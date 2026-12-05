# P3 scripts

| Script | What it does |
|---|---|
| `sam_refine.py` | Refines the train masks with SAM 2, keeping SAM's outline only when it agrees with the annotator (IoU ≥ 0.75, one clean piece). Writes `train/labels/`, `refine_stats.json`, `refine_examples.jpg`. |
| `compare.py` | Builds the ablation table (no balancing → P2 → P3) and the per-class gain from the Kaggle `*_summary.json` files. |

Order:
1. `python p3/sam_refine.py data/litter_p1 data/litter_p3_sam_labels` (needs `labeling/weights/sam2.1_t.pt`, about 40 min on a laptop GPU).
2. Zip `data/litter_p3_sam_labels/` and upload it as a Kaggle dataset.
3. Run `kaggle/p3_sam.ipynb` and `kaggle/ablation_no_balancing.ipynb` on Kaggle (see `kaggle/README.md`).
4. Put the results zips in `results/`, then `python p3/compare.py results/abl/abl_no_balancing_summary.json results/p2/p2_baseline_summary.json results/p3/p3_sam_summary.json`.

Method and numbers: `reports/p3/P3_method.md`.
