import re
p='build.js'; s=open(p).read()
def rep(a,b,cnt=1):
    global s
    assert s.count(a)==cnt,(s.count(a),a[:80]); s=s.replace(a,b)
def repline(start,new):
    global s
    lines=s.split('\n'); idx=[i for i,l in enumerate(lines) if l.lstrip().startswith(start)]
    assert len(idx)==1,(start,len(idx)); lines[idx[0]]=new; s='\n'.join(lines)

rep('''    { placeholder: { options: { name: "kicker", type: "body", x: p(40), y: p(96), w: p(1000), h: p(18), margin: 0, fontFace: MONO, fontSize: 8.5, charSpacing: 1.6, color: K.shallow }, text: "" } },\n''','')
rep('type: "title", x: p(40), y: p(114), w: p(1200), h: p(58), margin: 0, fontFace: SERIF, fontSize: 40,','type: "title", x: p(40), y: p(100), w: p(1200), h: p(62), margin: 0, fontFace: SERIF, fontSize: 36,')
rep('''    { image: { path: path.join(IMG, "hero.jpg"), x: p(520), y: 0, w: p(760), h: p(720) } },\n''','')
rep('''function content(section, kicker, title, sectionTitle) {
  const s = pres.addSlide({ masterName: "CoastEye Content", sectionTitle });
  s.addText(section.toUpperCase(), { placeholder: "section" });
  s.addText(kicker.toUpperCase(), { placeholder: "kicker" });
  s.addText(titleRuns(title), { placeholder: "title" });''','''function content(section, title, sectionTitle) {
  const s = pres.addSlide({ masterName: "CoastEye Content", sectionTitle });
  s.addText(section.toUpperCase(), { placeholder: "section" });
  s.addText(title, { placeholder: "title" });''')

T={
'"The problem"':('The problem','Drone surveys of beach litter are still screened by hand','Opening'),
'"Our solution"':('Our solution','SAM 2 refines the training labels; YOLO26n-seg runs on the board','Opening'),
'"P1 · Data · Leak-free split"':('P1 · Data','The official split leaks, so we built a clean test set','Method'),
'"P2 · Baseline"':('P2 · Baseline','Baseline: YOLO26n-seg, default settings, 3 seeds','Method'),
'"P3 · Contribution · Method"':('P3 · Method','SAM 2 replaces a training mask only when it agrees with the annotator','Method'),
'"P3 · Ablation · 3 seeds"':('P3 · Ablation','SAM 2 pre-training adds +1.4 mask mAP50-95 at equal training budget','Method'),
'"P4 · Test-set results"':('P4 · Test set','Mask mAP50-95: 0.704 on the official test, 0.522 on our clean test','Results'),
'"P5 · Embedded & energy"':('P5 · Embedded','NCNN FP16 on the board, measured at 640 × 640','Results'),
'"P6 · AI agent"':('P6 · Agent','A LangGraph agent plans, runs and scores the deployment experiments','Results'),
'"Live demo"':('Live demo','Live demo on the board','Results'),
'"Honest limits · next steps"':('Limits','Limits and next steps','Closing'),
'"Impact · Business Model Canvas"':('Impact','Business model canvas','Closing'),
'"What we deliver"':('Summary','Deliverables for each part of the brief','Closing'),
'"Appendix · Reproducibility"':('Appendix','Reproducibility: settings and per-seed results','Appendix'),
}
lines=s.split('\n'); done=0
for i,l in enumerate(lines):
    m=re.match(r'(\s*const s = content\()(".*?")(,.*)$',l)
    if m and m.group(2) in T:
        a,b,c=T[m.group(2)]; lines[i]=f'{m.group(1)}"{a}", "{b}", "{c}");'; done+=1
s='\n'.join(lines); assert done==14, done

a=s.index('{ // 1 · Title'); b=s.index('{ // 2 · Problem')
s=s[:a]+open('title_block.js').read()+'\n'+s[b:]

rep('''  [["Typical item size", K.human, "≈16", "pixels", "a 2.5 cm item at the median drone resolution (0.54 cm/px)"],
   ["Drone protocol", K.sand, "None", "standard", "15 European studies, 5–40 m altitudes, manual or ad-hoc screening"],
   ["Our data", K.shallow, "9,539", "tiles", "TUN-MED-MAR-UAV-LITTER · 20,767 objects · Tunisian beaches"],
   ["On the beach", K.leaf, "0", "network", "so the model has to run on the device carried there"]]''',
'''  [["Typical item size", K.human, "≈16", "px", "a 2.5 cm item at the median drone resolution of 0.54 cm/px"],
   ["Dataset", K.shallow, "9,539", "tiles", "TUN-MED-MAR-UAV-LITTER, drone images of Tunisian beaches"],
   ["Objects", K.shallow, "20,767", "", "7 classes: plastic, glass, metal, wood, fabrics, cardboard, other"],
   ["Class imbalance", K.sand, "9.5×", "", "objects in the largest class (plastic) vs the rarest"]]''')
