// Build the final research presentation from presentation/deck_data.json (verified outputs).
// Usage: cd presentation && npm ci && node build_deck.js   (see presentation/README.md)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json"), "utf8"));
const OUT = path.join(__dirname, "LLM_Diffusion_Final_Presentation.pptx");
// Speaker notes are generated from the standalone speaking script, so the two cannot drift apart.
const SCRIPT = fs.readFileSync(path.join(__dirname, "final_speaking_script.md"), "utf8");
function NOTE(n) {
  const m = SCRIPT.match(new RegExp(`## Slide ${n}: [^\\n]*\\((\\d+:\\d+), ends[^\\n]*\\n([\\s\\S]*?)\\n---`));
  if (!m) throw new Error(`speaking script has no section for slide ${n}`);
  const spoken = m[2]
    .replace(/\*\[[^\]]*\]\*/g, "")          // stage directions
    .replace(/\*\*?([^*]+)\*\*?/g, "$1")        // markdown emphasis
    .split("\n").map((l) => l.trim()).filter(Boolean).join("\n");
  return `[~${m[1]}] ${spoken}`;
}

const THEME = {
  name: "Diffusion",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2933", lt1: "FFFFFF", dk2: "323F4B", lt2: "F2F4F7",
    accent1: "E4572E", accent2: "1A9E8F", accent3: "3D7DD6", accent4: "D9952B",
    accent5: "7660C4", accent6: "7B8794", hlink: "3D7DD6", folHlink: "7660C4",
  },
};
const HEX = {
  ink: "1F2933", ink2: "52606D", muted: "7B8794", grid: "E4E7EB", tint: "F2F4F7",
  coral: "E4572E", teal: "1A9E8F", blue: "3D7DD6", amber: "D9952B", purple: "7660C4",
  ns: "B8C2CC", dark: "1F2933",
};
const ROLE_COL = { sharer: HEX.coral, socializer: HEX.teal, viewer: HEX.amber, debater: HEX.purple };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "LLM-derived behavioural policies and information diffusion";
pres.subject = "Research Methods final presentation";
const C = pres.SchemeColor;
const W = 13.333;

// ---------------- layouts ----------------
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dark },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.55, w: 7.6, h: 2.2, fontSize: 32, bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.95, w: 7.4, h: 1.1, fontSize: 18, color: "CBD2D9", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  margin: [0.5, 0.6, 0.5, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.68, w: 12.1, h: 0.75, fontSize: 28, bold: true, color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
    { text: { text: "LLM behavioural policies × network diffusion  ·  Final presentation", options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: HEX.muted, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: HEX.muted, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT_DARK",
  background: { color: HEX.dark },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.68, w: 12.1, h: 0.75, fontSize: 28, bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } },
    { text: { text: "LLM behavioural policies × network diffusion  ·  Final presentation", options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: "9AA5B1", margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: "9AA5B1", align: "right" },
});

// ---------------- helpers ----------------
let objN = 0;
const nm = (s) => `${s}-${++objN}`;
function chip(slide, text, opts = {}) {
  const w = opts.w || 0.13 * text.length * 0.62 + 0.45;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: opts.x ?? 0.6, y: opts.y ?? 0.28, w, h: 0.3, rectRadius: 0.15,
    fill: { color: opts.fill || HEX.tint }, line: { type: "none" }, objectName: nm("chip"),
  });
  slide.addText(text, {
    x: opts.x ?? 0.6, y: opts.y ?? 0.28, w, h: 0.3, fontSize: 11, bold: true, align: "center", valign: "middle",
    color: opts.color || HEX.ink2, margin: 0, charSpacing: 1, isTextBox: true, objectName: nm("chip-text"),
  });
}
function card(slide, x, y, w, h, fill = HEX.tint) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { type: "none" }, objectName: nm("card") });
}
function dot(slide, x, y, d, color, label) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color }, line: { type: "none" }, objectName: nm("dot") });
  if (label) slide.addText(label, { x, y, w: d, h: d, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: nm("dot-label") });
}
function txt(slide, text, o) {
  slide.addText(text, { margin: 0, isTextBox: true, valign: "top", color: HEX.ink, fontSize: 14, objectName: nm("text"), ...o });
}
function bullets(slide, items, o) {
  const runs = items.map((t, i) => {
    const parts = Array.isArray(t) ? t : [{ text: t }];
    return parts.map((p, j) => ({
      text: p.text,
      options: { ...(p.options || {}), ...(j === 0 ? { bullet: { indent: 14 } } : {}), ...(j === parts.length - 1 && i < items.length - 1 ? { breakLine: true } : {}) },
    }));
  }).flat();
  slide.addText(runs, { margin: 0, isTextBox: true, valign: "top", color: HEX.ink, fontSize: 14, paraSpaceAfter: 6, objectName: nm("bullets"), ...o });
}
function stat(slide, x, y, w, big, label, color = HEX.ink, bigSize = 34) {
  txt(slide, big, { x, y, w, h: 0.62, fontSize: bigSize, bold: true, color, fontFace: THEME.headFontFace });
  txt(slide, label, { x, y: y + 0.64, w, h: 0.55, fontSize: 12, color: HEX.ink2 });
}
const chartBase = () => ({
  catAxisLabelColor: HEX.ink2, valAxisLabelColor: HEX.ink2, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false, legendColor: HEX.ink2, legendFontSize: 11,
  dataLabelColor: HEX.ink, dataLabelFontSize: 11,
});
const pct = (v) => `${(v * 100).toFixed(0)}%`;
const fmt = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1);

