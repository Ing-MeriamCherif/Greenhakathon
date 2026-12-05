# Unconventional computer-vision ideas for protecting coasts and seas (GREENATHON 1.0 idea scan)

Scope: idea seeds that go beyond "detect litter and show a map", from 2022–2026 research, startups, competitions and Tunisian press, each adapted to the TUN-MED-MAR-UAV-LITTER drone dataset (sandy, rocky and Posidonia scenes) and the three challenges: SmallTrash-Net (small litter detection), Coastal-FoundationSeg (coastal segmentation with a foundation model) and PosidoniaGuard (seagrass protection). Scan date: 3 Dec 2026. About 22 web searches and 1 page fetch. Most evidence comes from search-result summaries. Items marked **[UNVERIFIED]** were not confirmed by opening the primary page, or rest on the researcher's background knowledge.

---

## Q1. Which distinct, original idea seeds exist (15–25), with what each does, evidence, novelty and how to adapt it to Tunisia?

### Takeaway
The strongest unconventional angles combine litter computer vision with a **second Tunisian stake**: Posidonia banquettes that municipalities wrongly remove, loggerhead nesting at Kuriat and Chebba, ghost fishing traps that trap seabird chicks, phosphogypsum at Gabès, or tourism revenue. They also turn detections into **an action, proof or money flow** (cleaning work orders, cleanup certificates, producer attribution, official reports). For several pairings (VLM report writing for beaches, logo attribution on beach litter, deep learning on citizen-cradle photos, Sentinel-2 phosphogypsum plume tracking), the searches found **no published system**. These are open gaps, which makes them good novelty claims.

### Cited Findings (22 idea seeds)

