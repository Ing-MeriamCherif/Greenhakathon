# CoastEye labels: drone (190 images) + Sentinel-2 (104 chips)

Machine-made labels, checked image by image by eye, with corrections. **They are not expert ground truth**: a teammate should spot-check them, and an INSTM marine scientist would be the right person to validate the satellite meadow labels.

## 1. Drone scene masks: `drone/`
- `images/`: 190 images (640×640) from the **train split** of TUN-MED-MAR-UAV-LITTER, one per video frame (no near-duplicates). `images/selection.json` maps each file to its original dataset file.
- `masks/<name>.png`: one value per pixel:

| value | class | share of pixels |
|---|---|---|
| 0 | sand | 30.9% |
| 1 | rock (incl. gravel/pebbles) | 28.7% |
| 2 | water | 0% (no water in the dataset) |
| 3 | posidonia_dead (banquettes, loose leaves, Neptune balls) | 27.1% |
| 4 | posidonia_live | 0% (not visible in the dataset) |
| 5 | other (soil, dry shrubs, land plants, wood) | 7.1% |
| 6 | litter (copied from the dataset's own polygons) | 5.1% |
| 255 | unknown / ignore | 1.2% |

- `split.json`: 160 train / 30 val.
- `seed_cells.txt` + `corrections.txt`: the hand labels (4×4 cell grid per image, read row by row a→d, columns 1→4). These override the model and were used to train it.
- `segments/`: SAM2 segment maps (intermediate, NumPy `.npy`, not viewable as images).
- `preview/`: **open these to see the labels**: image | coloured mask with legend and class %.
- `segments_preview/`: image | SAM2 segments, each in its own colour with a white box.
- Note: `masks/*.png` store class numbers (0–6, 255), so they look black and white in an image viewer. That's normal; training code reads the numbers.

**How they were made:** SAM2.1-tiny segments every image (GPU) → DINOv2-S patch features + logistic regression trained on 33 hand-labelled seed images + 25 correction images → each SAM segment takes the majority class → brown, round, compact segments become Neptune balls (posidonia_dead) → hand cell labels override → dataset litter polygons painted on top → visual review of all 190, corrections, retrain.

**Known limits:**
- No water and no living Posidonia in this dataset, so classes 2 and 4 are empty. The drone set is dry beach only.
- Neptune balls dusted with sand are often labelled sand (e.g. 164, 176).
- Corrected images have blocky 160 px cell edges.
- Litter missing from the original dataset labels stays as background.

## 2. Sentinel-2 meadow chips: `sentinel2/`
- `raw/`: 16 cloud-free summer scenes (2025–2026) of 8 sites: Kerkennah, Chebba, Mahdia, Monastir, Djerba west, Zarzis, Hammamet, Kélibia. Bands B02, B03, B04, B08 (10 m) + SCL, from the public Earth Search catalogue (AWS).
- `chips/images/<chip>.npy`: 4×256×256 uint16 (blue, green, red, NIR), plus `<chip>_rgb.png` for viewing.
- `chips/masks/<chip>.png`:

| value | class | avg share per chip | chips containing it |
|---|---|---|---|
| 0 | meadow (living Posidonia / dense seagrass) | 30.6% | 73 |
| 1 | bare seabed (sand / rock) | 26.3% | 94 |
| 2 | deep or turbid water | 12.3% | 58 |
| 3 | land | 21.4% | 93 |
| 255 | unknown (ignore) | rest | |

- `chips/preview/`: image | overlay, for checking.
- `chips/index.json`: per-chip class shares. `chips/split.json`: 86 train / 18 val, **split by scene** so val scenes are never seen in training.
- `cluster_map.json`: my cluster→class decision for each scene. `work/*_review.jpg`: the cluster maps I judged.

**How they were made:** land from NDWI + SCL; sun glint removed with NIR; sea pixels smoothed (5×5) and split into 7 colour clusters per scene; each cluster assigned by eye to meadow / bare seabed / deep-turbid / unknown; 256 px chips cut where meadow + bare seabed ≥ 10% and unknown ≤ 35%.

**Known limits:**
- "Meadow" means dark vegetated seabed seen from space. It can include Cymodocea or algae, not only Posidonia.
- Clusters I could not judge confidently were set to unknown (255), especially in Zarzis, Hammamet and Kélibia.
- Reliable only in shallow, clear water (about 0–15 m).

## 3. Rebuild
```
../.venv/bin/python scripts/sam_segments.py drone/images drone/segments
../.venv/bin/python scripts/drone_autolabel.py .
python scripts/s2_fetch.py sentinel2/raw
python scripts/s2_label.py cluster sentinel2/raw sentinel2/work
python scripts/s2_label.py chips sentinel2/raw sentinel2/work sentinel2/cluster_map.json sentinel2/chips 11
```

Dataset licence: TUN-MED-MAR-UAV-LITTER is for non-commercial academic use (CC BY-NC 4.0, © ENSIT–RIFTSI). Sentinel-2: Copernicus open data.
