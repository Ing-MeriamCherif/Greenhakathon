# ===== CELL 1: dependencies (safe for Kaggle: never upgrades torch / numpy / opencv) =====
import subprocess, sys, importlib, importlib.metadata as md

def ver(p):
    try: return md.version(p)
    except md.PackageNotFoundError: return None

# Freeze what Kaggle already has, so pip cannot replace it
FREEZE = ["torch", "torchvision", "torchaudio", "numpy", "opencv-python", "opencv-python-headless",
          "opencv-contrib-python", "pillow", "scipy", "matplotlib", "pandas", "protobuf", "polars"]
cons = [f"{p}=={ver(p)}" for p in FREEZE if ver(p)]
open("/tmp/constraints.txt", "w").write("\n".join(cons))
torch_before = ver("torch")

def pip(*args):
    return subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", *args]).returncode == 0

if not pip("ultralytics==8.4.227", "-c", "/tmp/constraints.txt"):
    print("Constrained install failed -> installing ultralytics without deps and only what is missing")
    pip("--no-deps", "ultralytics==8.4.227")
    for mod, pkg in [("thop", "ultralytics-thop>=2.2.4"), ("polars", "polars"), ("pynvml", "nvidia-ml-py"),
                     ("httpx", "httpx"), ("ultralytics_platform", "ultralytics-platform"), ("psutil", "psutil"),
                     ("cv2", "opencv-python-headless")]:
        try: importlib.import_module(mod)
        except ImportError: pip(pkg, "-c", "/tmp/constraints.txt") or pip("--no-deps", pkg)

import torch, ultralytics
assert ver("torch") == torch_before, f"torch changed {torch_before} -> {ver('torch')}"
print("ultralytics", ultralytics.__version__, "| torch", torch.__version__, "| CUDA", torch.cuda.is_available(),
      "|", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "NO GPU: turn on GPU T4 in Settings")
