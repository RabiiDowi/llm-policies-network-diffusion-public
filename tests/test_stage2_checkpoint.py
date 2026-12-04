import csv
import tempfile
import unittest
from pathlib import Path

from src.stage2_runner import load_completed_keys


FIELDS = ["run_key", "result"]


def append_checkpoint(path, keys):
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for key in keys:
            writer.writerow({"run_key": key, "result": 1})


class Stage2CheckpointTests(unittest.TestCase):
    def test_interrupt_resume_and_missing_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "checkpoint.csv"
            append_checkpoint(checkpoint, ["run-1", "run-2"])

            completed = load_completed_keys(checkpoint)
            self.assertEqual(completed, {"run-1", "run-2"})

            all_keys = ["run-1", "run-2", "run-3", "run-4"]
            missing = [key for key in all_keys if key not in completed]
            self.assertEqual(missing, ["run-3", "run-4"])

            with checkpoint.open("a", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=FIELDS)
                for key in missing:
                    writer.writerow({"run_key": key, "result": 1})

            resumed = load_completed_keys(checkpoint)
            clean = set(all_keys)
            self.assertEqual(resumed, clean)

            with checkpoint.open("r", newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 4)
            self.assertEqual(len({row["run_key"] for row in rows}), 4)

    def test_empty_checkpoint_is_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "checkpoint.csv"
            checkpoint.write_text("", encoding="utf-8")
            self.assertEqual(load_completed_keys(checkpoint), set())


if __name__ == "__main__":
    unittest.main()
