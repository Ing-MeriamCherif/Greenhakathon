# Computer Vision for Small Litter Detection (SmallTrash-Net): Beach, Shoreline, Floating, Underwater

Research date: 2026-12-02. Scope: datasets, detectors, small-object tricks, drone survey protocols, novel ideas, edge deployment.
Confidence convention: items marked **[verified]** were read in a fetched page or search result during this session. Items marked **[from canonical paper, not re-fetched]** come from well-known papers whose URLs are given, but whose exact numbers were not re-checked in this session. The report writer should treat those numbers as "likely correct, check before quoting on a slide".

---

## Q1. Public datasets (size, classes, licenses, links)

### Takeaway
There is no single "small beach litter" benchmark. Combine BePLi v2 (beach, 13 plastic classes, instance masks), UAVVaste (drone, 1 class), PlastOPol/TACO (ground-level litter in the wild), FloW / IWHR-Floater (floating), SeaClear / TrashCan (underwater) and MADOS/MARIDA (satellite) depending on the track. Several of these are non-commercial (CC BY-NC / CC BY-NC-SA), which is fine for a hackathon demo but should be stated to judges.

### Cited Findings

**Beach / shoreline**
- **BePLi Dataset v1** (Hidaka et al., *Data in Brief* 2023): beach litter monitoring photos from the Yamagata Prefecture government, covering sand beaches, rocky shores and tetrapod breakwaters. Instance-segmentation masks of all plastic objects (PET bottles, containers, fishing gear, styrene foam) in a single class, "plastic litter". The paper gives 3,709 images; SEANOE lists 3,708. COCO format. DOI 10.17882/92297. **[verified]** — [PMC article](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10173386/); [SEANOE v1](https://seanoe.org/data/00811/92297)
- **BePLi Dataset v2**: 3,722 original images with manually annotated instance masks in **13 object classes** (e.g. pet_bottle, plastic_bag, rope, fishing_net, styrene_foam). RLE masks. **License CC BY-NC-SA.** **[verified]** — [B2FIND record for BePLi v2](https://b2find.eudat.eu/dataset/4935d9d1-6977-5619-8bc5-9e373b2f7c74); [SEANOE](https://seanoe.org/data/00858/96963)
- **BeachLitter dataset** (same JAMSTEC group): 3,500 beach litter images with pixel-wise semantic labels. **[verified]** — [DOAJ: The BeachLitter dataset for image segmentation of beach litter](https://doaj.org/article/60177f2307a34fbd8d1805acd9a7bd01); [Japan Ministry of Environment doc](https://www.env.go.jp/content/000381278.pdf)
- **TACO** (Trash Annotations in Context; Proença & Simões 2020): litter in the wild, 60 categories. License **CC BY 4.0**. Split used in WasteBench: 1,099 / 201 / 200 images. **[verified]** — [WasteBench, arXiv 2611.39536](https://arxiv.org/html/2611.39536). The full dataset has 1,500 images, 4,784 annotations, 60 categories in 28 super-categories. **[from canonical paper, not re-fetched]** — [arXiv 2003.06975](https://arxiv.org/abs/2003.06975)
- **PlastOPol** (Córdova et al., "Litter Detection with Deep Learning: A Comparative Study", *Sensors* 2022, 22(2):548): single "litter" class, outdoor images. **[verified]** existence and benchmark — [MDPI / DOI](https://dx.doi.org/10.3390/s22020548). Size about 2,418 images and about 5,300 annotations. **[from canonical paper, not re-fetched]**
- **Drone beach datasets used in papers**: Merlino et al. 2020 (long-term UAV monitoring programme, *Remote Sensing* 12(8):1260) — [DOI](https://doi.org/10.3390/RS12081260) **[verified exists]**. "Use of UAVs and Deep Learning for Beach Litter Monitoring" (*Electronics* 2023, 12(1):198) — [DOI](https://doi.org/10.3390/electronics12010198) **[verified exists]**. I did not confirm that the image sets from these papers are public. Pinto et al. 2021 ("Detecting stranded macro-litter categories on drone orthophoto by a multi-class Neural Network", *Marine Pollution Bulletin* 169) — **[from canonical paper, not re-fetched]**; dataset availability not confirmed.

**Aerial (UAV)**
- **UAVVaste**: 1 class ("rubbish"). Split in WasteBench 590 / 94 / 88 = 772 images. License **Apache 2.0**. **[verified]** — [WasteBench](https://arxiv.org/html/2611.39536). Original paper: Kraft et al. 2021, "Autonomous, Onboard Vision-Based Trash and Litter Detection in Low Altitude Aerial Images Collected by an Unmanned Aerial Vehicle", *Remote Sensing* 13(5):965. About 3,718 annotations; onboard Jetson tests. **[from canonical paper, not re-fetched]** — [MDPI](https://www.mdpi.com/2072-4292/13/5/965)
- Curated list of more than 40 waste datasets with links and licenses — [AgaMiko/waste-datasets-review (GitHub)](https://github.com/AgaMiko/waste-datasets-review) **[verified exists]**

**Conveyor / recycling (useful for material classes)**
- **ZeroWaste-f**: 4 classes (cardboard, soft plastic, rigid plastic, metal); 3,002 / 572 / 929 images; **CC BY-NC 4.0**. **SortWaste**: 8 classes, 3,705 / 780 / 776, CC BY 4.0. **WaRP-D**: 28 classes, 2,215 / 237 / 522, CC0. **[verified]** — [WasteBench](https://arxiv.org/html/2611.39536). ZeroWaste paper: Bashkirova et al., CVPR 2022 — [arXiv 2106.02740](https://arxiv.org/abs/2106.02740) **[from canonical paper, not re-fetched]**
- **Drinking Waste Classification** (Kaggle): 4 classes (aluminium cans, glass bottles, PET bottles, HDPE milk bottles), about 4,800 images with YOLO labels. Useful for a PET-vs-HDPE demo. **[from memory, not re-fetched]** — [Kaggle](https://www.kaggle.com/datasets/arkadiyhacks/drinking-waste-classification)

**Floating / water surface**
- **IWHR-Floater**: 1 class, 2,100 / 450 / 450 images, Apache 2.0. **[verified]** — [WasteBench](https://arxiv.org/html/2611.39536)
- **FloW** (Cheng et al., ICCV 2021, "FloW: A Dataset and Benchmark for Floating Waste Detection in Inland Waters"): FloW-Img has about 2,000 images and about 5,271 floating bottles, mostly small objects. FloW-RI has about 200 synchronized camera and mmWave-radar sequences. **[from canonical paper, not re-fetched]** — [ICCV open access](https://openaccess.thecvf.com/content/ICCV2021/html/Cheng_FloW_A_Dataset_and_Benchmark_for_Floating_Waste_Detection_in_ICCV_2021_paper.html); [GitHub ORCA-Uboat/FloW-Dataset](https://github.com/ORCA-Uboat/FloW-Dataset)

**Underwater**
- **SeaClear Marine Debris Dataset** (Đuraš et al., *Scientific Data* 11, 2024, DOI 10.1038/s41597-024-03759-2): **8,610 images** from ROVs at several sites with different cameras. **40 categories**, including litter, animals, plants and robot parts. Baselines: Faster R-CNN and YOLOv6. **[verified]** — [PMC11344804](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11344804/); [TU Delft](https://www.dcsc.tudelft.nl/~bdeschutter/pub/abs/24_020)
- **TrashCan 1.0** (Hong, Fulton & Sattar 2020): about 7,212 underwater images from the JAMSTEC J-EDI archive. Two label sets: "instance" (about 22 classes) and "material" (about 16 classes). **[from canonical paper, not re-fetched]** — [arXiv 2007.08097](https://arxiv.org/abs/2007.08097)
- **Trash-ICRA19** (Fulton et al., ICRA 2019, "Robotic Detection of Marine Litter Using Deep Visual Detection Models"): about 5,700 images, 3 classes (plastic, bio, ROV). **[from canonical paper, not re-fetched]** — [arXiv 1804.01079](https://arxiv.org/abs/1804.01079)
- Optimized custom underwater-trash dataset paper — [arXiv 2305.16460](https://arxiv.org/pdf/2305.16460) **[verified exists]**

**Satellite (context only; not "small litter")**
- **MADOS** (Kikaki et al., *ISPRS J.* 2024): Sentinel-2, **15 classes** (marine debris, oil spill, Sargassum, ships, water types and more). About **1.5 M annotated pixels from 174 scenes**, 2015–2022. MariNeXt beats baselines by at least 12% F1 and mIoU, with about 89.1% overall accuracy. Classes are imbalanced (foam and natural organic material are rare). Hosted on Zenodo; code and models open. **[verified]** — [Zenodo 10664073](https://zenodo.org/records/10664073); [marine-pollution.github.io](https://marine-pollution.github.io); [NVIDIA blog](https://developer.nvidia.com/blog/high-tech-ai-framework-transforms-global-marine-pollution-tracking)
- **MARIDA** (Kikaki et al., *PLOS ONE* 2022): Sentinel-2 marine debris benchmark. **[verified exists]** — [PMC8740969](https://pmc.ncbi.nlm.nih.gov/articles/PMC8740969). It has about 1,381 patches from 63 scenes and 15 classes. **[from canonical paper, not re-fetched]**
- 2026 follow-ups: a Sentinel-1 SAR counterpart to MADOS ([ISPRS Annals 2026](https://isprs-annals.copernicus.org/articles/XI-3-2026/187/2026/isprs-annals-XI-3-2026-187-2026.pdf)) and MARIDA↔MADOS cross-dataset generalization ([Frontiers Mar. Sci. 2026](https://public-pages-files-2025.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2026.1765021/pdf)). **[verified exists]**

### Inferences
- Sentinel-2 pixels are 10 m, so satellite data cannot see items smaller than 2.5 cm. MADOS/MARIDA only fit a "where do debris windrows accumulate" storyline, not SmallTrash-Net itself.
- The best beach-specific asset is BePLi v2 (13 classes, masks). Its CC BY-NC-SA license allows hackathon use, but not commercial products.
- For a "one model, all four domains" claim, merge BePLi v2 + UAVVaste + TACO + IWHR-Floater/FloW + SeaClear into a two-level label space (litter vs background, then material). This mirrors the WasteBench design.

### Gaps
- **Cigarette-butt datasets**: no reliable source checked this session. Roboflow Universe hosts several community sets, but they are unvetted.
- **Microplastic / mesolitter image datasets** (smaller than 5 mm or 5–25 mm on sand): not found in this session's searches.
- Exact license for TrashCan/Trash-ICRA19 and FloW was not re-checked.

---

## Q2. Architectures and small-object tricks (with numbers)

### Takeaway
The best 2026 cross-domain litter benchmark (WasteBench, Nov 2026) shows **RF-DETR-small beats YOLO26-s and Faster R-CNN in-domain**, and RF-DETR keeps about twice YOLO's accuracy under domain shift. YOLO stays about 1.5× faster on GPU and 3× faster on CPU. Small objects remain the main failure mode: on TACO, recall for the smallest third of objects is 0.26, against 0.71 for the largest. **SAHI slicing plus a high-res fine-tune** is the cheapest proven gain. Zero-shot open-vocabulary detectors are too weak (mAP@0.5 of 0.3–0.42) to use alone, but are good for auto-labelling.

### Cited Findings

**WasteBench (Bekhouche et al., arXiv 2611.39536, 29 Nov 2026, *Waste Management*)** **[verified]** — [arXiv html](https://arxiv.org/html/2611.39536)
- In-domain mAP@0.5, Level 0 (waste vs background), YOLO26-s / Faster R-CNN / RF-DETR-small:
  TACO 0.439 / 0.475 / 0.490; UAVVaste 0.640 / 0.763 / **0.807**; IWHR-Floater 0.914 / 0.894 / 0.914; ZeroWaste-f 0.567 / 0.627 / 0.684; SortWaste 0.858 / 0.894 / 0.917; WaRP-D 0.732 / 0.756 / 0.815.
- Level 1 (material) mAP@0.5: TACO 0.164 / 0.190 / **0.348**; ZeroWaste-f 0.404 / 0.499 / 0.570.
- Cross-domain (train on one domain, test on another): YOLO26-s keeps about 25% of its in-domain mAP, Faster R-CNN 38% and RF-DETR-small 48%. Leave-one-domain-out mean mAP@0.5: YOLO26-s 0.368, Faster R-CNN 0.439, RF-DETR-small 0.453.
- **Few-shot: 100 labelled target-domain images recover 77–93% of in-domain accuracy.** This is the key hackathon fact: label about 100 images of the local beach.
- Small objects: recall rises with object size on 5 of 6 datasets. TACO recall is 0.257 for the smallest tercile and 0.713 for the largest. Recall also falls in dense scenes (TACO 0.704 sparse, 0.255 dense).
- Zero-shot mean mAP@0.5 (Level 0, six datasets): OWLv2-Base 0.424, Grounding DINO-Tiny 0.299, YOLOE 0.070 with concrete-noun prompts and 0.005 with literal labels.
- Speed (batch 1, FP32): YOLO26-s 11.5 ms (86.8 fps) on an NVIDIA L4 and 44.7 ms (22.4 fps) on a Xeon CPU. RF-DETR-small 17.1 ms (58.7 fps) on GPU, 133.5 ms on CPU. Faster R-CNN 68.8 ms on GPU. OWLv2-Base 277 ms (3.6 fps) on GPU.

**Older per-dataset numbers (different splits and metrics, not directly comparable)**
- PlastOPol: YOLOv5x AP50 **84.9**, YOLOv5s 79.9. TACO: YOLOv5x 63.3, YOLOv5s 54.7. **[verified]** — [Córdova et al. 2022, Sensors](https://dx.doi.org/10.3390/s22020548)
- Cross-dataset: YOLOv5l trained on PlastOPol scored 64.1 on PlastOPol and 31.4 on TACO; trained on TACO it scored 55.0 and 45.4. **[verified via search snippet]** — [pLitterStreet, arXiv 2401.14719](https://arxiv.org/pdf/2401.14719)
- UAVVaste: a review reports YOLOv4 at mAP@0.5 78.5% as best. **[verified via search snippet]** — [Springer review 2026, "Litter detection from aerial imagery"](https://link.springer.com/article/10.1007/s11042-026-21440-1)
- Marine litter with YOLOv12 (*Marine Pollution Bulletin* 2025): mAP@50 0.8354, mAP@50–95 0.7025, across UAV, surface-vehicle and underwater imagery. The same paper also cites "47.5%", so check the full text. — [ScienceDirect S0025326X25006113](https://www.sciencedirect.com/science/article/abs/pii/S0025326X25006113)
- Comparative assessment of manual surveys against UAV deep-learning surveys for beach litter (2026), with an improved YOLOv8 compared to YOLOv5/v7/v8 and gains on small and partly buried litter. Numbers not extracted. — [ScienceDirect S095965262600051X](https://www.sciencedirect.com/science/article/abs/pii/S095965262600051X)

**Small-object tricks (general UAV benchmarks)**
- **SOD-YOLO** (arXiv 2507.12727, 2025): VisDrone mAP50:95 0.351, against 0.258 for YOLOv8-m (+0.093). — [arXiv](https://arxiv.org/html/2507.12727)
- **LAF-YOLOv10** (arXiv 2602.13378, 2026): partial-convolution backbone, attention-guided FPN, **auxiliary P2 head** and Wise-IoU loss. Runs at 24.3 FPS on Jetson Orin Nano and 65.4 FPS on AGX Orin. — [arXiv](https://arxiv.org/pdf/2602.13378)
- MASW-YOLO and other lightweight UAV small-object YOLOs (*Scientific Reports* 2025) — [s41598-025-10428-w](https://www.nature.com/articles/s41598-025-10428-w.pdf); [s41598-025-16878-6](https://www.nature.com/articles/s41598-025-16878-6)
- **SAHI** (Akyon et al., ICIP 2022): slicing at inference adds +6.8 / +5.1 / +5.3 AP to FCOS / VFNet / TOOD on VisDrone. Adding slicing-aided fine-tuning brings the gains to +12.7 / +13.4 / +14.5 AP. Works with Ultralytics, MMDetection and HF models out of the box. **[from canonical paper, not re-fetched]** — [arXiv 2202.06934](https://arxiv.org/abs/2202.06934); [GitHub obss/sahi](https://github.com/obss/sahi)

**Open-vocabulary detection and auto-labelling**
- "Robust and Label-Efficient Deep Waste Detection" (Abid et al., BMVC 2025): zero-shot Grounding DINO, OWLv2 and YOLO-World on ZeroWaste-f. Class-name prompts do poorly. **LLM-optimised prompts raise OWLv2 from 7.3 to 13.5 mAP and Grounding DINO from 7.0 to 12.4 mAP.** The authors then use the models for label-efficient pseudo-labelling. — [arXiv 2508.18799](https://arxiv.org/html/2508.18799); [BMVC PDF](https://bmva-archive.org.uk/bmvc/2025/assets/papers/Paper_507/paper.pdf)
- Aerial zero-shot benchmark (arXiv 2601.22164, 2026): **OWLv2 is the most effective** (F1 27.6%, recall 24.7% on LAE-80C). Grounding DINO favours precision and merges nearby instances into one box, which is bad for clustered litter. — [arXiv](https://arxiv.org/html/2601.22164v1)
- SAM 3 promptable concept segmentation evaluated zero-shot on remote sensing (2026) — [arXiv 2607.09583](https://arxiv.org/pdf/2607.09583) **[verified exists; numbers not extracted]**
- YOLO-World speed is about 15 ms per image, against about 300 ms for Grounding DINO. These are vendor-guide figures, so treat them as rough. — [Mixpeek guide](https://mixpeek.com/guides/open-vocabulary-object-detection)

### Inferences
- **Recommended hackathon recipe:**
  1. Fine-tune **RF-DETR-small** (best accuracy and robustness) or **YOLO11/YOLO26-s with a P2 head** (fastest, easy edge export) on merged BePLi v2 + UAVVaste + TACO at imgsz 1024–1280, on Colab or Kaggle T4.
  2. Run **SAHI** at inference with 512–640 tiles and 20% overlap.
  3. Use **OWLv2 or Grounding DINO + SAM2** only to pre-label about 100 local images, then correct the labels by hand. Per WasteBench, about 100 target images recover 77–93% of in-domain mAP.
- Present **Level 0 (litter / not litter)** as the headline metric and material classes as a stretch goal. Material mAP on TACO is only 0.16–0.35, even for the best models.
- Do not rely on YOLOE or YOLO-World zero-shot for litter. WasteBench measured 0.005–0.07 mAP for YOLOE.

### Gaps
- No D-FINE or YOLO12 numbers were found on litter datasets this session. D-FINE COCO numbers (about 54–56 AP for the L/X sizes, arXiv 2410.13842) are **[from memory, not re-fetched]**.
- Super-resolution as a preprocessing step for litter: no litter-specific evidence found.
- FloW YOLO/DETR baseline mAP was not retrieved.

---

## Q3. Drone / UAV beach surveys: GSD, density, protocols

### Takeaway
Across 15 operational drone beach-litter studies, flight altitude ranged from 5 to 40 m and **GSD from 0.01 to 1.2 cm/px (median 0.54 cm/px)**. At the median GSD, a 2.5 × 2.5 cm item covers only about 4 × 4 = 16 pixels, below what most detectors handle well. There is still **no standard drone protocol**. Drones are presented as a complement to the OSPAR 100 m transect visual census.

### Cited Findings
- Gonçalves, Andriolo, Gonçalves, Sobral & Bessa, "Beach litter survey by drones: Mini-review and discussion of a potential standardization", *Environmental Pollution* 315 (2022) 120370. **[verified, full text read]** — [PDF](https://research.unl.pt/ws/portalfiles/portal/47290143/Beach_litter_survey_by_drones_potential_standardization.pdf); [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0269749122015846)
  - Macro-litter is defined as items larger than 2.5 cm (GESAMP 2019).
  - The review covers 15 European studies, all using DJI multirotors. Altitude ranges from 5 m (Takaya et al. 2022) to 40 m (Hengstmann & Fischer 2020), with a mean of about 20 m. 33% of studies flew at 10 m and 40% at 20 m or more.
  - GSD ranges from 0.01 to 1.2 cm/px, median 0.54 cm/px. "A litter object measuring 2.5 cm × 2.5 cm … would be theoretically represented by a square of 16 pixels."
  - GSD = (H · sensor width) / (f · image width). It depends on camera properties as well as altitude.
  - Some studies surveyed the typical 100 m OSPAR longshore transect so they could be compared with visual census (Escobar-Sánchez et al. 2021; Merlino et al. 2020).
  - Outputs reported include density (items/m²), total area covered by litter, and size, type, material and colour.
  - Detection methods include manual screening (sometimes crowdsourced on Zooniverse), pixel-based Random Forest (Gonçalves et al. 2020), and deep learning (Papakonstantinou et al. 2021; Takaya et al. 2022).
  - Dune ridges up to 12 m can force flights above 10–20 m for safety. "It seems difficult to propose a single standardized GSD value adaptable worldwide."
- Altitude sensitivity: optimal detection at 5 m with GSD 0.98 cm/px. Identification accuracy dropped to 56.9%, 42.8% and 34.7% at 6, 10 and 15 m. Another study found 10 m optimal (precision 0.83, F-score 0.96). **[verified via search snippet]** — [Drones 2024, 8(12):750, "Drone-Enabled AI Edge Computing and 5G … Real-Time Coastal Litter Detection"](https://www.mdpi.com/2504-446X/8/12/750); [Electronics 2023, 12(1):198](https://doi.org/10.3390/electronics12010198)
- Andriolo et al., "Drones for litter mapping: an inter-operator concordance test" (*Marine Pollution Bulletin*) — [earth-prints PDF](https://www.earth-prints.org/server/api/core/bitstreams/bea13903-4911-4ec3-ad6a-9969e7c7248e/content) **[verified exists]**
- Merlino et al. 2020, long-term UAV monitoring programme of beached litter — [Remote Sensing 12(8):1260](https://doi.org/10.3390/RS12081260) **[verified exists]**
- Field test of beach litter assessment by a commercial drone — [ResearchGate](https://www.researchgate.net/publication/338976865_Field_test_of_beach_litter_assessment_by_commercial_aerial_drone); Black Sea UAV litter detection — [ResearchGate](https://www.researchgate.net/publication/382350963_Marine_litter_and_plastic_detection_on_Black_Sea_beaches_by_using_unmanned_aerial_vehicle_UAV); WUR 2023 drone litter study, *Marine Pollution Bulletin* 195:115521 — [edepot.wur.nl](https://edepot.wur.nl/639045) **[all verified exist; details not extracted]**
- Martin et al. 2018, "Use of unmanned aerial vehicles for efficient beach litter monitoring", *Marine Pollution Bulletin* 131:662–673 (Red Sea beaches; drone imagery plus Random Forest object detection). **[from canonical paper, not re-fetched; numbers not verified]**
- Papakonstantinou et al. 2021, "A citizen science unmanned aerial system data acquisition protocol and deep learning techniques for the automatic detection and mapping of marine litter concentrations in the coastal zone", *Drones* 5(1):6. **[from canonical paper, not re-fetched]**

### Inferences
- **Back-of-envelope target**: a detector needs about 8–12 px across an object to work reliably. For a 2.5 cm item, that means a **GSD of about 0.2–0.3 cm/px**. With a 20 MP 1-inch sensor (e.g. DJI Mavic 3 / Phantom 4 Pro class), that is roughly a 5–8 m altitude. **This is my estimate from the GSD formula; it is not taken from a paper.** It explains why most studies at 10–20 m (GSD about 0.5 cm/px) target items larger than 2.5 cm and not smaller ones.
- Strong demo feature: convert detections to **items/m² heatmaps** on the orthomosaic grid (e.g. 1 m² or 5 × 5 m cells). Report them in the OSPAR/MSFD style (count per 100 m transect, with the share of plastic) so the output fits existing reporting.

### Gaps
- Precise Martin et al. 2018 performance numbers (drone vs human detection rate, time savings) were not re-verified.
- No formal comparison of drone counts against the MSFD TG-ML protocol was found beyond the review's statements.

---

## Q4. Novel ideas (judge-impressing)

### Takeaway
The strongest novel angles backed by recent literature are: (a) **diffusion-generated synthetic litter** to fix class imbalance (+3.87 mAP50 reported), with a known risk of synthetic-to-real gaps; (b) **foundation-model auto-labelling plus few-shot local adaptation** (100 images recover most of the accuracy); (c) **material-level classification** for recycling value; (d) **density maps aligned with OSPAR reporting**.

### Cited Findings
- Stable Diffusion plus an LLM used to expand the G-Litter marine litter dataset; YOLOv8 recall +7.82% and mAP50 +3.87% over baseline. — [ricerca.uniparthenope.it](https://ricerca.uniparthenope.it/handle/11367/147500) (date not confirmed)
- LoRA-based Stable Diffusion v1.5 augmentation for underwater garbage (pbag, glove, mask, net, can). — [Research Square rs-10718072](https://www.researchsquare.com/article/rs-10718072)
- "Automated Annotation-Free Synthetic Data Generation for Underwater Litter Detection: A Comparison of Generative Approaches" (arXiv 2611.23037, Nov 2026) — [arXiv](https://arxiv.org/pdf/2611.23037) **[exists; results not read]**
- Caution: in a study of urban-canal plastic waste, text-to-image synthetic data generalised poorly to real conditions despite strong internal validation scores. — reported in the search results around [arXiv 2509.20745](https://arxiv.org/pdf/2509.20745v1) (attribution to that specific paper not confirmed)
- Few-shot domain adaptation: 100 labelled target images recover 77–93% of in-domain mAP. — [WasteBench](https://arxiv.org/html/2611.39536)
- LLM-optimised prompts for open-vocabulary waste detection and pseudo-labelling. — [arXiv 2508.18799](https://arxiv.org/html/2508.18799)
- Citizen-science manual screening of drone images on Zooniverse is already used in beach-litter studies. — [Gonçalves et al. 2022 review](https://research.unl.pt/ws/portalfiles/portal/47290143/Beach_litter_survey_by_drones_potential_standardization.pdf)
- Drone + edge AI + 5G pipeline for real-time coastal litter detection. — [Drones 2024, 8(12):750](https://www.mdpi.com/2504-446X/8/12/750)
- RoLID-11K, a dashcam dataset for small-object roadside litter (2026), shows the same small-object methods carry over to other litter settings. — [arXiv 2601.00398](https://arxiv.org/pdf/2601.00398)

### Inferences (idea menu for a 24–48 h build)
1. **"Litter density map + OSPAR report generator"**: drone or phone images go through SAHI + RF-DETR/YOLO, then a GeoJSON heatmap of items/m², then an auto-filled OSPAR-style category table. Realistic in 24 h.
2. **"Label 100, adapt anywhere"**: OWLv2/Grounding DINO + SAM2 pre-labels local images, a human corrects them in Roboflow/CVAT, and the model is fine-tuned. Report the before/after mAP. Backed by WasteBench and the BMVC 2025 paper. Realistic.
3. **Material and recycling value**: a second-stage classifier (PET / HDPE / aluminium / glass / foam), trained on Drinking Waste + ZeroWaste + BePLi v2 classes, that outputs an estimated euro value or CO2e. Realistic, but material accuracy will be modest (Level-1 mAP 0.16–0.35 on TACO).
4. **Weight or volume estimate**: mask area × GSD gives cm², then a per-class areal density lookup gives grams. The area-from-pixels step is cited in the review (Takaya et al. counted pixels in boxes). The class→mass table would be the team's own assumption.
5. **Synthetic rare-class boosting** (cigarette butts, bottle caps, pellets) with SD/LoRA copy-paste. Feasible on Colab, but the evidence on synthetic-to-real gaps is mixed.
6. **Brand / EPR attribution**: OCR or logo detection on bottle crops. No litter-specific paper found this session, so this is novel but unvalidated.

### Gaps
- Sand-sieving cameras for microplastics, smartphone apps (Marine Debris Tracker, Litterati, Plastic Tide), and robots (BeBot, Searial Cleaners, TechTics): **not researched this session** because of the tool budget. No verified specs or FPS numbers.
- No verified paper on brand detection for EPR in beach litter.

---

## Q5. Edge deployment (real FPS)

### Takeaway
A plain Raspberry Pi 5 CPU only gets about 2–7 FPS with YOLO nano/small models. **Pi 5 + Hailo-8 (AI HAT+) or Jetson Orin Nano** is the realistic real-time tier (about 24 FPS reported for a small-object YOLOv10 variant on Orin Nano). DETR-family models are about 3× slower than YOLO on CPU, so YOLO stays the edge choice and RF-DETR the offline/server choice.

### Cited Findings
- Raspberry Pi 5 alone: unmodified YOLOv8 runs at **7.4 FPS** average (87.2% mAP on a UAV-detection task). **[verified via search snippet]** — [CEUR-WS Vol-3970 paper 1](https://ceur-ws.org/Vol-3970/PAPER1.pdf). A separate figure puts YOLO11n at about 2 FPS on Pi 5 at 640×480, against 7.1 FPS on the Jetson Nano GPU. (Source attribution in the search summary is unclear, so treat it as approximate.)
- Hailo-8 gives the highest measured energy efficiency (FPS/W) for YOLOv8l on Pi 5 among the edge devices tested. — [Scientific Reports 2026, "Review of large YOLOv8 and RT-DETR energy efficiency on edge devices"](https://www.nature.com/articles/s41598-026-46453-6)
- A GitHub project targets 50 FPS or more on Pi + AI HAT+ (Hailo-8, 26 TOPS). This is a goal, not a measurement. — [czarekkdev/drone_detection](https://github.com/czarekkdev/drone_detection)
- Vendor-guide estimates (unverified): YOLOv8s about 35 FPS on Hailo-8 and about 2 FPS on Pi 5 CPU. — [UAS Forge AI guide](https://uas-forge.com/ai-guide/)
- LAF-YOLOv10 (P2 head, small objects): **24.3 FPS on Jetson Orin Nano, 65.4 FPS on Jetson AGX Orin.** — [arXiv 2602.13378](https://arxiv.org/pdf/2602.13378)
- Jetson Nano + DeepStream with YOLOv5s: 6–9 FPS on drone imagery. — [arXiv 2501.02344](https://arxiv.org/pdf/2501.02344)
- CPU reference (Xeon Silver 4314, FP32): YOLO26-s 22.4 FPS, RF-DETR-small 7.5 FPS, Faster R-CNN 0.8 FPS, OWLv2 0.6 FPS. — [WasteBench](https://arxiv.org/html/2611.39536)
- UAVVaste paper evaluated onboard detection on embedded Jetson hardware. — [Kraft et al. 2021](https://www.mdpi.com/2072-4292/13/5/965) **[from canonical paper; FPS not re-verified]**

### Inferences
- **For the hackathon laptop (14 GB RAM, no local GPU):** train on Colab/Kaggle, export to ONNX/OpenVINO, and run CPU inference locally. YOLO26-s/YOLO11s at about 20 FPS on a desktop CPU is enough for a live demo. SAHI slicing multiplies latency by the number of tiles, so use it for still photos or orthomosaics, not live video.
- Phone demo: Ultralytics exports to TFLite/CoreML in one command. No litter-specific phone FPS numbers were found.
- Use open-vocabulary models (OWLv2 at 3.6 FPS on an L4 GPU) only offline for labelling, never on the edge.

### Gaps
- No litter-specific Hailo-8 or smartphone FPS benchmark was found.
- No verified on-drone (DJI onboard SDK / PSDK) litter inference numbers.

---

## 24–48 h realism summary (for the report writer)
- **Realistic**: fine-tune YOLO11/26-s (P2 head) or RF-DETR-small on Colab/Kaggle T4 using BePLi v2 + UAVVaste + TACO (a few thousand images, about 1–3 h of training). Add SAHI inference, a GeoJSON density heatmap and an OSPAR-style summary table. Pre-label local photos with OWLv2/Grounding DINO + SAM2.
- **Stretch**: material classifier with recycling-value estimate; diffusion-generated rare classes; Pi 5 + Hailo or phone TFLite demo.
- **Not realistic**: training on satellite data for small items (physics rules it out); a new dataset of more than 1k images; real microplastic detection without special optics.
- **RAM note**: training must stay on cloud GPUs. Local work should be limited to inference, labelling UI and the dashboard.
