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

def nvidia_stats():
    if platform.system() != "Windows" or not shutil.which("nvidia-smi"):
        return ("NVIDIA telemetry unavailable (nvidia-smi not found)", None, None, None, None)
    try:
        result=subprocess.run(["nvidia-smi","--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=3,check=False,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if result.returncode != 0 or not result.stdout.strip(): return ("NVIDIA telemetry unavailable",None,None,None,None)
        parts=[part.strip() for part in result.stdout.strip().splitlines()[0].split(",")]
        def num(value):
            try: return float(value)
            except ValueError: return None
        if len(parts)<5: return ("NVIDIA telemetry unavailable",None,None,None,None)
        return (parts[0],num(parts[1]),num(parts[2]),num(parts[3]),num(parts[4]))
    except (OSError,subprocess.SubprocessError,IndexError): return ("NVIDIA telemetry unavailable",None,None,None,None)

def get_snapshot():
    memory=psutil.virtual_memory()
    disk=psutil.disk_usage("C:\\\\" if platform.system()=="Windows" else "/")
    name,gpu,temp,vram_used,vram_total=nvidia_stats()
    return SystemSnapshot(psutil.cpu_percent(interval=None),memory.percent,memory.used/(1024**3),memory.total/(1024**3),disk.percent,disk.used/(1024**3),disk.total/(1024**3),name,gpu,temp,vram_used,vram_total)

def running_games():
    rows=[]
    excluded={"explorer.exe","chrome.exe","msedge.exe","discord.exe","steam.exe","epicgameslauncher.exe","searchhost.exe"}
    for proc in psutil.process_iter(["name","pid","memory_info"]):
        try:
            name=proc.info.get("name") or ""
            if name.lower().endswith(".exe") and name.lower() not in excluded:
                mem=proc.info["memory_info"].rss/(1024**2) if proc.info["memory_info"] else 0
                rows.append((name,int(proc.info["pid"]),mem))
        except (psutil.NoSuchProcess,psutil.AccessDenied,psutil.ZombieProcess): continue
    return sorted(rows,key=lambda item:item[2],reverse=True)

def top_processes(limit=8):
    rows=[]
    for proc in psutil.process_iter(["name","memory_info"]):
        try:
            info=proc.info
            mem=info["memory_info"].rss/(1024**2) if info["memory_info"] else 0.0
            rows.append((info.get("name") or "Unknown",proc.cpu_percent(None),mem))
        except (psutil.NoSuchProcess,psutil.AccessDenied,psutil.ZombieProcess): continue
    return sorted(rows,key=lambda row:row[2],reverse=True)[:limit]
