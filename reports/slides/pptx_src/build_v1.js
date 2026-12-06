// CoastEye pitch deck, PowerPoint version. Theme = the web UI tokens (globals.css); fonts = Geist / Geist Mono / Instrument Serif.
// Coordinates are written in the HTML deck's 1280x720 px space and converted to inches (96 px = 1 in → 13.333 x 7.5 in).
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const OUT = process.argv[2];
const IMG = path.join(__dirname, "img");
const THEME = {
  name: "CoastEye",
  headFontFace: "Instrument Serif",
  bodyFontFace: "Geist",
  colors: {
    dk1: "E9F2EE", lt1: "021015", dk2: "9FB8B6", lt2: "0A3440",
    accent1: "4FD1C5", accent2: "3FD08A", accent3: "E9D6A6", accent4: "4C86FF", accent5: "FF8A1E", accent6: "127A7A",
    hlink: "4FD1C5", folHlink: "9FB8B6",
  },
};
const HEX = { foam: "E9F2EE", mist: "9FB8B6", abyss: "021015", deep: "06222B", trench: "0A3440", shallow: "4FD1C5", leaf: "3FD08A", sand: "E9D6A6", machine: "4C86FF", human: "FF8A1E", lagoon: "127A7A", deadleaf: "A8743F" };
const SERIF = "Instrument Serif", SANS = "Geist", MONO = "Geist Mono";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: SERIF, bodyFontFace: SANS };
pres.title = "CoastEye: Greenathon 1.0 pitch";
pres.author = "Team Karaxis";
pres.company = "Team Karaxis";
const C = pres.SchemeColor;
const K = { foam: C.text1, mist: C.text2, abyss: C.background1, trench: C.background2, shallow: C.accent1, leaf: C.accent2, sand: C.accent3, machine: C.accent4, human: C.accent5, lagoon: C.accent6 };

const p = (v) => +(v / 96).toFixed(4);
const S = pres.ShapeType;
let N = 0;
const name = (s) => `${s}-${++N}`;

// ---------- primitives
function txt(slide, text, o) {
  slide.addText(text, {
    x: p(o.x), y: p(o.y), w: p(o.w), h: p(o.h), margin: 0, isTextBox: true, objectName: name(o.id || "text"),
    fontFace: o.font || SANS, fontSize: o.size || 13, color: o.color || K.foam, bold: !!o.bold, italic: !!o.italic,
    align: o.align || "left", valign: o.valign || "top", charSpacing: o.cs, lineSpacingMultiple: o.lsm, paraSpaceAfter: o.psa, fit: "none",
  });
}
const hud = (slide, text, o) => txt(slide, text.toUpperCase(), { font: MONO, size: 8.5, cs: 1.6, color: K.mist, h: 16, ...o });
function card(slide, x, y, w, h, o = {}) {
  slide.addShape(S.roundRect, {
    x: p(x), y: p(y), w: p(w), h: p(h), rectRadius: p(o.r || 16), objectName: name(o.id || "card"),
    fill: { color: o.fill || K.trench, transparency: o.t ?? 45 }, line: { color: o.line || K.mist, transparency: o.lt ?? 80, width: 0.75 },
  });
}
function dot(slide, x, y, color, d = 7) {
  slide.addShape(S.ellipse, { x: p(x), y: p(y), w: p(d), h: p(d), fill: { color }, line: { type: "none" }, objectName: name("dot") });
}
function hudDot(slide, text, x, y, w, color) { dot(slide, x, y + 4.5, color); hud(slide, text, { x: x + 14, y, w: w - 14 }); }
function bar(slide, x, y, w, h, frac, color) {
  slide.addShape(S.roundRect, { x: p(x), y: p(y), w: p(w), h: p(h), rectRadius: p(h / 2), fill: { color: K.mist, transparency: 88 }, line: { type: "none" }, objectName: name("track") });
  if (frac > 0) slide.addShape(S.roundRect, { x: p(x), y: p(y), w: p(Math.max(w * frac, h)), h: p(h), rectRadius: p(h / 2), fill: { color }, line: { type: "none" }, objectName: name("fill") });
}
// bullet list with coloured dots (UI style); heights estimated from text length
function list(slide, items, x, y, w, o = {}) {
  const size = o.size || 13, lh = size * 1.333 * 1.38, color = o.dot || K.shallow, gap = o.gap ?? 9;
  const cpl = (w - 18) / (size * 1.333 * 0.45);
  items.forEach((it, idx) => {
    const plain = typeof it === "string" ? it : it.map((r) => r.text).join("");
    const lines = (o.lines && o.lines[idx]) || Math.max(1, Math.ceil(plain.length / cpl));
    dot(slide, x, y + lh / 2 - 3.5, color);
    const runs = typeof it === "string" ? it : it.map((r) => ({ text: r.text, options: r.b ? { bold: true, color: K.foam } : {} }));
    txt(slide, runs, { x: x + 18, y, w: w - 18, h: lines * lh + 2, size, color: o.color || K.foam, lsm: 1.12 });
    y += lines * lh + gap;
  });
  return y;
}
const stat = (slide, x, y, w, h, label, color, big, small, note) => {
  card(slide, x, y, w, h);
  hudDot(slide, label, x + 18, y + 16, w - 30, color);
  txt(slide, [{ text: big, options: {} }, { text: small ? "  " + small : "", options: { fontSize: 15, color: K.mist } }], { x: x + 18, y: y + 38, w: w - 30, h: 44, font: SERIF, size: 34, valign: "bottom" });
  if (note) txt(slide, note, { x: x + 18, y: y + 88, w: w - 30, h: h - 96, size: 10.5, color: K.mist, lsm: 1.1 });
};
const titleRuns = (parts) => parts.map((t, i) => (typeof t === "string" ? { text: t, options: {} } : { text: t.e, options: { italic: true, color: t.s ? K.sand : K.leaf } }));

// ---------- layouts
const brand = [
  { image: { path: path.join(__dirname, "icon_eye.png"), x: p(40), y: p(27), w: p(37), h: p(22) } },
  { text: { text: "Coast", options: { x: p(82), y: p(22), w: p(52), h: p(32), margin: 0, fontFace: SERIF, italic: true, fontSize: 17, color: K.foam, valign: "middle", align: "right", wrap: false } } },
  { text: { text: "Eye", options: { x: p(144), y: p(22), w: p(60), h: p(32), margin: 0, fontFace: SANS, bold: true, fontSize: 14, color: K.foam, valign: "middle" } } },
];
const footL = (t) => ({ text: { text: t, options: { x: p(40), y: p(684), w: p(600), h: p(16), margin: 0, fontFace: MONO, fontSize: 8, charSpacing: 1.6, color: K.mist } } });
const footR = (t) => ({ text: { text: t, options: { x: p(640), y: p(684), w: p(600), h: p(16), margin: 0, fontFace: MONO, fontSize: 8, charSpacing: 1.6, color: K.mist, align: "right" } } });
pres.defineSlideMaster({
  title: "CoastEye Title",
  background: { path: path.join(IMG, "bg.jpg") },
  objects: [
    { image: { path: path.join(IMG, "hero.jpg"), x: p(520), y: 0, w: p(760), h: p(720) } },
    ...brand,
  ],
});
pres.defineSlideMaster({
  title: "CoastEye Content",
  background: { path: path.join(IMG, "bg.jpg") },
  slideNumber: { x: p(1168), y: p(20), w: p(72), h: p(34), fontFace: SANS, fontSize: 11, color: K.abyss, align: "center", valign: "middle", margin: 0 },
  objects: [
    ...brand,
    { text: { text: "", options: { shape: pres.ShapeType.roundRect, x: p(1168), y: p(20), w: p(72), h: p(34), rectRadius: p(17), fill: { color: K.foam }, line: { type: "none" } } } },
    { placeholder: { options: { name: "section", type: "body", x: p(340), y: p(29), w: p(600), h: p(18), margin: 0, align: "center", fontFace: MONO, fontSize: 8.5, charSpacing: 1.6, color: K.mist }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: p(40), y: p(114), w: p(1200), h: p(58), margin: 0, fontFace: SERIF, fontSize: 40, color: K.foam, align: "left", valign: "top" }, text: "" } },
  ],
});

