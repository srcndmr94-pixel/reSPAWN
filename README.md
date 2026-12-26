# reSPAWN

**Windows Performance & Gaming Optimization Suite**

reSPAWN is a Windows 10/11 desktop utility for monitoring system performance and applying cautious, reversible maintenance actions.

## Current foundation
- Dark black/red desktop interface.
- Live CPU, memory and disk monitoring.
- Process overview.
- Safe temporary-file cleanup (user temp folder only; files older than 24 hours; skips files that cannot be removed).
- Activity log and confirmation before cleanup.
- No registry edits, service disabling, driver changes or hidden background tweaks.

## Requirements
- Windows 10/11 (64-bit)
- Python 3.11+

## Run from source
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Build Windows executable
```powershell
python -m pip install pyinstaller
pyinstaller --noconfirm --clean --windowed --name reSPAWN --collect-all PySide6 main.py
```
The executable will be created in `dist\reSPAWN\` (one-folder build).

## Safety
Optimization actions are explicit and limited to documented operations. Review the action summary before applying changes. System-wide tuning features will only be added with clear explanations, backups where applicable, and rollback support.

## License
MIT