const S1 = D.stage1, F = D.family_counts, H = D.H_by_placement;
const sig = (k) => `${F[k].sig}/${F[k].n}`;

// ============ 1. Title ============
pres.addSection({ title: "Opening" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Opening" });
  chip(s, "RESEARCH METHODS · FINAL PRESENTATION", { y: 0.9, fill: "323F4B", color: "CBD2D9", w: 4.1 });
  s.addText("Who Spreads It, and Where They Sit: LLM-Derived Behavioural Policies in Network Diffusion", { placeholder: "title" });
  s.addText("From 14,400 LLM decisions to 27.8 million preregistered diffusion simulations and exact Shapley role attribution", { placeholder: "body" });
  txt(s, "Rabih Eldawi  ·  CSC689 Research Methods  ·  3 December 2026", { x: 0.7, y: 5.6, w: 7.4, h: 0.4, fontSize: 14, color: "9AA5B1" });
  const items = [
    ["14,400", "valid LLM decisions (Stage 1)"],
    ["27,831,960", "diffusion simulations (Stage 2)"],
    ["0", "truncated runs · 0 paid API calls in Stage 2"],
  ];
  items.forEach(([b, l], i) => {
    const y = 1.55 + i * 1.6;
    card(s, 8.95, y, 3.75, 1.35, "2A3642");
    txt(s, b, { x: 9.2, y: y + 0.18, w: 3.3, h: 0.6, fontSize: 32, bold: true, color: [HEX.coral, "5FC4B6", "8FB8EE"][i], fontFace: THEME.headFontFace });
    txt(s, l, { x: 9.2, y: y + 0.8, w: 3.3, h: 0.4, fontSize: 13, color: "CBD2D9" });
  });
  s.addNotes(NOTE(1));
}

// ============ 2. Recap (one slide): problem, prior work, gap, RQs, contribution ============
pres.addSection({ title: "Recap" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Recap" });
  chip(s, "RECAP OF PROPOSAL · ~1.5 MIN", { w: 2.95 });
  s.addText("Recap: problem, prior work, gap and research questions", { placeholder: "title" });
  const cols = [
    ["1", HEX.blue, "Problem", [
      "IC and LT give every node the same rule",
      "Real users differ by role and by whether content matches their interests",
    ]],
    ["2", HEX.teal, "Prior work", [
      "Threshold / cascade: Granovetter 1978; Kempe et al. 2003",
      "LLM agents as users: Park; Gao; Törnberg (2023)",
      "Degree placement: Pinheiro & Vasconcelos 2025",
      "LLM behaviour → diffusion: Feng et al. 2025",
    ]],
    ["3", HEX.coral, "Gap", [
      "LLM behaviour usually stays implicit inside the simulation loop",
      "Few studies carry LLM sampling uncertainty into network results",
      "Little role attribution under controlled network placement",
    ]],
  ];
  const cw = 3.95, cg = 0.125;
  cols.forEach(([n, col, head, items], i) => {
    const x = 0.6 + i * (cw + cg);
    card(s, x, 1.6, cw, 2.55);
    dot(s, x + 0.25, 1.78, 0.42, col, n);
    txt(s, head, { x: x + 0.8, y: 1.8, w: cw - 1.0, h: 0.4, fontSize: 17, bold: true, fontFace: THEME.headFontFace });
    bullets(s, items, { x: x + 0.25, y: 2.35, w: cw - 0.45, h: 1.75, fontSize: 12, paraSpaceAfter: 4 });
  });
  card(s, 0.6, 4.35, 7.8, 2.4);
  txt(s, "Research questions", { x: 0.85, y: 4.5, w: 7.3, h: 0.35, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  const rqs = [
    ["RQ1", "Do the LLM and the prompt change behavioural policies and simulated reach?"],
    ["RQ2", "Does role heterogeneity matter beyond the mean reshare rate, and does placement matter?"],
    ["RQ3", "Does contextual relevance (post matches interest) change diffusion?"],
    ["RQ4", "Which roles account for reach (Shapley), relative to established IC / LT baselines?"],
  ];
  rqs.forEach(([k, q], i) => {
    const y = 4.95 + i * 0.44;
    txt(s, k, { x: 0.85, y, w: 0.7, h: 0.38, fontSize: 13, bold: true, color: HEX.coral, fontFace: THEME.headFontFace });
    txt(s, q, { x: 1.6, y, w: 6.65, h: 0.38, fontSize: 12.5 });
  });
  card(s, 8.55, 4.35, 4.15, 2.4, HEX.dark);
  txt(s, "Contribution", { x: 8.8, y: 4.5, w: 3.7, h: 0.35, fontSize: 16, bold: true, color: "FFFFFF", fontFace: THEME.headFontFace });
  bullets(s, [
    "Frozen, explicit LLM-derived policies (Stage 1 → Stage 2)",
    "Controlled placement with the mean reshare rate held fixed",
    "Stage 1 uncertainty carried into every contrast",
    "Exact role-level Shapley; preregistered, AI-assisted audit",
  ], { x: 8.8, y: 4.95, w: 3.75, h: 1.75, fontSize: 12, color: "E4E7EB", paraSpaceAfter: 3 });
  s.addNotes(NOTE(2));
}

// ============ 3. Framework ============
pres.addSection({ title: "Methodology" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Methodology" });
  chip(s, "WHAT WE BUILT", { w: 1.75 });
  s.addText("From LLM decisions to attributed diffusion in four steps", { placeholder: "title" });
  const steps = [
    [HEX.blue, "Stage 1", "LLM decisions", "3 models × 2 prompts × 4 roles × 10 posts × 3 contexts × 20 reps", "14,400 decisions"],
    [HEX.teal, "Policies", "Frozen policies", "P(IGNORE / ENGAGE / RESHARE) per model × prompt × role (× relevance)", "12 policies + pooled"],
    [HEX.coral, "Stage 2", "Network diffusion", "120 graphs · 39 arms · 3 role placements · common random numbers", "27.8 M simulations"],
    [HEX.purple, "Analysis", "Contrasts & Shapley", "Paired contrasts, two-layer uncertainty, Holm; exact Shapley over 2⁴ role coalitions", "1,404 reach contrasts"],
  ];
  const bw = 2.75, gap = 0.37;
  steps.forEach(([col, tag, head, body, foot], i) => {
    const x = 0.6 + i * (bw + gap);
    card(s, x, 1.85, bw, 3.6);
    dot(s, x + 0.25, 2.1, 0.55, col, String(i + 1));
    txt(s, tag.toUpperCase(), { x: x + 0.95, y: 2.2, w: 1.7, h: 0.35, fontSize: 12, bold: true, color: col, charSpacing: 1 });
    txt(s, head, { x: x + 0.25, y: 2.85, w: bw - 0.45, h: 0.45, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
    txt(s, body, { x: x + 0.25, y: 3.4, w: bw - 0.45, h: 1.3, fontSize: 14, color: HEX.ink2 });
    txt(s, foot, { x: x + 0.25, y: 4.8, w: bw - 0.45, h: 0.4, fontSize: 15, bold: true, color: HEX.ink });
    if (i < 3) s.addShape(pres.shapes.CHEVRON, { x: x + bw + 0.09, y: 3.45, w: 0.2, h: 0.38, fill: { color: "9AA5B1" }, line: { type: "none" }, objectName: nm("arrow") });
  });
  card(s, 0.6, 5.75, 12.1, 0.95, "FDEDE8");
  txt(s, [
    { text: "Research governance:  ", options: { bold: true, color: HEX.coral } },
    { text: "preregistered protocol (stage2-v2.0.0 + Amendments A–C) · Stage 1 inputs checksummed (18/18 before and after) · no parameter changed after launch · AI-assisted interpretation audit · post-analysis p-value correction disclosed" },
  ], { x: 0.85, y: 5.9, w: 11.6, h: 0.7, fontSize: 14, valign: "middle" });
  s.addNotes(NOTE(3));
}

// ============ 4. Stage 1 ============
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Methodology" });
  chip(s, "STAGE 1 · POLICY EXTRACTION", { w: 2.8 });
  s.addText("Stage 1: personas are followed; models differ in how strongly", { placeholder: "title" });
  card(s, 0.6, 1.75, 4.3, 4.95);
  txt(s, "Design", { x: 0.85, y: 1.95, w: 3.8, h: 0.4, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
  bullets(s, [
    [{ text: "Models: ", options: { bold: true } }, { text: "Llama 3.1 8B Instruct, Ministral 8B, Qwen3.5 9B" }],
    [{ text: "Prompts: ", options: { bold: true } }, { text: "concise vs detailed" }],
    [{ text: "Roles: ", options: { bold: true } }, { text: "sharer, socializer, viewer, debater" }],
    [{ text: "Context: ", options: { bold: true } }, { text: "baseline, high relevance, low relevance" }],
    [{ text: "Content: ", options: { bold: true } }, { text: "10 neutral posts on 8 topics, 20 repetitions" }],
    [{ text: "Output: ", options: { bold: true } }, { text: "strict IGNORE / ENGAGE / RESHARE (temperature 0.7)" }],
  ], { x: 0.85, y: 2.45, w: 3.85, h: 3.0, fontSize: 14 });
  txt(s, [
    { text: "14,400 / 14,400 valid", options: { bold: true, color: HEX.ink, breakLine: true } },
    { text: `IGNORE ${pct(S1.action_share.IGNORE)} · ENGAGE ${pct(S1.action_share.ENGAGE)} · RESHARE ${pct(S1.action_share.RESHARE)}`, options: { color: HEX.ink2 } },
  ], { x: 0.85, y: 5.7, w: 3.85, h: 0.8, fontSize: 14 });

  const order = ["llama/concise", "llama/detailed", "mistral/concise", "mistral/detailed", "qwen/concise", "qwen/detailed"];
  const lab = { "llama/concise": "Llama con", "llama/detailed": "Llama det", "mistral/concise": "Mistral con", "mistral/detailed": "Mistral det", "qwen/concise": "Qwen con", "qwen/detailed": "Qwen det" };
  const roles = ["sharer", "socializer", "viewer", "debater"];
  const rr = S1.baseline_reshare_by_role;
  txt(s, "P(RESHARE) by role, baseline context (200 decisions per bar)", { x: 5.2, y: 1.75, w: 7.5, h: 0.35, fontSize: 14, bold: true });
  s.addChart(pres.charts.BAR, roles.map((r) => ({ name: r[0].toUpperCase() + r.slice(1), labels: order.map((o) => lab[o]), values: order.map((o) => rr[o][r]) })), {
    x: 5.1, y: 2.1, w: 7.6, h: 3.85, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: roles.map((r) => ROLE_COL[r]), ...chartBase(),
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0%",
    showLegend: true, legendPos: "t", objectName: "chart-stage1-reshare",
  });
  txt(s, "Sharers reshare 70–97% of posts, largely a persona manipulation check; other role cells ≤ 10.5%, except Llama/detailed viewers (34.5%) and socializers (25.5%). Mistral's non-sharers never reshared (0 of 200 per cell).", { x: 5.2, y: 6.0, w: 7.5, h: 0.75, fontSize: 12.5, color: HEX.ink2 });
  s.addNotes(NOTE(4));
}

// ============ 5. Stage 2 ============
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Methodology" });
  chip(s, "STAGE 2 · DIFFUSION ENGINE", { w: 2.7 });
  s.addText("Stage 2: the policies drive cascades on three network families", { placeholder: "title" });
  s.addImage({ path: path.join(__dirname, "figures", "topologies.png"), x: 0.75, y: 1.6, w: 7.6, h: 2.99, altText: "Example ER, WS and BA graphs with 100 nodes; top-25% degree nodes in coral, bottom-25% in teal", objectName: "img-topologies" });
  txt(s, [
    { text: "● ", options: { color: HEX.coral } }, { text: "top-25% degree = hub slots     " },
    { text: "● ", options: { color: HEX.teal } }, { text: "bottom-25% degree = periphery slots     (illustration: N = 100)" },
  ], { x: 0.85, y: 4.65, w: 7.5, h: 0.3, fontSize: 12, color: HEX.ink2 });
  const blocks = [
    ["Networks", "ER, WS, BA; mean degree 6; N = 200 and 1,000; 20 realisations each = 120 graphs"],
    ["Seeding", "2% of nodes (half by top degree); one fixed seed set per graph, shared by all arms"],
    ["Decision rule", "Single exposure: each node draws once, on first exposure; RESHARE exposes all neighbours, IGNORE / ENGAGE stop. Later exposures are ignored"],
  ];
  blocks.forEach(([h, b], i) => {
    const y = 5.15 + i * 0.6;
    txt(s, h, { x: 0.85, y, w: 1.75, h: 0.5, fontSize: 14, bold: true, color: HEX.coral });
    txt(s, b, { x: 2.6, y, w: 5.8, h: 0.55, fontSize: 13 });
  });
  card(s, 8.75, 1.75, 3.95, 4.95);
  txt(s, "Role placement (the key factor)", { x: 9.0, y: 1.95, w: 3.5, h: 0.4, fontSize: 17, bold: true, fontFace: THEME.headFontFace });
  const pl = [
    [HEX.blue, "Random", "roles assigned independently of degree"],
    [HEX.coral, "Sharers on hubs", "sharers occupy the top-25% degree nodes"],
    [HEX.teal, "Sharers on periphery", "sharers occupy the bottom-25% degree nodes"],
  ];
  pl.forEach(([col, h, b], i) => {
    const y = 2.55 + i * 0.95;
    dot(s, 9.0, y + 0.05, 0.3, col);
    txt(s, h, { x: 9.45, y, w: 3.1, h: 0.35, fontSize: 14, bold: true });
    txt(s, b, { x: 9.45, y: y + 0.35, w: 3.1, h: 0.5, fontSize: 13, color: HEX.ink2 });
  });
  txt(s, "In placement comparisons, role proportions (N/4 each) and the average reshare probability are preserved; only where roles sit changes. Each agent has one interest out of the 8 topics, which sets post relevance.", { x: 9.0, y: 5.4, w: 3.5, h: 1.2, fontSize: 12, color: HEX.ink2 });
  s.addNotes(NOTE(5));
}

// ============ 6. Experimental design & evaluation ============
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Methodology" });
  chip(s, "EVALUATION DESIGN", { w: 2.05 });
  s.addText("Preregistered contrasts, end-to-end uncertainty, baselines", { placeholder: "title" });
  const rows = [
    ["Family", "Question (paired contrast on reach)", "Tests"],
    ["H  heterogeneity", "Role policy vs homogeneous arm with identical q̄", "216"],
    ["M  models", "Same prompt, different LLM", "216"],
    ["P  prompts", "Same LLM, detailed vs concise", "108"],
    ["R  relevance", "All-high vs all-low relevance; realistic mix vs low", "216"],
    ["T  template", "Per-agent contextual vs role-only template", "108"],
    ["E  baselines", "LLM policies vs IC / LT baselines (descriptive)", "432"],
  ];
  s.addTable(rows.map((r, i) => r.map((c, j) => ({
    text: c, options: { bold: i === 0 || j === 0, color: i === 0 ? "FFFFFF" : HEX.ink, fill: { color: i === 0 ? HEX.dark : i % 2 ? "FFFFFF" : HEX.tint }, fontSize: 13, align: j === 2 ? "right" : "left", valign: "middle" },
  }))), { x: 0.6, y: 1.75, w: 7.2, colW: [1.85, 4.45, 0.9], rowH: 0.42, border: { type: "solid", pt: 0.5, color: HEX.grid }, margin: [0.03, 0.1, 0.03, 0.1], objectName: "tbl-families" });
  txt(s, "Each contrast is estimated in all 18 strata (3 topologies × 2 sizes × 3 placements). Holm correction within family.", { x: 0.6, y: 4.85, w: 7.2, h: 0.5, fontSize: 12, color: HEX.ink2 });
  card(s, 0.6, 5.45, 7.2, 1.25, "FDEDE8");
  txt(s, [
    { text: "Baselines = reference points, not accuracy benchmarks.  ", options: { bold: true, color: HEX.coral } },
    { text: "Established IC and LT models (Kempe et al. 2003); no real cascades are predicted. IC reach-matched on held-out graphs (p* = 0.101–0.177; within 1.4 pp); LT θ ~ U[0,1]; IC at raw p = 0.218." },
  ], { x: 0.85, y: 5.55, w: 6.75, h: 1.08, fontSize: 12, valign: "middle" });

  card(s, 8.1, 1.75, 4.6, 4.95);
  txt(s, "Statistical evaluation", { x: 8.35, y: 1.95, w: 4.1, h: 0.4, fontSize: 17, bold: true, fontFace: THEME.headFontFace });
  bullets(s, [
    [{ text: "Outcome: ", options: { bold: true } }, { text: "reach = unique exposed nodes incl. seeds, % of N" }],
    [{ text: "Pairing: ", options: { bold: true } }, { text: "common random numbers across arms" }],
    [{ text: "Two-layer 95% CI: ", options: { bold: true } }, { text: "graph-cluster + Stage 1 post-cluster bootstrap (1,000 draws × 5 panel graphs × 3 replicates)" }],
    [{ text: "Boundary rule: ", options: { bold: true } }, { text: "conservative interval when policy variance hits 0; a related p-value inconsistency was corrected and documented" }],
    [{ text: "Multiplicity: ", options: { bold: true } }, { text: "Holm within family (primary), with sensitivity checks (BH, BY)" }],
    [{ text: "Integrity: ", options: { bold: true } }, { text: "0 of 27,831,960 runs truncated (200-round cap)" }],
  ], { x: 8.35, y: 2.45, w: 4.15, h: 4.1, fontSize: 12, paraSpaceAfter: 6 });
  s.addNotes(NOTE(6));
}

// ============ 7. Result 1: placement ============
pres.addSection({ title: "Results" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  chip(s, "RESULT 1 · PLACEMENT · STRONGEST RESULT", { w: 3.95, fill: "FDEDE8", color: HEX.coral });
  s.addText("Where sharers sit shifts reach strongly, mean held fixed", { placeholder: "title" });
  const am = D.arm_means, k = "role_only:qwen:concise|";
  const topo = ["BA", "ER", "WS"];
  txt(s, "Reach, % of N: role-only Qwen/concise, N = 1,000 (mean of 20 graphs)", { x: 0.6, y: 1.7, w: 6.9, h: 0.35, fontSize: 14, bold: true });
  s.addChart(pres.charts.BAR, [
    { name: "Sharers on periphery", labels: topo, values: topo.map((t) => am[k + "sharer_periphery"][t + "1000"]) },
    { name: "Random placement", labels: topo, values: topo.map((t) => am[k + "random"][t + "1000"]) },
    { name: "Sharers on hubs", labels: topo, values: topo.map((t) => am[k + "sharer_hub"][t + "1000"]) },
  ], {
    x: 0.5, y: 2.05, w: 7.0, h: 4.0, barDir: "col", barGrouping: "clustered", barGapWidthPct: 55,
    chartColors: [HEX.teal, HEX.blue, HEX.coral], ...chartBase(), catAxisLabelFontSize: 14,
    valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 25, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
    showLegend: true, legendPos: "t", objectName: "chart-placement",
  });
  txt(s, "Example: on ER, reach moves from 34% (periphery) to 77% (random) to 91% (hubs) of the network, with the same mean reshare rate.", { x: 0.6, y: 6.1, w: 6.9, h: 0.6, fontSize: 13, color: HEX.ink2 });

  const cards = [
    [HEX.coral, `${H.sharer_hub.sig}/${H.sharer_hub.n}`, "Sharers on hubs", "significant; BA/ER +5.4 to +27.7 pp, WS +2.9 to +26.9 pp"],
    [HEX.teal, `${H.sharer_periphery.sig}/${H.sharer_periphery.n}`, "Sharers on periphery", "significant; BA/ER −9.8 to −41.5 pp, WS −1.9 to −15.5 pp (after a documented statistical correction)"],
    [HEX.muted, `${H.random.sig}/${H.random.n}`, "Random placement: design null", "−0.7 to +0.6 pp at N = 1,000. Expected from the single-exposure engine, not an empirical discovery"],
  ];
  cards.forEach(([col, big, h, b], i) => {
    const y = 1.75 + i * 1.33;
    card(s, 7.85, y, 4.85, 1.18);
    txt(s, big, { x: 8.05, y: y + 0.22, w: 1.45, h: 0.6, fontSize: 28, bold: true, color: col, fontFace: THEME.headFontFace });
    txt(s, h, { x: 9.55, y: y + 0.12, w: 3.0, h: 0.32, fontSize: 14, bold: true });
    txt(s, b, { x: 9.55, y: y + 0.45, w: 3.0, h: 0.65, fontSize: 12, color: HEX.ink2 });
  });
  card(s, 7.85, 5.8, 4.85, 0.9, "FDEDE8");
  txt(s, [
    { text: "Descriptive scale: median |placement Δ| 17.8 pp vs |model Δ| 8.7 pp (N = 1,000); ", options: { bold: true } },
    { text: "not like-for-like (placement set to extremes) and reversed on cascade size. BA hub ceiling: 12 of 24 arms ≥ 95% of N." },
  ], { x: 8.05, y: 5.86, w: 4.55, h: 0.82, fontSize: 10.5, valign: "middle" });
  s.addNotes(NOTE(7));
}

// ============ 8. Result 2: models, prompts, relevance ============
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  chip(s, "RESULT 2 · MODELS, PROMPTS, CONTEXT", { w: 3.6, fill: "FDEDE8", color: HEX.coral });
  s.addText("Model and prompt effects are real, selective, and track q̄", { placeholder: "title" });
  const fr = D.forest_er1000_random;
  const labels = fr.map(([l, v]) => `${l}   ${fmt(v.est)}`);
  txt(s, "Δ reach, pp of N, with 95% interval: role-only, ER, N = 1,000, random placement", { x: 0.6, y: 1.7, w: 7.3, h: 0.35, fontSize: 14, bold: true });
  s.addChart(pres.charts.BAR, [
    { name: "Holm-significant", labels, values: fr.map(([, v]) => (v.sig ? v.est : 0)) },
    { name: "Not significant after Holm", labels, values: fr.map(([, v]) => (v.sig ? 0 : v.est)) },
  ], {
    x: 0.5, y: 2.05, w: 7.4, h: 4.25, barDir: "bar", barGrouping: "stacked", barGapWidthPct: 45,
    chartColors: [HEX.blue, HEX.ns], ...chartBase(), catAxisLabelFontSize: 12,
    catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisMinVal: -20, valAxisMaxVal: 40, valAxisMajorUnit: 10, valAxisLabelFormatCode: "0",
    showLegend: true, legendPos: "t", objectName: "chart-forest-models",
  });
  txt(s, "Rows 1–4: models · rows 5–6: unsupported model rankings · rows 7–9: prompt (detailed − concise)", { x: 0.6, y: 6.35, w: 7.3, h: 0.35, fontSize: 11, color: HEX.muted });

  const blocks = [
    ["Models & prompts", `${sig("M_models")} model and ${sig("P_prompts")} prompt contrasts significant. Llama/detailed and Qwen/concise give more reach; the prompt effect is model-specific (Llama +, Qwen −, Mistral mostly n.s.).`],
    ["Why", "Direction follows the policy's mean reshare rate q̄ (Spearman 0.988–0.996 between q̄ and reach in every stratum; includes homogeneous arms)."],
    ["Relevance", "All-high vs all-low: every estimate positive (+1.5 to +32.1 pp at N = 1,000); 55/108 significant (Holm). Mistral: 2/36 Holm, 31/36 BH, 4/36 BY, so procedure-dependent. Realistic mix: +0.2 to +5.9 pp."],
    ["Template", `Contextual vs role-only template: all 108 estimates negative, ${F.T_template_plus_context.sig} significant (q̄ falls, e.g. Llama/det 0.40 → 0.22).`],
  ];
  let y = 1.75;
  blocks.forEach(([h, b], i) => {
    const hgt = [1.35, 1.15, 1.35, 1.05][i];
    card(s, 8.2, y, 4.5, hgt - 0.1);
    txt(s, h, { x: 8.4, y: y + 0.1, w: 4.1, h: 0.3, fontSize: 14, bold: true, color: HEX.coral });
    txt(s, b, { x: 8.4, y: y + 0.4, w: 4.1, h: hgt - 0.55, fontSize: 11.5 });
    y += hgt;
  });
  s.addNotes(NOTE(8));
}

// ============ 9. Result 3: Shapley ============
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  chip(s, "RESULT 3 · SHAPLEY ATTRIBUTION", { w: 3.15, fill: "FDEDE8", color: HEX.coral });
  s.addText("Sharers earn most of the credit; placement redistributes it", { placeholder: "title" });
  const sh = D.shapley_share;
  const plc = ["random", "sharer_hub", "sharer_periphery"];
  const plab = ["Random", "Sharers on hubs", "Sharers on periphery"];
  const roles = ["sharer", "socializer", "viewer", "debater"];
  txt(s, "Mean Shapley share of reach gained, all arms and strata (non-resharing reference)", { x: 0.6, y: 1.7, w: 7.4, h: 0.35, fontSize: 14, bold: true });
  s.addChart(pres.charts.BAR, roles.map((r) => ({ name: r[0].toUpperCase() + r.slice(1), labels: plab, values: plc.map((p) => sh[p][r]) })), {
    x: 0.5, y: 2.05, w: 7.5, h: 2.75, barDir: "bar", barGrouping: "percentStacked", barGapWidthPct: 45,
    chartColors: roles.map((r) => ROLE_COL[r]), ...chartBase(), catAxisLabelFontSize: 13, catAxisOrientation: "maxMin",
    valAxisLabelFormatCode: "0%", showLegend: true, legendPos: "t", objectName: "chart-shapley",
  });
  const head = ["Placement", "Sharer", "Socializer", "Viewer", "Debater", "Non-sharers"];
  const trows = plc.map((p, i) => [plab[i], ...roles.map((r) => sh[p][r].toFixed(2)), (sh[p].socializer + sh[p].viewer + sh[p].debater).toFixed(2)]);
  s.addTable([head, ...trows].map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 5, fontSize: 12, color: i === 0 ? HEX.ink2 : HEX.ink, align: j ? "right" : "left", fill: { color: i % 2 ? HEX.tint : "FFFFFF" } } }))), {
    x: 0.6, y: 5.0, w: 7.3, colW: [2.0, 1.0, 1.1, 1.0, 1.0, 1.2], rowH: 0.36, border: { type: "none" }, margin: [0.02, 0.1, 0.02, 0.1], objectName: "tbl-shapley",
  });
  const pts = [
    ["Largely restates Stage 1 under random placement", "Shapley share ≈ share of summed reshare probabilities (r = 0.999, mean |diff| 0.006). Sharer dominance is built into the personas."],
    ["What the network adds", "The match weakens under hubs (r = 0.989) and periphery (r = 0.918); non-sharers' credit moves 0.12 → 0.05 → 0.30."],
    ["Reference matters", "Mean-matched reference: non-sharers −3.5 to −9.3% of N, sharers +6.9 to +29.8%. Same ranking, different magnitudes and signs."],
    ["Definition & scope", "φ = weighted average of a role's marginal contribution over all 2⁴ coalitions (exact; efficiency gap ≤ 2.3e-13). Explains the simulated outcome, not LLM reasoning."],
  ];
  pts.forEach(([h, b], i) => {
    const y = 1.75 + i * 1.24;
    card(s, 8.25, y, 4.45, 1.12);
    txt(s, h, { x: 8.45, y: y + 0.1, w: 4.1, h: 0.3, fontSize: 13, bold: true, color: HEX.coral });
    txt(s, b, { x: 8.45, y: y + 0.4, w: 4.1, h: 0.68, fontSize: 12 });
  });
  s.addNotes(NOTE(9));
}

