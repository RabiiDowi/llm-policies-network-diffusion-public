"""Resumable, deduplicating Stage 2 v2 runner for primary, Shapley, and sensitivity scenarios.

Output files are append-only CSVs written one unit at a time with flush + fsync.
On resume: a trailing partial line (interrupted write) is truncated, every row key is
loaded, duplicates abort the run, a provenance manifest (scenario definition, config,
policy, code, and calibration hashes) must match exactly, and only missing rows are
computed. Every random stream is a pure function of the design cell, so recomputed rows
are bit-identical to an uninterrupted run. Sensitivity outputs live in their own
directory (<output>/sensitivity/<name>/) and never touch the primary files.
"""

import csv
import hashlib
import json
import os
import shutil
from multiprocessing import get_context
from pathlib import Path

from . import PROTOCOL_VERSION
from .agents import load_topics, relevance_map
from .arms import node_probabilities
from .calibration import calibrate_ic
from .context import build_context
from .mechanisms import run_independent_cascade, run_linear_threshold, run_policy
from .policies import bootstrap_draw, load_post_counts, plugin_draw, smoothed_draw
from .scenarios import (EMPTY, cells, empty_coalition_key, find_scenario, has_deterministic_empty,
                        run_key, scenario_run_count, units, verify_all)
from .streams import edge_uniforms, node_uniforms, thresholds

RESULT_FIELDS = ["reach", "cascade_size", "new_propagation_events", "engage_count", "ignore_count",
                 "max_depth", "mean_depth", "rounds", "truncated"]
FIELDS = (["run_key", "stage", "layer", "topology", "size", "realization", "replicate", "draw",
           "placement", "topic", "arm", "family", "model", "prompt", "coalition", "parameter"]
          + RESULT_FIELDS + ["seed_count", "largest_component"])


DEFAULT_MIN_FREE_GB = 2.0
BYTES_PER_ROW_ESTIMATE = 320          # measured 160-300 bytes/row; rounded up for safety


class InsufficientDiskSpace(RuntimeError):
    pass


def key_digest(key):
    """64-bit digest of a run key. The resume set stores digests (~70 bytes each in a Python set)
    instead of ~220-byte strings, so the largest file (9.72M rows) needs < 1 GB in memory. A
    digest collision can only cause a row to be skipped, never duplicated; the probability over
    all 27.8M planned keys is ~2e-5. A collision would show up as an incomplete file
    (`complete: false` in the run summary; the analysis also requires the complete design)."""
    return int.from_bytes(hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest(), "big")


def free_gb(path):
    path = Path(path)
    while not path.exists():
        path = path.parent
    return shutil.disk_usage(path).free / 1e9


def check_disk(path, min_free_gb, rows_to_write=0):
    """Pre-flight and per-unit guard: refuse to write if free space would fall below the floor."""
    needed = rows_to_write * BYTES_PER_ROW_ESTIMATE / 1e9
    available = free_gb(path)
    if available - needed < min_free_gb:
        raise InsufficientDiskSpace(
            f"Free disk {available:.2f} GB at {path}; need {needed:.2f} GB for pending rows plus a "
            f"{min_free_gb:.1f} GB floor. Completed units are saved; free space and re-run to resume.")
    return available


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def code_hash():
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def scenario_dir(output_dir, scenario):
    path = Path(output_dir) / scenario["output"]
    return path.parent


# ----------------------------------------------------------------------------- calibration

def calibration_path(output_dir, scenario=None):
    if scenario is None or scenario["calibration"] == "primary":
        return Path(output_dir) / "ic_calibration.json"
    return scenario_dir(output_dir, scenario) / "ic_calibration.json"


def run_calibration(config, config_bytes, output_dir, scenario=None):
    """Fit reach-matched IC on held-out graphs; per scenario only for calibration='own'."""
    topics, _ = load_topics(config["protocol"]["posts"])
    policy = plugin_draw(load_post_counts(config["protocol"]["stage1_decisions"]),
                         config["protocol"]["stage1_raw_policies"])
    topologies = scenario["topologies"] if scenario else config["network"]["topologies"]
    results = [calibrate_ic(config, topology, size, topics, policy)
               for topology in topologies for size in config["network"]["sizes"]]
    payload = {"protocol_version": PROTOCOL_VERSION, "config_sha256": sha256_bytes(config_bytes),
               "policy_digest": policy.digest(), "code_sha256": code_hash(),
               "scenario": scenario["name"] if scenario else "primary", "strata": results}
    path = calibration_path(output_dir, scenario)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def load_calibration(config_bytes, path, policy_digest):
    path = Path(path)
    if not path.exists():
        raise RuntimeError(f"IC calibration missing ({path}): run the 'calibrate' stage first")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload["config_sha256"] != sha256_bytes(config_bytes) or payload["policy_digest"] != policy_digest:
        raise RuntimeError("IC calibration was produced under a different config or policy")
    return {(s["topology"], s["size"]): s["reach_matched_probability"] for s in payload["strata"]}


