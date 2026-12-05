# P1 — Data preparation (TUN-MED-MAR-UAV-LITTER)

## 1. The data
- Official Roboflow export, version 1 (`anas-aouadi-28tuc/...`, CC BY 4.0), format YOLO26 segmentation polygons.
- 9,539 drone tiles of 640×640 px, 7 classes, 20,767 objects. Official split: train 7,624 / valid 475 / test 1,440.
- Three sources, all drone images, recognisable by file name: video frames (`frame_N_patch_x_y`, 6,611), DJI photo tiles (`renamed_DJI_N_tile_r_c`, 2,243), single images (`N`, 684).
- About 26% of the tiles (2,465) are rotated copies made by the uploader (black corners).
- Object sizes (clean train, COCO definition): 3.4% small (< 32² px), 59.3% medium, 37.3% large.

## 2. Data leakage in the official split, and how we handled it
**Finding:** 1,423 of the 1,440 official test tiles come from a video frame or photo that also has tiles in train/valid. 529 have an almost identical train image. Removing the redundant images from one side would leave 17 test images, or 1,320 of 8,099 training images. So a filter after the split cannot work.

**Grouped split** (`p1/make_split.py`, seed 0):
- We pool official train + valid (8,099 tiles). The official test (1,440) is kept apart, never trained on, for the submission format only.
- Every tile gets its source (frame N, photo N, image N). Neighbouring sources form a block: 60 frame numbers (20 sampled frames), 10 DJI numbers or 10 image numbers.
- Blocks linked by a near-duplicate image are merged (4 merges). Near-duplicates are found with two fingerprints: a 32×32 thumbnail for plain copies, and a rotation-invariant polar FFT for rotated or flipped copies. The thresholds are calibrated on the dataset's own rotated copies: these score 0.95–0.99, while unrelated images score at most 0.92 at the 99th percentile.
- Whole blocks are assigned to train / val / test (about 80/10/10). The assignment is chosen among 3,000 random draws as the one whose val/test class mix is closest to the pool.
- A gap removes train/val tiles within ±9 frame numbers, ±4 photo numbers or ±2 image numbers of a val/test source: 588 tiles (7.3%).

**Gate** (`p1/gate.py`, must pass before training): 0 shared sources, 0 neighbouring sources and 0 near-duplicates between train and val/test. The closest test↔train pair scores 0.929 and shows different objects on similar sand (`data/p1_split/gate_closest_pairs.jpg`). **PASS** on the split, and again on the final balanced dataset, copy-paste images included.

| Set | Images | Objects | Cardboard | Fabrics | Glass | Metal | Other | Plastic | Wood |
|---|---|---|---|---|---|---|---|---|---|
| Train (clean, before balancing) | 5,894 | 13,221 | 837 | 1,768 | 1,270 | 901 | 1,351 | 6,419 | 675 |
| Val (clean) | 814 | 1,443 | 155 | 118 | 184 | 71 | 148 | 712 | 55 |
| Test (clean, never seen) | 803 | 1,751 | 143 | 214 | 127 | 86 | 180 | 886 | 115 |
| Official test (kept apart) | 1,440 | 3,291 | 237 | 427 | 283 | 218 | 328 | 1,618 | 180 |

## 3. Balancing (mandatory), train only
**Method:** copy-paste of rare-class objects (`p1/balance.py`, seed 0).
- Each object is cut along its polygon, then transformed: rotation 0–360°, scale 0.8–1.2, flip, brightness ±10%.
- It is pasted onto train tiles that hold at most 2 objects and no plastic, covering at most 2% of any labelled object.
- Every class is raised to at least max/3 objects. Plastic is neither removed nor added.

**Why not repeat whole images:** plastic appears in most tiles, so repeating images with rare classes would add plastic too.

**Result:**
- 1,192 copy-paste tiles, which brings the training set to 7,086 images and 19,304 objects.
- Max/min ratio: **9.5 → 3.0**.

| Train | Cardboard | Fabrics | Glass | Metal | Other | Plastic | Wood |
|---|---|---|---|---|---|---|---|
| Before | 837 | 1,768 | 1,270 | 901 | 1,351 | 6,419 | 675 |
| After | 2,140 | 2,141 | 2,179 | 2,145 | 2,140 | 6,419 | 2,140 |

Val and test are left unbalanced, so they measure the real class mix. `lists/train_original.txt` lists the train set without copy-paste, for the balancing ablation (P3).

## 4. Mask quality control
- **Automatic** (`label_checks.json`, all 25,789 objects across all sets, including copy-paste):
  - 0 images without a label, 0 polygons with fewer than 3 points, 0 out of the image, 0 bad class ids;
  - 6 tiny polygons (< 16 px²);
  - 35 objects labelled twice with the same class, and 20 labelled twice with conflicting classes (e.g. Wood + Cardboard, Glass + Plastic). That is about 0.2% of the objects.
- These label errors are kept as published: val and test labels must stay official, and 0.2% in train has no measurable effect.
- **Visual:** `mask_check_1..4_*.jpg` show 48 random train/val/test images with their masks, and `copy_paste_check.jpg` shows 12 balanced images. The polygons follow the object outlines closely.
- Seen during the visual check: some litter in the original tiles is not labelled (e.g. a white foam block in `cp_00637`'s background), and the classes of crushed items are ambiguous (Cardboard vs Plastic vs Metal).

## 5. Reproduce
```
.venv/bin/python p1/make_split.py dataset-hackathon-official-yolo-26/official data/p1_split --seed 0
.venv/bin/python p1/gate.py data/p1_split
.venv/bin/python p1/balance.py data/p1_split dataset-hackathon-official-yolo-26/official data/litter_p1 --ratio 3 --seed 0
for s in train val test; do ls -d "$PWD/data/litter_p1/$s/images/"* > data/litter_p1/lists/$s.txt; done
.venv/bin/python p1/gate.py data/litter_p1/lists
.venv/bin/python p1/stats_and_check.py dataset-hackathon-official-yolo-26/official data/litter_p1 reports/p1
```
Output dataset for training: `data/litter_p1/` (`data.yaml`, train/val/test/test_official).
