# Greenathon 1.0: hackathon context and coastal environmental problems (Tunisia and the Mediterranean), as of December 2026

## 1. Who organizes Greenathon, the logistics, and what the three challenges likely mean

### Takeaway
GREENATHON 1.0 ("Hackathon IA pour des côtes propres") takes place on 5–6 December 2026 at ENSIT (École Nationale Supérieure d'Ingénieurs de Tunis). It is tied to ENSIT's RIFTSI lab and the IEEE ENSIT student branch. It almost certainly uses RIFTSI's new open drone dataset of Tunisian coastal litter, TUN-MED-MAR-UAV-LITTER, which has 10,397 images and 22,736 polygon-annotated objects. The registration form names the three challenges but does not describe them, so their meaning has to be inferred from the dataset.

### Cited findings
**From the registration form** ([Google Form](https://docs.google.com/forms/d/e/1FAIpQLSeC-GpixAkKK5hpHFoiKWuoLLoDs2pnWiOTOzKE_A96FtnR9A/viewform), read successfully):
- Title: "GREENATHON 1.0 – Inscription", subtitle "Hackathon IA pour des côtes propres".
- Dates and place: 5–6 December 2026, ENSIT, Tunis.
- Prizes: 1st place 1,500 DT plus a laptop; 2nd place 1,000 DT plus a tablet; 3rd place 500 DT plus a smartwatch.
- Fees per person, meals and coffee breaks included: pupils 5 DT, students 25 DT, professionals 40 DT. Payment was due before 30 November 2026. Places are limited.
- Payment contacts are two IEEE members: Elyanoubli Med Amine and Ahlem Ben Ali.
- Challenges offered in the form: "SmallTrash-Net", "Coastal-FoundationSeg", "PosidoniaGuard". The form gives no description of any of them.
- Teams can enter solo or as a team.
- The form offers an optional certified "drone pilot" training on Saturday 5 December, before the hackathon starts.
- The form gives no rules and no judging criteria.

**Organizer and event listings:**
- An IEEE vTools event listing titled "Greenathon 1.0" is dated 05 Dec 2026, 08:00 UTC, in Tunis, and hosted by IEEE units SBC13271D / STB13271. That listing is the only source tying the event to IEEE. The IEEE ENSIT Student Branch was founded in 2013, has more than 120 members, and has run drone hackathons ("Dronathon") before. Sources: [IEEE vTools search](https://events.vtools.ieee.org/events/search?page=5), [IEEE ENSIT SB](https://ensit.ieee.tn/), [IEEE Tunisia RAS – Dronathon](https://site.ieee.org/tunisia-ras/2024/04/20/dronathon/).
- A LinkedIn post (ENSIT Geeks Club) says the RIFTSI lab of ENSIT organizes GREENATHON 1.0. It describes a 23-hour hackathon built on a national drone image dataset of coastal waste in Tunisia, linked to SDG 13 — [LinkedIn, ENSIT Geeks Club](https://www.linkedin.com/in/ensit-geeks-club-552608235). The search engine showed an odd post age for it, so the post's date is unverified. The form confirms the December 2026 dates.

**The dataset behind the event: TUN-MED-MAR-UAV-LITTER (launched late October 2026)** — [Tekiano, 30 Oct 2026](https://www.tekiano.com/2026/10/30/dechets-marins-lensit-lance-une-base-de-donnees-tunisienne-pour-entrainer-lia-a-surveiller-les-cotes/); [La Presse, 29 Oct 2026](https://www.lapresse.tn/2026/10/29/environnement-lensit-lance-une-base-de-donnees-ouverte-pour-detecter-les-dechets-cotiers/); [allAfrica](https://fr.allafrica.com/stories/202610290625.html); [African Manager](https://africanmanager.com/lensit-lance-une-base-de-donnees-ouverte-pour-detecter-les-dechets-cotiers-par-ia/)
- Size: 10,397 drone images and 22,736 objects with polygon annotations.
- Classes: 7 major classes and 19 subclasses. Named classes include cardboard, fabric, glass, metal, plastic, wood and "other".
- Coverage: 17 Tunisian beaches and 58 evaluation zones. Images are geo-referenced and were taken in real-world conditions.
- Environments: sandy beaches, rocky areas, Posidonia seagrass meadows or banquettes, and mixed settings.
- Baseline: 36 architectures were tested (CNNs, Transformers, YOLO variants). The best results were 91.71% classification accuracy and 87% segmentation mask mAP@0.5:0.95. Only the training split is augmented (rotation, lighting, noise).
- Availability: open on Zenodo (zenodo.org/records/23624900) and Roboflow. Other posts also mention Kaggle and Hugging Face. The license is not stated in the articles.
- People: Prof. Hassene Seddik (scientific director, RIFTSI/ENSIT); PhD researchers Riadh Salah Chaouachi, Moataz Harrazi, Anas Aouadi and Rabie Ouerghie; Noureddine Zaaboub (INSTM, scientific collaborator).
- Partners: INSTM (Institut National des Sciences et Technologies de la Mer) and ENICar. No funder is named.
- Researchers at Dalian Maritime University (China) used the dataset to benchmark "CoastalLitterNet" and reported 89.99% mIoU — [Webdo](https://www.webdo.tn/fr/actualite/national/ia-des-chercheurs-chinois-sappuient-sur-les-travaux-de-lensit-pour-detecter-la-pollution-marine/406306/).

**Web searches:** "SmallTrash-Net", "PosidoniaGuard", "Coastal-FoundationSeg" and "Greenathon Tunisie" returned no public page about these challenges. The "Greenathon in VET" site ([greenathon.eu](https://greenathon.eu/)) is an unrelated EU project.

### Inferences
None of the following is confirmed by the organizers.
- **SmallTrash-Net:** most likely detection or segmentation of small litter objects (bottle caps, cigarette butts, small fragments) in the drone images. This is the classic small-object problem, where an item spans only a few pixels at the drone's ground sampling distance. Relevant techniques: tiling/SAHI, high-resolution feature pyramids, P2 detection heads, copy-paste augmentation.
- **Coastal-FoundationSeg:** most likely segmentation built on foundation models (SAM/SAM2, DINOv2, Grounding-DINO/Florence-style open-vocabulary models), applied to coastal scenes. That could mean litter masks and/or scene classes such as sand, rock, water, vegetation and Posidonia. Possible angles are zero-shot, few-shot or label-efficient segmentation on the 7/19-class taxonomy.
- **PosidoniaGuard:** the dataset explicitly includes Posidonia environments. The challenge most likely asks teams to tell Posidonia banquettes (natural, protective, often mistaken for "dirt") apart from real litter, and/or to map meadows or banquettes. A strong framing: "guide cleanup crews to remove litter but leave banquettes in place." This connects directly to the APAL mechanical-cleaning programme (see section 3).
- The drone-pilot training suggests the organizers value solutions built around a field drone workflow: flight altitude, GSD, geo-referenced output maps.
- The organizers are an academic lab (RIFTSI) plus INSTM marine scientists. Judges will probably reward technical rigor (proper metrics such as mAP and mIoU, no test-set augmentation) and relevance to Tunisian coastal management (APAL, municipalities).

### Gaps
- No public rules, judging criteria, schedule or challenge descriptions were found. The form has none.
- No sponsors (GIZ, UNDP, WWF, ministry, etc.) were found. Only ENSIT/RIFTSI, IEEE ENSIT SB, INSTM and ENICar appear.
- The full list of the 19 subclasses, the drone model, the flight altitude/GSD and the license of TUN-MED-MAR-UAV-LITTER could not be confirmed. The La Presse page refused the connection. Check the Zenodo record 23624900 directly.

## 2. Mediterranean marine litter: quantities, composition, and why small litter is a gap

### Takeaway
The Mediterranean holds about 1% of the world's water but about 7% of its microplastics (WWF, 2018). Plastics make up 83–100% of most litter counts. Mediterranean beaches had a median of 233 items/100 m in 2020–2021 (EEA), more than ten times the EU "good status" threshold of 20 items/100 m. Cigarette butts are the most common beach item, and they and other small items are hard to detect from a drone.

### Cited findings
- Plastics are 95–100% of total floating litter and more than 50% of seabed litter in the Mediterranean — [UNEP/MAP pollution factsheet](https://www.unep.org/unepmap/resources/factsheets/pollution).
- Mediterranean beaches had a median of 233 litter items/100 m in 2020–2021, second only to the Black Sea (684). That was a 38% decrease over the period. The MSFD threshold for Good Environmental Status is 20 macro-litter items/100 m — [EEA, Litter found on European beaches](https://www.eea.europa.eu/en/circularity/sectoral-modules/plastics/litter-found-on-european-beaches).
- Cigarette butts and filters dominate beach litter in every EU regional sea except the North-East Atlantic, including the Mediterranean — [EEA Marine Litter Watch](https://water.europa.eu/marine/resources/other-marine-policies-data-tools/marine-litter-watch); [ETC/BE Report 2024/01](https://eionet.europa.eu/etcs/etc-be/products/etc-be-products/marine-litter-watch-2013-europe2019s-beach-litter-assessment/@@download/file/ETC%20BE%20Report%202024-01_Marine%20Litter%20Watch%20%E2%80%93%20Europe%E2%80%99s%20Beach%20Litter%20Assessment.pdf).
- WWF (March 2025): 83% of litter on Greek and Mediterranean beaches is plastic, and cigarette butts rank first. On Greek beaches in 2021–2024, cigarette butts were 25% of items, and five item types made up half of all items — [Greek Reporter on the WWF report](https://greekreporter.com/2025/03/07/beaches-across-greece-mediterranean-drowning-plastic-report-finds/).
- A 2019 NGO survey of 23 Mediterranean sites found densities from 53 to 6,660 items/100 m (median 451). Single-use plastics were 38% of items. This survey used different methods from the EEA and is not directly comparable — [PubMed 32000335](https://www.pubmed.gov/32000335/).
- WWF 2018: the Mediterranean has 1% of the world's water but 7% of its microplastics, about 1.25 million fragments/km², nearly four times the Pacific "plastic island" density — [WWF Out of the Plastic Trap (2018)](https://www.wwf.org.uk/sites/default/files/2018-06/WWF_Plastics_MED_WEB.pdf); [Al Jazeera](https://www.aljazeera.com/news/2018/6/8/worldoceansday-mediterranean-could-become-a-sea-of-plastic).
- WWF July 2024: more than 87% of the Mediterranean is polluted with microplastics and other pollutants — [Wikipedia summary](https://www.wikipedia.org/wiki/Plastic_pollution_in_the_Mediterranean_sea) (secondary source).
- About 0.57 million tonnes of plastic enter the Mediterranean each year (WWF 2019) — [WWF "Stop the flood of plastic"](https://wwfes.awsassets.panda.org/downloads/wwfmmi_stop_the_flood_of_plastic_mediterranean.pdf).
- Microplastic concentration in the Mediterranean is about four times higher than elsewhere — [Frontiers in Marine Science review, 2021](https://www.doi.org/10.3389/FMARS.2021.634934).

**Why small litter is a computer-vision gap:**
- Drone litter-survey quality depends on ground sampling distance (GSD), set by flight altitude and camera. Andriolo et al. studied which GSD suits litter surveys and reviewed 15 operational drone surveys to push for standardization — [Drones for litter monitoring: suitable flight altitude and image resolution](https://agris.fao.org/search/en/records/669f688900eb85b7d72cc354); [drones-05-00140](https://iris.unife.it/retrieve/e309ade5-2cb8-3969-e053-3a05fe0a2c94/drones-05-00140_ridotto.pdf).
- A Japanese Ministry of the Environment demonstration reports its AI detected objects of about 30 pixels (about 5 x 6 cm). Litter larger than 2.5 cm that the drone/AI could not see was handled separately — [env.go.jp](https://www.env.go.jp/content/000239686.pdf).
- Low-altitude UAV imagery catches small objects that aircraft and satellites miss — [Chalmers YOLOv5 study](https://research.chalmers.se/publication/544207/file/544207_Fulltext.pdf).

### Inferences
- Cigarette butts (about 2–3 cm) and bottle caps (about 3 cm) are the most numerous items, yet they sit at or below the roughly 5 cm detectability floor of typical drone and AI pipelines. A model that recovers them would close the gap between drone counts and the standard manual counts (UNEP/MAP and MSFD items/100 m). That makes it a strong pitch for SmallTrash-Net.
- Producing items-per-100-m outputs that match the MSFD/UNEP-MAP protocol would make a CV tool directly useful for official monitoring.

### Gaps
- The search did not reach MedQSR 2023 or a 2025–2026 UNEP/MAP beach-litter figure for southern-shore (Tunisian) beaches.
- No study gave drone detection rates specifically for cigarette butts.

## 3. Tunisia: hotspots, erosion, beach waste, tourism stakes, 2025–2026 news

### Takeaway
Tunisia faces three overlapping coastal crises:
- **Beach litter:** about 8,000 m³ a day collected in summer, 85% of it plastic.
- **Chronic erosion:** nearly half of its 670 km of beaches are acutely threatened.
- **Industrial pollution hotspots:** Gabès phosphogypsum, about 8,000 ha contaminated; the Gulf of Monastir, where the sewage-treatment system runs at more than 400% of capacity and a June 2026 chemical alert was issued.

The state runs a mechanical beach-cleaning programme (154 beaches in 2026). That programme creates a direct operational use for computer vision.

### Cited findings
**Beach litter and cleaning:**
- In summer, about 8,000 m³ of waste are collected from Tunisian beaches each day, 85% of it plastic (Aug 2025) — [WebManagerCenter](https://www.webmanagercenter.com/2025/08/07/550175/tunisie-8-000-m³-de-dechets-ramasses-chaque-jour-sur-les-plages-en-ete-dont-85-de-plastique/); [allAfrica](https://fr.allafrica.com/stories/202508070582.html).
- More than 84% of waste in Tunisia's coastal marine environment is plastic — [Zawya](https://www.zawya.com/en/economy/north-africa/over-84-of-waste-in-tunisian-coastal-marine-environment-mainly-made-up-of-plastics-apq57uxs).
- The 2025 APAL programme covered 133 beaches (about 192 km, about 5,739 ha) with a 1.8 million DT budget. It combined mechanical sand sieving with manual cleaning of dunes and accesses, co-funded by the Fonds de protection des zones touristiques — [allAfrica Aug 2025](https://fr.allafrica.com/stories/202508080460.html); [80% of beaches cleaned](https://fr.allafrica.com/stories/202508090131.html).
- 2026: 154 beaches were included in the Programme national de nettoyage mécanique, starting mid-May with weekly raking and sieving — [allAfrica Apr 2026](https://fr.allafrica.com/stories/202604150575.html).

**Plastic waste and the waste system:**
- WWF (2019): about 0.08 Mt of plastic waste leaks into nature in Tunisia each year. The recycling rate is about 4%, and 76% goes to landfill or open dumps despite 226 licensed recycling companies. Tunisia is the fourth-largest per-capita plastic consumer in the Mediterranean — [WWF Tunisia guidebook 2019](https://www.tekiano.com/wp-content/uploads/2019/06/05062019_wwf_tunisia_guidebook.pdf); [WebManagerCenter 2019](https://www.webmanagercenter.com/2019/06/12/435806/tunisie-4eme-consommateur-de-produits-en-plastique-par-habitant-dans-la-region-mediterraneenne).
- Greenpeace MENA (2026, via Rio Times), using World Bank data: about 188,000 t of plastic waste a year, about 17,000 t reaching the Mediterranean each year, and a central cost estimate of about US$400 M a year. This conflicts with WWF's 80,000 t leakage figure because the methods differ — [Rio Times](https://www.riotimesonline.com/tunisia-plastic-pollution-inaction-10-billion-2026/).
- The World Bank's Plastic-Free Coastlines brief covers Morocco and Tunisia (2022) — [World Bank](https://www.worldbank.org/en/region/mena/brief/plastic-free-coastlines-addressing-marine-plastic-pollution-in-morocco-and-tunisia).

**Coastal erosion:**
- APAL (2020 data): nearly half of Tunisia's 670 km of beaches are acutely threatened by erosion, more than three times the 1995 figure. 32 km of coast had been protected by 2020. APAL attributes erosion mainly to construction that ignores coastal dynamics — [Arab News/AFP](https://www.arabnews.com/node/2554576/amp); [phys.org](https://phys.org/news/2024-07-tunisia-sandy-beaches-eaten-coastal.pdf); [Context](https://www.context.news/?p=95805).
- World Bank (2021): average erosion of 0.64 m a year in Tunisia versus a 0.07 m regional average. Eroding sections retreat 2.4 m a year on average, the highest rate in the Maghreb — [World Bank Cost of Coastal Erosion note](https://thedocs.worldbank.org/en/doc/dedd3c9a263f4853763daad98b072427-0280012021/original/Note-Cost-of-Coastal-Erosion-Fr.pdf). Euronews (2023) says "almost 70 cm a year" — [Euronews](https://www.euronews.com/green/2023/02/23/why-are-tunisias-beaches-disappearing-and-what-does-it-mean-for-the-country).
- Hammamet beach is threatened by erosion and pollution (Sept 2025) — [allAfrica](https://fr.allafrica.com/stories/202509080596.html). Takelsa beaches show climate-change effects (Sept 2025) — [allAfrica](https://fr.allafrica.com/stories/202509290653.html).

**Gulf of Gabès (phosphogypsum, Groupe Chimique Tunisien):**
- The Environment Minister acknowledged on 8 Nov 2025 that about 8,000 ha of the Gulf are contaminated by phosphogypsum. A study to dredge or drain 9,000 ha of seabed is planned. Between 40,000 and 45,000 people protested at the 21 Oct 2025 general strike. The Industry Minister (Mar 2025) said phosphogypsum recovery projects need up to five years — [Business News](https://businessnews.com.tn/2025/11/11/golfe-de-gabes-8-000-hectares-contamines-par-le-phosphogypse/1372234/).
- Gas leaks in autumn 2025 caused more than 300 asphyxia cases among students. A Gabès court rejected a request to halt the polluting units in February 2026, and the case was later postponed again — [allAfrica Feb 2026](https://fr.allafrica.com/stories/202602270418.html); [S&P Global](https://www.spglobal.com/energy/en/news-research/latest-news/energy-transition/022726-bid-to-close-tunisias-gcts-phosphate-fertilizer-plant-in-gabes-fails); [Webdo](https://www.webdo.tn/fr/actualite/regions/gabes-pollution-phosphogypse-et-industries-en-crise-ce-quil-faut-retenir-du-debat-parlementaire/387610/).
- One expert estimates about 200 Mt of phosphogypsum discharged in total and 2–3 years needed to clean the seabed. The sea "could regenerate in one year" if discharges stopped — [allAfrica Oct 2025](https://fr.allafrica.com/stories/202510230107.html); [Kapitalis](https://kapitalis.com/tunisie/?p=17723375).
- Mongabay (July 2026) investigated the plant's health impact — [Mongabay](https://news.mongabay.com/2026/07/a-tunisian-phosphate-plant-that-sickens-children-so-us-europe-can-get-fertilizer/).
- Whether the units were still running in late 2026 is unverified.

**Gulf of Monastir (Khniss, Ksibet El Mediouni):**
- October 2025: ONAS said its sewage-treatment facilities run at more than 400% of capacity. The gulf covers about 1,700 ha and borders seven towns. About 400 unlicensed car-wash stations reportedly pollute more than 20 industrial firms combined. Reports describe black water, deserted beaches and fishermen giving up — [La Presse Oct 2025](https://lapresse.tn/2025/10/08/monastir-une-mer-noire-etouffe-sous-les-dechets/); [WebManagerCenter](https://www.webmanagercenter.com/2025/10/08/553275/golfe-de-monastir-une-mer-en-agonie-sous-les-rejets-industriels-et-domestiques/).
- June 2026: a possible chemical-pollution alert advised against swimming and fishing over about 5 nautical miles (Sayada, Lamta, Ksibet El Mediouni, Khniss, up to Monastir's old port) — [La Presse Jun 2026](https://www.lapresse.tn/2026/06/20/monastir-alerte-a-une-possible-pollution-chimique-sur-le-littoral/).
- Denim-washing effluent is a major source of pollution — [Inkyfada 2023](https://inkyfada.com/en/2023/11/03/marine-pollution-jean-industry-tunisia/). The Khniss canal is the main source of nutrients and trace metals — [HAL](https://hal.archives-ouvertes.fr/hal-01550712).
- July 2025: Monastir, Sousse and Ben Arous were named among beaches choked by pollution — [allAfrica](https://fr.allafrica.com/stories/202507100233.html).

### Inferences
- Several angles could serve a computer-vision solution:
  - Tourism and beach cleaning (APAL's 154 beaches a year).
  - Erosion and shoreline change. Coastal-FoundationSeg could include shoreline or land-cover segmentation.
  - Pollution hotspot surveillance (discoloured water at Monastir and Gabès).
- The beach-cleaning use case is the most concrete for a drone-litter model. A model that tells APAL crews where litter concentrates, and which areas hold only Posidonia, could cut sieving that damages dunes and banquettes.

### Gaps
- No 2025–2026 APAL erosion update was found; the latest figures are from 2020–2021.
- No Tunisian sea-level-rise figures were found in these searches.
- No 2025–2026 data on illegal construction on the public maritime domain was found.
- No Bizerte or Djerba 2025–2026 data was retrieved.
- No Blue Flag count for Tunisia was found.

## 4. Posidonia oceanica: decline, threats, Tunisia's status, banquettes

### Takeaway
Basin-wide, Posidonia meadows have shrunk by about 34% in 50 years (Telesca et al., 2015). Tunisia holds by far the largest meadows in the Mediterranean, over 1 million ha. In the Gulf of Gabès, about 90% of the original meadow surface has been lost to phosphogypsum, trawling and other pressures. Tunisia has no dedicated legal protection for seagrass yet. Beach banquettes are a recurring tourism conflict: civil society in Nabeul argued in 2026 that they should be kept.

### Cited findings
- Meadows have regressed about 34% over the last 50 years, from cumulative local stressors — [Telesca et al. 2015, Sci. Rep.](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4516961/).
- Other estimates put the loss at 13–50% of areal extent — [UIB repository](https://dspace.uib.es/xmlui/handle/11201/150427).
- WWF (2025): more than 30% lost in 50 years to anchoring, coastal development, pollution and bottom trawling, with anchoring "particularly harmful" — [WWF anchoring report](https://wwfeu.awsassets.panda.org/downloads/safeguarding-mediterranean-seagrass-blue-forests-from-anchoring-damage-full-report.pdf).
- Corsica case study: 72.9 ha lost in Sant'Amanza Bay to boat anchoring — [Ifremer archive](https://archimer.ifremer.fr/doc/00787/89931/95749.pdf).
- Gulf of Gabès: in the early 20th century it held the most extensive Posidonia beds in the Mediterranean. Since the 1970s, more than 500 Mt of wet phosphogypsum has caused the loss of about 90% of the original surface. The 2014 loss was valued at €105 M (about €915/ha), and coastal fisheries losses exceeded €750 M over 1990–2014 — [AGRIS/FAO record](https://agris.fao.org/search/en/records/65dff6820f3e94b9e5de0c1b); [HAL 02949095](https://hal.archives-ouvertes.fr/hal-02949095); [KFUPM economic impact](https://pure.kfupm.edu.sa/en/publications/economic-impact-of-human-induced-shrinkage-of-posidonia-oceanica-/).
  - The tonnage conflicts with the other estimate (200 Mt total) in section 3.
- Tunisia has "by far the largest meadows in the Mediterranean", over 1 million ha (researcher quoted by AFP). Growth is under 5 cm a year. These ecosystems have no specific legal protection framework in Tunisia. Study days in February 2026 recommended a national roadmap — [Le Courrier de l'Atlas](https://www.lecourrierdelatlas.com/?p=182914).
- Reuters (2024): local teams in Tunisia are restoring seagrass threatened by warming waters — [York Univ. mirror of Reuters](https://mideastenvironment.apps01.yorku.ca/2024/08/local-teams-in-tunisia-save-sea-plants-from-warming-waters-environment-and-development-reuters/).
- A blue-carbon project announced in March 2026 is supported by the FFEM and WWF. The article body says €1 M; the headline says €2 M — [allAfrica Mar 2026](https://fr.allafrica.com/stories/202603200412.html).
- **Banquettes:** they protect beaches against erosion, and the claim that they harm tourism is "far from demonstrated" — [Port-Cros / Astier paper on Tunisia](https://www3.portcros-parcnational.fr/sites/portcros-parcnational.fr/files/34_15-21_posidonie_tunisie_astier.pdf). An Italy–Tunisia ISPRA leaflet advises against bulldozing banquettes to landfill — [ISPRA](https://www.isprambiente.gov.it/files2023/progetti/panneau-plage-ecologique.pdf).
- In 2026, Cap Bon and Nabeul beaches saw heavy Posidonia accumulation, and civil society called for preservation — [allAfrica Jul 2026](https://fr.allafrica.com/stories/202607140337.html); [allAfrica May 2026](https://fr.allafrica.com/stories/202605310045.html).

### Inferences
- PosidoniaGuard has a strong policy hook. Telling banquettes apart from litter, and mapping banquette extent, would support "ecological beach" management. It would also stop mechanical sieving from removing banquettes, which accelerates erosion. Erosion affects about half of Tunisia's beaches.
- Underwater or aerial meadow mapping (Gabès, Kerkennah) is a second possible framing, but the dataset seems to be beach-level drone imagery.

### Gaps
- No Kerkennah-specific meadow area or trend figures were found.
- Results are mixed on whether APAL sieving removes banquettes.
- No 2025–2026 Tunisian law on Posidonia was found.

## 5. Policy drivers in 2025–2026

### Takeaway
Global plastics treaty talks are stalled: INC-5.2 failed in August 2025, a new chair was elected in February 2026, and formal talks are set to resume in 2027. Regionally and in the EU, the beach-litter monitoring requirements (MSFD threshold of 20 items/100 m, UNEP/MAP regional plan) create demand for cheap, standardized, automated monitoring. A drone and CV tool fills exactly that need.

### Cited findings
- INC-5.2 in Geneva (August 2025) ended without agreement — [SeafoodSource](https://www.seafoodsource.com/news/environment-sustainability/inc-5-2-plastics-treaty-negotiations-fail-to-reach-consensus-inc-5-3-scheduled-for-february-2026).
- INC-5.3 on 7 February 2026 elected Julio Cordano (Chile) as chair — [ENB/IISD](https://enb.iisd.org/plastic-pollution-marine-environment-negotiating-committee-inc5.3-07Feb2026).
- Around August 2026 the chair released an "Aid to Negotiations" text, which campaigners criticized. INC-5.4 is reported for March 2027, though sources conflict on the date — [Mongabay Jun 2026](https://news.mongabay.com/2026/06/with-plastic-treaty-in-limbo-mongabay-speaks-to-top-negotiator-julio-cordano/); [IISD explainer](https://www.iisd.org/articles/explainer/inc5.3-global-plastics-treaty-talks-why-meeting-matters).
- MSFD Good Environmental Status threshold: 20 macro-litter items/100 m of beach — [EEA](https://www.eea.europa.eu/en/circularity/sectoral-modules/plastics/litter-found-on-european-beaches).
- UNEP/MAP Regional Plan on Marine Litter Management in the Mediterranean (Barcelona Convention) — [UNEP LEAP case study](https://leap.unep.org/en/countries/al/case-studies/regional-plan-marine-litter-management-mediterranean); [UNEP/MAP decision IG.25/27 document](https://wedocs.unep.org/bitstream/handle/20.500.11822/37131/21ig25_27_2509_eng.pdf).
- Tunisian national drivers:
  - APAL mechanical-cleaning programme: 154 beaches in 2026 — [allAfrica](https://fr.allafrica.com/stories/202604150575.html).
  - FNCT municipal hackathon 2026, which pushes municipal innovation — [WebManagerCenter](https://www.webmanagercenter.com/2026/02/16/561833/hackathon-municipal-2026-la-fnct-mobilise-les-etudiants-pour-50-innovations-au-service-des-communes/).

### Inferences
- Pitch angle: automated drone and CV beach-litter counts in items/100 m, aligned with the UNEP/MAP and MSFD protocols. This lets Tunisia (a Barcelona Convention party) report on its beaches at scale, while the global treaty is stalled and local action matters more.

### Gaps
- No sourced information was retrieved on the 2025–2026 status of the EU Nature Restoration Law as it affects seagrass, on Blue Flag criteria changes, or on specific Tunisian laws (for example the plastic-bag ban decree or the coastal-domain law). These were not covered in the 16 tool calls used.
- No MedQSR 2023 figures were retrieved directly.