function content(section, kicker, title, sectionTitle) {
  const s = pres.addSlide({ masterName: "CoastEye Content", sectionTitle });
  s.addText(section.toUpperCase(), { placeholder: "section" });
  s.addText(titleRuns(title), { placeholder: "title" });
  return s;
}

// =====================================================================================================
pres.addSection({ title: "Opening" });
{ // 1 · Title
  const s = pres.addSlide({ masterName: "CoastEye Title", sectionTitle: "Opening" });
  // corner brackets, as in the UI
  const ln = (x, y, w, h) => s.addShape(S.line, { x: p(x), y: p(y), w: p(w), h: p(h), line: { color: K.foam, width: 0.75, transparency: 40 }, objectName: name("corner") });
  ln(680, 96, 22, 0); ln(680, 96, 0, 22); ln(1218, 656, 22, 0); ln(1240, 634, 0, 22);
  txt(s, [{ text: "Every piece", options: { breakLine: true } }, { text: "of litter.", options: { italic: true, color: K.sand } }], { x: 64, y: 200, w: 680, h: 200, font: SERIF, size: 76, lsm: 0.86 });
  txt(s, "SAM 2 as a teacher, a 6 MB student that runs on the board, and a test set that never leaks.", { x: 64, y: 418, w: 540, h: 70, size: 16, color: K.foam, lsm: 1.2 });
  card(s, 1010, 540, 230, 92, { fill: K.abyss, t: 25, r: 14 });
  hud(s, "Test tile · unseen", { x: 1010, y: 552, w: 214, align: "right" });
  txt(s, "640 × 640", { x: 1010, y: 570, w: 214, h: 30, font: MONO, size: 19, align: "right" });
  hud(s, "Final model · 7 classes", { x: 1010, y: 604, w: 214, align: "right" });
  s.addNotes("0:00–0:15. Who we are, in one sentence: we segment beach litter in drone images with a model small enough for the board, trained with SAM 2 as a teacher. The image is our final model on a tile it never saw.");
}

{ // 2 · Problem
  const s = content("The problem", "Why it matters", ["Drones see the beach. ", { e: "Nobody counts the litter.", s: 1 }], "Opening");
  txt(s, "One drone flight gives thousands of tiles. Today they are screened by hand, or the survey is done on foot.", { x: 40, y: 180, w: 1100, h: 22, size: 13, color: K.mist });
  const W = (1200 - 3 * 14) / 4;
  [["Typical item size", K.human, "≈16", "pixels", "a 2.5 cm item at the median drone resolution (0.54 cm/px)"],
   ["Drone protocol", K.sand, "None", "standard", "15 European studies, 5–40 m altitudes, manual or ad-hoc screening"],
   ["Our data", K.shallow, "9,539", "tiles", "TUN-MED-MAR-UAV-LITTER · 20,767 objects · Tunisian beaches"],
   ["On the beach", K.leaf, "0", "network", "so the model has to run on the device carried there"]]
    .forEach((d, i) => stat(s, 40 + i * (W + 14), 220, W, 132, ...d));
  card(s, 40, 366, 680, 296);
  hud(s, "What makes it hard", { x: 64, y: 388, w: 600 });
  list(s, [[{ text: "Small, thin, shiny objects on bright sand: ", b: 1 }, { text: "caps, bottle necks, fabric scraps." }],
           [{ text: "7 imbalanced classes: ", b: 1 }, { text: "plastic has 9.5× more objects than the rarest class." }],
           [{ text: "Hand-drawn masks are loose: ", b: 1 }, { text: "a few pixels of sand are a big share of a small mask." }]],
    64, 418, 630, { dot: K.human, size: 13.5, gap: 14 });
  card(s, 734, 366, 506, 296);
  hud(s, "What the challenge asks", { x: 758, y: 388, w: 460 });
  txt(s, titleRuns(["Get a ", { e: "light, accurate", s: 1 }, " segmentation model out of the foundation models."]), { x: 758, y: 414, w: 458, h: 120, font: SERIF, size: 25, lsm: 1.05 });
  txt(s, "Sources: Gonçalves et al., Environmental Pollution 315 (2022), drone beach-litter review; GESAMP 2019 (macro-litter > 2.5 cm).", { x: 758, y: 594, w: 458, h: 44, size: 10, color: K.mist });
  s.addNotes("0:15–0:40. Litter is small (about 16 px), the classes are imbalanced, and beaches have no network. So we need masks, not boxes, from a model that runs on a small board.");
}

{ // 3 · Solution
  const s = content("Our solution", "Teacher → student → board", ["SAM 2 teaches. ", { e: "A 6 MB model" }, " does the work."], "Opening");
  txt(s, "The foundation model is used offline, on the training labels only. The deployed network is a plain YOLO26n-seg: no extra cost on the board.", { x: 40, y: 180, w: 1150, h: 22, size: 13, color: K.mist });
  const steps = [
    ["P1 · Data", "Leak-free, balanced", "Split by source photo with a gap, gate-checked. Copy-paste of rare classes.", "ratio 9.5 → 3.0"],
    ["P2 · Baseline", "YOLO26n-seg", "Family 2, NMS-free, Ultralytics defaults, 3 seeds.", "0.552 ± 0.007"],
    ["P3 · Teacher", "Gated SAM 2 labels", "SAM 2 redraws an outline only where it agrees with the annotator. Pre-train on them, fine-tune on the originals.", "+1.4 mAP · +3.3 mIoU"],
    ["P4–P5 · Student", "On the board", "NCNN FP16 export, numpy-only pipeline, measured at 640 × 640.", "5.3 MB · FP16 loss 0.0"],
    ["P6 · Agent", "Self-running lab", "A LangGraph agent plans and runs the deployment experiments and builds the ablation and Pareto chart.", "12 runs · fully logged"],
  ];
  const W = (1200 - 4 * 26) / 5;
  steps.forEach(([no, h, b, k], i) => {
    const x = 40 + i * (W + 26);
    card(s, x, 226, W, 340);
    hud(s, no, { x: x + 18, y: 246, w: W - 30, color: K.shallow });
    txt(s, h, { x: x + 18, y: 270, w: W - 30, h: 64, font: SERIF, size: 22, lsm: 0.95 });
    txt(s, b, { x: x + 18, y: 340, w: W - 30, h: 150, size: 11.5, color: K.foam, lsm: 1.15 });
    s.addShape(S.line, { x: p(x + 18), y: p(510), w: p(W - 36), h: 0, line: { color: K.mist, transparency: 80, width: 0.75 }, objectName: name("rule") });
    txt(s, k, { x: x + 18, y: 524, w: W - 30, h: 18, font: MONO, size: 10, color: K.leaf });
    if (i < 4) txt(s, "→", { x: x + W + 2, y: 384, w: 22, h: 24, size: 16, color: K.shallow, align: "center" });
  });
  txt(s, "Method follows the brief: baseline → contribution → ablation → 3 seeds → test on unseen images → embedded → statistics.", { x: 40, y: 590, w: 1100, h: 18, size: 11, color: K.mist });
  s.addNotes("0:40–1:00. One pipeline, five steps. Key point: SAM 2 is the teacher, used offline; the student is what we deploy and what is scored.");
}

