#!/usr/bin/env python3
"""Benchmark the pipeline on this board, to pick the live settings.

  python bench.py                      # coast sizes 644/448/364 + YOLO (.pt and NCNN if present) at 640/416
  python bench.py --quick              # only the Pi preset (coast 364, YOLO 416)

Prints milliseconds per frame and peak memory for each part. Runs one model at a time to stay inside 1 GB.
"""
import argparse, gc, glob, os, resource, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'models'))
W = os.path.join(HERE, '..', 'models', 'weights')


def peak_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024


def frames(n):
    fs = sorted(glob.glob(os.path.join(HERE, '..', 'web', 'public', 'data', 'drone', '*.jpg')))[:n]
    if not fs: sys.exit('no frames found in web/public/data/drone')
    return [np.asarray(Image.open(f).convert('RGB')) for f in fs]


def timed(fn, ims, warm=1):
    for im in ims[:warm]: fn(im)
    t = []
    for im in ims[warm:]:
        t0 = time.perf_counter(); fn(im); t.append((time.perf_counter() - t0) * 1000)
    return np.median(t)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--quick', action='store_true'); ap.add_argument('--n', type=int, default=6)
    ap.add_argument('--threads', type=int, default=os.cpu_count())
    a = ap.parse_args()
    os.environ.setdefault('OMP_NUM_THREADS', str(a.threads))
    import torch; torch.set_num_threads(a.threads)
    ims = frames(a.n)
    print(f'{len(ims)} frames, {a.threads} threads, torch {torch.__version__}', flush=True)

    from coast_seg import CoastSeg
    for size in ([364] if a.quick else [644, 448, 364]):
        seg = CoastSeg(os.path.join(W, 'coast_head.pt'), device='cpu', size=size)
        print(f'coast  {size:>3}px : {timed(seg.predict, ims):7.0f} ms   peak RSS {peak_mb()} MiB', flush=True)
        del seg; gc.collect()

    from ultralytics import YOLO
    models = [('pt', os.path.join(W, 'litter_yolo26s-seg.pt'))]
    nc = os.path.join(HERE, 'export', 'litter_yolo26s-seg_ncnn_model')
    if os.path.isdir(nc): models.append(('ncnn', nc))
    for kind, path in models:
        m = YOLO(path, task='segment')
        for sz in ([416] if a.quick or kind == 'ncnn' else [640, 416]):
            f = lambda im: m.predict(np.ascontiguousarray(im[:, :, ::-1]), imgsz=sz, conf=0.55, device='cpu', verbose=False)
            print(f'litter {kind:>4} {sz}px : {timed(f, ims):7.0f} ms   peak RSS {peak_mb()} MiB', flush=True)
        del m; gc.collect()


if __name__ == '__main__':
    main()
