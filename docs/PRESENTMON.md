# PresentMon setup

reSPAWN uses the official PresentMon console application for frame-presentation telemetry.

1. Download the x64 console application from the official [PresentMon releases](https://github.com/GameTechDev/PresentMon/releases).
2. Place the extracted executable at `tools/PresentMon.exe` in the reSPAWN project folder, or add it to PATH.
3. Launch reSPAWN, open **Oyun Performansı**, scan running processes, select the game and start measurement.
4. If ETW access is denied, close reSPAWN and retry with appropriate Windows permissions.

FPS and %1 Low are derived from captured frame intervals. Display latency and input-to-photon latency are not claimed unless a supported sensor provides them.

Official documentation: https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md