pres.addSection({ title: "Method" });
{ // 4 · P1
  const s = content("P1 · Data · Leak-free split", "Finding · the official split leaks", ["A test set that ", { e: "never saw" }, " training"], "Method");
  txt(s, "1,423 of the 1,440 official test tiles share a source photo or video frame with the training set.", { x: 40, y: 180, w: 1100, h: 22, size: 13, color: K.mist });
  const W = (1200 - 3 * 14) / 4;
  [["Clean train / val / test", K.shallow, "5,894", "/ 814 / 803"], ["Leakage gate", K.leaf, "0", "shared · PASS"], ["Class ratio max/min", K.sand, "9.5", "→ 3.0"], ["mAP inflated by the leak", K.human, "+17", "pts"]]
    .forEach((d, i) => stat(s, 40 + i * (W + 14), 218, W, 92, ...d));
  card(s, 40, 324, 640, 340);
  hud(s, "Balancing · train objects per class", { x: 64, y: 344, w: 600 });
  const cls = ["Plastic", "Fabrics", "Other", "Glass", "Metal", "Cardboard", "Wood"];
  s.addChart(pres.ChartType.bar, [
    { name: "Before", labels: cls, values: [6419, 1768, 1351, 1270, 901, 837, 675] },
    { name: "After copy-paste", labels: cls, values: [6419, 2141, 2140, 2179, 2145, 2140, 2140] },
  ], {
    x: p(52), y: p(364), w: p(616), h: p(290), barDir: "bar", barGrouping: "clustered", barGapWidthPct: 45, chartColors: [HEX.mist, HEX.leaf],
    catAxisOrientation: "maxMin", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLabelColor: HEX.foam, catAxisLabelFontSize: 10, catAxisLabelFontFace: "+mn-lt", catAxisLineShow: false,
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: HEX.mist, dataLabelFontSize: 8.5, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "#,##0",
    showLegend: true, legendPos: "b", legendColor: HEX.mist, legendFontSize: 9, legendFontFace: "+mn-lt", objectName: name("chart-balance"),
  });
  card(s, 694, 324, 546, 340);
  hud(s, "Same model, two test sets · mask mAP50-95", { x: 718, y: 344, w: 500 });
  [["Official test (leaky)", 0.721, K.mist], ["Our clean test", 0.552, K.leaf]].forEach(([l, v, c], i) => {
    const y = 378 + i * 34;
    txt(s, l, { x: 718, y, w: 160, h: 18, size: 12 });
    bar(s, 880, y + 4, 270, 10, v, c);
    txt(s, v.toFixed(3), { x: 1160, y, w: 56, h: 18, font: MONO, size: 11.5, align: "right" });
  });
  txt(s, titleRuns(["The leak adds ", { e: "17 points", s: 1 }, ". We show both, and decide on the clean one."]), { x: 718, y: 462, w: 500, h: 80, font: SERIF, size: 24, lsm: 1.05 });
  txt(s, "Split grouped by source photo and neighbouring frames, with a gap; near-duplicate check, rotation-invariant. Mask check: 0 broken polygons, 55 double labels (0.2%).", { x: 718, y: 580, w: 500, h: 60, size: 10.5, color: K.mist, lsm: 1.1 });
  s.addNotes("1:00–1:30. First finding: the official test leaks, +17 points. We built a grouped split with a gap and a gate that checks near-duplicates, even rotated ones. Balancing is copy-paste of rare objects, train only; val and test keep the real class mix.");
}

{ // 5 · P2
  const s = content("P2 · Baseline", "No foundation model · defaults · 3 seeds", ["The baseline is ", { e: "the model we deploy" }], "Method");
  txt(s, "So every point gained in P3 is measured on the network that runs on the board.", { x: 40, y: 180, w: 1100, h: 22, size: 13, color: K.mist });
  card(s, 40, 218, 590, 300);
  hud(s, "Why YOLO26n-seg (family 2)", { x: 64, y: 240, w: 540 });
  list(s, [[{ text: "NMS-free: ", b: 1 }, { text: "no costly post-processing step on an embedded CPU." }],
           [{ text: "Nano size: ", b: 1 }, { text: "fits a 1 GB board, and leaves room for the camera pipeline." }],
           [{ text: "640 px: ", b: 1 }, { text: "the tile size, and the resolution the jury measures at." }],
           [{ text: "Defaults kept ", b: 1 }, { text: "(\"sans modification\"): only epochs 40, batch 32 and seed set. Kaggle 2×T4." }]],
    64, 270, 545, { size: 13, gap: 11 });
  card(s, 644, 218, 596, 300);
  hud(s, "Mask mAP · mean ± std over seeds 0, 1, 2", { x: 668, y: 240, w: 540 });
  const hdr = (t, a = "right") => ({ text: t, options: { fontFace: MONO, fontSize: 8, color: K.mist, align: a, charSpacing: 1.2 } });
  const B = { type: "solid", pt: 0.5, color: HEX.trench }, NB = { type: "none" };
  const cell = (t, o = {}) => ({ text: t, options: { fontFace: o.mono ? MONO : SANS, fontSize: 11.5, color: o.c || K.foam, align: o.a || "right", fill: o.fill ? { color: o.fill } : undefined, bold: !!o.b } });
  const hi = "0B3033";
  s.addTable([
    [hdr("", "left"), hdr("VAL"), hdr("CLEAN TEST"), hdr("OFFICIAL (LEAKY)")],
    [cell("mAP50", { a: "left" }), cell("0.748 ± .008", { mono: 1 }), cell("0.702 ± .012", { mono: 1 }), cell("0.893 ± .002", { mono: 1 })],
    [cell("mAP50-95", { a: "left", fill: hi, b: 1 }), cell("0.604 ± .005", { mono: 1, fill: hi }), cell("0.552 ± .007", { mono: 1, fill: hi, c: K.leaf }), cell("0.721 ± .002", { mono: 1, fill: hi })],
    [cell("mIoU (conf .25)", { a: "left" }), cell("—", { mono: 1, c: K.mist }), cell("0.591 ± .011", { mono: 1 }), cell("—", { mono: 1, c: K.mist })],
  ], { x: p(664), y: p(268), w: p(556), colW: [p(130), p(130), p(140), p(156)], rowH: p(34), border: [NB, NB, B, NB], valign: "middle", margin: [0, 0.07, 0, 0.07], objectName: name("table-p2") });
  txt(s, "Seeds agree within 0.007, so a gap above ≈ 1.5 pts is real. Best val epoch 35 of 40. Weakest class: Other (0.28); best: Glass (0.84).", { x: 668, y: 424, w: 548, h: 60, size: 10.5, color: K.mist, lsm: 1.1 });
  const W = (1200 - 3 * 14) / 4;
  [["Parameters", K.shallow, "3.09", "M"], ["Compute at 640", K.shallow, "10.4", "GFLOPs"], ["Weights", K.leaf, "6.3", "MB"], ["Post-processing", K.sand, "0", "NMS"]]
    .forEach((d, i) => stat(s, 40 + i * (W + 14), 532, W, 132, ...d, ["the nano size of family 2", "the jury measures at 640 × 640", "best.pt, before export", "end-to-end head, no NMS step"][i]));
  s.addNotes("1:30–1:45. Fast slide: why nano, why family 2, defaults, 3 seeds, the numbers.");
}

