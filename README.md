# VRXFILE CPU Monitor

A lightweight, always-on-top Windows hardware telemetry monitor built with Python (`Tkinter`) and styled after an aviation instrument panel. It displays real-time system utilization, temperatures, fan speeds, used disk space, and a composite system summary as scalable analog dial gauges with digital readouts underneath, plus a unified multi-parameter live graph view and 6 selectable interface themes.

## Features

- **Always-On-Top & Minimize Protection** — Anchored at `(0, 0)` with selectable window sizes (`800×480`, `1024×600` default, `1280×720`, `1280×800`, `1920×1080`), stays above other windows and resists minimizing (including `Win+D` / `Win+M`), without closing open dropdown menus or flashing dialogs.
- **6 Selectable Interface Themes** — Header theme dropdown selector (or press `T` to cycle) restyles the entire cockpit interface, aviation gauges, and live graph palette across **Dark** (night cockpit), **Light** (daylight avionics), **GTA (Miami)** (80s neon synthwave), **Fallout (Pip-Boy)** (green CRT phosphor terminal), **Metro 2033** (underground bunker brass & Nixie-tube amber), and **Umbrella Corporation** (Raccoon City Hive obsidian & crimson).
- **5 Switchable Instrument Screens** (click tabs or press keys `1`–`5`):
  1. **Utilization** — Airspeed indicators for CPU, RAM, GPU, Disk Read/Write, and Network Down/Up.
  2. **Temperatures** — Fuel temperature gauges (`°C`) for CPU, Motherboard, RAM, GPU, and Storage sensors (automatically excluding static SSD `Warning`/`Critical` threshold values).
  3. **Fans** — Tachometers (`RPM` / `%`) for CPU, motherboard (SuperIO/EC), AIO/fan controllers, PSU, and GPU fans, with automatic PWM (`Control %`) fallback when RPM tachometers are unavailable.
  4. **Disks** — Fuel quantity gauges (`E — 1/4 — 1/2 — 3/4 — F`) showing used disk space with high-usage warnings (`≥ 80%` amber, `≥ 90%` red).
  5. **Summary** — 6 composite system-wide indicators:
     - **Overall PC Load Index** (`%`, weighted across CPU, RAM, GPU, Disk I/O, and Network I/O)
     - **Average Temperature** (`°C` across all active hardware sensors)
     - **Average Fan Speed** (`RPM` / `%` across all active fans)
     - **Cooling Efficiency** (`%`, balancing thermal headroom, system load, and fan strain)
     - **Total Disk Usage** (`%` and GB used across all mounted partitions)
     - **Total Power Draw** (`W`, read from PSU/CPU/GPU power sensors via LHM/WMI/NVML with automatic estimation fallback)
- **Live Graph Mode** — Toggle between aviation gauges and a real-time multi-parameter line graph (`Graph` / `Gauges` button or `G` key) plotting the active tab's telemetry series with a side color legend.
- **Dynamic Auto-Sizing Layout** — Automatically computes the optimal grid and scales every gauge or graph legend so all items fit on one screen without scrollbars.
- **Multi-Source Sensor Backend** — Reads hardware temperatures, fan speeds, loads, and power draw directly via `LibreHardwareMonitorLib.dll` (`pythonnet` 3.x compatible enum handling and resilient `SubHardware` SuperIO/EC traversal), with automatic WMI fallback (`root\LibreHardwareMonitor`, `root\OpenHardwareMonitor`, and `root\CIMV2` `Win32_Fan` via `.NET System.Management`), `NVML` GPU load/temp/power/multi-fan fallback for NVIDIA GPUs, and `psutil` for CPU, memory, disk, and network metrics.
- **Automatic Tab Switching & Live Clock** — Built-in Auto toggle switch with selectable cycling intervals (`1 s`, `2 s`, `5 s`, `10 s` default, `30 s`, `45 s`, `60 s`, `90 s`, `180 s`, `300 s`) across all 5 tabs (works in both Gauge and Graph modes), plus a live main-window digital clock (`HH:MM:SS`) and date (`DD.MM.YYYY`).
- **Configurable & Multilingual (11 Languages)** — Refresh interval selector (`100 ms` – `10 s`), instant language dropdown selector supporting **Russian (`RU`)**, **English (`EN`)**, **German (`DE`)**, **French (`FR`)**, **Italian (`IT`)**, **Spanish (`ES`)**, **Polish (`PL`)**, **Chinese Simplified (`ZH`)**, **Hebrew (`HE`)**, **Arabic (`AR`)**, and **Persian (`FA`)** (or press `L` to cycle), and automatic UAC elevation on Windows.

