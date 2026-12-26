from __future__ import annotations

import csv
import shutil
import subprocess
import tempfile
import time
from collections import deque
from pathlib import Path
from statistics import mean
import psutil

class PresentMonCapture:
    """Collects actual frame presentation intervals using the official PresentMon CLI."""
    def __init__(self) -> None:
        self.process: subprocess.Popen | None = None
        self.csv_path: Path | None = None
        self.frame_times: deque[float] = deque(maxlen=2400)
        self.process_name: str | None = None
        self.error: str | None = None

    @staticmethod
    def executable() -> str | None:
        local = Path(__file__).resolve().parent.parent / "tools" / "PresentMon.exe"
        if local.is_file():
            return str(local)
        return shutil.which("PresentMon.exe") or shutil.which("PresentMon")

    def start(self, process_name: str) -> bool:
        self.stop()
        exe = self.executable()
        if not exe:
            self.error = "PresentMon bulunamadı. tools/PresentMon.exe konumuna ekleyin."
            return False
        safe = "".join(c for c in process_name if c.isalnum() or c in "._-") or "game"
        self.csv_path = Path(tempfile.gettempdir()) / f"respawn-{safe}-{int(time.time())}.csv"
        self.frame_times.clear()
        self.process_name = process_name
        try:
            self.process = subprocess.Popen(
                [exe, "--process_name", process_name, "--output_file", str(self.csv_path), "--no_console_stats"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self.error = None
            return True
        except OSError as exc:
            self.error = f"PresentMon başlatılamadı: {exc}"
            self.process = None
            return False

    def poll(self) -> dict[str, float | int | str | None]:
        if self.process and self.process.poll() is not None:
            self.error = f"PresentMon sonlandı (kod {self.process.returncode}). ETW erişimi için yönetici izni gerekebilir."
            self.process = None
        if self.csv_path and self.csv_path.exists():
            try:
                with self.csv_path.open("r", encoding="utf-8-sig", newline="") as stream:
                    rows = list(csv.DictReader(stream))
                values = []
                for row in rows:
                    raw = next((row.get(key) for key in ("MsBetweenPresents", "msBetweenPresents", "msBetweenPresents") if row.get(key)), None)
                    try:
                        ms = float(raw) if raw and raw.upper() != "NA" else 0.0
                        if 0.1 <= ms <= 1000:
                            values.append(ms)
                    except (ValueError, AttributeError):
                        continue
                self.frame_times.clear()
                self.frame_times.extend(values[-2400:])
            except (OSError, UnicodeError, csv.Error):
                pass
        intervals = list(self.frame_times)
        if len(intervals) < 5:
            return {"fps": None, "avg_fps": None, "low_1": None, "frametime": None, "samples": len(intervals), "process": self.process_name}
        fps_values = sorted(1000.0 / interval for interval in intervals)
        slowest_count = max(1, round(len(fps_values) * 0.01))
        return {
            "fps": 1000.0 / intervals[-1],
            "avg_fps": mean(1000.0 / interval for interval in intervals),
            "low_1": mean(fps_values[:slowest_count]),
            "frametime": intervals[-1],
            "samples": len(intervals),
            "process": self.process_name,
        }

    def stop(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None
        self.process_name = None
