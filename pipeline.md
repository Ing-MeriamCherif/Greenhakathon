# CoastEye: technical pipeline

```
Drone image (RGB, + thermal if available)
 ├─► 1. YOLO26-seg ───────────► litter outlines + class + confidence      (SmallTrash-Net)
 ├─► 2. Coast segmentation ───► sand / rock / water / Posidonia           (Coastal-FoundationSeg)
 │      ▲ trained on labels made with SAM
 └─► 3. PosidoniaGuard ───────► detect Posidonia (dead / alive / plastic inside)
                                + decide each zone: MACHINE / HUMAN / PROTECT / RECOVER
                                        │
                              4. GeoJSON map + dashboard
```

In one sentence: YOLO finds the litter, SAM teaches the model to recognise Posidonia and the coast, and the guard decides who cleans what and what stays protected.

## 1. Litter detection (SmallTrash-Net)
- **Model:** YOLO26s-seg (compare with YOLO11s-seg on the same split and keep the better one on the held-out beach). Train it on the dataset's 7 classes: Cardboard, Fabrics, Glass, Metal, Other, Plastic, Wood. The labels are already YOLO segmentation polygons, so no conversion is needed.
- **Training:** image size 1024, on Kaggle or Colab GPU, never on the laptop. Split the data **by beach**, so you can show results on a beach the model never saw.
- **Small objects:** use **SAHI** at inference. It cuts each image into 640 px tiles with 20% overlap, so tiny caps and fragments aren't lost when the image is shrunk.
- **Output:** for each piece of litter, its mask (exact outline), class and confidence.
- YOLO-seg already outputs exact outlines, so SAM isn't needed for litter. **YOLO-detect + SAM** is an optional comparison for a foundation-model slide; it's slower, and SAM is weak on objects only a few pixels wide.

## 2. Coast segmentation (Coastal-FoundationSeg), where SAM comes in
The dataset doesn't label Posidonia, sand or rock, so you create those labels.

**2a. Making labels with SAM, 2–3 person-hours:**
1. Ask Grounding DINO or OWLv2 for "seaweed pile", "rocks", "sea water", "sand". They return rough boxes.
2. Give the boxes to **SAM 2**, which draws precise masks.
3. A person corrects the masks in CVAT or Label Studio (both have a SAM click-to-segment mode).
4. Target 80–100 images that mix sandy, rocky and Posidonia scenes.

**2b. Segmentation model:**
- Either **frozen DINOv2 or DINOv3 features plus a small trained head** (linear or UperNet), which learns from few labels and trains fast, or a fine-tuned **SegFormer-B2**.
- Classes: `sand, rock, water, posidonia_dead, posidonia_live, other`.

**2c. Optional:** run SAM 2 again on the predicted masks, using their boxes and points as prompts, to sharpen the edges of the Posidonia piles.

**Telling live from dead Posidonia:**
- **Live** is under water: darker green patches inside the water class, only visible in shallow water.
- **Dead** is above the waterline: brown or grey piles on sand.
- **Thermal**, if available, may help separate wet seagrass from plastic. Treat that as a quick test, not something to count on.

## 3. PosidoniaGuard: detect, then decide
PosidoniaGuard has two parts:
1. **Detection (the AI part):** find the Posidonia and tell dead from alive (dead piles on the beach, living meadow in shallow water), plus the plastic trapped inside the piles. This comes from the Posidonia classes of step 2 and the litter masks of step 1 that fall inside the piles.
2. **Decision (the guard part):** classify each zone as MACHINE, HUMAN, PROTECT or RECOVER.

The decision works like this:
1. Lay the litter masks on top of the coast map.
2. For each piece of litter, find what's underneath it and around it (a 1 m ring around the mask).
3. Cut the image into a grid of cells (1 m² or 5×5 m), using the ground resolution worked out from the flight altitude and camera.
4. Decide each cell:

```python
def decide(cell):
    if cell.has("posidonia_live"):
        return "PROTECT"                      # living meadow: never touched
    if cell.has("posidonia_dead"):
        if cell.flagged_obstruction:          # set by the operator: harbour, ramp, entrance
            return "RECOVER"                  # clean it, then reuse or sell it
        if cell.litter_density > T:           # plastic trapped in the pile
            return "HUMAN"                    # hand-pick the plastic only
        return "PROTECT"                      # clean pile: leave it as the shield
    if cell.litter_count > 0:
        if cell.majority in ("rock", "water") or cell.near("posidonia", 1.0):
            return "HUMAN"                    # machines can't go there
        return "MACHINE"                      # litter on open sand
    return "CLEAN"
```

## 4. Output
- Each cell becomes a **GeoJSON** polygon. The images are georeferenced, and the ground control points were Ghdhabna, Mahdia, Rejiche, Chebba and Chaabna.
- A **Streamlit + folium** dashboard shows the coloured map:
  - 🔵 machine
  - 🟠 human
  - 🟢 protect
  - 🟣 recover
- It also shows a GPS pick list for the human crews, and summary numbers: items per m², plastic share, and m² of Posidonia protected.

## 5. Evaluation, for the jury or a leaderboard
- **Litter:** mask mAP overall, **recall by object size** (small, medium, large), and the score on a held-out beach.
- **Coast segmentation:** mIoU per class, including IoU on Posidonia.
- **Decisions:** check about 50 cells by hand, and report the share where the AI chose the same action as a human would.

## Laptop vs cloud
- **Kaggle or Colab:** all training, and SAM labelling at scale.
- **Laptop:** ONNX inference on a few demo images, plus the dashboard. Results for the demo images can be computed in advance.

## To ask the organizers at kickoff
- What exactly is the PosidoniaGuard task, and how is it scored?
