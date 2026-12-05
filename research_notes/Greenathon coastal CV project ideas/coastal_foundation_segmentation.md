# Coastal Segmentation with Foundation Models (Coastal-FoundationSeg challenge) — research notes, Dec 2026

Notes on sourcing. Items marked **[verified]** were read in a primary source during this session (Dec 2026). Items marked **[ref]** are well-known publications cited from prior knowledge with stable URLs; their headline description is reliable, but any numbers in them were NOT re-checked this session, so confirm them before you put them on a slide.

---

## Q1. Which foundation models matter for coastal and marine segmentation, how do they perform, and what do they need?

### Takeaway
There are two families. (a) **Promptable RGB segmenters** (SAM / SAM 2 / SAM 3, HQ-SAM, plus CLIP-style VLMs) work best for drone, phone and fixed-camera images. They give label-free masks of water, sand and swash, but zero-shot they trail supervised models by roughly 3–18 IoU points and are weak on exact boundary placement. (b) **Multispectral geospatial FMs** (TerraMind, Prithvi-EO-2.0, DOFA, Copernicus-FM, Galileo, Clay, SatMAE, SpectralGPT, OceanMAE) suit Sentinel-2/1. On the MADOS marine-pollution benchmark, **TerraMind-B (69.5 mIoU) is the best general GFM**, well above Prithvi (49.9). Specialised small models (OceanMAE 70.8, MambaMPD 69.8) match or beat it. For a 24–48 h hackathon: frozen FM encoder + light decoder (UperNet/linear) or LoRA. Frozen or precomputed embeddings (AlphaEarth) are the cheapest route.

