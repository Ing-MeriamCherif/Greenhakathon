# PosidoniaGuard: CV/Remote Sensing for Monitoring and Protecting Posidonia oceanica, plus Blue Carbon

Research date: 2 December 2026. About 16 search/fetch calls. Most figures were checked against search-result abstracts or snippets; only the Andromède (PosBacia) page was fetched in full. The Nature/Sci Rep 2024 full text was paywalled and redirected, so its numbers come from the abstract snippet.

## Q1. Satellite and aerial mapping of Posidonia/seagrass (Sentinel-2, PlanetScope, SkySat/WorldView, GEE)

### Takeaway
Free Sentinel-2 imagery processed in Google Earth Engine maps Posidonia reliably to about 15–25 m depth in clear water. Accuracy is usually 65–92%, and it is best above about 15 m. Deep learning (CNN/U-Net/DeepLabv3) now matches or beats classic Random Forest/SVM pipelines. The most promising recent design trains a Sentinel-2 CNN on labels taken from VHR imagery (SkySat). Water-column correction and depth limits are still the main constraints.

### Cited Findings
- Traganos & Reinartz (2017, Marine Pollution Bulletin) mapped P. oceanica and Cymodocea nodosa with Sentinel-2 at >90% accuracy down to 16.5 m in very clear water, after atmospheric and water-column correction. The water-column correction used an analytical inverse model for optically shallow water (Maritorena et al.) plus site-specific satellite-derived bathymetry. — [Traganos & Reinartz 2017 PDF (DLR)](https://elib.dlr.de/113978/1/Traganos_MPB_2017_Seegras_pp.pdf); [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0025326X17305726)
- Traganos et al. (2018, Remote Sensing 10:1227) built a scalable seagrass-mapping workflow in Google Earth Engine on the free Sentinel-2 archive (Aegean and Ionian Seas). It composites one month of imagery from the season of peak seagrass growth and best water-column stratification, and reached 72% overall accuracy against independent field data. — [Remote Sensing 2018](https://doi.org/10.3390/rs10081227); [DLR PDF](https://elib.dlr.de/121352/1/Traganos_Seagras_GEE_remotesensing-10-01227.pdf)
- A follow-up paper, "Mediterranean-wide seagrass mapping using Sentinel-2 on Google Earth Engine" (Traganos et al.), scales the approach to the whole basin. — [ResearchGate](https://www.researchgate.net/publication/329715299_Mediterranean-wide_seagrass_mapping_using_Sentinel-2_on_Google_Earth_Engine); the methods are also summarized in Traganos' DLR thesis — [thesis PDF](https://elib.dlr.de/137795/1/thesis_traganos.pdf)
- Scientific Reports (2024), "AI-driven remote sensing enhances Mediterranean seagrass monitoring and conservation to combat climate change and anthropogenic impacts": a deep neural network pipeline on Sentinel-2 mapped P. oceanica at 74–92% overall accuracy, 72–91% user's accuracy and 81–92% producer's accuracy, best at 0–25 m depth. One final output was lower, at 64%. — [Nature Sci Rep](https://www.nature.com/articles/s41598-024-59091-7); [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11006664/)
- bioRxiv preprint (2024), "Mapping the distribution of seagrass meadows from space with deep convolutional neural networks" (Balearic Islands): CNN segmentation of the P. oceanica class reached 77.30% mean IoU on test data, against 91.97% on training data, and the authors report it generalized across Balearic regions. — [bioRxiv](https://www.biorxiv.org/content/10.1101/2024.03.21.586047v1.full)
- EGU26-9686 (2026 abstract): a Random Forest on SkySat VHR imagery reached 92.3% OA (κ = 0.89). Its output was used as pseudo-labels to train a Sentinel-2 CNN, which reached 89% OA (κ = 0.81), best shallower than 15 m. This VHR-to-pseudo-label-to-free-imagery pattern fits a hackathon well. — [EGU26-9686](https://meetingorganizer.copernicus.org/EGU26/EGU26-9686.html)
- ISPRS Archives (2026), "Deep Learning-Based Underwater Mapping of Posidonia Oceanica from Satellite Data": U-Net and DeepLabv3 on Sentinel-2, using a single September 2015 scene. — [ISPRS 2026](https://isprs-archives.copernicus.org/articles/XLIX-B4-2026/111/2026/)
- Algerian coast (ScienceDirect 2025, Regional Studies in Marine Science): Sentinel-2 plus field data. The P. oceanica class had the highest user's accuracy, 96.3–100% across experiments. — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2352485525006644)
- Cyprus (MDPI Remote Sensing 17(21):3610, 2025): reports that Mediterranean Sentinel-2 seagrass studies typically reach 65–80% accuracy, and its own results fall in that range. — [MDPI 2025](https://www.mdpi.com/2072-4292/17/21/3610)
- High-resolution optical imagery is also used to study Posidonia "reefs" (barrier reefs). — [ResearchGate](https://www.researchgate.net/publication/353142834_The_use_of_very_high-resolution_images_for_studying_Posidonia_oceanica_reefs)
- The POSEIDON project (multitemporal mapping of Posidonia meadows and banquettes for blue-carbon conservation) combines meadow mapping with banquette monitoring. It flags horizontal/vertical accuracy of underwater photogrammetry 3D models as a hard problem. — [ResearchGate POSEIDON](https://www.researchgate.net/publication/381853708_Multitemporal_Seagrass_Mapping_and_Monitoring_of_Posidonia_Meadows_and_Banquettes_for_Blue_Carbon_Conservation_The_Poseidon_Project)

### Inferences
- A realistic hackathon baseline is a GEE Sentinel-2 median composite (summer, low-turbidity) with a Lyzenga/depth-invariant index or the Traganos-style correction, then RF or U-Net. Expect about 70–90% OA in 0–15 m and poor results below about 20–25 m. Deep meadows (down to about 40 m) need acoustic/side-scan sonar, ROV or diver data.
- The SkySat/PlanetScope-to-Sentinel-2 pseudo-label approach (EGU26) reduces labelling cost. This is a good innovation angle: buy or obtain a few VHR tiles and scale with free imagery.
- Change detection (meadow loss or anchoring scars over time) is the value-add over static maps. Existing maps are mostly snapshots.

### Gaps
- I did not retrieve Allen Coral Atlas seagrass methods. The Atlas covers tropical reefs and their benthic seagrass class; I could not confirm Mediterranean coverage. Global Seagrass Watch was also not verified (no results).
- PlanetScope- or WorldView-specific Posidonia accuracy papers were not found in this pass.
- Author names of the 2024 Sci Rep paper were not verified, because the full text was paywalled.

## Q2. Underwater imagery: datasets, deep learning, CV-measurable health indicators

### Takeaway
There are several strong Posidonia-specific deep-learning segmentation papers, mostly from the University of the Balearic Islands (UIB), with about 95–97% accuracy and mIoU of up to 96%. However, I found no public, downloadable Posidonia-specific labelled dataset. The main public seagrass image sets are Australian (DeepSeagrass, Looking for Seagrass; CC BY-NC-ND). SAM2 and ViT approaches appeared in 2024–2025. Separating live and dead Posidonia ("dead matte") is already shown in a 2025 paper.

### Cited Findings
- Martin-Abadal et al. (2018), "Deep Semantic Segmentation in an AUV for Online Posidonia Oceanica Meadows Identification" (UIB, Palma Bay): an onboard network reached 96.57% precision and 96.81% accuracy, which the authors say is more reliable than manual labelling. — [arXiv 1807.03117](https://arxiv.org/pdf/1807.03117); [UIB](https://srv.uib.es/publication/deep-semantic-segmentation-in-an-auv-for-online-posidonia-oceanica-meadows-identification/)
- Burguera et al. (2020, Ecological Informatics), "Segmentation through patch classification: a neural network approach to detect Posidonia oceanica in underwater images": a CNN reached 97% precision, 95.4% recall and 95.5% accuracy, up to 8.6x faster than other DL methods. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1574954120300030)
- "Towards Multi-Class Segmentation of Seafloor Images with Posidonia Oceanica" (IEEE, 2025): DeepLabv3+ trained on 806 robot-collected images from 5 sites, with classes alive P. oceanica, dead P. oceanica, sand and rock. It reached 96.21% mean IoU on the test set, using transfer learning, augmentation and early stopping. — [IEEE](https://ieeexplore.ieee.org/abstract/document/11104690)
- "Semantic Segmentation for Posidonia Oceanica Coverage Estimation" estimates Posidonia cover % from segmentation. — [ResearchGate](https://www.researchgate.net/publication/350238341_Semantic_Segmentation_for_Posidonia_Oceanica_Coverage_Estimation)
- "A Closer Look at Seagrass Meadows: Semantic Segmentation for Visual Coverage Estimation" (IEEE, 2019) compared segmentation networks; DeepLabv3+ was best, at about 87.8% mIoU. — [IEEE](https://ieeexplore.ieee.org/document/8867064/)
- "Real-time Seafloor Segmentation and Mapping" (2025) builds on Posidonia segmentation for real-time robotic mapping. — [ResearchGate](https://www.researchgate.net/publication/390811368_Real-time_Seafloor_Segmentation_and_Mapping)
- DeepSeagrass (Raine et al., 2020, "Multi-species Seagrass Detection and Classification from Underwater Images", CSIRO Data61/QUT): oblique diver-view images from 9 seagrass beds in Moreton Bay, Australia (Feb 2020). It has 3 seagrass morphotypes plus background, and a 5-class variant splitting substrate and water column. The model reached 92.4% overall accuracy. Data are on the CSIRO portal under CC BY-NC-ND 4.0, and code and pretrained models are on GitHub. — [arXiv 2009.09924](https://arxiv.org/pdf/2009.09924v1.pdf); [DeepSeagrass dataset paper arXiv 2103.05226](https://arxiv.org/pdf/2103.05226); [GitHub csiro-robotics/deepseagrass](https://github.com/csiro-robotics/deepseagrass); [Research Data Australia](https://researchdata.edu.au/deepseagrass/1670799)
- Later studies used DeepSeagrass for multi-species classification: Noman et al. 2021, Ozaeta et al. 2023 and Paul et al. 2023. — [survey arXiv 2411.11287](https://arxiv.org/pdf/2411.11287)
- "Advancing Seagrass semantic segmentation with SAM2 models" fine-tunes SAM2 and SAM2-UNet on the "Looking for Seagrass" dataset across two depth subsets, aimed at real-time drone and underwater-camera monitoring. The venue/date is unclear (JHSS). — [PDF](https://jhss.scholasticahq.com/api/v1/articles/138532-advancing-seagrass-semantic-segmentation-with-sam2-models.pdf)
- SeagrassFinder (arXiv 2412.16147, Dec 2024): Vision Transformers detect eelgrass in underwater video at AUROC >0.95, with a DL image-enhancement pre-step. It separates "spatial coverage" (density) from pixel coverage, and estimates cover from prediction frequency over frame sequences. — [arXiv](https://arxiv.org/pdf/2412.16147)
- DTU (2025, Environmental Modelling & Software): seagrass coverage and depth-limit analysis from (diver/ROV) video. — [DTU Orbit PDF](https://backend.orbit.dtu.dk/ws/files/400510388/1-s2.0-S136481522500177X-main.pdf)
- Survey of label-efficient underwater scene understanding (datasets, self-/semi-supervised techniques), useful for finding datasets. — [arXiv 2411.11287](https://arxiv.org/pdf/2411.11287)
- Non-destructive leaf area to biomass relationships for P. oceanica (MDPI Water 2026) let image-based leaf measurements be converted to biomass. — [MDPI Water 18(12):1419](https://www.mdpi.com/2073-4441/18/12/1419)

### Inferences
- CV can already measure cover % and live vs dead matte. Shoot density, leaf length and epiphyte load are measured manually in standard Posidonia monitoring protocols. Leaf length is plausible with close-range or stereo imaging plus the leaf area-to-biomass relationships above, but I found no deployed CV tool for shoot density or epiphytes. That is an open niche.
- For a hackathon: fine-tune SAM2 or DeepLabv3+ on a small hand-labelled Posidonia set (alive/dead matte/sand/rock, as in the IEEE 2025 classes). Pre-train on DeepSeagrass and Looking for Seagrass, but check that the NC-ND licence allows your use.

### Gaps
- I did not find a public "Posidonia oceanica underwater dataset" download. The UIB datasets may be available from the authors on request.
- ECOSEA and CATAMI (the Australian benthic annotation scheme) were not verified in this pass.
- I found no paper doing CV-based shoot counting, epiphyte quantification or necrosis-mark detection for Posidonia.

## Q3. Boat anchoring threat: AIS, satellite boat detection, apps, enforcement, trawling

### Takeaway
Anchoring is the main manageable pressure, and the French Donia ecosystem (Andromède Océanologie) is the reference tool: a free app showing seagrass maps, plus a paid "DONIA Manager" back office that fuses AIS. Peer-reviewed work shows AIS misses about 95% of boats under 24 m, and that low-resolution satellites cannot see small boats. VHR optical imagery works but is costly. That gap is the CV opportunity: cheaper detection of small anchored boats over mapped meadows.

### Cited Findings
- Marine Pollution Bulletin 195 (2023) 115511, "Anchoring pressure and the effectiveness of new management measures quantified using AIS data and a mobile application" (French Med, Ifremer/Andromède et al.):
  - Only about 5% of boats under 24 m carry AIS, so Donia user tracks fill the gap.
  - AIS and low-resolution satellite imagery are poorly suited to detecting small-boat anchoring.
  - Between 2019 and 2022, the surface anchored within Posidonia fell 72% for large boats (≥24 m, under the new prefectoral rules) but rose 67% for small boats.
  - [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0025326X23009451); [Archimer PDF](https://archimer.ifremer.fr/doc/00853/96521/105319.pdf); [Medtrix PDF](https://medtrix.fr/wp-content/uploads/2023/09/Anchoring-pressure-and-the-effectiveness-of-new-management-measures-quantified-using-AIS-data-and-a-mobile-application.pdf)
- Ocean & Coastal Management (2024), "Quantifying the impact of small boats on Posidonia seagrass meadows: methods and path for future efficient management of anchoring pressure":
  - High-resolution satellite imagery is "very efficient" even for small-boat detection, but its cost limits it to targeted surveys.
  - Landscape indices show impacts from boats under 24 m.
  - [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0964569124004393); [ResearchGate](https://www.researchgate.net/publication/385587064_Quantifying_the_impact_of_small_boats_on_Posidonia_seagrass_meadows_Methods_and_path_for_future_efficient_management_of_anchoring_pressure)
- Donia (Andromède Océanologie): a navigation and anchoring app with detailed seabed/Posidonia maps and suggested anchorage areas. It pulls AIS from the AISHub network, and DONIA Manager (paid) lets managers monitor anchoring from AIS and app positions. — [Donia home](https://donia.fr/en/home/); [Donia 5.0 manual](https://donia.fr/wp-content/uploads/2020/06/5.0_en.pdf); [App Store](https://apps.apple.com/gr/app/donia/id751225905); [Boatsnews](https://www.boatsnews.com/story/34455/donia-mapping-to-ensure-good-anchorages-while-preserving-posidonia)
- Balearic Islands: Decree 25/2018 bans anchoring on Posidonia for all vessel sizes, which sources call a Mediterranean first. Patrol boats have monitored since 2017.
  - Fines are reported inconsistently: €100–€450,000 regionally, up to €2M under national law, and about €1,800–6,000 or about €3,000 in practice.
  - Enforcement is described as patchy.
  - The Balearic government has an official app, "Posidonia GOIB".
  - Drone patrols are documented in France (Gendarmerie Maritime and Affaires Maritimes at Pampelonne, Saint-Tropez), not the Balearics.
  - Sources: [Yacht.de](https://www.yacht.de/en/travel-and-charter/spain-and-portugal/balearic-islands-mallorca-tightens-controls-on-anchoring/); [Mallorca Yacht Management 2026](https://mallorcayachtmanagement.es/anchoring-in-mallorca-posidonia/); [Lujorca](https://lujorca.com/posidonia-anchoring-rules-mallorca/); [Majorca Daily Bulletin 2023](https://www.majorcadailybulletin.com/the-mallorcans/news-2/2023/07/20/115169/mallorca-guardian-neptune-grass.html); [The Ecologist Jan 2026](https://theecologist.org/2026/jan/26/tourism-takes-toll-ancient-seagrass); [boattomorrow (France drones)](https://boattomorrow.com/articles/french-maritime-law-sailing-regulations-guide)
- One source mentions a Spanish decree of March 2026 that generally prohibits anchoring on P. oceanica and Cymodocea nodosa beds. I could not verify this against an official source. — [boat-and-yacht.com](https://www.boat-and-yacht.com/en/blog/mallorca-intensifies-efforts-against-anchoring-on-seagrass-meadows-heavy-fines-imposed)
- BoatNet (2023, PMC): deep learning on satellite imagery detected small leisure and fishing boats (Gulf of California) at 93.9% accuracy and 74.0% precision. — [PMC10208328](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10208328/)
- PlanetScope (3 m, daily revisit) plus a CNN has been used to classify vessels, for dark ship-to-ship transfer detection (2024). — [arXiv 2404.07607](https://arxiv.org/html/2404.07607)
- An ESA project proposed SAR detection of anchored boats near the coast, followed by statistical anchoring-probability modelling for Posidonia. — [ESA PI project](https://earth.esa.int/pi/esa?addattribute=false&appdomain=60&caller=%2Fpi%2Fesa%3FitemsPerPage%3D10&cmd=appdomain&cmd=project&colorTheme=03&colorTheme=03&coordinates=&displayMode=center&displayMode=center&downloadAsCsv=false&header=&id=14945&role=0&showAll=true&startFrom=0&subnavigation=1&targetIFramePage=%2Fweb%2Fguest%2Fpi-community%2Fsearch-results-and-projects%2Fapplication&targetIFramePage=%2Fweb%2Fguest%2Fpi-community%2Fsearch-results-and-projects%2Fapplication&token=&toprint=-1&ts=1526466147652&ts=1526466147652&type=10)

### Inferences
- PosidoniaGuard can be different from existing tools by fusing three things:
  1. An open Posidonia map: Sentinel-2 CNN, or an existing national map.
  2. Small-boat detection from PlanetScope/SkySat or coastal webcams/drones, which can see the about 95% of small boats that AIS misses.
  3. Rule-based alerts for managers and boaters.
- Donia already covers the boater-app side in France. In Tunisia and North Africa there appears to be no equivalent (not verified), so a localized Arabic/French version is a gap.
- Drone- or shore-camera CV (YOLO boat detection plus a meadow polygon overlay) is cheaper than VHR satellite imagery for hotspot bays.

### Gaps
- "Posidonia Maps" (Balearics) and Ecomouillage were not verified in this pass.
- I found no source on Global Fishing Watch being used specifically for Posidonia trawling. GFW relies on AIS/VMS and SAR, and small Tunisian trawlers often lack AIS (inference, not verified).
- The exact fine schedule and the official text of the March 2026 Spanish decree were not verified.

## Q4. Beached Posidonia banquettes: detection, quantification, value, valorization

### Takeaway
UAV photogrammetry (SfM digital elevation models) can measure banquette volume accurately (R² > 0.99 in validation tests), and multi-year protocols exist in Sardinia and Tunisia. However, no standard protocol exists. UAVs combined with ML also separate Posidonia debris from plastic litter. Valorization is mostly at the R&D / EU-project stage: insulation panels (λ about 0.038 W/m·K), nonwovens and packaging, and compost (≤20% in Italy).

### Cited Findings
- ISPRS Archives (2026), "Multitemporal monitoring of Posidonia oceanica banquettes using UAV photogrammetry" (Maurizio Vitale Beach, Sardinia): four UAV surveys over 2022–2025, using DEM differencing for volumetric change. It found a net loss of −74.2 m³ over 2022–2024, calls the method scalable, and notes that monitoring has lacked standardization. — [ISPRS 2026](https://isprs-archives.copernicus.org/articles/XLIX-B2-2026/1051/2026/)
- Frontiers in Marine Science (2022), "3D-Reconstruction of a Giant Posidonia oceanica Beach Wrack (Banquette): Sizing Biomass, Carbon and Nutrient Stocks by Combining Field Data With High-Resolution UAV Photogrammetry" (Capo Feto, Sicily): the banquette volume was converted to biomass, carbon and nutrient stocks. — [Frontiers PDF](https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2022.903138/pdf); [ResearchGate](https://www.researchgate.net/publication/361511193_3D-Reconstruction_of_a_Giant_Posidonia_oceanica_Beach_Wrack_Banquette_Sizing_Biomass_Carbon_and_Nutrient_Stocks_by_Combining_Field_Data_With_High-Resolution_UAV_Photogrammetry)
- Regional Studies in Marine Science (2023), "Using UAVs and machine learning techniques for the assessment of Posidonia debris and marine (plastic) litter on coastal ecosystems": the UAV volume method was validated against cubes of 125 to 88,218 cm³ (R² > 0.99). The related work covers Tunisian beaches (Kerkennah, Mahdia-Chebba) using orthomosaics. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S2352485523003754) (per search summary; the Tunisian-site attribution comes from the search snippet)
- Banquettes can reach up to 2 m high and extend for hundreds of metres. Clean Technologies (MDPI 2026) reviews valorization in a circular-economy framework: historical and current uses include building insulation, straw/compost substitute, mattress filling and packaging. — [MDPI Clean Technol. 8(2):56](https://www.mdpi.com/2571-8797/8/2/56)
- Insulation: a 2026 study measured cellulose-based P. oceanica materials at 90–140 kg/m³ density and 0.038 ± 0.005 W/m·K thermal conductivity, comparable to or better than wood-based insulators. — [Springer Biomass Conv. Bioref. 2026](https://link.springer.com/article/10.1007/s13399-026-07250-3)
- Tunisian research (Mehrez, Hachem, Gheith, Jemni 2022, J. Composite Materials) studied valorization of P. oceanica leaves for building insulation. Separate work used Posidonia balls (aegagropiles) for insulating material. — [SAGE 2022](https://journals.sagepub.com/doi/abs/10.1177/00219983221087793); [ResearchGate](https://www.researchgate.net/publication/344413984_Valorization_of_Posidonia_oceanica_Balls_for_the_Manufacture_of_an_Insulating_and_Ecological_Material)
- The EU BIO4EEB project makes panels and fibres only from beached banquettes collected by municipalities, including a Posidonia + rice straw + bio-epoxy panel by Sophia Starcell. — [BIO4EEB products](https://www.bio4eeb.eu/products/); [Posidonia panels PDF](https://www.bio4eeb.eu/wp-content/uploads/2025/06/Posidonia-Panels-by-Sophia-Starcell.pdf)
- A wet-laid nonwoven made from P. oceanica fibre and a CMC binder targets insulation, filtration and packaging, and fibres have been blended with starch/gluten for biodegradable packaging. — [PMC8912526](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8912526/); [JMSE 13:177 (UniBo)](https://cris.unibo.it/retrieve/1635e762-6ba2-44be-a8cb-92b49596c183/jmse-13-00177.pdf)
- Italian rules allow beached Posidonia in compost, after sand separation, at up to 20% of the mix. The "spiaggia ecologica" (ecological beach) model in Lazio leaves banquettes in place. — [MDPI Clean Technol.](https://www.mdpi.com/2571-8797/8/2/56); [ResearchGate (Lazio)](https://www.researchgate.net/publication/344434040_La_spiaggia_ecologica_gestione_sostenibile_della_banquette_di_Posidonia_ocenica_sugli_arenili_del_Lazio)
- Wind (aeolian) transport moves beach-cast Posidonia into the dunes, which is part of the ecological case for keeping banquettes. — [ResearchGate](https://www.researchgate.net/publication/318020939_Aeolian_transport_of_seagrass_Posidonia_oceanica_beach-cast_to_terrestrial_systems)

### Inferences
- A phone or drone app that segments banquettes and estimates volume (photogrammetry, or monocular depth plus segmentation) could tell municipalities which beaches to leave alone, which to relocate, and how much biomass is available to valorization buyers. Banquette volume could feed a "Posidonia biomass marketplace", which is an extra revenue line for the pitch.
- The tourism conflict (beach cleaning by bulldozers removes sand and banquettes) is a management problem that CV quantification helps with.

### Gaps
- I found no verified commercial startup with revenue figures (searches returned EU projects and papers). Candidate companies to check by hand: Sophia Starcell (BIO4EEB partner), plus Posidonia-based packaging and insulation firms in Tunisia, Spain and Italy.
- I found no satellite-based banquette detection study in this pass.

## Q5. Blue carbon: stocks, methodologies, credit projects, MRV, prices

### Takeaway
P. oceanica has the largest per-area carbon store of any seagrass, because its matte can be metres thick. Estimates range from about 34 to about 711 Mg C/ha depending on how deep you count. France's Label Bas-Carbone (LBC) approved a Posidonia method in April 2023 that credits avoided anchoring damage. The first project, ARCHIPEL/PosBacia (6,500 ha), had about a third of 100,000 requested credits certified in June 2025. Verra VM0033 is the only global voluntary seagrass methodology. Blue-carbon prices run about $13–40/t, with a record Platts assessment of $29.30/t in August 2025. MRV (meadow extent, anchoring pressure, and condition over time) is exactly where CV can cut cost.

### Cited Findings
- Carbon stocks (wide range, depending on depth and method):
  - Corsica: 711 (±289) Mg C/ha organic carbon in the matte, with a mean matte thickness of 210 cm. — [ResearchGate (matte as carbon sink)](https://www.researchgate.net/publication/353193629_The_Posidonia_oceanica_matte_a_unique_coastal_carbon_sink_for_climate_change_mitigation_and_implication_for_management)
  - Basin-wide matte stocks: 40–237 kg C/m², about 400–2,370 Mg C/ha. Extrapolated over 1.0–1.5 Mha of meadows, that gives about 711–1,067 million Mg C (an extrapolation). — same source family; [ResearchGate (contribution to climate mitigation)](https://www.researchgate.net/publication/347654039_Contribution_of_Posidonia_oceanica_meadows_in_the_context_of_climate_change_mitigation_in_the_Mediterranean_Sea)
  - Calvi Bay, Corsica (multi-approach inventory): 20.2–50.3 kg Corg/m² in the first metre of matte. — [ResearchGate Calvi Bay](https://www.researchgate.net/publication/366305159_A_multi-approach_inventory_of_the_blue_carbon_stocks_of_Posidonia_oceanica_seagrass_meadows_Large_scale_application_in_Calvi_Bay_Corsica_NW_Mediterranean)
  - Seismic reflection study: a much lower 33.9 ± 7.7 Mg C/ha in the top metre. — [ResearchGate seismic](https://www.researchgate.net/publication/353171766_Sizing_the_carbon_sink_associated_with_Posidonia_oceanica_seagrass_meadows_using_very_high-resolution_seismic_reflection_imaging)
  - Conflict: per-hectare figures differ by more than 10x across studies, depending on the depth counted, organic vs total carbon, and site. Do not apply 711 Mg C/ha everywhere.
- The French Label Bas-Carbone method for protecting P. oceanica (reducing anchoring and boating impacts) was officially approved in April 2023, and a restoration method is in development. — [Endangered Landscapes blue carbon primer 2026](https://www.endangeredlandscapes.org/wp-content/uploads/2026/02/Blue-carbon-primer-final.pdf); [Ifremer methodological developments PDF](https://archimer.ifremer.fr/doc/00864/97593/106993.pdf)
- ARCHIPEL / PosBacia (Fondation ELYX under Fondation Bullukian), the first Mediterranean blue-carbon credits certified by the French state:
  - Covers 6,500 ha of Posidonia between La Ciotat and Menton, about 10% of France's Posidonia area.
  - 100,000 credits requested; about one third certified at the first issuance, announced June 2025 at UNOC.
  - Carbon assessment by Foresteam with the Université de Corse.
  - The anti-anchoring lever is the Donia app (Andromède).
  - Distributor: TP ICAP. First buyer: the French Ministry of Europe and Foreign Affairs. AFD co-finances.
  - More than 15% of revenue goes to restoration, training and awareness.
  - Price per tonne was not disclosed.
  - Label granted in about 5 months.
  - [Andromède Océanologie June 2025](https://www.andromede-ocean.com/blog/2025/06/15/posidonie-premiers-credits-carbone-bleus-mediterraneens-certifies-par-letat-francais/); [Foresteam PosBacia](https://www.foresteam.fr/post/projet-posbacia)
- LBC context: 1,935 labelled projects by 18 Sept 2025, with a potential of more than 7.2 MtCO2e. Reported average sale price is about €33/tCO2e (all LBC project types, not seagrass-specific). — [Apolownia 2025 LBC reforms](https://www.apolownia.com/post/the-new-label-bas-carbone-a-deep-dive-into-france-s-2025-carbon-credit-reforms)
- Verra VM0033 (Tidal Wetland and Seagrass Restoration) is described as the only globally accepted voluntary-market seagrass methodology. Seagrass projects are in development in Japan, the US, Spain, France, Italy, the UK and elsewhere. — [Nature npj Ocean Sustainability 2025](https://www.nature.com/articles/s44183-025-00141-6)
- Prices: the S&P Global Platts blue-carbon assessment hit a record $29.30/t in August 2025, with a trade at $30.50/t (Delta Blue Carbon, a VM0033 mangrove project). BeZero via Cloverly puts blue carbon at $13–35/t, with some up to $40. About 7 million blue-carbon credits were issued 2014–2025 at a weighted average of about $27 (blue carbon overall, mostly mangroves). — [Abaris Advisors](https://abarisadvisors.substack.com/p/mangroves-margins-and-the-measurement); [Cloverly](https://cloverly.com/blog/the-ultimate-guide-to-blue-carbon); [Senken](https://www.senken.io/academy/carbon-methodologies/blue-carbon); [Nature s44183-025-00141-6](https://www.nature.com/articles/s44183-025-00141-6)
- Seagrass recovery and carbon mitigation depend on the management approach (2025). — [Nature npj s44183-025-00111-y](https://www.nature.com/articles/s44183-025-00111-y)
- The "Join forces to save Posidonia" sustainable financing mechanism was discussed toward UNOC 2025 (Monaco Ocean Week 2024). — [Monaco Ocean Week](https://app.monacooceanweek.org/event/monaco-ocean-week-2024/planning/UGxhbm5pbmdfMTc5OTgzMw==)

### Inferences
- Avoided-damage Posidonia credits (the LBC model) need yearly evidence of anchoring pressure and meadow extent/condition. Today that comes from AIS, app tracks and divers. A CV stack (Sentinel-2 extent + VHR/drone boat counts + underwater live/dead matte segmentation) directly reduces MRV cost and can be pitched as "MRV-as-a-service" to project developers such as Foresteam, BlueSeeds and Fondation ELYX.
- Rough revenue illustration (inference): at about €30–35/t, the ~33k PosBacia credits would be worth about €1M. This assumes LBC average prices apply, which is not confirmed.

### Gaps
- PosBacia's credit price per tonne was not disclosed.
- No Plan Vivo seagrass project was verified.
- The number of VM0033 seagrass-only credits issued, and any Verra Posidonia project, were not verified. Seagrass-only market size was not found; only blue-carbon totals.

## Q6. Tunisia: extent, threats, programmes

### Takeaway
Tunisia, and especially the Gulf of Gabès and Kerkennah, holds one of the largest remaining P. oceanica expanses in the Mediterranean. One Gabès mapping counts about 1.15 Mha of Posidonia, and a Tunis researcher cites more than 1 Mha nationally. These meadows face illegal shallow "kiss" bottom trawling, with an estimated 34% loss over 50 years. A new WWF France / FFEM / WWF North Africa project, PENELOPE (March 2026 to March 2029), targets Posidonia knowledge, fishing pressure and Tunisia's first blue-carbon fund. This is a strong local partner and funding hook.

### Cited Findings
- Gulf of Gabès mapping ("Le couvert végétal marin du golfe de Gabès: cartographie et réseau de surveillance de l'herbier de posidonie"): a 3,407,600 ha study area, of which 1,152,900 ha (34%) is Posidonia. It used 4,800 direct-observation stations (diving, free-diving, ROV) plus side-scan sonar and satellite imagery, from the shoreline to the 50 m isobath. — [Academia.edu](https://www.academia.edu/16867416/Le_couvert_vegetal_marin_du_golfe_de_Gabes_cartographie_et_reseau_de_surveillance_de_lherbier_de_posidonie)
- Kerkennah: total meadow surface 4,051.4 ha (older study), with average Posidonia cover of 16–21%. The largest "striped" meadows are around Kerkennah. — [ResearchGate Kerkennah](https://www.researchgate.net/publication/237152522_Contribution_a_la_caracterisation_des_herbiers_a_Posidonia_oceanica_L_Delile_aux_Iles_Kerkennah_Est_de_la_Tunisie_Mediterranee_orientale); [FishAct 2018](https://fishact.org/wp-content/uploads/2018/12/FishAct_Tunisia_Report_2018_final_version.pdf)
- Conflict between figures: Gabès 1.15 Mha vs Kerkennah 4,051 ha. These are different scopes and eras, and the Gabès figure may include sparse or degraded meadow. The Action Plan notes that extent from Telesca et al. (2015) may be under- or over-estimated.
- National: "more than a million hectares" (a Tunis researcher), with risk-of-extinction coverage in the press (AFP 2022). — [France24 2022](https://www.france24.com/fr/info-en-continu/20220502-en-tunisie-les-herbiers-marins-de-posidonie-risquent-l-extinction); [Franceinfo](https://www.franceinfo.fr/monde/afrique/tunisie/tunisie-les-herbiers-marins-de-posidonies-risquent-l-extinction_5116204.html)
- The "Plan d'Action pour la conservation de la végétation marine en Tunisie" (RAC/SPA-supported, 2021) uses the Telesca et al. (2015) distribution map. — [ResearchGate Action Plan](https://www.researchgate.net/publication/400348774_Plan_d'Action_Pour_la_conservation_de_la_vegetation_marine_en_Tunisie); [EBRD ELMED net-gain doc](https://www.ebrd.com/content/dam/ebrd_dxp/documents/project/54389/1284_Initial%20Net%20Gain%20Strategy%20Rev01.pdf)
- Kiss trawling: illegal shallow-water bottom trawling in the Gulf of Gabès destroys Posidonia. EJF estimates 34% meadow loss over 50 years. The meadows are protected under the Barcelona Convention SPA/BD Protocol. — [EJF policy brief](https://ejfoundation.org/resources/downloads/Tunisia-Kiss-Trawling-Policy-Brief.pdf); [EJF "Kiss of Death" report](https://ejfoundation.org/resources/downloads/EJF-Tunisia-illegal-bottom-trawling-report.pdf); [FishAct 2022 report](https://fishact.org/wp-content/uploads/2023/03/FishAct-2022-Tunisia-Report.pdf)
- RAC/SPA review: trawling on Posidonia is banned in most Mediterranean countries, and the Gulf of Gabès is singled out for high trawling impact. RAC/SPA's MedPosidonia programme brochure is also available. — [RAC/SPA fishing effects](https://www.rac-spa.org/sites/default/files/doc_spabio/d1eng.pdf); [RAC/SPA MedPosidonia brochure](https://www.rac-spa.org/sites/default/files/doc_vegetation/broch_medpos.pdf)
- The COVID-19 lockdown (2020) acted as a natural experiment showing trawling effects on macrobenthos in shallow Gabès waters. — [PMC8834931](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8834931/)
- A feasibility study covers artificial reefs and anti-trawl blocks for protecting Kerkennah. — [Docplayer](https://docplayer.fr/61870490-Protection-des-iles-kerkennah-tunisie-etude-de-faisabilite-pour-la-mise-en-place-de-recifs-artificiels-et-de-blocs-anti-chalut.html)
- PENELOPE, "Preserving Posidonia and promoting blue carbon for sustainable fishing and resilient coastlines in Tunisia":
  - Run by FFEM, WWF France and WWF North Africa. AFD co-finances; OFB and BlueSeeds are partners.
  - Runs from 11 March 2026 to 31 March 2029.
  - Goals: improve and share knowledge, reduce fishing pressure, strengthen legal protection, and create Tunisia's first carbon fund.
  - BlueSeeds designs the blue-carbon mechanism. Its 2025 report mentions Kerkennah as a site for measuring carbon protected by eco-moorings.
  - [FFEM press release](https://www.ffem.fr/en/press-releases/ffem-and-wwf-france-are-launching-project-protect-posidonia-seagrass-beds-and); [FFEM project page](https://www.ffem.fr/en/projects/preserving-posidonia-and-promoting-blue-carbon-sustainable-fishing-and-resilient); [BlueSeeds 2025 report](https://blueseeds.org/wp-content/uploads/2026/05/blueseeds-2025-activity-report-EN-Final.pdf); [BlueSeeds 2023 report](https://blueseeds.org/wp-content/uploads/2024/06/blueseeds-2023-activity-report-EN-VF-1.pdf)
- Tunisia's 5th national CBD report also covers marine vegetation. — [CBD Tunisia NR5](https://www.cbd.int/doc/world/tn/tn-nr-05-fr.pdf)

### Inferences
- A Tunisia-specific PosidoniaGuard is fundable if it plugs into PENELOPE's MRV and fishing-pressure needs. The pitch: Sentinel-2/S-1 meadow-change detection in Gabès/Kerkennah, combined with detecting trawl scars and vessels (SAR + optical) in the shallow zone where trawling is illegal (under 50 m), plus banquette valorization on Kerkennah beaches.
- Partners to approach: SPA/RAC (Tunis-based), WWF North Africa, BlueSeeds, INSTM, and APAL (the coastal agency; not verified in this pass).

### Gaps
- I found no recent official national Posidonia extent (post-2015) and no current enforcement statistics on kiss trawling.
- I could not confirm which sites PENELOPE targets, or the Kuriat MPA's status.
- MedPAN Tunisia-specific Posidonia projects were not found in this pass.
- I found no published Global Fishing Watch analysis for Gabès trawling.