rep('''  hud(s, "What the challenge asks", { x: 758, y: 388, w: 460 });
''','''  hud(s, "What the challenge asks", { x: 758, y: 388, w: 460 });
  list(s, ["A segmentation model trained with help from a foundation model (SAM 2, DINOv2 or an open-vocabulary detector).",
           "Small enough for an embedded board, measured at 640 × 640.",
           "Scored on mask mAP50-95 and mIoU on images never used for training."], 758, 418, 460, { size: 13, gap: 12 });
''')
repline('txt(s, titleRuns(["Get a ', '')
rep('"Small, thin, shiny objects on bright sand: "','"Small objects on bright sand: "')
rep("0:15–0:40. Litter is small (about 16 px), the classes are imbalanced, and beaches have no network. So we need masks, not boxes, from a model that runs on a small board.",
    "0:15–0:40. Litter items are small (about 16 px), the classes are imbalanced, and today the images are screened by hand. The challenge asks for masks from a model small enough for an embedded board.")
rep('One drone flight gives thousands of tiles. Today they are screened by hand, or the survey is done on foot.','One drone flight gives thousands of image tiles. Most surveys still count litter by eye, on the images or on foot.')
rep('"Leak-free, balanced"','"Clean split, balancing"'); rep('"On the board"','"Board deployment"'); rep('"Self-running lab"','"Experiment agent"')
rep('"12 runs · fully logged"','"12 runs logged"')
repline('txt(s, titleRuns(["The leak adds ', '  txt(s, "With the same P2 model, the official test scores 17 points higher than our clean test. We report both, and select models on the clean split only.", { x: 718, y: 462, w: 500, h: 80, size: 13.5, lsm: 1.2 });')
rep("1:00–1:30. First finding: the official test leaks, +17 points.","1:00–1:30. First finding: the official test leaks, which adds 17 points.")
repline('txt(s, titleRuns(["Without SAM 2, 20 more epochs ', '  hud(s, "Control run", { x: 856, y: 520, w: 360 });\n  txt(s, "20 extra epochs without SAM 2: clean test −1.2, leaky official test +0.9, a sign of overfitting. With SAM 2 pre-training first, the same 20 epochs improve the clean test.", { x: 856, y: 544, w: 364, h: 110, size: 12.5, lsm: 1.18 });')
repline('txt(s, titleRuns(["FP16 halves the size ', '  hud(s, "Choice", { x: 758, y: 478, w: 460 });\n  txt(s, "We deploy NCNN FP16: half the size of FP32 with no accuracy loss. INT8 loses 1.7 points and was not faster on the Pi 3B+ CPU.", { x: 758, y: 502, w: 460, h: 90, size: 13, lsm: 1.2 });')
rep('''  s.addImage({ path: path.join(IMG, "pred_tile.jpg"), x: p(763), y: p(200), w: p(456), h: p(424), sizing: { type: "crop", w: p(456), h: p(424) }, objectName: name("demo-tile"), altText: "Final model's masks on an unseen clean-test tile" });
  txt(s, "Final model on an unseen clean-test tile · conf 0.4 · 7 objects", { x: 763, y: 636, w: 456, h: 16, size: 9.5, color: K.mist });
  card(s, 1050, 520, 156, 82, { fill: K.abyss, t: 20, r: 12 });
  hud(s, "Computed on", { x: 1050, y: 532, w: 142, align: "right" });
  txt(s, "the board", { x: 1050, y: 550, w: 142, h: 24, font: MONO, size: 15, align: "right" });
  hud(s, "Wi-Fi off", { x: 1050, y: 578, w: 142, align: "right", color: K.leaf });''',
'''  s.addImage({ path: path.join(IMG, "demo_tile.png"), x: p(763), y: p(204), w: p(456), h: p(424), sizing: { type: "crop", w: p(456), h: p(424) }, objectName: name("demo-tile"), altText: "Final model's masks on an unseen clean-test tile: a can and a plastic bag on dry grass" });
  txt(s, "Final model on an unseen clean-test tile", { x: 763, y: 638, w: 456, h: 16, size: 9.5, color: K.mist });''')
rep('["3", "Wi-Fi off", "and it keeps segmenting: the board computes, not the laptop."]','["3", "Wi-Fi off", "the board keeps segmenting, so the laptop is not doing the work."]')
rep('s.addNotes("4:30–4:40. Say the limits ourselves before the jury does.");','s.addNotes("4:30–4:40. State the limits briefly.");')
rep('''"Masks by material: plastic, glass, metal…", "Works offline, on a cheap board", "Repeatable numbers, not manual screening", "Targets cleanups and shows if they worked"], { vp: 1, big: ["Where, how much and ", { e: "what kind", s: 1 }, " of litter, per beach."] });''',
'''"Litter maps per beach, by material", "Counts and areas instead of manual screening", "Runs offline on a low-cost board", "Before/after numbers for cleanup campaigns"], { vp: 1 });''')
repline('txt(s, titleRuns(["Honest test, a teacher that helps, ', '  txt(s, "Thank you. Questions?", { x: 40, y: 586, w: 1200, h: 40, font: SERIF, size: 28 });')
rep('"SAM 2 effect · same 20 epochs"','"SAM 2 effect, same 20 epochs"')
open(p,'w').write(s); print("ok")
