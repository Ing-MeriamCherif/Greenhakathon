"""Fetch Sentinel-2 L2A crops (B02,B03,B04,B08 at 10 m, SCL resampled) for Tunisian coastal sites
from the public Earth Search STAC (AWS, no account), using gdal_translate on the COGs.
Usage: python s2_fetch.py <outdir>"""
import json, os, sys, subprocess, urllib.request
import numpy as np
from PIL import Image
OUT = sys.argv[1]
SITES = {
    'kerkennah':   [11.05, 34.62, 11.25, 34.75],
    'chebba':      [11.03, 35.15, 11.20, 35.30],
    'mahdia':      [11.00, 35.45, 11.15, 35.58],
    'monastir':    [10.78, 35.66, 10.95, 35.82],
    'djerba_west': [10.68, 33.70, 10.90, 33.90],
    'zarzis':      [11.05, 33.45, 11.25, 33.62],
    'hammamet':    [10.52, 36.30, 10.75, 36.42],
    'kelibia':     [11.02, 36.76, 11.20, 36.90],
}
BANDS = ['blue', 'green', 'red', 'nir', 'scl']
ENV = dict(os.environ, GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2')

def search(bb):
    body = json.dumps({"collections": ["sentinel-2-l2a"], "bbox": bb,
                       "datetime": "2025-05-01T00:00:00Z/2026-10-15T23:59:59Z",
                       "query": {"eo:cloud_cover": {"lt": 3}}, "limit": 100}).encode()
    req = urllib.request.Request("https://earth-search.aws.element84.com/v1/search", data=body, headers={"Content-Type": "application/json"})
    fs = json.load(urllib.request.urlopen(req, timeout=60))['features']
    fs = [f for f in fs if f['properties']['datetime'][5:7] in ('05', '06', '07', '08', '09', '10')]
    fs.sort(key=lambda f: (f['properties'].get('s2:nodata_pixel_percentage', 100), f['properties']['eo:cloud_cover']))
    return fs

def crop(href, bb, dst, size=None):
    cmd = ['timeout', '240', 'gdal_translate', '-q', '-projwin_srs', 'EPSG:4326', '-projwin', str(bb[0]), str(bb[3]), str(bb[2]), str(bb[1])]
    if size: cmd += ['-outsize', str(size[1]), str(size[0]), '-r', 'nearest']
    return subprocess.run(cmd + ['/vsicurl/' + href, dst], env=ENV, capture_output=True).returncode == 0

ONLY = sys.argv[2:]
for site, bb in SITES.items():
    if ONLY and site not in ONLY: continue
    got, seen = 0, set()
    for f in search(bb):
        d = f['properties']['datetime'][:10]
        if d in seen: continue
        seen.add(d); name = f"{site}_{d}"
        if os.path.exists(f"{OUT}/{name}.npz"):
            got += 1; print(site, d, 'exists', flush=True)
            if got >= 2: break
            continue
        tmp = []; shape = None; ok = True
        for b in BANDS:
            t = f"{OUT}/_{name}_{b}.tif"
            if not crop(f['assets'][b]['href'], bb, t, shape): ok = False; break
            a = np.asarray(Image.open(t)) if False else None
            import rasterio
            with rasterio.open(t) as r:
                arr = r.read(1); tr = r.transform; crs = r.crs.to_string()
            shape = shape or arr.shape
            tmp.append(arr); os.remove(t)
            if b == 'blue' and (arr == 0).mean() > 0.01: ok = False; break
        if not ok:
            print(site, d, 'download failed', flush=True); continue
        a = np.stack(tmp)
        if (a[0] == 0).mean() > 0.01:
            print(site, d, 'skip nodata', flush=True); continue
        np.savez_compressed(f"{OUT}/{name}.npz", bands=a.astype(np.uint16), transform=np.array(tr)[:6], crs=crs, bbox=np.array(bb))
        rgb = np.clip(np.stack([a[2], a[1], a[0]], -1) / 1500.0 * 255, 0, 255).astype(np.uint8)
        Image.fromarray(rgb).save(f"{OUT}/{name}_rgb.png")
        print(site, d, a.shape, flush=True)
        got += 1
        if got >= 2: break