{ // 6 · P3 method
  const s = content("P3 · Contribution · Method", "Foundation model as teacher · pseudo-annotation", ["SAM 2 redraws the outline ", { e: "only when it agrees" }], "Method");
  card(s, 40, 194, 620, 166);
  hud(s, "Agreement gate, per object", { x: 64, y: 212, w: 560 });
  list(s, [[{ text: "Prompt SAM 2.1-tiny ", b: 1 }, { text: "with the annotator's box." }],
           [{ text: "Keep its mask only if IoU ≥ 0.75 ", b: 1 }, { text: "with the annotator and it forms one clean piece." }],
           [{ text: "Else keep the hand polygon. ", b: 1 }, { text: "18,294 of 19,302 outlines refined (94.8%)." }]], 64, 238, 575, { size: 12.5, gap: 6 });
  card(s, 40, 372, 620, 124);
  hud(s, "Two-stage training", { x: 64, y: 390, w: 560 });
  list(s, [[{ text: "Stage 1: ", b: 1 }, { text: "40 epochs on the SAM 2 masks (tight shapes)." }],
           [{ text: "Stage 2: ", b: 1 }, { text: "20 epochs on the annotator masks, to match how the test is labelled." }]], 64, 416, 575, { size: 12.5, gap: 6 });
  card(s, 40, 508, 620, 156);
  hud(s, "Why drone images · state of the art", { x: 64, y: 524, w: 560 });
  txt(s, "On ≈16 px objects, a loose hand outline costs a lot of mask IoU. SAM 2 is tight on caps and bottles but fragments fabric, hence the gate. Builds on SAM-generated masks for remote sensing (SAMRS, NeurIPS 2023) and promptable SAM 2 (Meta, 2024), and adds agreement filtering plus a fine-tune back to the target label style.",
    { x: 64, y: 546, w: 572, h: 110, size: 11, lsm: 1.12 });
  card(s, 674, 194, 566, 470);
  s.addImage({ path: path.join(IMG, "sam2_sheet.jpg"), x: p(690), y: p(210), w: p(534), h: p(534 / 1.5114), objectName: name("sam2-examples"), altText: "Six training objects with the annotator outline in sand and the accepted SAM 2 outline in green" });
  const ly = 590;
  s.addShape(S.line, { x: p(694), y: p(ly + 8), w: p(22), h: 0, line: { color: K.sand, width: 2 }, objectName: name("legend") });
  txt(s, "Annotator", { x: 722, y: ly, w: 100, h: 18, size: 11.5 });
  s.addShape(S.line, { x: p(820), y: p(ly + 8), w: p(22), h: 0, line: { color: K.leaf, width: 2 }, objectName: name("legend") });
  txt(s, "SAM 2 (accepted)", { x: 848, y: ly, w: 160, h: 18, size: 11.5 });
  txt(s, "Train-set examples at IoU 0.83. Median IoU between SAM 2 and the annotators: 0.90.", { x: 694, y: 616, w: 526, h: 34, size: 10.5, color: K.mist });
  s.addNotes("1:45–2:15. The contribution. Hand outlines are generous; SAM 2 is tight but sometimes wrong. We accept SAM 2 only when it agrees. Then pre-train on SAM 2 and fine-tune back on the annotators. It runs offline only, so it costs nothing on the board.");
}

{ // 7 · P3 ablation
  const s = content("P3 · Ablation · 3 seeds", "Clean test · never seen · mean ± std", ["SAM 2 is a ", { e: "regulariser" }, ", not a shortcut"], "Method");
  card(s, 40, 194, 780, 470);
  hud(s, "Ablation · each row adds or changes one thing · mask mAP50-95, axis 0.50–0.58", { x: 64, y: 214, w: 740 });
  const X0 = 300, BW = 300;
  hud(s, "Step", { x: 64, y: 244, w: 200, size: 7.5 }); hud(s, "mAP50-95", { x: 620, y: 244, w: 110, size: 7.5, align: "right" }); hud(s, "mIoU", { x: 740, y: 244, w: 60, size: 7.5, align: "right" });
  const rows = [
    ["No balancing (1 seed)", 0.537, 0, K.mist, "0.537", "0.643"],
    ["+ balancing = P2", 0.552, 0.007, K.shallow, "0.552 ± .007", "0.591"],
    ["+ 20 epochs, no SAM 2", 0.540, 0.009, K.human, "0.540 ± .009", "0.588"],
    ["SAM 2 labels only", 0.526, 0.006, K.human, "0.526 ± .006", "0.595"],
    ["SAM 2 + fine-tune = P3 final", 0.554, 0.012, K.leaf, "0.554 ± .012", "0.621"],
  ];
  const f = (v) => (v - 0.5) / 0.08;
  rows.forEach(([l, v, sd, c, vs, mi], i) => {
    const y = 270 + i * 62, last = i === 4;
    if (last) s.addShape(S.roundRect, { x: p(52), y: p(y - 8), w: p(756), h: p(48), rectRadius: p(8), fill: { color: K.leaf, transparency: 90 }, line: { type: "none" }, objectName: name("hi-row") });
    txt(s, l, { x: 64, y: y + 4, w: 230, h: 20, size: 12.5, bold: last });
    bar(s, X0, y + 8, BW, 12, f(v), c);
    if (sd) {
      const a = X0 + BW * f(v - sd), b = X0 + BW * f(v + sd);
      s.addShape(S.line, { x: p(a), y: p(y + 14), w: p(b - a), h: 0, line: { color: K.foam, width: 1.5 }, objectName: name("std") });
      s.addShape(S.line, { x: p(a), y: p(y + 9), w: 0, h: p(10), line: { color: K.foam, width: 1.5 }, objectName: name("std") });
      s.addShape(S.line, { x: p(b), y: p(y + 9), w: 0, h: p(10), line: { color: K.foam, width: 1.5 }, objectName: name("std") });
    }
    txt(s, vs, { x: 610, y: y + 5, w: 120, h: 18, font: MONO, size: 11, align: "right", color: last ? K.leaf : K.foam });
    txt(s, mi, { x: 740, y: y + 5, w: 60, h: 18, font: MONO, size: 11, align: "right" });
  });
  txt(s, "White whisker = ± 1 std over 3 seeds. Per class vs the control: Metal +4.2, Glass +1.8, Fabrics +1.7, Wood +1.6, Other +1.1.", { x: 64, y: 594, w: 730, h: 40, size: 10.5, color: K.mist });
  stat(s, 834, 194, 406, 140, "SAM 2 effect · same 20 epochs", K.leaf, "+1.4", "mAP50-95", "+1.9 mAP50 · +3.3 mIoU over the control");
  stat(s, 834, 348, 406, 140, "Vs the P2 baseline", K.shallow, "+3.0", "mIoU", "+0.8 mAP50 · +0.2 mAP50-95 (within seed noise)");
  card(s, 834, 502, 406, 162);
  txt(s, titleRuns(["Without SAM 2, 20 more epochs ", { e: "memorise", s: 1 }, ": clean test −1.2, leaky test +0.9. With SAM 2 first, they generalise."]), { x: 856, y: 522, w: 364, h: 124, font: SERIF, size: 20, lsm: 1.08 });
  s.addNotes("2:15–2:50. The control run is the key: the same extra epochs without SAM 2 overfit. With SAM 2 first, +1.4 mAP and +3.3 mIoU. Be honest: against P2 alone, mAP50-95 is within noise; the clear gain is mIoU.");
}