def needs_calibration(scenario):
    return any(arm["family"] == "ic" and arm.get("probability") == "calibrated" for arm in scenario["arms"]) \
        and scenario["kind"] == "diffusion"


# ----------------------------------------------------------------------------- worker

_WORKER = {}


def _init_worker(config, scenario, calibration):
    topics, _post_topic = load_topics(config["protocol"]["posts"])
    post_counts = load_post_counts(config["protocol"]["stage1_decisions"])
    if scenario["policy_source"] == "smoothed":
        base = smoothed_draw(config["protocol"]["stage1_smoothed_policies"])
    else:
        base = plugin_draw(post_counts, config["protocol"]["stage1_raw_policies"])
    _WORKER.clear()
    _WORKER.update(config=config, scenario=scenario, calibration=calibration, topics=topics,
                   post_topic=_post_topic, post_counts=post_counts, base=base)


def _policy_for(draw):
    if draw == 0:
        return _WORKER["base"]
    scenario = _WORKER["scenario"]
    return bootstrap_draw(_WORKER["post_counts"], draw, scenario["bootstrap_cluster"], _WORKER["post_topic"])


def _parse_coalition(label):
    if label is None:
        return None
    return frozenset() if label == EMPTY else frozenset(label.split("+"))


def compute_unit(unit, skip_keys=frozenset()):
    config, scenario, topics = _WORKER["config"], _WORKER["scenario"], _WORKER["topics"]
    max_rounds = config["execution"]["max_rounds"]
    context = build_context(config, unit["topology"], unit["size"], unit["realization"], topics,
                            seed_fraction=scenario["seed_fraction"],
                            interests_per_agent=scenario["interests_per_agent"])
    graph, seeds = context.graph, context.seeds
    rows = []
    if has_deterministic_empty(scenario):
        exposed = set(seeds) | {t for s in seeds for t in graph.out_neighbors[s]}
        rows.append(_row(scenario, unit, empty_coalition_key(scenario, unit), "-", "-",
                         {"arm": {"id": "__empty_coalition__", "family": "deterministic"},
                          "placement": None, "topic": None, "coalition": EMPTY}, "",
                         {"reach": len(exposed), "cascade_size": len(seeds), "new_propagation_events": 0,
                          "engage_count": None, "ignore_count": None, "max_depth": 0, "mean_depth": 0.0,
                          "rounds": 1 if len(exposed) > len(seeds) else 0, "truncated": False}, context))
    for replicate in unit["replicates"]:
        uniforms = node_uniforms(context.key, replicate, graph.size)
        arc_draws = None
        lt_cache = {}
        for draw in unit["draws"]:
            policy = _policy_for(draw)
            for cell in cells(scenario, unit, topics, replicate, draw):
                key = run_key(scenario, unit, replicate, draw, cell)
                if key in skip_keys:
                    continue
                arm = cell["arm"]
                parameter = ""
                if arm["family"] == "ic":
                    if arc_draws is None:
                        arc_draws = edge_uniforms(context.key, replicate, graph.arc_count)
                    parameter = (_WORKER["calibration"][(unit["topology"], unit["size"])]
                                 if arm["probability"] == "calibrated" else arm["probability"])
                    result = run_independent_cascade(graph, seeds, parameter, arc_draws, max_rounds)
                elif arm["family"] == "lt":
                    if arm["id"] not in lt_cache:
                        if arm["distribution"] == "uniform":
                            lt_cache[arm["id"]] = tuple(thresholds(context.key, replicate, graph.size,
                                                                   arm["low"], arm["high"]))
                        else:
                            lt_cache[arm["id"]] = (arm["value"],) * graph.size
                    parameter = arm["id"].split(":", 1)[1]
                    result = run_linear_threshold(graph, seeds, lt_cache[arm["id"]], max_rounds)
                else:
                    placement = cell["placement"] or "random"
                    relevance = relevance_map(context.interests, cell["topic"]) if cell["topic"] else None
                    reshare, engage = node_probabilities(
                        arm, policy, context.roles[placement], relevance, scenario["interests_per_agent"],
                        len(topics), coalition=_parse_coalition(cell["coalition"]),
                        reference=scenario["shapley_reference"])
                    result = run_policy(graph, seeds, reshare, engage, uniforms, max_rounds)
                rows.append(_row(scenario, unit, key, replicate, draw, cell, parameter, result.as_row(), context))
    return rows


