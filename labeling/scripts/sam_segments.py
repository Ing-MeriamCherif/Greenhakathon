"""Run SAM2-tiny 'segment everything' on drone images (GPU) and save a segment-id map per image."""
import glob, os, sys, time, numpy as np, torch
from ultralytics import SAM
src, out = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
os.makedirs(out, exist_ok=True)
model = SAM(os.path.join(os.path.dirname(__file__), '..', 'weights', 'sam2.1_t.pt'))
for p in sorted(glob.glob(f"{src}/*.jpg"))[:limit]:
    name = os.path.splitext(os.path.basename(p))[0]
    if os.path.exists(f"{out}/{name}.npy"): continue
    t = time.time()
    r = model(p, device=0, verbose=False, imgsz=1024)[0]
    seg = np.zeros(r.orig_shape, np.uint16)
    if r.masks is not None:
        m = r.masks.data.cpu().numpy().astype(bool)
        order = np.argsort(-m.reshape(len(m), -1).sum(1))  # big first, small ones paint on top
        for k, i in enumerate(order, 1):
            seg[m[i]] = k
    np.save(f"{out}/{name}.npy", seg)
    print(name, int(seg.max()), 'segs', f"{time.time()-t:.1f}s", flush=True)
    torch.cuda.empty_cache()