### Cited Findings
**Benchmark numbers on marine pollution (Sentinel-2, MADOS: 15 classes incl. marine debris, oil spill, Sargassum)**
- MADOS foundation-model comparison, PANGAEA protocol (frozen encoder + UperNet decoder with 4 feature levels), mIoU %: **TerraMind-B 69.5**, GFM-Swin 64.7, RemoteCLIP 60.0, DOFA 59.58, SpectralGPT 57.9, Scale-MAE 57.3, SatlasNet 55.9, SSL4EO-S12-MoCo 51.8, **Prithvi 49.9**, SSL4EO-MAE 49.9, SSL4EO-DINO 49.4, SSL4EO-Data2Vec 44.4, PANGAEA U-Net 57.8, PANGAEA ViT-B/16 48.2. Non-FM models on the same data (F1/mIoU/OA): RF 56.6/43.9/67.1; U-Net 63.8/51.0/82.9; SegNeXt 60.6/49.2/86.6; MariNeXt (reproduced) 70.6/59.2/81.6; OSDMamba 71.2/68.1/82.3; MambaMPD 74.8/69.8/83.1. All trained on an RTX 4070 Ti — [MambaMPD, Chen et al., arXiv 2609.15676, 2026](https://arxiv.org/pdf/2609.15676) [verified]
- OceanMAE (Stamer, Agrafiotis, Rasti, Demir, TU Berlin, arXiv Apr 2026) is an MAE pre-trained on 100k Sentinel-2 L2A ocean/coastal patches ("Hydro" dataset). On MADOS: OceanMAE+FE 70.8 mIoU / 81.3 macro-F1, vs MariNeXt 64.3/76.0 (as reported by MariNeXt authors), FGMAE 65.1, SSL4EO 63.6, SatMAE 60.0, U-Net 51.0. On MARIDA: OceanMAE+FF 0.61 mIoU / 0.72 F1, vs U-Net 0.57/0.69. Note that the MARIDA table shows odd PA/mIoU orderings for SatMAE/FGMAE (mIoU 0.67–0.68 with PA 0.54), so treat the MARIDA numbers cautiously. Code and weights: https://git.tu-berlin.de/joanna.stamer/SSLORS2 — [OceanMAE arXiv 2604.08171](https://arxiv.org/html/2604.08171) [verified]
- Note the conflict: MariNeXt's MADOS mIoU is 64.3 in its original paper (cited by OceanMAE) but 59.2 when reproduced by MambaMPD — [OceanMAE](https://arxiv.org/html/2604.08171); [MambaMPD](https://arxiv.org/pdf/2609.15676) [verified]
- TerraMind usually scores at or above Prithvi in other PANGAEA-style benchmarks too (cryosphere: TerraMind 67.66 vs Prithvi 55.93 avg mIoU in v5 of Cryo-Bench) — [Cryo-Bench arXiv 2603.01576](https://arxiv.org/html/2603.01576v5) [verified via search snippet]

**SAM family (RGB: drone, phone, fixed cameras, high-res aerial)**
- SAM (Kirillov et al., Meta, 2023): SA-1B pre-training, point/box prompts, no class semantics — [arXiv 2304.02643](https://arxiv.org/abs/2304.02643) [ref]. An early remote-sensing evaluation found SAM struggles to separate contiguous land features (large tree stands, roads) — [Osco et al., arXiv 2306.16623](https://arxiv.org/pdf/2306.16623) [verified via search snippet]
- SAM 2 / 2.1 (Meta, 2024) adds streaming memory for video, with Hiera-T/S/B+/L sizes — [arXiv 2408.00714](https://arxiv.org/abs/2408.00714) [ref]. A 2026 Coastal Engineering Journal study applied SAM2 zero-shot to raw beach video and to cross-shore timestacks for shoreline and total-water-level monitoring. It defined the shoreline as the landward edge of the swash mask and compared against an edge-detection baseline — [Tandfonline 10.1080/21664250.2026.2732511](https://www.tandfonline.com/doi/full/10.1080/21664250.2026.2732511) (full text paywalled/403; metrics not retrieved)
- SAM 3 "Segment Anything with Concepts" (Meta, Nov 2025) does promptable concept segmentation from short noun phrases or image exemplars, e.g. "plastic bottle" — [arXiv 2511.16719](https://arxiv.org/abs/2511.16719) [ref]. Remote-sensing evaluations so far:
  - SegEarth-OV3: training-free open-vocabulary RS segmentation with SAM 3 on 17 (v1) → 20 (v2) benchmarks, code released — [arXiv 2512.08730](https://arxiv.org/html/2512.08730v1)
  - Text-only, geometry-only and hybrid prompts with lightweight fine-tuning of SAM 3 on RS — [arXiv 2512.15564](https://arxiv.org/html/2512.15564v1)
  - Zero- and one-shot study: visual prompts help with overhead geometry, while **text prompts add a ground-level semantic bias that hurts localization** — [arXiv 2607.09583](https://arxiv.org/abs/2607.09583)
  - ROSE-SAM3: RS predictions vary with prompt wording, so the paper proposes prompt selection — [arXiv 2611.28112](https://arxiv.org/pdf/2611.28112) [all verified via search snippets]
- HQ-SAM (Ke et al., NeurIPS 2023) adds a high-quality output token for sharper boundaries — [arXiv 2306.01567](https://arxiv.org/abs/2306.01567) [ref]. SAM-OIL uses HQ-SAM's adapter + an object detector on Sentinel-1 SAR (M4D) and reaches **69.52 mIoU** (oil-spill IoU 51.60) — [arXiv 2401.07502](https://arxiv.org/pdf/2401.07502); [MambaMPD Table 4](https://arxiv.org/pdf/2609.15676) [verified]
- RS-specific SAM adaptations:
  - RSPrompter: learns prompts for SAM, instance segmentation (Chen et al., TGRS 2024) — [arXiv 2306.16269](https://arxiv.org/abs/2306.16269) [ref]
  - SAMRS: ~105k RS images with SAM-generated masks, used for pre-training (Wang et al., NeurIPS 2023 D&B) — [arXiv 2305.02034](https://arxiv.org/abs/2305.02034) [ref]
  - GeoSAM: fine-tuned SAM for mobility infrastructure (Sultan et al. 2023) — [arXiv 2311.11319](https://arxiv.org/abs/2311.11319) [ref]
  - segment-geospatial ("samgeo", Qiusheng Wu) wraps SAM/SAM2 (and later versions) for GeoTIFFs with text prompts via Grounding DINO — [GitHub opengeos/segment-geospatial](https://github.com/opengeos/segment-geospatial) [ref]
- Zero-shot VLM + SAM shoreline benchmark (Shi et al., Remote Sensing 18(18):3228, 2026) on the Coastal Aerial Imagery Dataset (CAID: 20,689 NAIP 500×500 images, 850 Great Lakes sites; 3,104-image test set), with no fine-tuning — [MDPI rs18183228](https://www.mdpi.com/2072-4292/18/18/3228) [verified]
  - Best IoU: **Qwen-VL-Max points → SAM ViT-B 0.7962** (PA 0.9362), CLIPSeg 0.7922, GPT-4o+SAM 0.7367, Florence-2 0.6159
  - Boundary error (AED) 51–121 px; Florence-2 best at 50.99 px
  - Complete failures (IoU < 0.05): 11–27% of images
  - Region and boundary metrics are only weakly correlated (Spearman −0.20 to −0.47), so **high IoU ≠ correct shoreline**
  - Zero-shot trails supervised segmentation by 3–18 IoU points
  - Adding verbose text rules plus negative points made results *worse*
  - Failures concentrate in sheltered, complex shorelines
- SAM lacks temporal modelling, so masks are inconsistent across tidal/lighting sequences. Recent work adds temporal enhancement for shoreline time series — [search summary of ScienceDirect paper](https://www.tandfonline.com/doi/full/10.1080/21664250.2026.2732511) (temporal-SAM paper not directly retrieved; treat as a lead)

**Self-supervised vision backbones and CLIP-family**
- DINOv2 (Oquab et al., 2023) — [arXiv 2304.07193](https://arxiv.org/abs/2304.07193) [ref]
- DINOv3 (Meta, Aug 2025) includes a satellite-pretrained variant on **SAT-493M** (Maxar RGB) — [arXiv 2508.10104](https://arxiv.org/abs/2508.10104) [ref]. Meta/WRI Canopy Height Maps v2 (Mar 2026) swapped DINOv2 for the DINOv3 SAT-493M backbone and report "substantial improvements"; weights are downloadable and maps are on GEE — [Meta AI blog](https://ai.meta.com/blog/world-resources-institute-dino-canopy-height-maps-v2/) [verified]. DINOv3-SAT is **RGB only** and is a good frozen backbone for drone or very-high-res imagery.
- RemoteCLIP (Liu et al., TGRS 2024) — [arXiv 2306.11029](https://arxiv.org/abs/2306.11029) [ref]; it scored 60.0 mIoU on MADOS in PANGAEA ([MambaMPD](https://arxiv.org/pdf/2609.15676)) [verified]. GeoRSCLIP / RS5M — [arXiv 2306.11300](https://arxiv.org/abs/2306.11300) [ref].

**Multispectral / multimodal geospatial FMs (Sentinel-2/1, Landsat)**
- **Prithvi-EO-2.0** (IBM/NASA, Dec 2024): 300M/600M ViT trained on HLS (Harmonized Landsat-Sentinel, 6 bands) with temporal and location embeddings. Fine-tuned via TerraTorch. HF: `ibm-nasa-geospatial/Prithvi-EO-2.0-300M-TL` — [arXiv 2412.02732](https://arxiv.org/abs/2412.02732) [ref]. It is weak on MADOS (49.9 mIoU, above) [verified].
- **TerraMind** (IBM + ESA Φ-lab, Apr 2025): any-to-any generative multimodal FM (S2 L1C/L2A, S1 GRD/RTC, DEM, LULC, NDVI, captions), pre-trained on TerraMesh. Uses "Thinking-in-Modalities" (generating extra modalities at inference). HF: `ibm-esa-geospatial/TerraMind-1.0-base` — [arXiv 2504.11171](https://arxiv.org/abs/2504.11171) [ref]; **best GFM on MADOS, 69.5 mIoU** [verified].
- DOFA (Xiong et al., 2024): wavelength-conditioned dynamic patch embedding, so any band set works (S1, S2, RGB, hyperspectral). It is the most flexible choice when mixing sensors — [arXiv 2403.15356](https://arxiv.org/abs/2403.15356) [ref]; 59.58 mIoU on MADOS [verified].
- Copernicus-FM (Wang et al., ICCV 2025): handles any Sentinel mission via dynamic hypernetworks plus metadata encoding. Comes with Copernicus-Pretrain (~18.7M images) and Copernicus-Bench — [arXiv 2503.11849](https://arxiv.org/abs/2503.11849) [ref]
- Galileo (Tseng et al., Feb 2025): multimodal pixel/time-series FM with very small variants (nano/tiny), which fit CPU or a laptop — [arXiv 2502.09356](https://arxiv.org/abs/2502.09356) [ref]
- Clay v1/v1.5 (Clay Foundation, open): MAE with dynamic embedding for multiple sensors (S2, Landsat, NAIP, S1) — [Clay docs](https://clay-foundation.github.io/model/) [ref]
- SatMAE (Cong et al., NeurIPS 2022) — [arXiv 2207.08051](https://arxiv.org/abs/2207.08051) [ref]; 60.0 mIoU on MADOS per OceanMAE [verified]
- SpectralGPT (Hong et al., TPAMI 2024) — [arXiv 2311.07113](https://arxiv.org/abs/2311.07113) [ref]; 57.9 mIoU on MADOS [verified]
- **AlphaEarth Foundations** (Google DeepMind, Jul 2025): an embedding-field model distributed as global, annual, **10 m, 64-dimensional** embeddings for 2017–2024 in Google Earth Engine (Satellite Embedding dataset). The paper reports it consistently outperforms other featurisations across mapping evaluations without re-training — [arXiv 2507.22291](https://arxiv.org/html/2507.22291v2) [verified via snippet]. Caveat: the model itself is "neither open nor reproducible" (only embeddings are released) — [TESSERA arXiv 2506.20380](https://arxiv.org/html/2506.20380v5) [verified via snippet]. Its annual composites cannot capture single-day events (oil slicks, debris windrows) but are well suited to land-cover/coastal-class change.
- Major TOM (ESA Φ-lab, 2024): an open, gridded, terabyte-scale S1/S2 dataset standard with precomputed embedding expansions — [arXiv 2402.12095](https://arxiv.org/abs/2402.12095) [ref]
- PANGAEA benchmark (2024) is the standard harness; it includes MADOS, Sen1Floods11 and others, so it is a ready-made fine-tuning codebase — [arXiv 2412.04204](https://arxiv.org/pdf/2412.04204) [verified exists; MADOS protocol per MambaMPD]

**Fine-tuning / compute**
- PANGAEA-style evaluation = frozen encoder + trainable UperNet decoder on four intermediate feature levels — [MambaMPD §4.2](https://arxiv.org/pdf/2609.15676) [verified]. Parameter-efficient tuning of SAM on SAR oil spills with limited labels reached F1 0.86 — [Remote Sensing 18(12):1948, 2026](https://www.mdpi.com/2072-4292/18/12/1948) [verified via snippet]
- MambaMPD reports all MADOS/M4D training on a single consumer RTX 4070 Ti, with FPS 10–66 for SAR models on M4D — [arXiv 2609.15676](https://arxiv.org/pdf/2609.15676) [verified]

### Inferences
- **For Sentinel-2 marine debris, oil and Sargassum**, the best bet is TerraMind-B (or a small task-specific model like OceanMAE) with a frozen encoder and UperNet decoder via TerraTorch/PANGAEA. Do NOT default to Prithvi-EO-2.0 for marine tasks, because it trails a plain U-Net-era baseline on MADOS. Prithvi is trained on 6 HLS land bands and misses the red-edge/NIR detail that matters for floating matter.
- **For drone, phone and Argus/CoastSnap images:**
  - SAM 2.1 (video/timestack consistency) or SAM 3 (text concepts like "sand", "water", "seaweed", "plastic") gives masks zero-shot.
  - Use point/box prompts or a VLM to place points, rather than relying on text alone; RS papers show text-only prompting is fragile.
  - For semantic classes (sand/water/vegetation/rock), train a small decoder on frozen DINOv3 (or DINOv2) features with a few dozen labelled images. Use SAM only for boundary refinement.
- Evaluate shorelines with a boundary metric (distance in m/px along transects), not just IoU. The CAID benchmark shows IoU and boundary accuracy are only weakly correlated.
- Laptop/Colab budget:
  - Comfortable: ViT-B-sized encoders (TerraMind-B, DOFA-B, Prithvi-300M frozen, SAM ViT-B/SAM2-small) on a free T4 (16 GB) at batch 4–16 with 224–256 px chips.
  - Avoid: ViT-H SAM, Prithvi-600M full fine-tuning and DINOv3-7B; these are not practical. (Inference from model sizes; not benchmarked here.)

### Gaps
- No published MARIDA/MADOS numbers found for SAM 3, Copernicus-FM, Galileo, Clay or AlphaEarth embeddings on marine debris.
- Exact metrics of the 2026 SAM2 beach-video paper were not retrieved (paywall/403).
- No direct head-to-head of DINOv3-SAT vs DINOv2 on coastal segmentation was found.
- Compute figures (GPU hours, VRAM) for fine-tuning TerraMind on MADOS were not found in primary sources.

---

## Q2. Coastal datasets and benchmarks to use

### Takeaway
For Sentinel-2 marine pollution, **MADOS** (superset-style, 174 scenes, 15 classes) and **MARIDA** are the standard datasets. For land–water and shoreline work, there are four main options:
- **SWED** (UKHO, S2, binary water/non-water)
- **SNOWED** (S2, auto-labelled from certified shorelines)
- **CAID** (20k aerial images, 2025)
- USGS **Coast Train**

For SAR oil spills, use **M4D** (Krestenitis) or the 2025 global Sentinel-1 oil-slick dataset. No public Tunisia-specific labelled segmentation dataset was found, so a team would need to label its own Tunisian scenes (a selling point).

### Cited Findings
- **MADOS** (Kikaki et al., ISPRS J. Photogramm. 2024, DOI 10.1016/j.isprsjprs.2024.02.017): 174 Sentinel-2 scenes from 2015–2022, ~1.5M annotated pixels, global. 15 classes including Marine Debris, Dense Sargassum and Oil Spill. Imbalanced (water and oil abundant; foam and natural organic material rare). Data on Zenodo, project page marine-pollution.github.io — [Zenodo 10664073](https://zenodo.org/records/10664073); [project page](https://marine-pollution.github.io) [verified via snippets]
- **MARIDA** (Kikaki et al., PLOS ONE 2022): Sentinel-2 marine debris benchmark, 15 sea-surface classes — [PLOS ONE 10.1371/journal.pone.0262247](https://doi.org/10.1371/journal.pone.0262247) [ref]; benchmark numbers in Q1 [verified]
- **SWED** (Seale, Redfern, Chatfield, UK Hydrographic Office; Remote Sensing of Environment 2022): global Sentinel-2, 16 labelled training scenes + 98 test pairs, water (1) vs non-water (0). Free under the UKHO Data Exploration Licence. Proposes boundary-focused losses — [openmldata.ukho.gov.uk](https://openmldata.ukho.gov.uk/); [Exeter repository](https://ore.exeter.ac.uk/repository/handle/10871/129802) [verified]
- **SNOWED** (Andria et al., Sensors 23(9):4491, 2023): Sentinel-2 sea–land segmentation, labels built automatically from certified shoreline data, mostly sub-pixel label error — [MDPI Sensors](https://www2.mdpi.com/1424-8220/23/9/4491) [verified]
- **CAID** (Coastal Aerial Imagery Dataset, Aug 2025): 20,689 NAIP images (500×500) from 850 Great Lakes sites, manually annotated for shoreline mapping — [MDPI rs18183228](https://www.mdpi.com/2072-4292/18/18/3228) [verified]
- **Coast Train** (USGS, Wernette et al., Scientific Data 2023): labelled coastal imagery (NAIP, Landsat, S2, aerial) for segmentation. It underpins the CoastSeg/Segmentation Zoo models — [Sci Data s41597-023-01929-2](https://www.nature.com/articles/s41597-023-01929-2) [ref]
- **CoastSeg zoo models** (4-class water/whitewater/sand/other, Segmentation Gym). The developers warn that segmentation validation scores do not necessarily reflect shoreline position accuracy — [CoastSeg models page](https://satelliteshorelines.github.io/CoastSeg/models) [verified via snippet]
- **M4D** (Krestenitis et al., 2019): Sentinel-1 SAR oil spill, 1002 train / 110 test images, 5 classes (sea, oil spill, look-alike, ship, land). SOTA ~70–71 mIoU (MambaMPD 70.85, OSDMamba 70.25, TransOilSeg 69.74, SAM-OIL 69.52, U-Net 64.97). Oil-spill IoU best 68.20 — [MambaMPD Table 4](https://arxiv.org/pdf/2609.15676) [verified]
- Global Sentinel-1 oil-slick segmentation dataset (J. Remote Sensing, May 2025, DOI 10.34133/remotesensing.0613), UNet++ with co-training/"snowballing" refinement — [EurekAlert release](https://www.eurekalert.org/news-releases/1087716) [verified via snippet]. Peruvian coastal Sentinel-1 oil spill dataset (Dec 2025, IEEE DataPort, linked to arXiv 2512.02290) — [IEEE DataPort](https://ieee-dataport.org/documents/peruvian-coastal-sentinel-1-sar-oil-spill-segmentation-dataset) [unverified details]
- **Sen1Floods11** (Bonafilia et al., CVPRW 2020): S1/S2 water segmentation, a standard Prithvi/TerraMind fine-tuning demo — [paper](https://openaccess.thecvf.com/content_CVPRW_2020/html/w11/Bonafilia_Sen1Floods11_A_Georeferenced_Dataset_to_Train_and_Test_Deep_Learning_CVPRW_2020_paper.html) [ref]
- **LoveDA** (Wang et al., NeurIPS 2021 D&B): 0.3 m urban/rural land cover including water class — [arXiv 2110.08733](https://arxiv.org/abs/2110.08733) [ref]
- Smartphone coastal segmentation + Sargassum: low-cost smartphone camera system with superpixels + MobileNet + CRF (JMSE 8(1):23, 2020) — [MDPI JMSE](https://mdpi.com/2077-1312/8/1/23) [verified via snippet]
- **Tunisia-specific work:**
  - Jerba Island: (semi-)automatic coastal monitoring with Landsat-5 + Sentinel-2, comparing RF and deep-learning classifiers (2023) — [AMiner listing](https://www.aminer.org/pub/656dc7a4939a5f4082f3958f/deep-and-machine-learning-methods-for-the-semi-automatic-extraction-of-sandy)
  - Kerkennah archipelago: Pléiades shoreline extraction, non-DL (MNF + Laplacian best, 98.8% coastline extracted, 2025) — [Frontiers in Remote Sensing 10.3389/frsen.2025.1542241](https://www.frontiersin.org/articles/10.3389/frsen.2025.1542241/full)
  - Northern Tunisia erosion trends — [ISPRS Archives XLIX-B4-2026-111](https://isprs-archives.copernicus.org/articles/XLIX-B4-2026/111/2026/) [verified via snippets; which paper is which in the snippet mix was not fully verified]
- **Mediterranean Posidonia:**
  - Banquettes affect beach dynamics; Terracciano et al. analysed beach evolution with banquettes from high-res multispectral imagery — [Coastal Engineering PDF](https://iris.unife.it/retrieve/6106f5b2-912d-4afd-8068-f41ee2b174fc/Terracciano%20et%20al_Coastal%20Engineering-2.pdf)
  - Sentinel-2 + bathymetry + DL benthic (Posidonia meadow) mapping — [ISPRS Annals XI-3-2026-187](https://isprs-annals.copernicus.org/articles/XI-3-2026/187/2026/isprs-annals-XI-3-2026-187-2026.pdf)
  - PoliTo thesis: U-Net/DeepLabv3 for Posidonia on S2 — [PoliTo thesis](https://webthesis.biblio.polito.it/37126/1/tesi.pdf) [verified via snippets]

### Inferences
- The fastest credible hackathon baseline is to fine-tune on MADOS via PANGAEA/TerraTorch, then run inference on Tunisian Sentinel-2 tiles (Gulf of Gabès, Sfax, Monastir, Bizerte) and hand-label ~50 Tunisian chips for a local sanity check.
- For shoreline work, train or evaluate on SWED/SNOWED (S2), then validate with CoastSat outputs on Tunisian beaches.

### Gaps
- No public labelled Tunisia coastal segmentation dataset was found.
- No public labelled dataset of *beached* Posidonia banquettes (as opposed to submerged meadows) was found.
- CoastSnap-specific segmentation datasets were not found. Argus imagery is mostly not openly labelled.
- MARIDA's exact patch counts were not re-verified.

---

## Q3. High-impact applications and what the literature shows

### Takeaway
The mature, operational pipelines are classical. CoastSat/CoastSeg give satellite-derived shorelines (SDS) and the Floating Debris Index (FDI) gives floating-matter detection. FMs add value in three ways: better class separation (debris vs Sargassum vs foam vs ships), label-efficiency, and RGB camera/drone segmentation. SAR oil spill detection with adapted SAM/SAM2 is now competitive (~70 mIoU on M4D).

### Cited Findings
- **Shoreline change:**
  - CoastSeg is an interactive Python/browser package for SDS, published in JOSS 2024 — [JOSS 10.21105/joss.06683](https://joss.theoj.org/papers/10.21105/joss.06683.pdf); [PyPI](https://pypi.python.org/pypi/coastseg) [verified]
  - The USGS (OFR 2025-1054) compared CoastSeg SDS for 1984–2023 against traditional shoreline data at multiple U.S. sites — [USGS OFR 2025-1054](https://pubs.usgs.gov/publication/ofr20251054/full) [verified via snippet]
  - A 2023 Communications Earth & Environment paper benchmarked SDS algorithms (CoastSat, SHOREX, CASSIE…) from Landsat/S2 against in-situ surveys at four sites, including wave-setup correction effects — [Nature CommsEE s43247-023-01001-2](https://www.nature.com/articles/s43247-023-01001-2) [verified exists; error values not retrieved]
  - CoastSat (Vos et al., Environ. Modelling & Software 2019): open-source GEE-based SDS toolkit — [GitHub kvos/CoastSat](https://github.com/kvos/CoastSat) [ref]
  - DSAS (USGS Digital Shoreline Analysis System) computes erosion rates (EPR, LRR) along transects — [USGS DSAS](https://www.usgs.gov/centers/whcmsc/science/digital-shoreline-analysis-system-dsas) [ref]
- **Camera-based monitoring:**
  - SAM2 has been applied zero-shot to beach video and timestacks for shoreline and total water level — [Coastal Eng. J. 2026](https://www.tandfonline.com/doi/full/10.1080/21664250.2026.2732511)
  - USGS ML on time-series imagery from five beaches extracts total water level at human-digitiser accuracy, about 10 s per image vs 10 min manually — [USGS news](https://www.usgs.gov/centers/spcmsc/news/separating-land-sea-image-segmentation-support-coastal-hazards-research-and) [verified via snippet]
  - A Massey University study adapts CoastSnap for cliff monitoring: first align photos to a common view, then apply prompted segmentation. Separating geometry from semantics reduces sensitivity to phone, lighting and tide — [search result, Massey/Jaramillo-Velez](https://rda.sliit.lk/bitstreams/f7d99770-027d-4c46-9681-a7da7b0b5cbf/download) (attribution of URL not fully verified)
  - A Springer chapter uses U-Net/Bi-LSTM for shoreline extraction and **SAM for beach seagrass wrack detection** from beach imaging systems, directly relevant to Posidonia banquettes — [Springer 978-3-032-15477-4_62](https://link.springer.com/chapter/10.1007/978-3-032-15477-4_62) [verified via snippet]
- **Floating debris / plastics:**
  - FDI (Biermann et al., Sci. Rep. 2020) detects floating aggregations in S2 using NIR/red-edge/SWIR — [Sci Rep s41598-020-62298-z](https://www.nature.com/articles/s41598-020-62298-z) [ref]
  - MARIDA/MADOS (Kikaki) and the Rußwurm et al. "marinedebrisdetector" (S2, coastal, global) — [GitHub MarcCoru/marinedebrisdetector](https://github.com/MarcCoru/marinedebrisdetector) [ref]
  - Mifdal et al. 2021 (learned spatial features for floating objects on S2) [ref, URL not verified]
  - Survey of RS marine-debris methods and challenges — [arXiv 2210.06090](https://arxiv.org/pdf/2210.06090) [verified exists]
- **Oil spills (SAR):**
  - SAM-OIL 69.52 mIoU on M4D [verified]
  - OilSAM2 (2026) uses SAM2's memory over unordered SAR scenes and claims SOTA on two public datasets — [arXiv 2603.10231](https://arxiv.org/html/2603.10231v1) [verified via snippet]
  - Domain-adapted SAM with PEFT reaches F1 0.86 — [MDPI 18(12):1948](https://www.mdpi.com/2072-4292/18/12/1948) [verified via snippet]
  - "Look-alike" discrimination remains the weak class (MambaMPD look-alike IoU 43.60 despite best mIoU) — [arXiv 2609.15676](https://arxiv.org/pdf/2609.15676) [verified]
- **Sargassum:** MADOS includes Dense/Sparse Sargassum classes — [MADOS project](https://marine-pollution.github.io) [verified]. Smartphone camera Sargassum monitoring — [JMSE 8(1):23](https://mdpi.com/2077-1312/8/1/23) [verified via snippet].
- **Turbid plumes / wastewater:** MADOS includes turbid-water and related sea-surface classes — [MambaMPD dataset description](https://arxiv.org/pdf/2609.15676) [verified]

### Inferences
- In Tunisia the high-impact targets are:
  - shoreline retreat rates per beach (CoastSat + DSAS-style transects)
  - beached Posidonia banquette area per season (drone/phone + SAM 3 "seaweed" prompts, or a DINOv3 decoder)
  - floating litter and oil in the Gulf of Gabès and shipping lanes (S2 + TerraMind-on-MADOS; S1 + SAM-adapted oil models)
  - phosphogypsum/industrial plumes at Gabès as a "turbid plume" class
- Illegal coastal construction can be detected as change in built-up class inside the public maritime domain strip, using AlphaEarth annual embeddings (2017–2024) or S2 FM features. This is untested in the literature found here.

### Gaps
- No peer-reviewed SAM 3 application to beached-algae/Posidonia or to CoastSnap shorelines was found.
- No FM-based illegal-construction detector for coasts was found.
- Quantitative SDS accuracy (RMSE in m) for CoastSat/CoastSeg was not retrieved this session.

---

## Q4. Novel ideas worth pitching

### Takeaway
The strongest hackathon story is a **tiered system**. Sentinel-2/1 FM segmentation gives free, wide-area weekly screening for debris, oil and shoreline. Hotspots then trigger drone or citizen-phone captures, which are segmented with SAM 2/3. Results feed a coast "digital twin" dashboard of shoreline position, banquette area and litter alerts. Each component has a literature precedent; the integration and the Tunisian focus are the novelty.

### Cited Findings
- **CoastSnap-style crowd photos + prompted segmentation** is feasible if images are first registered to a common view — [Massey CoastSnap cliff study (search result)](https://rda.sliit.lk/bitstreams/f7d99770-027d-4c46-9681-a7da7b0b5cbf/download)
- **Text-prompted segmentation ("segment all plastic"):**
  - SAM 3 concept prompts work training-free on RS (SegEarth-OV3) — [arXiv 2512.08730](https://arxiv.org/html/2512.08730v1)
  - Wording sensitivity needs prompt ensembles/selection (ROSE-SAM3) — [arXiv 2611.28112](https://arxiv.org/pdf/2611.28112)
  - Text prompts can hurt localisation on overhead imagery — [arXiv 2607.09583](https://arxiv.org/abs/2607.09583)
- **VLM-as-prompter** (Qwen-VL-Max points → SAM) was the best zero-shot shoreline pipeline (IoU 0.796) — [MDPI rs18183228](https://www.mdpi.com/2072-4292/18/18/3228)
- **Change detection with embeddings:**
  - AlphaEarth annual 10 m embeddings 2017–2024 in GEE support training-free featurisation — [arXiv 2507.22291](https://arxiv.org/html/2507.22291v2)
  - SegEarth-OV3 v2 also covers 3 change-detection datasets — [arXiv 2512.08730v2](https://arxiv.org/html/2512.08730v2)
- **Temporal consistency:** SAM2 memory for video/timestacks — [Coastal Eng. J. 2026](https://www.tandfonline.com/doi/full/10.1080/21664250.2026.2732511); OilSAM2 for SAR sequences — [arXiv 2603.10231](https://arxiv.org/html/2603.10231v1)

### Inferences
- **Demo-able idea in 48 h:**
  1. A Streamlit/Gradio app takes a beach photo (or drone frame).
  2. SAM 3 with prompts ["sand", "sea water", "seaweed", "plastic litter"], plus a DINOv3-linear fallback, produces masks.
  3. The app computes the waterline and banquette area.
  4. A side panel shows the S2 MADOS-trained TerraMind map of the same coast plus a CoastSat shoreline time series.
- **Embedding change map:** cosine distance between AlphaEarth 2018 and 2024 embeddings along the Tunisian coastal strip, flagging new construction or erosion hotspots (cheap: runs in GEE, no GPU).
- **Ensemble FDI + FM:** use FDI as a physics prior or extra input channel to the FM decoder to reduce false positives. This is plausible but untested here.

### Gaps
- No published evaluation of end-to-end satellite→drone tiered coastal monitoring was found.
- No published "digital twin of the coast" built on FMs was found.

---

## Q5. Practical: data access, compute, what is feasible in 24–48 h

### Takeaway
All needed data is free:
- Sentinel-2: 10 m, ~5-day revisit
- Sentinel-1: 10 m IW
- Landsat 8/9: 30 m
- AlphaEarth embeddings: in GEE

Access is via Copernicus Data Space, GEE, Planetary Computer or Sentinel Hub. On a 14 GB laptop, do data prep and inference only; do all training on a free Colab/Kaggle T4/P100 with frozen ViT-B encoders and small chips.

### Cited Findings
- Copernicus Data Space Ecosystem: free S1/S2 access (STAC/openEO/S3) — [dataspace.copernicus.eu](https://dataspace.copernicus.eu/) [ref]
- Google Earth Engine: free for non-commercial use; hosts S2 SR, S1 GRD, Landsat and the AlphaEarth Satellite Embedding collection — [GEE catalog](https://developers.google.com/earth-engine/datasets) [ref]
- Microsoft Planetary Computer: free STAC API for S2 L2A, S1 RTC and Landsat — [planetarycomputer.microsoft.com](https://planetarycomputer.microsoft.com/) [ref]
- Sentinel Hub: free trial/EO Browser — [sentinel-hub.com](https://www.sentinel-hub.com/) [ref]
- Sentinel-2: 13 bands at 10/20/60 m, 5-day revisit with two satellites (three since Sentinel-2C) — [ESA Sentinel-2](https://sentiwiki.copernicus.eu/web/s2-mission) [ref]
- Sentinel-1: C-band SAR, 10 m IW GRD; Sentinel-1C launched Dec 2024, restoring ~6-day revisit — [ESA Sentinel-1](https://sentiwiki.copernicus.eu/web/s1-mission) [ref]
- MADOS/M4D models were trained on a single RTX 4070 Ti (12 GB class consumer GPU), which implies T4-class feasibility for these dataset sizes — [arXiv 2609.15676](https://arxiv.org/pdf/2609.15676) [verified]
- Fine-tuning toolkits:
  - TerraTorch (IBM) for Prithvi/TerraMind — [GitHub IBM/terratorch](https://github.com/IBM/terratorch) [ref]
  - PANGAEA-bench (MADOS config included) — [arXiv 2412.04204](https://arxiv.org/pdf/2412.04204) [ref]
  - samgeo for SAM on GeoTIFFs — [GitHub](https://github.com/opengeos/segment-geospatial) [ref]
  - CoastSeg/CoastSat for SDS — [CoastSeg](https://satelliteshorelines.github.io/CoastSeg/models) [verified]

### Inferences
- **Feasible 48 h plan:**
  - **h0–6:** download MADOS (Zenodo) on Colab/Kaggle, clone PANGAEA or TerraTorch, start TerraMind-B frozen + UperNet training. Expect 2–6 T4 hours; this is an estimate.
  - **In parallel, on the laptop (light):** run CoastSat for 2–3 Tunisian beaches over 2017–2026 in GEE, then compute transect erosion rates.
  - **h6–24:** run SAM 2.1-small / SAM 3 on drone or phone photos in Colab, and build the photo-segmentation app.
  - **h24–40:** run inference on Tunisian S2 tiles and draw the AlphaEarth change map in GEE.
  - **h40–48:** build the dashboard and pitch.
- **RAM rule:** keep the laptop to GEE/geemap and lightweight inference. Avoid loading full S2 SAFE scenes (~1 GB each) into RAM; use STAC windowed reads (rasterio/odc-stac) on 256 px chips.
- Model sizes that fit a free T4 (16 GB):
  - fits: SAM ViT-B / SAM2-S, TerraMind-B, DOFA-B, Prithvi-300M frozen
  - feasible with mixed precision and small batches: SAM 3 (~0.85B params) inference
  - not practical: DINOv3-7B and full fine-tuning of Prithvi-600M

  These limits are estimates from parameter counts, not measured here.

### Gaps
- Measured VRAM and time for TerraMind/Prithvi fine-tuning on MADOS on a T4 were not found.
- SAM 3 memory footprint on a T4 was not verified.
- Current free-tier quotas for Colab/Kaggle (Dec 2026) were not checked.