pres.addSection({ title: "Results" });
{ // 8 · P4
  const s = content("P4 · Test-set results", "Karaxis_predictions.json · COCO RLE masks · scored with pycocotools", ["Final model on ", { e: "images it never saw" }], "Results");
  const W = (1200 - 3 * 14) / 4;
  [["Official · mask mAP50-95", K.shallow, "0.704", "", "1,440 tiles · mAP50 0.875 · mAP75 0.802"],
   ["Official · mIoU", K.shallow, "0.772", "", "7 classes, background excluded"],
   ["Clean · mask mAP50-95", K.leaf, "0.522", "", "803 tiles, no shared source · mAP50 0.663"],
   ["Clean · mIoU", K.leaf, "0.608", "", "conf 0.5, chosen on val, not on test"]]
    .forEach((d, i) => stat(s, 40 + i * (W + 14), 194, W, 132, ...d));
  card(s, 40, 340, 700, 324);
  hud(s, "Mask mAP50-95 per class", { x: 64, y: 358, w: 600 });
  const cls = ["Glass", "Metal", "Plastic", "Cardboard", "Wood", "Fabrics", "Other"];
  s.addChart(pres.ChartType.bar, [
    { name: "Official test", labels: cls, values: [0.847, 0.842, 0.775, 0.680, 0.652, 0.611, 0.524] },
    { name: "Clean test", labels: cls, values: [0.848, 0.635, 0.632, 0.363, 0.468, 0.439, 0.270] },
  ], {
    x: p(52), y: p(376), w: p(676), h: p(280), barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: [HEX.mist, HEX.leaf],
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLabelColor: HEX.foam, catAxisLabelFontSize: 10, catAxisLabelFontFace: "+mn-lt", catAxisLineShow: false,
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: HEX.mist, dataLabelFontSize: 8, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0.00",
    showLegend: true, legendPos: "t", legendColor: HEX.mist, legendFontSize: 9, legendFontFace: "+mn-lt", objectName: name("chart-perclass"),
  });
  card(s, 754, 340, 486, 324);
  hud(s, "Read it right", { x: 778, y: 358, w: 420 });
  list(s, [[{ text: "1,423 of 1,440 ", b: 1 }, { text: "official test tiles share a source photo with train. The clean test measures generalisation." }],
           [{ text: "Final model = P3 final seed 0, chosen on val. ", b: 1 }, { text: "Seed 2 scores higher on test (0.568); we did not pick it." }],
           [{ text: "pycocotools ", b: 1 }, { text: "reads 2–3 pts below Ultralytics for every model. We report the jury's tool." }]], 778, 388, 440, { size: 12.5, gap: 12 });
  s.addNotes("2:50–3:15. Headline on the official test: 0.704 mask mAP, 0.772 mIoU. Right next to it, the honest clean number. Glass is easy; Other is the hard class.");
}

{ // 9 · P5
  const s = content("P5 · Embedded & energy", "640 × 640 · full pipeline incl. masks · numpy + ncnn, no PyTorch", ["It runs ", { e: "on the board" }, ", not the laptop"], "Results");
  card(s, 40, 194, 680, 470);
  hud(s, "Measured with the jury · NCNN FP16", { x: 64, y: 212, w: 400 });
  txt(s, "[board model]", { x: 470, y: 210, w: 226, h: 18, font: MONO, size: 9, color: K.sand, align: "right" });
  const B = { type: "solid", pt: 0.5, color: HEX.trench }, NB = { type: "none" };
  const h = (t, a = "left") => ({ text: t, options: { fontFace: MONO, fontSize: 8, color: K.mist, align: a, charSpacing: 1.2 } });
  const c = (t, o = {}) => ({ text: t, options: { fontFace: o.mono ? MONO : SANS, fontSize: 11.5, color: o.todo ? K.sand : (o.mist ? K.mist : K.foam), align: o.a || "left" } });
  s.addTable([
    [h("METRIC"), h("OURS", "right"), h("GRID · SBC / PHONE", "right")],
    [c("FPS"), c("[ __ ]", { mono: 1, todo: 1, a: "right" }), c("≥10 · 5–10 · 2–5 · <2", { mono: 1, mist: 1, a: "right" })],
    [c("Latency p50 / p95"), c("[ __ / __ ms ]", { mono: 1, todo: 1, a: "right" }), c("p95 <150 · 150–500 · >500", { mono: 1, mist: 1, a: "right" })],
    [c("Power · J/image · FPS/W"), c("[__ W · __ J · __]", { mono: 1, todo: 1, a: "right" }), c("USB wattmeter", { mist: 1, a: "right" })],
    [c("Temperature · throttling"), c("[ __ °C · __ ]", { mono: 1, todo: 1, a: "right" }), c("over the run", { mist: 1, a: "right" })],
    [c("Peak RAM · model size"), c("[ __ MB ] · 5.3 MB", { mono: 1, todo: 1, a: "right" }), c("—", { mist: 1, a: "right" })],
    [c("Params · FLOPs"), c("3.09 M · 10.4 G", { mono: 1, a: "right" }), c("at 640 × 640", { mist: 1, a: "right" })],
  ], { x: p(60), y: p(240), w: p(640), colW: [p(205), p(185), p(250)], rowH: p(40), border: [NB, NB, B, NB], valign: "middle", margin: [0, 0.07, 0, 0.07], objectName: name("table-p5") });
  txt(s, "Pi 3B+ (1 GB) dry run, under-voltage, CPU held at 600 MHz: 0.50 FPS, p50 1.98 s / p95 2.15 s, 248 MB RAM, 57 °C. With a proper supply, expect ≈ 1 s per image.", { x: 64, y: 548, w: 630, h: 60, size: 10.5, color: K.mist, lsm: 1.1 });
  card(s, 734, 194, 506, 250);
  hud(s, "Quantization · clean test, 803 tiles", { x: 758, y: 212, w: 460 });
  const hi = "0B3033";
  const q = (t, o = {}) => ({ text: t, options: { fontFace: o.mono ? MONO : SANS, fontSize: 11.5, color: o.col || K.foam, align: o.a || "left", fill: o.hi ? { color: hi } : undefined, bold: !!o.b } });
  s.addTable([
    [h("FORMAT"), h("SIZE", "right"), h("MASK MAP50-95", "right")],
    [q("FP32 (ONNX = NCNN)"), q("10.6 MB", { mono: 1, a: "right" }), q("0.524", { mono: 1, a: "right" })],
    [q("NCNN FP16 · deployed", { hi: 1, b: 1 }), q("5.3 MB", { mono: 1, a: "right", hi: 1 }), q("0.525 (+0.03)", { mono: 1, a: "right", hi: 1, col: K.leaf })],
    [q("ONNX INT8"), q("3.3 MB", { mono: 1, a: "right" }), q("0.508 (−1.7)", { mono: 1, a: "right", col: K.human })],
  ], { x: p(754), y: p(240), w: p(466), colW: [p(200), p(110), p(156)], rowH: p(40), border: [NB, NB, B, NB], valign: "middle", margin: [0, 0.07, 0, 0.07], objectName: name("table-quant") });
  card(s, 734, 458, 506, 206);
  txt(s, titleRuns(["FP16 halves the size ", { e: "for free", s: 1 }, ". INT8 costs 1.7 pts and is not faster on the Pi's ARM CPU."]), { x: 758, y: 480, w: 460, h: 110, font: SERIF, size: 23, lsm: 1.06 });
  txt(s, "Every format checked against Ultralytics: NCNN FP16 matches 20 of 21 detections, mask IoU 0.988.", { x: 758, y: 600, w: 460, h: 40, size: 10.5, color: K.mist });
  s.addNotes("3:15–3:45. Fill the sand values in brackets with this morning's jury measurement. Explain why FP16 and not INT8: measured, not assumed.");
}

