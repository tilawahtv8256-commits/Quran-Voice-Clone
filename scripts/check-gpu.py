#!/usr/bin/env python3
"""
GPU and Hardware Detection Script for Islamic Video Studio.
Detects GPU capability, CUDA support, PyTorch status, and CPU cores.
Writes results to data/gpu.json.
"""

import os
import sys
import json
import shutil
import subprocess
import platform

def detect_hardware():
    info = {
        "platform": platform.platform(),
        "python_version": sys.version,
        "cpu_count": os.cpu_count() or 1,
        "has_cuda": False,
        "gpu_name": None,
        "torch_installed": False,
        "torch_version": None,
        "device_type": "cpu",
        "warnings": []
    }

    # 1. Check PyTorch
    try:
        import torch
        info["torch_installed"] = True
        info["torch_version"] = torch.__version__
        if torch.cuda.is_available():
            info["has_cuda"] = True
            info["device_type"] = "cuda"
            info["gpu_name"] = torch.cuda.get_device_name(0)
            info["cuda_device_count"] = torch.cuda.device_count()
    except ImportError:
        info["warnings"].append("PyTorch is not installed in the active Python environment.")

    # 2. Check nvidia-smi if torch didn't detect CUDA
    if not info["has_cuda"]:
        nvidia_smi = shutil.which("nvidia-smi")
        if nvidia_smi:
            try:
                res = subprocess.run([nvidia_smi, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                                     capture_output=True, text=True, timeout=5)
                if res.returncode == 0 and res.stdout.strip():
                    info["gpu_name"] = res.stdout.strip().split("\n")[0]
                    info["warnings"].append(f"NVIDIA GPU detected ({info['gpu_name']}), but PyTorch with CUDA is not installed. CPU fallback will be used.")
            except Exception as e:
                pass

    if not info["has_cuda"]:
        info["warnings"].append("Running on CPU. AI voice generation will use CPU or cloud/local stub engine.")

    # Write output to data/gpu.json
    workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(workspace_root, "data")
    os.makedirs(data_dir, exist_ok=True)
    out_file = os.path.join(data_dir, "gpu.json")

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)

    print(f"Hardware diagnostics saved to {out_file}:")
    print(json.dumps(info, indent=2))
    return info

if __name__ == "__main__":
    detect_hardware()