def _row(scenario, unit, key, replicate, draw, cell, parameter, result, context):
    arm = cell["arm"]
    row = {"run_key": key, "stage": scenario["name"], "layer": scenario["layer"], "topology": unit["topology"],
           "size": unit["size"], "realization": unit["realization"], "replicate": replicate, "draw": draw,
           "placement": cell["placement"] or "", "topic": cell["topic"] or "", "arm": arm["id"],
           "family": arm["family"], "model": arm.get("model", ""), "prompt": arm.get("prompt", ""),
           "coalition": cell["coalition"] or "", "parameter": parameter,
           "seed_count": len(context.seeds), "largest_component": context.largest_component}
    for field in RESULT_FIELDS:
        row[field] = "" if result[field] is None else result[field]
    return row


def _compute_unit_task(args):
    unit, skip = args
    return unit, compute_unit(unit, frozenset(skip))


# ----------------------------------------------------------------------------- files

def repair_partial_line(path):
    """Truncate an interrupted trailing line. Returns the number of bytes removed."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return 0
    data = path.read_bytes()
    if data.endswith(b"\n"):
        return 0
    keep = data.rfind(b"\n") + 1
    with path.open("r+b") as file:
        file.truncate(keep)
        file.flush()
        os.fsync(file.fileno())
    return len(data) - keep


def load_existing_keys(path, digests=False):
    """Validate the file (schema, complete rows, no duplicate keys) and return its keys, or
    64-bit key digests when `digests` is True (memory-lean resume for very large files)."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return set()
    seen = set()
    count = 0
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        header = next(reader)
        if header != FIELDS:
            raise ValueError(f"Unexpected schema in {path}; refusing to append")
        width = len(FIELDS)
        for row in reader:
            if len(row) != width:
                raise ValueError(f"Malformed row in {path}; refusing to resume")
            seen.add(key_digest(row[0]) if digests else row[0])
            count += 1
    if count != len(seen):
        raise ValueError(f"Duplicate run keys in {path}; manual review required")
    return seen


def append_rows(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, extrasaction="raise")
        if new_file:
            writer.writeheader()
        writer.writerows(rows)
        file.flush()
        os.fsync(file.fileno())


def check_manifest(path, manifest):
    path = Path(path)
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != manifest:
            raise RuntimeError(f"Provenance manifest differs from {path}; refusing to mix versions")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------- streaming resume

def schedule(scenario, topics):
    """Yield (unit_index, unit, key) in exactly the order compute_unit writes rows."""
    for index, unit in enumerate(units(scenario)):
        for key in unit_keys_in_write_order(scenario, unit, topics):
            yield index, unit, key


def unit_keys_in_write_order(scenario, unit, topics):
    if has_deterministic_empty(scenario):
        yield empty_coalition_key(scenario, unit)
    for r in unit["replicates"]:
        for d in unit["draws"]:
            for c in cells(scenario, unit, topics, r, d):
                yield run_key(scenario, unit, r, d, c)


