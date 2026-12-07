from __future__ import annotations

import shutil
import subprocess
from typing import Any

import psutil


def gpu_metrics() -> dict[str, Any]:
    """GPU/VRAM via nvidia-smi, sonst klar 'nicht verfügbar'."""
    if shutil.which("nvidia-smi") is None:
        return {
            "available": False,
            "message": "nicht verfügbar (kein nvidia-smi)",
            "gpus": [],
        }
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if result.returncode != 0:
            return {
                "available": False,
                "message": "nicht verfügbar (nvidia-smi Fehler)",
                "gpus": [],
            }
        gpus = []
        for line in result.stdout.strip().splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 4:
                continue
            name, util, mem_used, mem_total = parts[:4]
            gpus.append(
                {
                    "name": name,
                    "gpu_util_percent": float(util),
                    "vram_used_mb": float(mem_used),
                    "vram_total_mb": float(mem_total),
                }
            )
        return {"available": True, "message": "ok", "gpus": gpus}
    except Exception as exc:  # noqa: BLE001
        return {
            "available": False,
            "message": f"nicht verfügbar ({exc})",
            "gpus": [],
        }


def system_resources() -> dict[str, Any]:
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.0),
        "ram_percent": vm.percent,
        "ram_used_gb": round(vm.used / (1024**3), 2),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "disk_percent": disk.percent,
        "disk_free_gb": round(disk.free / (1024**3), 2),
        "gpu": gpu_metrics(),
    }