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
    gpu_percent: float | None
    gpu_temp_c: float | None
    vram_used_mb: float | None
    vram_total_mb: float | None

def nvidia_stats() -> tuple[str, float | None, float | None, float | None, float | None]:
    if platform.system() != "Windows" or not shutil.which("nvidia-smi"):
        return ("NVIDIA telemetry unavailable (nvidia-smi not found)", None, None, None, None)
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0 or not result.stdout.strip():
            return ("NVIDIA telemetry unavailable", None, None, None, None)
        parts = [p.strip() for p in result.stdout.strip().splitlines()[0].split(",")]
        if len(parts) < 5:
            return ("NVIDIA telemetry unavailable", None, None, None, None)
        def number(value: str) -> float | None:
            try:
                return float(value)
            except ValueError:
                return None
        return (parts[0], number(parts[1]), number(parts[2]), number(parts[3]), number(parts[4]))
    except (OSError, subprocess.SubprocessError, IndexError):
        return ("NVIDIA telemetry unavailable", None, None, None, None)

def get_snapshot() -> SystemSnapshot:
    memory = psutil.virtual_memory()
    disk_root = "C:\\\\" if platform.system() == "Windows" else "/"
    disk = psutil.disk_usage(disk_root)
    gpu_name, gpu_percent, gpu_temp, vram_used, vram_total = nvidia_stats()
    return SystemSnapshot(
        cpu_percent=psutil.cpu_percent(interval=None),
        memory_percent=memory.percent,
        memory_used_gb=memory.used / (1024 ** 3),
        memory_total_gb=memory.total / (1024 ** 3),
        disk_percent=disk.percent,
        disk_used_gb=disk.used / (1024 ** 3),
        disk_total_gb=disk.total / (1024 ** 3),
        gpu_name=gpu_name, gpu_percent=gpu_percent, gpu_temp_c=gpu_temp,
        vram_used_mb=vram_used, vram_total_mb=vram_total,
    )

def running_games() -> list[tuple[str, int, float]]:
    rows = []
    for proc in psutil.process_iter(["name", "pid", "memory_info"]):
        try:
            name = proc.info.get("name") or ""
            if name.lower().endswith(".exe") and name.lower() not in {
                "explorer.exe", "chrome.exe", "msedge.exe", "discord.exe",
                "steam.exe", "epicgameslauncher.exe", "searchhost.exe"
            }:
                mem = proc.info["memory_info"].rss / (1024 ** 2) if proc.info["memory_info"] else 0
                rows.append((name, int(proc.info["pid"]), mem))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return sorted(rows, key=lambda item: item[2], reverse=True)

def top_processes(limit: int = 8) -> list[tuple[str, float, float]]:
    rows = []
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            info = proc.info
            memory = info["memory_info"].rss / (1024 ** 2) if info["memory_info"] else 0.0
            rows.append((info.get("name") or "Unknown", proc.cpu_percent(None), memory))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return sorted(rows, key=lambda row: row[2], reverse=True)[:limit]
