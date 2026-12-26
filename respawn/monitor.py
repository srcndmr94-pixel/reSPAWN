from __future__ import annotations
import platform
import shutil
import subprocess
from dataclasses import dataclass
import psutil

@dataclass(frozen=True)
class SystemSnapshot:
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_percent: float
    disk_used_gb: float
    disk_total_gb: float
    gpu_name: str

def _gpu_name() -> str:
    if platform.system() != "Windows" or not shutil.which("nvidia-smi"):
        return "GPU bilgisi için üretici aracı bulunamadı"
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=2, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return result.stdout.strip().splitlines()[0] if result.returncode == 0 and result.stdout.strip() else "NVIDIA GPU algılanamadı"
    except (OSError, subprocess.SubprocessError, IndexError):
        return "GPU bilgisi alınamadı"

def get_snapshot() -> SystemSnapshot:
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\")
    return SystemSnapshot(
        cpu_percent=psutil.cpu_percent(interval=None),
        memory_percent=memory.percent,
        memory_used_gb=memory.used / (1024 ** 3),
        memory_total_gb=memory.total / (1024 ** 3),
        disk_percent=disk.percent,
        disk_used_gb=disk.used / (1024 ** 3),
        disk_total_gb=disk.total / (1024 ** 3),
        gpu_name=_gpu_name(),
    )

def top_processes(limit: int = 8) -> list[tuple[str, float, float]]:
    rows: list[tuple[str, float, float]] = []
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            info = proc.info
            memory = info["memory_info"].rss / (1024 ** 2) if info["memory_info"] else 0.0
            rows.append((info.get("name") or "Bilinmeyen", proc.cpu_percent(None), memory))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return sorted(rows, key=lambda row: row[2], reverse=True)[:limit]