def scan_prefix(path, scenario, topics):
    """Constant-memory resume check. Units are written whole, in schedule order (imap is
    ordered), so a valid file is an exact prefix of the schedule; only the last unit can be
    partial (interrupted write). Verifies schema, row width, key order, uniqueness (implied by
    order) and no extra rows, without holding keys in memory.
    Returns (rows_matched, index of the last unit touched, keys of that unit already present)."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return 0, -1, []
    expected = schedule(scenario, topics)
    matched, last_index, last_unit_keys = 0, -1, []
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        if next(reader) != FIELDS:
            raise ValueError(f"Unexpected schema in {path}; refusing to append")
        width = len(FIELDS)
        for row in reader:
            if len(row) != width:
                raise ValueError(f"Malformed row {matched + 2} in {path}; refusing to resume")
            try:
                index, _, key = next(expected)
            except StopIteration:
                raise ValueError(f"{path} has more rows than the schedule; manual review required")
            if row[0] != key:
                raise ValueError(f"Row {matched + 2} of {path} is not the next scheduled run "
                                 f"(found {row[0]!r}, expected {key!r}); manual review required")
            if index != last_index:
                last_index, last_unit_keys = index, []
            last_unit_keys.append(key)
            matched += 1
    return matched, last_index, last_unit_keys


def scheduled_rows(scenario, topics):
    deterministic = sum(1 for _ in units(scenario)) if has_deterministic_empty(scenario) else 0
    return scenario_run_count(scenario, topics) + deterministic


# ----------------------------------------------------------------------------- driver

def unit_keys(scenario, unit, topics):
    keys = [run_key(scenario, unit, r, d, c)
            for r in unit["replicates"] for d in unit["draws"]
            for c in cells(scenario, unit, topics, r, d)]
    if has_deterministic_empty(scenario):
        keys.append(empty_coalition_key(scenario, unit))
    return keys


def run_scenario(config, config_bytes, name, layer, output_dir, workers=1, max_units=None, progress=print,
                 min_free_gb=DEFAULT_MIN_FREE_GB):
    topics, _ = load_topics(config["protocol"]["posts"])
    verify_all(config, topics)
    scenario = find_scenario(config, name, layer)
    post_counts = load_post_counts(config["protocol"]["stage1_decisions"])
    plugin = plugin_draw(post_counts, config["protocol"]["stage1_raw_policies"])
    calibration, calibration_hash = {}, None
    if needs_calibration(scenario):
        path = calibration_path(output_dir, scenario)
        calibration = load_calibration(config_bytes, path, plugin.digest())
        calibration_hash = sha256_bytes(path.read_bytes())
    output = Path(output_dir) / scenario["output"]
    manifest = {"protocol_version": PROTOCOL_VERSION, "scenario": scenario,
                "config_sha256": sha256_bytes(config_bytes), "policy_digest": plugin.digest(),
                "code_sha256": code_hash(), "calibration_sha256": calibration_hash, "fields": FIELDS,
                "planned_runs": scenario_run_count(scenario, topics)}
    check_manifest(output.with_suffix(".manifest.json"), manifest)
    repaired = repair_partial_line(output)
    if repaired:
        progress(f"Removed {repaired} bytes of an interrupted trailing row from {output}")
    matched, last_index, last_keys = scan_prefix(output, scenario, topics)
    total_rows = scheduled_rows(scenario, topics)

    pending = []
    pending_rows = 0
    for index, unit in enumerate(units(scenario)):
        if index < last_index:
            continue
        present = last_keys if index == last_index else []
        size = sum(1 for _ in unit_keys_in_write_order(scenario, unit, topics))
        if len(present) == size:
            continue
        pending.append((unit, present))
        pending_rows += size - len(present)
        if max_units is not None and len(pending) >= max_units:
            break
    available = check_disk(output.parent, min_free_gb, pending_rows)
    progress(f"{name}/{layer}: {matched}/{total_rows} rows present; {len(pending)} units ({pending_rows} rows) "
             f"to compute; {available:.1f} GB free")

    written = 0
    if workers > 1:
        pool = get_context("spawn").Pool(workers, initializer=_init_worker,
                                         initargs=(config, scenario, calibration))
        iterator = pool.imap(_compute_unit_task, pending)
    else:
        _init_worker(config, scenario, calibration)
        pool, iterator = None, map(_compute_unit_task, pending)
    try:
        for (unit, present), rows in zip(pending, (r for _, r in iterator)):
            skip = set(present)
            fresh = [row for row in rows if row["run_key"] not in skip]
            check_disk(output.parent, min_free_gb, len(fresh))   # stop cleanly between units
            append_rows(output, fresh)
            written += len(fresh)
    finally:
        if pool is not None:
            pool.close()
            pool.join()
    final_rows, _, _ = scan_prefix(output, scenario, topics)   # order, uniqueness, schema (streaming)
    return {"scenario": name, "layer": layer, "output": str(output), "rows_written": written,
            "rows_total": final_rows, "units_computed": len(pending),
            "planned_runs": manifest["planned_runs"], "complete": final_rows == total_rows}


def run_stage(config, config_bytes, stage, layer, output_dir, workers=1, max_units=None, progress=print,
              min_free_gb=DEFAULT_MIN_FREE_GB):
    """Backward-compatible entry point for the preregistered stages ('primary', 'shapley')."""
    if stage not in ("primary", "shapley"):
        raise ValueError(f"Unknown stage: {stage}")
    return run_scenario(config, config_bytes, stage, layer, output_dir, workers, max_units, progress, min_free_gb)
