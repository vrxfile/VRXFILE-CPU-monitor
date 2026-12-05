# VRXFILE CPU Monitor

A lightweight, always-on-top Windows hardware telemetry monitor built with Python (`Tkinter`) and styled after an aviation instrument panel. It displays real-time system utilization, temperatures, fan speeds, and used disk space as scalable analog dial gauges with digital readouts underneath, plus a unified multi-parameter live graph view.

## Features

- **Always-On-Top & Minimize Protection** — Anchored at `(0, 0)` with selectable window sizes (`800×480`, `1024×600` default, `1280×720`, `1280×800`, `1920×1080`), stays above other windows and resists minimizing (including `Win+D` / `Win+M`), without closing open dropdown menus or flashing dialogs.
- **4 Switchable Instrument Screens** (click tabs or press keys `1`–`4`):
  1. **Utilization** — Airspeed indicators for CPU, RAM, GPU, Disk Read/Write, and Network Down/Up.
  2. **Temperatures** — Fuel temperature gauges (`°C`) for CPU, Motherboard, RAM, GPU, and Storage sensors.
  3. **Fans** — Tachometers (`RPM` / `%`) for system, pump, and GPU fans.
  4. **Disk Used Space** — Fuel quantity gauges (`E — 1/4 — 1/2 — 3/4 — F`) with high-usage warnings (`≥ 80%` amber, `≥ 90%` red).
- **Live Graph Mode** — Toggle between aviation gauges and a real-time multi-parameter line graph (`Graph` / `Gauges` button or `G` key) plotting all telemetry series simultaneously with a side color legend.
- **Dynamic Auto-Sizing Layout** — Automatically computes the optimal grid and scales every gauge or graph legend so all items fit on one screen without scrollbars.
- **Direct Sensor Backend** — Reads hardware sensors directly via `LibreHardwareMonitorLib.dll` (`pythonnet`), with `NVML` fallback for NVIDIA GPUs and `psutil` for CPU, memory, disk, and network metrics.
- **Configurable & Bilingual** — Refresh interval selector (`100 ms` – `10 s`), instant `RU` / `EN` language switch, and automatic UAC elevation on Windows.

## Requirements

- Windows 10 / 11 (64-bit)
- Python 3.9+ (with built-in `tkinter`)
- `LibreHardwareMonitorLib.dll` (from [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor)) placed in the same folder as `VRXFILE-CPU-monitor.py` or inside a `libs/` subfolder

## Installation

```bash
pip install -r requirements.txt
```

> **Windows Note:** If you downloaded `LibreHardwareMonitorLib.dll` from the internet, right-click the file → **Properties** → check **Unblock** so `pythonnet` can load it.

## Usage

```bash
python VRXFILE-CPU-monitor.py
```

- On launch, the app automatically requests Administrator privileges (UAC) to unlock full motherboard, CPU, and fan telemetry.
- Pass `--no-elevate` to run without triggering a UAC prompt:
  ```bash
  python VRXFILE-CPU-monitor.py --no-elevate
  ```
- Use keys `1`–`4` to switch instrument screens, or press `G` to toggle Graph mode.

## Project Structure

- `VRXFILE-CPU-monitor.py` — Main Tkinter application, WinAPI pin/anti-minimize guard, telemetry collector, scalable aviation gauge widgets, and live multi-parameter graph panel.
- `requirements.txt` — Python dependencies (`psutil`, `pythonnet`, `clr-loader`, `nvidia-ml-py`).
- `README.md` — Project documentation.

## Credits & Author

- **Generated with:** Google AI Studio (Neon 4)
- **Author:** Rostislav Varzar (`vrxfile@mail.ru`, `vrxfile1987@gmail.com`)
- **Version:** `1.0.0`
