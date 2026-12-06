{ // 1 · Title
  const s = pres.addSlide({ masterName: "CoastEye Title", sectionTitle: "Opening" });
  hud(s, "Challenge 1 · Coastal-FoundationSeg", { x: 64, y: 168, w: 600, color: K.shallow });
  txt(s, "Beach-litter segmentation from drone images", { x: 64, y: 194, w: 600, h: 180, font: SERIF, size: 54, lsm: 0.92 });
  txt(s, "SAM 2 refines the training masks. The deployed model is a 3.1 M-parameter YOLO26n-seg that runs on an embedded board.", { x: 64, y: 384, w: 560, h: 60, size: 15, color: K.mist, lsm: 1.2 });
  const kp = [["0.704", "mask mAP50-95", "official test"], ["0.522", "mask mAP50-95", "clean test"], ["5.3 MB", "NCNN FP16", "deployed model"]];
  kp.forEach(([v, a, b], i) => {
    const x = 64 + i * 186;
    if (i) s.addShape(S.line, { x: p(x - 18), y: p(478), w: 0, h: p(76), line: { color: K.mist, transparency: 75, width: 0.75 }, objectName: name("kp-rule") });
    txt(s, v, { x, y: 474, w: 170, h: 40, font: SERIF, size: 30 });
    txt(s, a, { x, y: 516, w: 170, h: 18, size: 11 });
    txt(s, b, { x, y: 534, w: 170, h: 18, size: 11, color: K.mist });
  });
  card(s, 700, 88, 540, 560, { r: 20, t: 35 });
  s.addImage({ path: path.join(IMG, "hero_tile.png"), x: p(720), y: p(108), w: p(500), h: p(500), objectName: name("hero-tile"), altText: "Final model's masks on an unseen clean-test tile: a plastic bottle, a glass bottle and a white wrapper on sand" });
  txt(s, "Final model on an unseen test tile, 640 × 640", { x: 720, y: 618, w: 500, h: 18, size: 10, color: K.mist });
  hud(s, "Team Karaxis · Member 1 · Member 2 · Member 3", { x: 40, y: 684, w: 640, size: 8 });
  hud(s, "ENSIT Tunis · 6 December 2026", { x: 640, y: 684, w: 600, size: 8, align: "right" });
  s.addNotes("0:00–0:15. We segment beach litter in drone images with a model small enough for an embedded board, using SAM 2 to improve the training labels. The image is our final model on a tile it never saw.");
}