**Seed 1: "Smart Clean": separate Posidonia banquettes from litter and produce cleaning work orders that keep the banquette** (PosidoniaGuard + Coastal-FoundationSeg + SmallTrash-Net)
- What it does: segment the beach into sand, rock, banquette (beach-cast Posidonia) and water. Detect litter *inside and on top of* banquettes. Produce a work order: pick litter by hand here, do NOT bulldoze the banquette there. Estimate banquette area and volume to show the erosion protection it gives.
- Evidence: there is no law protecting P. oceanica in Tunisia, so "the destruction of P. oceanica meadows and the removal of the banquette from the beaches are therefore legal". A Zarzis local initiative shows that leaving banquettes in place is compatible with tourism — [Astier, Port-Cros case study on Zarzis](https://www3.portcros-parcnational.fr/sites/portcros-parcnational.fr/files/34_15-21_posidonie_tunisie_astier.pdf) (via search summary)
- Mechanical removal in Mallorca caused severe erosion of the "cleaned" beach and the foredune after a storm. A Sardinia estimate gives sediment losses of 0.5–1725 m³. Beach cleaning costs EUR 15,000–130,000 per municipality per year plus landfill — [Frontiers Mar. Sci. 2025](https://www.frontiersin.org/articles/10.3389/fmars.2025.1681826/full); [Rotini et al., Water 2020](https://www.mdpi.com/2073-4441/12/11/3238) (attribution of each figure to each paper not verified)
- The POSBEMED guidelines advise avoiding mechanical beach cleaning. The IUCN/POSBEMED booklet includes Tunisian cases (Bahdia beach in Mahdia, Iberostar's hotel in Djerba) — [IUCN POSBEMED booklet](https://iucn.org/sites/default/files/2024-07/posbemed-booklet-examples-from-mediterranean-destinations_compressed.pdf)
- The first 3D UAV-photogrammetry mapping of a giant banquette (Sicily) found a new "Multiple Mega-Ridge" form. Earlier wrack mapping was 2D only — [Tomasello et al., Frontiers Mar. Sci. 2022](https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2022.903138/full)
- Novelty: the searches found no automated segmentation of banquettes that is coupled with litter detection and a cleaning work order.
- Tunisia adaptation: the dataset already contains Posidonia scenes. Use SAM or another foundation-model segmenter prompted with the "banquette" class, plus small-litter detection on top. Output a PDF work order for the municipality or the coastal agency APAL, and a hotel badge ("banquette-friendly beach").

**Seed 2: Turtle-safe cleanup planner (nesting-season mode)**
- What it does: during May–Sept, drone surveys detect crawl tracks and nest marks and flag artificial light sources. Litter detections then become routed cleanup paths with buffers around nests. Heavy machinery is not allowed on flagged zones.
- Evidence: Kuriat is described as Tunisia's main loggerhead site: 11 nests in 1997, about 40–45 per year later — [Yahoo/AFP "Tunisia's sea turtles are beating the odds"](https://sg.news.yahoo.com/tunisias-sea-turtles-beating-odds-071205562.html). One French-language report gives **123 nests in 2025**, which conflicts with the 40–45 figure. **[UNVERIFIED, check]** candidates: [AllAfrica Jun 2026](https://fr.allafrica.com/stories/202606080746.html), [Business News](https://businessnews.com.tn/?p=1402820)
- A newly confirmed nesting site at Ghedhabna beach averages 39.33 nests per year, the second most important in Tunisia — [Sustainability 2026, MDPI 18(6):2765](https://www.mdpi.com/2071-1050/18/6/2765) **[UNVERIFIED attribution]**; [AllAfrica Mar 2026, new nesting site confirmed](https://fr.allafrica.com/stories/202603290049.html)
- At Essir beach (Chebba), 100% of hatchlings were disoriented by light sources — [Open Veterinary Journal, Oct 2025 (Jribi)](https://doaj.org/article/2a997758048a421e996085aec4eae466)
- Drones detected 20% more turtles or tracks than ground patrols — Sellés-Ríos et al. 2022 (seen in a search summary, primary URL not captured) **[UNVERIFIED URL]**. A CNN for turtles in drone imagery cut manual review from 2,971,554 to 44,822 windows — [Gray et al. 2019, Duke](https://scholars.duke.edu/publication/1364453). A University of Malta work uses AI to recognise turtle tracks in beach photos — [UM OAR PDF](https://www.um.edu.mt/library/oar/bitstream/123456789/145381/1/2618SCIGSC551205088294_1.PDF)
- Novelty: no system was found that couples track and nest detection with litter cleanup planning.
- Tunisia adaptation: partner pitch to the NGO Notre Grand Bleu (Monastir), INSTM and Imed Jribi's team. The dataset probably has no track labels, so use a zero-shot detector (Grounding DINO/OWL) with a few hand-labelled tracks as a demo layer.

**Seed 3: Ghost-trap and seabird entanglement hotspot detector**
- What it does: detect abandoned fishing gear (plastic "nasses", nets, ropes) as a separate class on drone imagery. Score entanglement risk near bird colonies and nests. Send gear-retrieval tasks to fishers or NGOs.
- Evidence: on 5 May 2026 the association Notre Grand Bleu found yellow-legged gull chicks trapped in stranded plastic fish traps ("engins de pêche fantômes") on the Kuriat beaches — [AllAfrica/La Presse, May 2026](https://fr.allafrica.com/stories/202605060271.html) (fetched)
- The Gulf of Gabès faces a growing threat from lost or abandoned gear, with limited research or policy on it in Tunisia — [Sustainability 2024, 16(7):2632](https://doi.org/10.3390/su16072632). Plastic traps are replacing palm-leaf traps on Kerkennah, and about 700 t per year of plastic waste reaches sebkhas and beaches there — [Heinrich Böll Stiftung, "Tunisian Islands are suffocating with plastic"](https://ps.boell.org/en/node/1135)
- The state of the art is mostly sonar: GhostNetZero.ai (DeepLabV3/ResNet50) reaches about 94% on side-scan sonar — [Microsoft GhostNetZero](https://unlocked.microsoft.com/ghostnetzeroai/). Drone pilots exist in northern Australia — [CSIRO alumni story](https://alumni.csiro.au/?p=8426); [NVIDIA blog](https://developer.nvidia.com/blog/ai-helps-locate-dangerous-fishing-nets-lost-at-sea)
- Novelty: the searches found no peer-reviewed 2024 paper on drone deep learning for ghost gear on beaches (see the survey [arXiv 2403.18067](https://arxiv.org/pdf/2403.18067v1)). A gear-specific class plus wildlife-risk scoring is open ground.

**Seed 4: Litter-to-producer attribution (logo and brand audit) for extended producer responsibility**
- What it does: drone detection gives the location and count. A phone close-up (or high-resolution drone crops) plus logo/OCR recognition ranks the brands found on Tunisian beaches. The output is a "brand audit" for extended producer responsibility (EPR) talks and media.
- Evidence: UC Berkeley's "Litter Log" project trained YOLO logo detection on OpenLogo/Logo3kdet and a YOLOv8 brand classifier on OpenLitterMap photos. Problems included class imbalance and Starbucks logos confused with cup lids — [Berkeley iSchool Litter Log](https://www.ischool.berkeley.edu/projects/2024/litter-log); [presentation PDF](https://ischool.berkeley.edu/sites/default/files/sproject_attachments/litterlog-presentation.pdf). IBM's PlasticNet listed logo attribution as future work — [PlasticNet mirror](https://gitee.com/mirrors_ibm/PlasticNet)
- Manual brand audits are well established: Break Free From Plastic ran 236 cleanups in 42 countries and catalogued more than 187,000 items — [National Geographic](https://www.nationalgeographic.com/environment/article/greenpeace-beach-cleanup-report-highlights-ocean-plastic-problem); [SAS Brand Audit 2019](https://www.sas.org.uk/resource/brand-audit-report-2019/)
- Novelty: the searches found no published deep-learning logo attribution applied to beach plastic.
- Caveat: brand logos are unlikely to be readable at typical drone altitude, so a phone step is needed.

**Seed 5: Anchor watch over Posidonia meadows** (PosidoniaGuard)
- What it does: detect boats in drone, fixed-camera or high-resolution satellite images, overlay a Posidonia meadow mask, and raise "likely anchoring on seagrass" alerts. Recommend eco-mooring buoy sites.
- Evidence: AIS and low-resolution satellites are poorly suited to detect small-boat anchoring. High-resolution imagery works but is costly. An automated multi-source tool was tested in Corsica — [Bockel et al. 2024, Ifremer Archimer](https://archimer.ifremer.fr/doc/00916/102771/114203.pdf)
- In Cyprus, Periopsis AI logged 2,060 vessels entering marine protected areas in summers 2024–25 and warned that this "does not confirm that vessels were anchored" — [Cyprus Mail, Oct 2026](https://cyprus-mail.com/2026/10/06/more-than-2000-vessels-detected-across-cyprus-marine-protected-areas)
- Deep-learning Posidonia mapping from satellite (POSEIDON, Polito) reached OA 0.882 and Kappa 0.843 — [Polito thesis](https://webthesis.biblio.polito.it/37126/1/tesi.pdf). About 30% of 0 to −80 m habitats show anchoring pressure, with Posidonia the most affected (Deter 2017, via [HAL Montpellier](https://hal.umontpellier.fr/hal-02390724v1/document))
- Tunisia adaptation: Monastir, Hammamet and Djerba marinas, plus the Kuriat marine protected area.

**Seed 6: Phone-cradle "CoastSnap for litter + shoreline"** (citizen fixed-view stations)
- What it does: a fixed phone cradle at the beach; visitors snap a photo and upload it. The repeat views give litter-density time series, shoreline and erosion change, and banquette presence over time.
- Evidence: CoastSnap turns beachgoer phone photos from cradles into shoreline data nearly as accurate as professional monitoring. It has more than 2,500 images from about 1,000 participants in NSW and has spread to Massachusetts and the Bahamas — [UNSW news](https://www.unsw.edu.au/news/2019/05/revolutionising-coastal-monitoring--one-social-media-photo-at-a-); [WGBH 2025](https://www.wgbh.org/news/local/2025-09-05/coastsnap-turns-beachgoers-into-citizen-scientists-to-track-shoreline-changes). The USGS proposes machine learning on crowd-sourced photos — [USGS](https://usgs.gov/centers/pcmsc/news/crowd-sourcing-coastal-change-data-along-cliffs-bluffs). An Argus camera ResNet18 pipeline is in [ISPRS 2026](https://isprs-archives.copernicus.org/articles/XLIX-B2-2026/763/2026/isprs-archives-XLIX-B2-2026-763-2026.pdf)
- Novelty: the searches found no deep-learning litter analysis on CoastSnap-type photos.
- Business hook: erosion time series could feed parametric insurance or municipal planning. **[UNVERIFIED: no insurer source found]**

**Seed 7: Phone microscope or sieve photo microplastic and pellet counter**
- What it does: a citizen sieves sand, photographs the tray (or uses a $10 phone microscope), and a model counts and classifies fragments, pellets and lines.
- Evidence: a U-Net + VGG16 pipeline classified 1–5 mm beach microplastics from phone or camera photos (≥16 MP) with 98.11% accuracy, Tenerife — [Lorenzo-Navarro et al., ULPGC](https://accedacris.ulpgc.es/handle/10553/75110). A 2024 workflow co-authored with The Ocean Cleanup accepts phone-quality images for citizen beach sampling — [Frontiers Env. Sci. 2024](https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2024.1386292/full). A $10 phone microscope + YOLOv5 reached 98% on microplastics from salt, tea bags and other consumer products — [RSC Advances 2025](https://pubs.rsc.org/en/content/articlehtml/2025/ra/d4ra07991d)
- Tunisia adaptation: this is a separate track from the drone dataset. It makes a good "second sensor" demo for school kits and Blue Flag education.

**Seed 8: Tar ball and oil-residue patrol on beaches**
- What it does: add a "tar/oil" class to the beach segmenter to flag contamination after storms or ship incidents near the Sfax/Gabès shipping lanes.
- Evidence: a 2022 CNN flags small oil patches in cheap-drone beach imagery with georeferenced output — [VISAPP 2022](https://www.scitepress.org/Papers/2022/108026/108026.pdf). A public drone dataset of 1,268 port images gives a U-Net F1 of 0.71 for oil — [PubMed 39477957](https://pubmed.ncbi.nlm.nih.gov/39477957/). Beach oil-spill segmentation with DeepLabV3+ is in [Remote Sensing 17:3892](https://mdpi-res.com/d_attachment/remotesensing/remotesensing-17-03892/article_deploy/remotesensing-17-03892.pdf) **[UNVERIFIED match to that paper]**
- Gap: the searches found nothing specific to tar balls.

**Seed 9: Jellyfish stranding and bloom early warning from drone and phone**
- What it does: detect stranded or near-shore jellyfish in drone or phone images, then push alerts to bathers and lifeguards.
- Evidence: the Medjelly app (ICM-CSIC) covers Spain, Malta and **Tunisia**, with expert-validated citizen reports. It does not use camera deep learning — [FAO AGRIS Medjelly](https://agris.fao.org/search/en/records/679ba43e969e37f4376ed8c2). JellyNet reaches 97.5% on UAV bloom imagery (UK/Canada), and Jellytoring reaches 95.2% on underwater video (Balearics) — [SINTEF/DOAJ IJAEOG 2021](https://doaj.org/article/212fb0b9581f4745a8cd82e2cdd2bb53); [MBA Jellytoring](https://mymba.mba.ac.uk/resource/jellytoring-a-global-tool-in-the-making.html). Spot the Jellyfish (Malta) plans AI ID — [UM THINK PDF](https://um.edu.mt/library/oar/bitstream/123456789/123058/1/THINK35A11.pdf)
- Novelty: the searches found no Mediterranean system that combines CV detection with a citizen app.

**Seed 10: Invasive blue crab ID and market app (Portunus segnis vs Callinectes sapidus)**
- What it does: a fisher or market photo is classified to species, sex and size. Reports feed invasion maps and connect catch to buyers (turning the pest into revenue).
- Evidence: P. segnis first appeared in the Gulf of Gabès in 2014. Morphology confuses it with P. pelagicus, which COI barcoding resolves — [MDPI Fishes 9(12):485, 2024](https://www.mdpi.com/2410-3888/9/12/485/html). Key distinguishing traits from C. sapidus: lateral tooth, colour, 4 frontal teeth — [IUCN MedMIS](https://iucn-medmis.org/en/node/628). The searches found no Tunisia-specific ID app.
- Caveat: off-topic for the drone dataset. It fits only as a side module.

**Seed 11: Sewage outfall and plume sentinel**
- What it does: drone or phone images detect outfall pipes and discoloured plumes along the coast, linked to litter hotspots (sanitary items, cotton buds) and bathing-water warnings.
- Evidence: a Scientific Data 2024 dataset has 10,481 UAV and handheld images of sewage outfalls, validated with YOLOv10 — [DOAJ, Scientific Data Jul 2024](https://doaj.org/article/6ac6c13a8f004ca4b4d826209c4d8e46). "Eyes on the Water" (UK) trained AI on citizen photos and found sewer misconnections that were then fixed — [WRc](https://www.wrcgroup.com/headlines/corporate/thousands-of-citizen-photos-train-ai-to-monitor-river-pollution/)

**Seed 12: Gabès phosphogypsum plume watcher**
- What it does: Sentinel-2 plus drone/phone imagery segment the phosphogypsum discolouration and track its extent over time as public evidence for the ongoing debate.
- Evidence: contamination covers about 3 km offshore of Chatt Essalem and Ghannouch, and an expert says the sea could recover in about a year if discharge stopped — [AllAfrica Oct 2025](https://fr.allafrica.com/stories/202510230107.html). Mongabay/ARIJ used Sentinel-5 for air pollution — [Mongabay Jul 2026](https://news.mongabay.com/2026/07/a-tunisian-phosphate-plant-that-sickens-children-so-us-europe-can-get-fertilizer/). An older estimate puts the affected area at about 60 km² — [OSD 2011 supplement](https://os.copernicus.org/preprints/7/C804/2011/osd-7-C804-2011-supplement.pdf). Impact study — [PLoS ONE 2018 / PMC5957445](https://pmc.ncbi.nlm.nih.gov/articles/PMC5957445)
- Gap: no Sentinel-2 phosphogypsum plume study was found. This is a novelty claim, but politically sensitive.

**Seed 13: Label-free bootstrapping (Grounding DINO + CLIP) for Tunisian small litter**
- What it does: zero-shot detection plus CLIP classification pseudo-labels unlabelled Tunisian drone frames. A human-in-the-loop pass corrects them, and this feeds SmallTrash-Net training.
- Evidence: [arXiv 2405.14815, "Designing a sustainable marine debris clean-up framework without human labels"](https://arxiv.org/abs/2405.14815v2). A VLM-based river floating-litter method needs no labelled images — [EGU26-8285](https://meetingorganizer.copernicus.org/EGU26/EGU26-8285.html). RT-DETR on beach litter reaches mAP@50 0.816 — [arXiv 2508.13101](https://arxiv.org/abs/2508.13101v1)

**Seed 14: "Talk to your beach": a VLM agent that writes the official report**
- What it does: drone survey, then detections, then an LLM/VLM agent writes a structured report (counts per category, density per 100 m, trend, recommended actions) in the format of UNEP/MAP IMAP Common Indicator 23 or the EU MSFD/OSPAR protocols, in Arabic, French and English. The user can ask follow-up questions.
- Evidence: an arXiv Jan 2026 framework pairs LLMs with lightweight VLMs for UAV-USV port inspection, with regulatory compliance checks and structured report generation — [arXiv 2601.13096](https://arxiv.org/html/2601.13096)
- The searches found no beach-litter VLM report generator, so this is an open gap.
- **[UNVERIFIED]** that Tunisia reports beach litter under the Barcelona Convention IMAP (Common Indicator 23). Not checked in this scan.

**Seed 15: Synthetic small-litter augmentation (SAM-masked copy-paste plus diffusion inpainting)**
- What it does: cut litter instances with SAM and paste them into Tunisian sand, rock and Posidonia backgrounds with scale matched to flight altitude. Optionally use diffusion for realism. This targets rare classes and tiny objects.
- Evidence: UAVGen (diffusion, focal small-object regions, label refinement) — [arXiv 2604.02966](https://arxiv.org/html/2604.02966v1). Copy-paste improves small-object UAV mAP but is hard for nano models — [alphaXiv 2604.19999](https://www.alphaxiv.org/abs/2604.19999.md). Copy-paste with SAM-extracted instances was the best synthetic configuration for plastic waste detection — [SBC ENIAC](https://sol.sbc.org.br/index.php/eniac/article/download/47086/46843/). Stable Diffusion instances on aerial backgrounds, with mask-mismatch issues — [arXiv 2311.12345](https://arxiv.org/pdf/2311.12345)
- Note: this is a technique more than a product, but it raises the SmallTrash-Net score directly.

**Seed 16: Beach Cleanliness Index → tourism booking badge**
- What it does: drone or phone CV produces a daily cleanliness score per beach. Hotels and booking sites show the badge, and the municipality is ranked publicly.
- Evidence: a 2025 Mediterranean Beach Cleanliness Index combines ML plastic detection with user feedback in real time and was tested at high-tourism sites — [Applied Sciences 15(17):9564](https://mdpi.com/2076-3417/15/17/9564). An Indian study used AI detection to compute the Clean Coast Index and found most beaches "dirty" or "extremely dirty" — [Frontiers Mar. Sci. 2025](https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2025.1604055/full). The JRC tracks Blue Flags as a tourism-quality indicator — [JRC dataset](https://data.jrc.ec.europa.eu/dataset/336eb078-91f6-4c0c-b536-88355df6c0fd)
- Gap: no system was found that links CV scores to Blue Flag status or booking platforms.

**Seed 17: "Proof-of-Clean": drone before/after verified cleanup certificates (CSR and plastic credits)**
- What it does: a sponsor funds a cleanup. A drone pass before and after, with litter detection, gives a verifiable delta (items and estimated kg removed, per m²). This produces a tamper-evident certificate for CSR reports or plastic-credit audits.
- Evidence: CleanHub collectors log waste by QR code plus photo. AI estimates bag volume and density, six automated flagging rules run on each event (for example, "is the scale visible"), and every kg has an AI-verified audit trail — [CleanHub auto-flagging blog](https://blog.cleanhub.com/auto-flagging); [CleanHub plastic credits](https://eddy.cleanhub.com/plastic-credits). Plastic Bank uses AI-assisted transaction auditing — [Plastic Bank methodology](https://plasticbank.com/plastic-credit-methodology). A WEF expert: "You can't have the same company issuing the credit as audits it" — [WEF story](https://www.weforum.org/stories/nature-and-biodiversity/waste-pickers-tackle-plastic-pollution-globally/)
- Novelty: existing verification uses photos of collected bags. Verifying the *beach itself* by drone change detection was not found.

**Seed 18: Litter back-tracking ("where did it come from?")**
- What it does: combine detections with Lagrangian particle back-tracking from Copernicus currents and winds to estimate whether litter is local (beachgoers) or arrived from the sea (shipping, other countries, the Gabès/Sfax fisheries). This targets interventions.
- Evidence: the Blue-Cloud Hackathon 2025 winners ("The Particle Trackers") built a plastic-pollution data tool on an open particle-simulation framework and won a €25,000 prize — [PML news](https://pml.ac.uk/news/pml-team-celebrates-win-at-blue-cloud-hackathon-2025/); [Utrecht mailing](https://mailings.uu.nl/i/hbZCdtSg4MUKCs-C9hIEXWDHGgqtJ3Bp); [TheFishSite](https://thefishsite.com/articles/blue-cloud-hackathon-winners-help-tackle-ocean-plastic)
- Feasibility: an OceanParcels/Copernicus Marine API back-trajectory demo is possible in a few hours. **[UNVERIFIED: time estimate]**

**Seed 19: Rip-current plus litter beach-safety layer**
- What it does: the same coastal segmentation model also flags rip currents for lifeguards. This gives a "safety + cleanliness" dashboard for municipal beaches.
- Evidence: AIM 2025 Rip Current Segmentation (RipSeg) Challenge, with top team "RipEye" at score 0.68 per a table fragment — [arXiv 2508.13401](https://arxiv.org/pdf/2508.13401v1) **[UNVERIFIED: ranking and paper identity]**

**Seed 20: Fisher photo logging as a sensor network (SmartCatch model)**
- What it does: fishers photograph their catch and any lost or retrieved gear. CV logs species and gear, so the fishers act as distributed ghost-gear and invasive-species sensors.
- Evidence: WorldFish's SmartCatch, a phone-photo catch logging tool for low-connectivity coasts, won the AI for Good 2025 "AI for Planet" prize — [WorldFish](https://worldfishcenter.org/node/14888); [EurekAlert](https://www.eurekalert.org/news-releases/1091217). Its exact CV role is unclear.

**Seed 21: Drone-mapped debris for marine reserves (student app winner pattern)**
- Evidence: the Iwa App (Hawaii 2025 Congressional App Challenge winner) pairs mapping with drone imagery for marine debris at Papahānaumokuākea — [Congressional App Challenge](https://www.congressionalappchallenge.us/?p=11587). This is a "map" idea, included only as a baseline for what juries have already seen.

**Seed 22: Value-chain digital platforms (Africa hackathon winner pattern)**
- Evidence: IslandPlas "Uber Plastic", a digital system creating value along the PET recycling chain, won first place at Ocean Hackathon Africa (Cape Town, 2025) — [IUCN story](https://iucn.org/story/202511/islandplas-innovation-advances-global-ocean-hackathon-stage). Copernicus Ocean Hackathon 2025 (Reykjavik) was won by "Kelpture" (content not described) — [EU-Space final report](https://eu-space.europa.eu/sites/default/files/images/migrated/fpcup_res_copernicus_ocean_hackathon_-_final_report.pdf)
- Lesson: recent winners pair the technology with **an economic loop** (who pays, who earns), not detection accuracy alone.

### Inferences
- Pure "litter detection + heatmap" is already done (Iwa App, Litter Log, CCI papers). The differentiators are (a) **ecological constraints on cleanup** (banquettes, nests, bird colonies), (b) **verification and money flows** (Proof-of-Clean, credits, tourism badges, producer attribution), and (c) **automated official reporting**.
- Seed 1 is the one that most naturally uses all three hackathon challenges at once, using the dataset's own Posidonia scenes.
- Tunisia lacks legal protection for banquettes (Zarzis study), so a tool that documents banquette value and erosion risk is policy-relevant and fundable (POSBEMED/IUCN, hotels already doing it in Djerba).
- Kuriat now sits on two documented threats (nesting turtles, gull chicks in ghost traps in May 2026), which gives a strong, recent and local narrative hook for a demo.

### Gaps
- Searches did not confirm the exact composition and labels of TUN-MED-MAR-UAV-LITTER (for example, whether it includes fishing gear, tar or banquette classes). Check the dataset card.
- Kuriat nest count conflicts: about 40–45 per year (AFP/Jribi) vs 123 in 2025 (one French-language report, not opened).
- No source found on Tunisian insurers or parametric erosion insurance using imagery. The insurance angle is speculative.
- No verified source on Tunisia's IMAP CI23 beach-litter reporting format or on Tunisia's EPR system (ECO-Lef) for producer attribution. Not checked.
- XPRIZE, Ocean Exchange, NASA Space Apps 2025 ocean winners and IEEE Tunisia hackathon winners were not reached within the search budget.
- Sellés-Ríos 2022 thermal-drone paper: claim seen in a summary, primary URL not captured.

---

## Q2. Top 5 seeds ranked by novelty × feasibility in 23 h × business potential in Tunisia

### Takeaway
1) Smart Clean (banquette-aware cleanup), 2) Proof-of-Clean + cleanliness badge, 3) Turtle- and bird-safe cleanup mode for Kuriat/Chebba, 4) VLM report agent, 5) Ghost-trap detector with entanglement risk. The best pitch probably merges #1 + #2 as the core, with #3 and #4 as demo layers.

### Cited Findings (scores 1–5; product = rank basis)

| Rank | Seed | Novelty | 23 h feasibility | Tunisia business | Product | Reasoning |
|---|---|---|---|---|---|---|
| 1 | **Smart Clean**: banquette vs litter segmentation → do-not-bulldoze work orders | 5 | 4 | 5 | 100 | Uses dataset Posidonia scenes plus all 3 challenges. Legal gap in Tunisia ([Zarzis](https://www3.portcros-parcnational.fr/sites/portcros-parcnational.fr/files/34_15-21_posidonie_tunisie_astier.pdf)). Cleaning costs EUR 15k–130k per municipality per year ([Frontiers 2025](https://www.frontiersin.org/articles/10.3389/fmars.2025.1681826/full)). Hotel precedent in Djerba ([POSBEMED](https://iucn.org/sites/default/files/2024-07/posbemed-booklet-examples-from-mediterranean-destinations_compressed.pdf)). No automated equivalent was found. |
| 2 | **Proof-of-Clean + Beach Cleanliness badge** | 4 | 4 | 5 | 80 | Before/after drone delta is simple to build on the detector. Customers: CSR sponsors, hotels, Blue Flag candidates. CleanHub shows the market pays for AI-verified audit trails ([CleanHub](https://blog.cleanhub.com/auto-flagging)). The BCI paper shows the scoring concept ([MDPI 2025](https://mdpi.com/2076-3417/15/17/9564)). |
| 3 | **Turtle- and bird-safe cleanup mode** (Kuriat/Chebba) | 5 | 3 | 3 | 45 | Very strong local story ([Kuriat chicks May 2026](https://fr.allafrica.com/stories/202605060271.html); [Chebba light 100% disorientation](https://doaj.org/article/2a997758048a421e996085aec4eae466)). Track labels are probably absent, so zero-shot or few-shot is needed. Revenue is mainly grants and NGOs. |
| 4 | **VLM report agent ("talk to your beach")** | 4 | 5 | 3 | 60* | Easy in 23 h on top of detections and very visible to juries. No beach equivalent found ([closest: arXiv 2601.13096](https://arxiv.org/html/2601.13096)). Business through ministries and municipalities is slower. *Its product beats #3, but it is ranked below because it differentiates less on its own: every team may add an LLM.* |
| 5 | **Ghost-trap and entanglement detector + gear attribution** | 5 | 2–3 | 3 | 38 | Tunisian evidence is strong ([Gabès ghost gear](https://doi.org/10.3390/su16072632); [Kerkennah traps](https://ps.boell.org/en/node/1135)), but it depends on whether the dataset contains gear instances. Few-shot or copy-paste (Seed 15) could help. |

### Inferences
- Suggested winning bundle: **"PosidoniaGuard Smart Clean"**. Small-litter detector (SmallTrash-Net with SAM copy-paste augmentation, Seed 15) + foundation-model segmentation of sand, rock, banquette and water (Coastal-FoundationSeg) → work order that keeps the banquette (PosidoniaGuard) → before/after Proof-of-Clean certificate → VLM-generated trilingual report. Add the turtle- and bird-safe layer as a "nesting-season mode" slide.
- Revenue story: municipalities and APAL (cleaning cost savings, avoided erosion), hotels (badge, CSR), sponsors (verified cleanups), NGOs (Notre Grand Bleu, WWF North Africa) for the biodiversity layers.
- Feasibility in 23 h is high when the build reuses pretrained models (YOLO/RT-DETR fine-tune, SAM/SAM2 zero-shot masks, an off-the-shelf VLM API) and the scope stays on the provided dataset.

### Gaps
- Feasibility scores assume the dataset has Posidonia and banquette scenes with enough resolution for small litter. This needs checking against the actual dataset.
- Business scoring is judgement, not market data. No Tunisian willingness-to-pay figures were found.