{ // 10 · P6
  const s = content("P6 · AI agent", "LangGraph · ReAct planner & analyst · parallel experiment subgraphs", ["An agent that ", { e: "runs the lab" }], "Results");
  card(s, 40, 194, 760, 300);
  hud(s, "Workflow · generated from the LangGraph graph", { x: 64, y: 212, w: 600 });
  const box = (x, y, w, h, t, col, o = {}) => {
    s.addShape(S.roundRect, { x: p(x), y: p(y), w: p(w), h: p(h), rectRadius: p(7), fill: { color: HEX.deep }, line: { color: col, width: 1, dashType: o.dash ? "dash" : "solid" }, objectName: name("wf-box") });
    if (t) txt(s, t, { x, y: o.ty ?? y, w, h: o.th ?? h, size: o.size || 9.5, align: "center", valign: o.va || "middle", color: o.tc || K.foam, font: o.font || SANS });
  };
  const arrow = (x1, y1, x2, y2, col = K.mist, dash) => s.addShape(S.line, { x: p(Math.min(x1, x2)), y: p(Math.min(y1, y2)), w: p(Math.abs(x2 - x1)), h: p(Math.abs(y2 - y1)), flipV: y2 < y1, flipH: x2 < x1, line: { color: col, width: 1, endArrowType: "triangle", dashType: dash ? "dash" : "solid" }, objectName: name("wf-arrow") });
  // planner
  box(58, 268, 120, 128, "", K.shallow, { dash: 1 });
  txt(s, "PLANNER · REACT", { x: 58, y: 276, w: 120, h: 14, font: MONO, size: 7, color: K.shallow, align: "center", cs: 0.8 });
  box(70, 300, 96, 30, "LLM", K.machine); box(70, 342, 96, 30, "tools", K.sand);
  // experiments
  const fm = ["onnx_fp32", "onnx_int8", "ncnn_fp32", "ncnn_fp16"];
  fm.forEach((f, i) => {
    const y = 240 + i * 58;
    box(222, y, 300, 48, "", K.leaf, { dash: 1 });
    txt(s, "EXPERIMENT · " + f.toUpperCase(), { x: 230, y: y + 4, w: 280, h: 12, font: MONO, size: 6.5, color: K.leaf, cs: 0.6 });
    ["cache", "infer", "COCO score", "log"].forEach((n, j) => { box(232 + j * 72, y + 19, 64, 22, n, [K.mist, K.leaf, K.lagoon, K.foam][j], { size: 8 }); });
    arrow(178, 332, 222, y + 24, K.leaf);
    arrow(522, y + 24, 560, 332, K.leaf);
  });
  // aggregate
  box(560, 262, 96, 140, "", K.sand, { dash: 1 });
  txt(s, "AGGREGATE", { x: 560, y: 268, w: 96, h: 14, font: MONO, size: 7, color: K.sand, align: "center", cs: 0.8 });
  ["latency", "ablation", "Pareto"].forEach((n, j) => box(570, 288 + j * 36, 76, 28, n, K.sand, { size: 8.5 }));
  // analyst + report
  box(684, 268, 100, 92, "", K.shallow, { dash: 1 });
  txt(s, "ANALYST · REACT", { x: 684, y: 276, w: 100, h: 14, font: MONO, size: 7, color: K.shallow, align: "center", cs: 0.6 });
  box(694, 296, 80, 24, "LLM", K.machine, { size: 8.5 }); box(694, 328, 80, 24, "tools", K.sand, { size: 8.5 });
  arrow(656, 332, 684, 314);
  box(694, 400, 80, 28, "report", K.human, { size: 9 });
  arrow(734, 360, 734, 400);
  arrow(694, 414, 522, 470, K.human, true);
  txt(s, "round 2 if the analyst asks for more", { x: 600, y: 470, w: 200, h: 14, size: 8.5, color: K.human });
  txt(s, "Send() fan-out · parallel · cached per format", { x: 222, y: 470, w: 300, h: 14, size: 8.5, color: K.leaf, align: "center" });

  card(s, 814, 194, 426, 300);
  hud(s, "Accuracy–latency Pareto · by the agent", { x: 836, y: 212, w: 390 });
  const pts = [["ONNX FP32 · 10.6 MB", 67.5, 0.5242, HEX.leaf], ["NCNN FP16 · 5.3 MB", 83.7, 0.5245, HEX.shallow], ["NCNN FP32 · 10.5 MB", 77.8, 0.5242, HEX.mist], ["ONNX INT8 · 3.3 MB", 67.6, 0.5075, HEX.human]];
  const xs = pts.map((d) => d[1]);
  s.addChart(pres.ChartType.scatter, [{ name: "X", values: xs }, ...pts.map((d, i) => ({ name: d[0], values: xs.map((_, j) => (j === i ? d[2] : null)) }))], {
    x: p(826), y: p(232), w: p(404), h: p(250), lineSize: 0, lineDataSymbol: "circle", lineDataSymbolSize: 9, chartColors: pts.map((d) => d[3]),
    valAxisMinVal: 0.50, valAxisMaxVal: 0.53, valAxisMajorUnit: 0.01, valAxisLabelFormatCode: "0.00", valAxisLabelColor: HEX.mist, valAxisLabelFontSize: 8, valAxisLabelFontFace: "+mn-lt",
    catAxisMinVal: 60, catAxisMaxVal: 90, catAxisLabelColor: HEX.mist, catAxisLabelFontSize: 8, catAxisLabelFontFace: "+mn-lt",
    showValAxisTitle: true, valAxisTitle: "mask mAP50-95", valAxisTitleColor: HEX.mist, valAxisTitleFontSize: 8, valAxisTitleFontFace: "+mn-lt",
    showCatAxisTitle: true, catAxisTitle: "p50 latency, ms · laptop CPU, 4 threads", catAxisTitleColor: HEX.mist, catAxisTitleFontSize: 8, catAxisTitleFontFace: "+mn-lt",
    valGridLine: { color: HEX.trench, size: 0.5 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendColor: HEX.foam, legendFontSize: 8, legendFontFace: "+mn-lt", objectName: name("chart-pareto"),
  });
  const W = (1200 - 2 * 14) / 3;
  [["Plans & launches", "The LLM planner (gpt-oss-120b) picks formats and thread counts. Each experiment = infer → COCO score → log, run in parallel."],
   ["Computes & tabulates", "p50/p95, FPS, J/image, quantization loss, and the training ablation table built from the seed summaries."],
   ["Logs everything", "experiments.jsonl, every node and tool call in trace.jsonl, versions in run_meta.json, the analyst's report."]]
    .forEach(([hh, b], i) => { const x = 40 + i * (W + 14); card(s, x, 508, W, 156); hud(s, hh, { x: x + 20, y: 526, w: W - 40 }); txt(s, b, { x: x + 20, y: 552, w: W - 40, h: 100, size: 11.5, lsm: 1.15 }); });
  s.addNotes("3:45–4:05. The agent plans the deployment experiments, runs them in parallel, scores them with the COCO tools, and draws the Pareto chart and the ablation table by itself. Final run: 12 experiments on all 803 clean-test tiles. ONNX FP32 and NCNN FP16 are the Pareto front.");
}

{ // 11 · Demo
  const s = content("Live demo", "60 seconds · live", ["Watch it ", { e: "segment." }], "Results");
  card(s, 742, 186, 498, 478, { r: 18 });
  s.addImage({ path: path.join(IMG, "pred_tile.jpg"), x: p(763), y: p(200), w: p(456), h: p(424), sizing: { type: "crop", w: p(456), h: p(424) }, objectName: name("demo-tile"), altText: "Final model's masks on an unseen clean-test tile" });
  txt(s, "Final model on an unseen clean-test tile · conf 0.4 · 7 objects", { x: 763, y: 636, w: 456, h: 16, size: 9.5, color: K.mist });
  card(s, 1050, 520, 156, 82, { fill: K.abyss, t: 20, r: 12 });
  hud(s, "Computed on", { x: 1050, y: 532, w: 142, align: "right" });
  txt(s, "the board", { x: 1050, y: 550, w: 142, h: 24, font: MONO, size: 15, align: "right" });
  hud(s, "Wi-Fi off", { x: 1050, y: 578, w: 142, align: "right", color: K.leaf });
  const steps = [["1", "Unseen test tiles", "from the clean test, under the board's camera."], ["2", "Masks and classes", "drawn live, with FPS, latency and temperature on screen."], ["3", "Wi-Fi off", "and it keeps segmenting: the board computes, not the laptop."], ["4", "Wattmeter", "on the USB supply shows the power draw."]];
  steps.forEach(([n, h, b], i) => {
    const y = 214 + i * 96;
    s.addShape(S.ellipse, { x: p(40), y: p(y), w: p(40), h: p(40), fill: { color: K.trench, transparency: 30 }, line: { color: K.leaf, width: 1 }, objectName: name("step") });
    txt(s, n, { x: 40, y: y + 9, w: 40, h: 22, font: MONO, size: 14, color: K.leaf, align: "center" });
    txt(s, h, { x: 98, y: y - 2, w: 540, h: 28, font: SERIF, size: 22 });
    txt(s, b, { x: 98, y: y + 34, w: 600, h: 40, size: 13, color: K.mist });
  });
  txt(s, "Backup: recorded video of the same run.", { x: 40, y: 600, w: 600, h: 18, size: 11, color: K.mist });
  s.addNotes("4:05–4:30. Switch to the board. Show masks and readouts, then turn Wi-Fi off. If anything fails, play the backup video.");
}

pres.addSection({ title: "Closing" });
{ // 12 · Limits
  const s = content("Honest limits · next steps", "What we know we don't know", ["Honest about ", { e: "the limits", s: 1 }], "Closing");
  card(s, 40, 194, 593, 470); card(s, 647, 194, 593, 470);
  hud(s, "Limits", { x: 64, y: 216, w: 520, color: K.human });
  list(s, [[{ text: "Gain over P2 on mask mAP50-95 is +0.2, within seed noise. ", b: 1 }, { text: "The clear gains are mIoU (+3.0) and +1.4 at equal training budget." }],
           [{ text: "The no-balancing ablation has 1 seed.", b: 1 }],
           [{ text: "\"Other\" stays weak ", b: 1 }, { text: "(0.27 on the clean test): a catch-all class with no consistent shape." }],
           [{ text: "Below 2 FPS on a 1 GB board: ", b: 1 }, { text: "fine for survey tiles, not for video." }]], 64, 250, 545, { dot: K.human, size: 13.5, gap: 18, lines: [3, 1, 2, 2] });
  hud(s, "Next", { x: 671, y: 216, w: 520, color: K.leaf });
  list(s, [[{ text: "Multi-family comparison: ", b: 1 }, { text: "YOLO11n-seg in the same notebook, same conditions." }],
           [{ text: "Simulated drone mission: ", b: 1 }, { text: "slide a flight path over a full orthophoto, tile by tile, on the board, and output a litter map." }],
           [{ text: "Small-object tiling ", b: 1 }, { text: "at inference for items under 16 px (SAHI-style)." }],
           [{ text: "BePLi v2 ", b: 1 }, { text: "as declared external pre-training data, to test cross-domain generalisation." }]], 671, 250, 545, { dot: K.leaf, size: 13.5, gap: 18 });
  s.addNotes("4:30–4:40. Say the limits ourselves before the jury does.");
}

{ // 13 · BMC
  const s = content("Impact · Business Model Canvas", "From a hackathon model to a coastal monitoring service", ["Who pays for ", { e: "cleaner beaches" }], "Closing");
  const X = 40, Y = 190, Wt = 1200, G = 10, cw = (Wt - 4 * G) / 5, r1 = 152, r2 = 152, r3 = 140;
  const blk = (x, y, w, h, t, items, o = {}) => {
    card(s, x, y, w, h, o.vp ? { fill: K.lagoon, t: 55, line: K.shallow, lt: 60 } : {});
    hud(s, t, { x: x + 14, y: y + 12, w: w - 24, color: K.shallow, size: 7.5 });
    let yy = y + 34;
    if (o.big) { txt(s, titleRuns(o.big), { x: x + 14, y: yy, w: w - 26, h: 84, font: SERIF, size: 18, lsm: 1.02 }); yy += 90; }
    for (const it of items) {
      const lines = Math.ceil(it.length / ((w - 36) / 6.4));
      dot(s, x + 14, yy + 6, K.mist, 4);
      txt(s, it, { x: x + 24, y: yy, w: w - 36, h: lines * 16, size: 10.5, lsm: 1.0 });
      yy += lines * 16 + 6;
    }
  };
  const col = (i) => X + i * (cw + G);
  blk(col(0), Y, cw, r1 + G + r2, "Key partners", ["Coastal protection agency (APAL), municipalities", "Drone operators and certified pilots", "Beach-cleanup NGOs and volunteers", "Universities: dataset, labelling, research"]);
  blk(col(1), Y, cw, r1, "Key activities", ["Survey flights + on-device segmentation", "Retraining with SAM 2 labels on new beaches", "Litter maps and seasonal reports"]);
  blk(col(1), Y + r1 + G, cw, r2, "Key resources", ["6 MB edge model + SAM 2 label pipeline", "Leak-free Tunisian drone dataset", "Agent for automated re-evaluation"]);
  blk(col(2), Y, cw, r1 + G + r2, "Value proposition", ["Masks by material: plastic, glass, metal…", "Works offline, on a cheap board", "Repeatable numbers, not manual screening", "Targets cleanups and shows if they worked"], { vp: 1, big: ["Where, how much and ", { e: "what kind", s: 1 }, " of litter, per beach."] });
  blk(col(3), Y, cw, r1, "Customer relationships", ["Seasonal monitoring contracts", "Dashboard with trends per site", "Co-labelling with local teams"]);
  blk(col(3), Y + r1 + G, cw, r2, "Channels", ["Public tenders, municipal programmes", "Drone-service companies (licence)", "Hotel and tourism associations"]);
  blk(col(4), Y, cw, r1 + G + r2, "Customer segments", ["Coastal municipalities and agencies", "Hotels and beach concessions", "NGOs and research labs", "Producers under packaging-waste (EPR) schemes: material breakdown"]);
  const half = (Wt - G) / 2;
  blk(X, Y + r1 + r2 + 2 * G, half, r3, "Cost structure", ["Drone, board and pilot time in the field", "GPU time for retraining (Kaggle-scale today)", "Label review for new regions"]);
  blk(X + half + G, Y + r1 + r2 + 2 * G, half, r3, "Revenue streams", ["Per-survey fee, per km of coastline", "Annual monitoring subscription with reports", "On-device model licence for drone operators"]);
  s.addNotes("4:40–4:50. Only if time allows. One sentence: per-beach, per-material litter maps for municipalities, computed offline on a cheap board.");
}

{ // 14 · Scorecard
  const s = content("What we deliver", "Every part of the brief · where to check it", ["Every part, ", { e: "with evidence" }], "Closing");
  card(s, 40, 194, 1200, 360);
  const B = { type: "solid", pt: 0.5, color: HEX.trench }, NB = { type: "none" };
  const h = (t) => ({ text: t, options: { fontFace: MONO, fontSize: 8, color: K.mist, charSpacing: 1.2 } });
  const st = (t, col) => ({ text: t.toUpperCase(), options: { fontFace: MONO, fontSize: 8.5, color: col, charSpacing: 1, bold: true } });
  const r = (a, b, t, col) => [{ text: a, options: { fontSize: 12, color: K.foam, bold: true } }, { text: b, options: { fontSize: 11.5, color: K.foam } }, st(t, col)];
  s.addTable([
    [h("PART"), h("EVIDENCE"), h("STATUS")],
    r("P1 Data", "Before/after class stats · grouped split + leakage gate PASS · 4 mask-check sheets", "done", K.leaf),
    r("P2 Baseline", "YOLO26n-seg (family 2), defaults, 3 seeds, val results, choices justified", "done", K.leaf),
    r("P3 Foundation", "Gated SAM 2 pseudo-labels · ablation with control · 3 seeds, mean ± std · clean test", "done", K.leaf),
    r("P4 Test", "Karaxis_predictions.json (COCO RLE) · mask mAP50-95 0.704 · mIoU 0.772", "submitted", K.leaf),
    r("P5 Embedded", "ONNX + NCNN export · FP16 vs INT8 loss · params/FLOPs · board measurement at 640", "jury slot", K.sand),
    r("P6 Agent", "LangGraph agent · auto metrics + ablation · Pareto chart · workflow diagram", "done", K.leaf),
    r("P7 Report", "Code, versions, seeds, .pt + .onnx · 10-page report · this pitch + live demo", "delivered", K.leaf),
  ], { x: p(60), y: p(210), w: p(1160), colW: [p(170), p(850), p(140)], rowH: p(40), border: [NB, NB, B, NB], valign: "middle", margin: [0, 0.09, 0, 0.09], fontFace: SANS, objectName: name("table-score") });
  txt(s, titleRuns(["Honest test, a teacher that helps, ", { e: "a model that fits in the field.", s: 1 }]), { x: 40, y: 580, w: 1200, h: 50, font: SERIF, size: 28 });
  s.addNotes("4:50–5:00. One sentence to close, then questions.");
}

pres.addSection({ title: "Appendix" });
{ // A1 · Reproducibility
  const s = content("Appendix · Reproducibility", "For the Q&A", ["Every run can be ", { e: "re-run" }], "Appendix");
  card(s, 40, 194, 593, 470); card(s, 647, 194, 593, 470);
  hud(s, "Settings", { x: 64, y: 214, w: 520 });
  const B = { type: "solid", pt: 0.5, color: HEX.trench }, NB = { type: "none" };
  const kv = (k, v) => [{ text: k, options: { fontSize: 11.5, color: K.foam } }, { text: v, options: { fontFace: MONO, fontSize: 11, color: K.foam, align: "right" } }];
  s.addTable([kv("Framework", "Ultralytics 8.4.227"), kv("Model", "YOLO26n-seg, 640 px"), kv("Seeds", "0, 1, 2 · deterministic"), kv("Stage 1 / stage 2", "40 ep / 20 ep · batch 32"), kv("Stage 2 changes", "warm-up 1 ep · mosaic off last 10"), kv("SAM 2 teacher", "SAM 2.1-tiny · IoU gate 0.75"), kv("Hardware", "Kaggle 2×T4 · RTX 3050 laptop")],
    { x: p(60), y: p(242), w: p(553), colW: [p(200), p(353)], rowH: p(44), border: [NB, NB, B, NB], valign: "middle", margin: [0, 0.07, 0, 0.07], objectName: name("table-settings") });
  hud(s, "Per seed · clean test mask mAP50-95", { x: 671, y: 214, w: 520 });
  const hh = (t) => ({ text: t, options: { fontFace: MONO, fontSize: 8, color: K.mist, align: "right", charSpacing: 1.2 } });
  const v = (t, o = {}) => ({ text: t, options: { fontFace: MONO, fontSize: 11.5, color: o.c || K.foam, align: "right", fill: o.hi ? { color: "0B3033" } : undefined } });
  s.addTable([
    [{ text: "", options: {} }, hh("SEED 0"), hh("SEED 1"), hh("SEED 2"), hh("MEAN ± STD")],
    [{ text: "P2 baseline", options: { fontSize: 11.5, color: K.foam } }, v("0.560"), v("—", { c: K.mist }), v("—", { c: K.mist }), v("0.552 ± .007")],
    [{ text: "Control", options: { fontSize: 11.5, color: K.foam } }, v("—", { c: K.mist }), v("—", { c: K.mist }), v("—", { c: K.mist }), v("0.540 ± .009")],
    [{ text: "P3 final", options: { fontSize: 11.5, color: K.foam, bold: true, fill: { color: "0B3033" } } }, v("0.546", { hi: 1, c: K.leaf }), v("0.548", { hi: 1 }), v("0.568", { hi: 1 }), v("0.554 ± .012", { hi: 1 })],
  ], { x: p(667), y: p(242), w: p(553), colW: [p(118), p(84), p(84), p(84), p(183)], rowH: p(44), border: [NB, NB, B, NB], valign: "middle", margin: [0, 0.07, 0, 0.07], objectName: name("table-seeds") });
  txt(s, "Seed 0 is the deployed model: chosen on val (0.6085), not on test. Per-seed values for P2 seeds 1–2 and the control are in results.md.", { x: 671, y: 438, w: 545, h: 40, size: 10.5, color: K.mist });
  hud(s, "Code", { x: 671, y: 500, w: 520 });
  txt(s, [{ text: "p1/ ", options: { fontFace: MONO, color: K.shallow } }, { text: "split, gate, balancing   " }, { text: "p3/sam_refine.py ", options: { fontFace: MONO, color: K.shallow } }, { text: "SAM 2 labels   " },
          { text: "kaggle/*.ipynb ", options: { fontFace: MONO, color: K.shallow } }, { text: "training   " }, { text: "p4/ ", options: { fontFace: MONO, color: K.shallow } }, { text: "COCO export and scoring   " },
          { text: "p5/ ", options: { fontFace: MONO, color: K.shallow } }, { text: "export, board inference, benchmark   " }, { text: "p6/ ", options: { fontFace: MONO, color: K.shallow } }, { text: "agent   " },
          { text: "results.md ", options: { fontFace: MONO, color: K.shallow } }, { text: "every result and what it means" }],
    { x: 671, y: 524, w: 545, h: 120, size: 11.5, lsm: 1.3 });
}

// ---------- write, theme, transitions
pres.addSection({ title: "End" });
{ // Thank you
  const s = pres.addSlide({ masterName: "CoastEye Title", sectionTitle: "End" });
  txt(s, [{ text: "Thank you", options: { breakLine: true } }, { text: "for your attention.", options: { italic: true, color: K.sand } }], { x: 64, y: 230, w: 600, h: 180, font: SERIF, size: 62, lsm: 0.86 });
  txt(s, "Questions are welcome.", { x: 64, y: 438, w: 540, h: 40, size: 16, color: K.foam });
  s.addNotes("Thank the jury and open the floor to questions. If asked about settings or per-seed results, go back to the appendix (slide 15).");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  // Fade transition on every slide (0.6 s); PowerPoint and LibreOffice both read <p:transition>.
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  const slides = Object.keys(zip.files).filter((f) => /^ppt\/slides\/slide\d+\.xml$/.test(f));
  for (const f of slides) {
    let x = await zip.file(f).async("string");
    if (!x.includes("<p:transition")) {
      const tr = '<p:transition spd="med"><p:fade/></p:transition>';
      x = x.includes("<p:timing") ? x.replace("<p:timing", tr + "<p:timing") : x.replace("</p:sld>", tr + "</p:sld>");
      zip.file(f, x);
    }
  }
  for (const f of Object.keys(zip.files)) if (zip.files[f].dir) delete zip.files[f];
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", OUT, slides.length, "slides");
})();
