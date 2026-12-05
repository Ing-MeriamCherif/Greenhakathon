# P3 — Foundation-model contribution: agreement-gated SAM 2 label refinement

## 1. Idea
The annotators' polygons are hand-drawn and often generous: they include sand around caps, bottle necks and thin objects. A model trained on them learns loose outlines. SAM 2 draws much tighter outlines, but it sometimes misreads an object (fabric falls apart into several pieces).

So SAM 2 is used as a **teacher for the training labels only**, and its answer is accepted only when it agrees with the annotator:
1. SAM 2.1-tiny is prompted with the box of each annotator polygon.
2. Its mask replaces the polygon only if **IoU(SAM, annotator) ≥ 0.75** (same object, only the outline changes)…
3. …and if the **largest piece holds ≥ 90 %** of the mask (no fragmented answer).
4. Otherwise, or if SAM's outline is under 16 px, the annotator's polygon is kept.

Only the train labels change (copy-paste images included). Images, val and test labels stay exactly as delivered, so the evaluation is the same as for P2.

**Why gated, not a full replacement:** on 150 images the median IoU between SAM 2 and the annotators is 0.90. The val/test labels keep the annotators' style, so replacing everything blindly could move the model away from what it is scored against.

## 2. Result of the refinement (full train set)
18,294 of 19,302 outlines refined (**94.8 %**): 982 kept for low agreement, 26 kept because SAM's mask was fragmented. 39 min on an RTX 3050 laptop GPU.

| Class | Objects | Refined | Share |
|---|---|---|---|
| Cardboard | 2,140 | 2,080 | 97.2 % |
| Fabrics | 2,141 | 1,992 | 93.0 % |
| Glass | 2,179 | 2,130 | 97.8 % |
| Metal | 2,145 | 2,129 | 99.3 % |
| Other | 2,138 | 1,878 | 87.8 % |
| Plastic | 6,419 | 6,096 | 95.0 % |
| Wood | 2,140 | 1,989 | 92.9 % |

IoU between SAM 2 and the annotator, all objects:

| IoU | Objects | Share |
|---|---|---|
| 0.9–1.0 | 11,228 | 58.2 % |
| 0.8–0.9 | 6,142 | 31.8 % |
| 0.7–0.8 | 1,427 | 7.4 % |
| < 0.7 | 505 | 2.6 % |

"Other" and fabrics are refined least: they have the loosest shapes, and SAM disagrees most with the annotators there. Examples: `data/litter_p3_sam_labels/refine_examples.jpg` (green = annotator, magenta = SAM 2).

## 3. Why it suits drone images
- Litter on a beach is small, thin and often shiny on bright sand. A few pixels of extra sand in a label are a large part of a small object's mask, so loose outlines cost a lot of mask mAP50-95.
- SAM 2 is used offline, on the training labels only. The deployed model is still YOLO26n-seg: no extra cost on the Raspberry Pi.

## 4. Experiment
- Same notebook, settings and seeds as P2 (`kaggle/p3_sam.ipynb`); only the train labels differ.
- Ablation: no balancing (1 seed) → + copy-paste balancing (P2, 3 seeds) → + SAM 2 labels (P3, 3 seeds).
- Table: `python p3/compare.py <abl> <p2> <p3>` writes `reports/p3/ablation.md`.

## 5. Results
To fill once the Kaggle runs finish (`reports/p3/ablation.md`).

## 6. Reproduce
```
python p3/sam_refine.py data/litter_p1 data/litter_p3_sam_labels --iou-min 0.75 --sam labeling/weights/sam2.1_t.pt
cd data && zip -r litter_p3_sam_labels.zip litter_p3_sam_labels
```
Then upload the zip as a Kaggle dataset and run `kaggle/p3_sam.ipynb` with both datasets as inputs.