## Requirements

- Windows 10 / 11 (64-bit)
- Python 3.9+ (with built-in `tkinter`)
- **Administrator privileges** — Required to read low-level CPU, motherboard, RAM, storage, power, and fan sensors.
- **PawnIO Driver** — Must be installed on the system for kernel-level sensor access (download from [https://pawnio.eu/](https://pawnio.eu/)).
- **Required DLL files** (from [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor)) placed in the **same folder** as `VRXFILE-CPU-monitor.py`:
  - `BlackSharp.Core.dll`
  - `DiskInfoToolkit.dll`
  - `HidSharp.dll`
  - `LibreHardwareMonitorLib.dll`
  - `RAMSPDToolkit-NDD.dll`
  - `System.Memory.dll`
  - `System.Numerics.Vectors.dll`
  - `System.Runtime.CompilerServices.Unsafe.dll`

## Installation

```bash
pip install -r requirements.txt
```

> **Windows Note:** If you downloaded the DLL files from the internet, make sure they are not blocked by Windows (right-click each `.dll` file → **Properties** → check **Unblock** if present) so `pythonnet` can load them.

## Usage

```bash
python VRXFILE-CPU-monitor.py
```

- On launch, the app automatically requests Administrator privileges (UAC) to unlock full motherboard, CPU, power, and fan telemetry.
- Pass `--no-elevate` to run without triggering a UAC prompt:
  ```bash
  python VRXFILE-CPU-monitor.py --no-elevate
  ```
- Use keys `1`–`5` to switch instrument screens, press `G` to toggle Graph mode, press `T` to cycle through all 6 themes, or pick a language from the blue header dropdown (press `L` to cycle through all 11 languages).

## Troubleshooting Motherboard & CPU Fans

If only GPU fans appear while CPU and motherboard fans are missing on Windows 10/11:

1. **Run as Administrator** — Motherboard SuperIO / Embedded Controller chips require elevated privileges (GPU drivers expose sensors in user mode, so GPU fans appear even without admin rights).
2. **Use a Recent `LibreHardwareMonitorLib.dll` (PawnIO)** — On Windows 11 with Memory Integrity (HVCI) or Windows Defender enabled, the legacy `WinRing0` driver may be blocked. Use a current LibreHardwareMonitor release with PawnIO support (keep all required companion DLLs in the same folder).
3. **Background WMI Fallback** — Alternatively, running the standalone `LibreHardwareMonitor.exe` or `OpenHardwareMonitor.exe` as Administrator allows the monitor to automatically read CPU and motherboard fans via WMI (`root\LibreHardwareMonitor` / `root\OpenHardwareMonitor`).

## Project Structure

- `VRXFILE-CPU-monitor.py` — Main Tkinter application, 6-theme engine (`Dark`, `Light`, `GTA (Miami)`, `Fallout (Pip-Boy)`, `Metro 2033`, `Umbrella Corporation`), WinAPI pin/anti-minimize guard, multi-source telemetry collector (LHM + WMI + NVML + psutil), scalable aviation gauge widgets, 5th composite Summary screen, and live multi-parameter graph panel.
- `requirements.txt` — Python dependencies (`psutil`, `pythonnet`, `clr-loader`, `nvidia-ml-py`).
- `README.md` — Project documentation.

## Credits & Author

- **Generated with:** Google AI Studio (Neon 4)
- **Author:** Rostislav Varzar (`vrxfile@mail.ru`, `vrxfile1987@gmail.com`)
- **Version:** `1.0.0`