// ============ 10. Robustness, limitations, conclusions ============
pres.addSection({ title: "Closing" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Closing" });
  chip(s, "ROBUSTNESS · LIMITATIONS · CONCLUSIONS", { w: 3.85 });
  s.addText("Placement findings are robust; the claims stay conditional", { placeholder: "title" });
  const sc = [["Jeffreys-smoothed policies", 100], ["2 interests per agent", 100], ["4 interests per agent", 100], ["Seed fraction 1%", 98.4], ["Seed fraction 5%", 96.2], ["Directed ER", 93.7]];
  txt(s, "Effect direction: % of contrasts keeping their sign (|Δ| > 1% of N)", { x: 0.6, y: 1.7, w: 5.6, h: 0.35, fontSize: 14, bold: true });
  s.addChart(pres.charts.BAR, [{ name: "Same sign", labels: sc.map((x) => x[0]), values: sc.map((x) => x[1]) }], {
    x: 0.5, y: 2.0, w: 5.7, h: 2.6, barDir: "bar", barGapWidthPct: 40, chartColors: [HEX.teal], ...chartBase(), catAxisLabelFontSize: 12,
    catAxisOrientation: "maxMin", valAxisMinVal: 0, valAxisMaxVal: 112, valAxisMajorUnit: 25, valAxisHidden: true, valGridLine: { style: "none" },
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", showLegend: false, objectName: "chart-robustness",
  });
  card(s, 0.6, 4.7, 5.6, 0.95, "E6F4F2");
  txt(s, [
    { text: "Significance (topic-cluster bootstrap): ", options: { bold: true } },
    { text: "762 of 806 significant contrasts stay significant; placement 134/136 (Holm, corrected p); all hub/periphery signs hold in every scenario." },
  ], { x: 0.8, y: 4.78, w: 5.25, h: 0.8, fontSize: 12, valign: "middle" });

  txt(s, "Limitations", { x: 6.6, y: 1.7, w: 6.0, h: 0.35, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  bullets(s, [
    [{ text: "Synthetic evidence: ", options: { bold: true } }, { text: "no real cascades; claims concern simulated reach, not human behaviour" }],
    [{ text: "Simple contagion: ", options: { bold: true } }, { text: "one decision per node makes the random-placement null structural" }],
    [{ text: "Imposed placement: ", options: { bold: true } }, { text: "counterfactual extremes; BA/ER hub ceilings" }],
    [{ text: "Narrow Stage 1 content: ", options: { bold: true } }, { text: "10 posts on 8 topics; few bootstrap clusters, so borderline results are tentative" }],
    [{ text: "Baselines are reference points: ", options: { bold: true } }, { text: "no accuracy claim; IC reach 21% → 99% as p goes 0.02 → 0.30 (ER)" }],
  ], { x: 6.6, y: 2.1, w: 6.1, h: 3.6, fontSize: 13, paraSpaceAfter: 5 });

  card(s, 0.6, 5.8, 12.1, 0.95, HEX.dark);
  txt(s, [
    { text: "Conclusions  ", options: { bold: true, color: HEX.coral } },
    { text: "(1) Strongest result: with the mean held fixed, placing sharers by degree shifts simulated reach strongly (up to +27.7 / −41.5 pp). (2) Model and prompt effects are selective and act mainly through q̄. (3) Shapley credit is reference-dependent and mostly mirrors Stage 1, except where placement redistributes it.", options: { color: "FFFFFF" } },
  ], { x: 0.85, y: 5.88, w: 11.6, h: 0.8, fontSize: 13, valign: "middle" });
  s.addNotes(NOTE(10));
}

// ============ 11. Publication target ============
{
  const s = pres.addSlide({ masterName: "CONTENT_DARK", sectionTitle: "Closing" });
  chip(s, "PUBLICATION PLAN", { w: 1.9, fill: "323F4B", color: "CBD2D9" });
  s.addText("Target: Information Processing & Management, VSI: AINet", { placeholder: "title" });
  card(s, 0.6, 1.75, 6.3, 4.95, "2A3642");
  txt(s, "TARGET JOURNAL AND SPECIAL ISSUE", { x: 0.9, y: 1.98, w: 5.7, h: 0.3, fontSize: 12, bold: true, color: HEX.coral, charSpacing: 1 });
  txt(s, "Information Processing & Management (Elsevier)", { x: 0.9, y: 2.3, w: 5.75, h: 0.85, fontSize: 20, bold: true, color: "FFFFFF", fontFace: THEME.headFontFace });
  bullets(s, [
    "Special issue: Explainable AI and Network Science for Social Systems and Collective Intelligence (category VSI: AINet)",
    "Topic 8: LLM-based social simulation for behavior prediction",
    "Fit: network science and explaining simulated diffusion (strong); agents are LLM-derived and interact only via the network",
    "Exploratory prediction (previously collected decisions): policies predicted LLM-agent decisions on unseen posts better than a pooled baseline (log-loss 0.582 vs 1.061); not prediction of human behaviour",
  ], { x: 0.9, y: 3.3, w: 5.75, h: 3.3, fontSize: 13, color: "E4E7EB", paraSpaceAfter: 6 });

  card(s, 7.2, 1.75, 5.5, 2.35, "2A3642");
  txt(s, "SUBMISSION CHECKLIST", { x: 7.45, y: 1.98, w: 5.0, h: 0.3, fontSize: 12, bold: true, color: "5FC4B6", charSpacing: 1 });
  bullets(s, [
    "Highlights (5) · 6 keywords · CRediT statement",
    "Confirm review model and reference style on the official Guide for Authors",
    "Deadline 31 Mar 2027 per a third-party listing; confirm on the official page",
  ], { x: 7.45, y: 2.35, w: 5.05, h: 1.7, fontSize: 13, color: "E4E7EB", paraSpaceAfter: 4 });
  card(s, 7.2, 4.35, 5.5, 2.35, "2A3642");
  txt(s, "NEXT STEPS", { x: 7.45, y: 4.5, w: 5.0, h: 0.3, fontSize: 12, bold: true, color: "8FB8EE", charSpacing: 1 });
  bullets(s, [
    [{ text: "With the paper: ", options: { bold: true, color: "FFFFFF" } }, { text: "release code, frozen policies, preregistration, checksums" }],
    [{ text: "Future work, not in this study: ", options: { bold: true, color: "FFFFFF" } }, { text: "an exposure-sensitive model where P(RESHARE) depends on how many neighbours reshared, plus relevance and role. Needs new, authorised exposure-varied LLM data and a broader post set." }],
  ], { x: 7.45, y: 4.85, w: 5.05, h: 1.8, fontSize: 12, color: "E4E7EB", paraSpaceAfter: 4 });
  s.addNotes(NOTE(11));
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  // Post-process: add custom 95% error bars to the model/prompt chart (pptxgenjs has no error-bar API).
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  const fr = D.forest_er1000_random;
  let patched = 0;
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    let xml = await zip.file(name).async("string");
    if (!xml.includes("Holm-significant")) continue;
    let si = 0;
    xml = xml.replace(/<c:ser>([\s\S]*?)<\/c:ser>/g, (m, inner) => {
      const isSig = si++ === 0;
      const pts = (f) => fr.map(([, v], i) => `<c:pt idx="${i}"><c:v>${(v.sig === isSig ? f(v) : 0).toFixed(2)}</c:v></c:pt>`).join("");
      const lit = (f) => `<c:numLit><c:formatCode>General</c:formatCode><c:ptCount val="${fr.length}"/>${pts(f)}</c:numLit>`;
      const err = `<c:errBars><c:errBarType val="both"/><c:errValType val="cust"/><c:noEndCap val="1"/>` +
        `<c:plus>${lit((v) => v.hi - v.est)}</c:plus><c:minus>${lit((v) => v.est - v.lo)}</c:minus>` +
        `<c:spPr><a:ln w="15875"><a:solidFill><a:srgbClr val="${HEX.ink}"/></a:solidFill></a:ln></c:spPr></c:errBars>`;
      patched++;
      return `<c:ser>${inner.replace("<c:cat>", err + "<c:cat>")}</c:ser>`;
    });
    zip.file(name, xml);
  }
  if (patched !== 2) throw new Error(`expected to patch 2 series, patched ${patched}`);
  // pptxgenjs cannot write theme colours: put THEME's colour scheme and name into the theme part.
  const THEME_PART = "ppt/theme/theme1.xml";
  const SLOTS = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];
  const scheme = `<a:clrScheme name="${THEME.name}">` +
    SLOTS.map((k) => `<a:${k}><a:srgbClr val="${THEME.colors[k]}"/></a:${k}>`).join("") + "</a:clrScheme>";
  const theme = (await zip.file(THEME_PART).async("string"))
    .replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => scheme)
    .replace(/(<a:(?:theme|fontScheme)\b[^>]*?\bname=")[^"]*"/g, (_, head) => `${head}${THEME.name}"`);
  if (!theme.includes(scheme)) throw new Error("theme part has no colour scheme to replace");
  zip.file(THEME_PART, theme);
  for (const n of Object.keys(zip.files)) if (zip.files[n].dir) delete zip.files[n];   // no bare folder entries (files kept)
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", OUT);
})();
