from __future__ import annotations
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class CleanupResult:
    scanned: int
    removed: int
    reclaimed_bytes: int
    skipped: int

def cleanup_user_temp(min_age_hours: int = 24) -> CleanupResult:
    """Delete old regular files only inside the current user's temp directory.
    Directories and symbolic links are never removed; inaccessible files are skipped.
    """
    root = Path(tempfile.gettempdir()).resolve()
    cutoff = time.time() - min_age_hours * 3600
    scanned = removed = skipped = reclaimed = 0
    if not root.is_dir():
        return CleanupResult(0, 0, 0, 0)
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        dirs[:] = [d for d in dirs if not (Path(current) / d).is_symlink()]
        for filename in files:
            path = Path(current) / filename
            scanned += 1
            try:
                if path.is_symlink() or not path.is_file():
                    skipped += 1
                    continue
                stat = path.stat()
                if stat.st_mtime > cutoff:
                    skipped += 1
                    continue
                size = stat.st_size
                path.unlink()
                removed += 1
                reclaimed += size
            except OSError:
                skipped += 1
    return CleanupResult(scanned, removed, reclaimed, skipped)
