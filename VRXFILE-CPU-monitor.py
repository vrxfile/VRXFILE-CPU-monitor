# -*- coding: utf-8 -*-
"""
System Hardware Monitor GUI (Tkinter / Windows)
Direct sensor backend via LibreHardwareMonitorLib.dll (pythonnet) + Auto UAC Elevation
Author: Rostislav Varzar
Email: vrxfile@mail.ru, vrxfile1987@gmail.com
Version: 1.0.0
"""

import ctypes
from ctypes import wintypes
import datetime
import math
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from typing import Dict, List, Optional, Tuple

import psutil

# Optional pythonnet for direct access to LibreHardwareMonitorLib.dll
try:
    import clr
    HAS_CLR = True
except ImportError:
    HAS_CLR = False

# Fallback NVIDIA driver (used if LibreHardwareMonitorLib.dll is unavailable)
try:
    import pynvml
    HAS_NVML = True
except ImportError:
    HAS_NVML = False


APP_VERSION = "1.0.0"
AUTHOR_NAME = "Rostislav Varzar"
AUTHOR_EMAILS = "vrxfile@mail.ru, vrxfile1987@gmail.com"

# Strict cockpit palette: black, blue, red, white (+ aviation instrument accents)
COLORS = {
    "bg": "#000000",          # Main black background
    "panel_bg": "#050A14",    # Deep dark-blue panel background
    "bar_bg": "#0D1A33",      # Scale track background
    "border": "#0066CC",      # Blue borders
    "accent": "#0088FF",      # Bright blue accent
    "accent_dark": "#003D80", # Dark blue (hover / active selection)
    "text": "#FFFFFF",        # Primary white text
    "text_dim": "#99CCFF",    # Secondary light-blue text
    "danger": "#FF2222",      # Red (critical values / warnings)
    "danger_bg": "#990000",   # Red exit button background
    "danger_act": "#CC0000",  # Red active button background
    "bezel_bg": "#08101E",    # Aviation gauge housing
    "dial_bg": "#03070F",     # Gauge dial face
    "lcd_bg": "#02050B",      # Digital readout box under the needle
    "warn": "#FFAA00",        # Amber warning arc on scale
    "screw": "#1E3A5F",       # Corner mounting screws
    "led_off": "#16243A",     # Inactive warning indicator LED
}

# WinAPI constants to block minimizing (including Win+D) and keep the window always on top
GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_MAXIMIZEBOX = 0x00010000
WS_MINIMIZEBOX = 0x00020000
WS_EX_TOPMOST = 0x00000008
SC_MINIMIZE = 0xF020
SC_MAXIMIZE = 0xF030
MF_BYCOMMAND = 0x00000000
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040
SW_RESTORE = 9
SW_SHOWNOACTIVATE = 4
GUI_INMENUMODE = 0x00000004
GUI_POPUPMENUMODE = 0x00000010

# Base aviation gauge proportions for dynamic scaling
GAUGE_BASE_W = 224.0
GAUGE_BASE_H = 198.0
GAUGE_ASPECT = GAUGE_BASE_W / GAUGE_BASE_H

REFRESH_OPTIONS_MS = [100, 250, 500, 1000, 2000, 5000, 10000]
WINDOW_SIZE_OPTIONS: List[Tuple[int, int]] = [
    (800, 480),
    (1024, 600),
    (1280, 720),
    (1280, 800),
    (1920, 1080),
]
DEFAULT_WINDOW_SIZE: Tuple[int, int] = (1024, 600)

# High-contrast line palette for real-time multi-parameter graph mode
GRAPH_HISTORY_LEN = 60
GRAPH_PALETTE: List[str] = [
    "#00B4FF", "#FF4D4D", "#00E676", "#FFB300", "#D580FF", "#FF6EC7",
    "#26F7FD", "#FF7043", "#B2FF59", "#FFE57F", "#40C4FF", "#FF5252",
    "#69F0AE", "#EA80FC", "#FFAB40", "#80D8FF", "#FF80AB", "#CCFF90",
    "#FFD180", "#84FFFF", "#B388FF", "#FF9E80", "#A7FFEB", "#FFFFFF",
]

TRANSLATIONS = {
    "ru": {
        "window_title": f"Монитор системы v{APP_VERSION}",
        "header_title": f"МОНИТОР СИСТЕМЫ v{APP_VERSION}",
        "size_label": "Размер:",
        "refresh_label": "Обновление:",
        "btn_graph": "График",
        "btn_gauges": "Приборы",
        "btn_lang": "Язык: RU",
        "btn_about": "Об авторе",
        "btn_exit": "Выход",
        "tab_load": "1. ЗАГРУЗКА",
        "tab_temp": "2. ТЕМПЕРАТУРЫ",
        "tab_fans": "3. ВЕНТИЛЯТОРЫ",
        "tab_disks": "4. ЗАНЯТО НА ДИСКАХ",
        "sec_load": "ЗАГРУЗКА СИСТЕМЫ (СПИДОМЕТРЫ)",
        "sec_temp": "ТЕМПЕРАТУРЫ ДАТЧИКОВ (ТЕМПЕРАТУРА ТОПЛИВА, °C)",
        "sec_fans": "СКОРОСТЬ ВЕНТИЛЯТОРОВ (ТАХОМЕТРЫ, RPM)",
        "sec_disks": "ЗАНЯТОЕ МЕСТО НА ДИСКАХ (ДАТЧИКИ ТОПЛИВА)",
        "sec_graph": "ГРАФИК ВСЕХ ПАРАМЕТРОВ (0–100%)",
        "graph_legend": "ЛЕГЕНДА ЦВЕТОВ",
        "graph_scale_hint": "Шкала 0–100% | 0–120°C | 0–4000 RPM | 0–250/10 МБ/с",
        "cat_cpu": "CPU",
        "cat_mobo": "Мат. плата",
        "cat_ram": "Память",
        "cat_gpu": "GPU",
        "cat_storage": "Накопитель",
        "cat_other": "Датчик",
        "lbl_cpu_total": "CPU Общая",
        "lbl_ram_usage": "ОЗУ (RAM)",
        "lbl_gpu_load": "GPU Загрузка",
        "lbl_disk_read": "Диски: Чтение",
        "lbl_disk_write": "Диски: Запись",
        "lbl_net_down": "Сеть: Приём",
        "lbl_net_up": "Сеть: Отдача",
        "lbl_used_of": "Занято из",
        "lbl_disk_used_short": "Занято",
        "unit_ms": "мс",
        "unit_s": "с",
        "unit_gb": "ГБ",
        "unit_mb_s": "МБ/с",
        "unit_kb_s": "КБ/с",
        "unit_mhz": "МГц",
        "no_temp_data": "Датчики температур не найдены.\nПроверьте LibreHardwareMonitorLib.dll\nи запуск от имени администратора.",
        "no_fan_data": "Вентиляторы не найдены.\nПроверьте LibreHardwareMonitorLib.dll\nи запуск от имени администратора.",
        "no_disk_data": "Разделы дисков не найдены.",
        "no_gpu_data": "Нет данных GPU",
        "status_source": "Источник:",
        "status_updated": "Обновлено:",
        "warn_no_admin": "Нет прав администратора (часть датчиков недоступна)",
        "warn_no_clr": "Не установлен pythonnet (pip install pythonnet)",
        "warn_no_dll": "Не найден LibreHardwareMonitorLib.dll рядом со скриптом",
        "warn_dll_err": "Ошибка загрузки DLL (проверьте «Разблокировать» в свойствах)",
        "warn_lhm_driver": "Нет доступа к датчикам мат. платы (проверьте PawnIO / Defender / права адм.)",
        "about_title": "Об авторе",
        "about_prog": "Монитор аппаратных ресурсов Windows",
        "about_author": "Автор:",
        "about_email": "Эл. почта:",
        "about_ver": "Версия программы:",
        "about_close": "Закрыть",
    },
    "en": {
        "window_title": f"System Monitor v{APP_VERSION}",
        "header_title": f"SYSTEM MONITOR v{APP_VERSION}",
        "size_label": "Size:",
        "refresh_label": "Refresh:",
        "btn_graph": "Graph",
        "btn_gauges": "Gauges",
        "btn_lang": "Lang: EN",
        "btn_about": "About",
        "btn_exit": "Exit",
        "tab_load": "1. UTILIZATION",
        "tab_temp": "2. TEMPERATURES",
        "tab_fans": "3. FANS",
        "tab_disks": "4. DISK USED SPACE",
        "sec_load": "SYSTEM UTILIZATION (AIRSPEED INDICATORS)",
        "sec_temp": "TEMPERATURE SENSORS (FUEL TEMP GAUGES, °C)",
        "sec_fans": "FAN SPEEDS (TACHOMETERS, RPM)",
        "sec_disks": "DISK USED SPACE (FUEL QUANTITY GAUGES)",
        "sec_graph": "ALL PARAMETERS TELEMETRY GRAPH (0–100%)",
        "graph_legend": "COLOR LEGEND",
        "graph_scale_hint": "Scale 0–100% | 0–120°C | 0–4000 RPM | 0–250/10 MB/s",
        "cat_cpu": "CPU",
        "cat_mobo": "Motherboard",
        "cat_ram": "RAM",
        "cat_gpu": "GPU",
        "cat_storage": "Storage",
        "cat_other": "Sensor",
        "lbl_cpu_total": "CPU Total",
        "lbl_ram_usage": "Memory (RAM)",
        "lbl_gpu_load": "GPU Load",
        "lbl_disk_read": "Disk Read",
        "lbl_disk_write": "Disk Write",
        "lbl_net_down": "Network Down",
        "lbl_net_up": "Network Up",
        "lbl_used_of": "Used of",
        "lbl_disk_used_short": "Used",
        "unit_ms": "ms",
        "unit_s": "s",
        "unit_gb": "GB",
        "unit_mb_s": "MB/s",
        "unit_kb_s": "KB/s",
        "unit_mhz": "MHz",
        "no_temp_data": "No temperature sensors detected.\nCheck LibreHardwareMonitorLib.dll\nand run as Administrator.",
        "no_fan_data": "No fans detected.\nCheck LibreHardwareMonitorLib.dll\nand run as Administrator.",
        "no_disk_data": "No disk partitions detected.",
        "no_gpu_data": "No GPU data",
        "status_source": "Backend:",
        "status_updated": "Updated:",
        "warn_no_admin": "Not running as Admin (some sensors unavailable)",
        "warn_no_clr": "pythonnet is missing (pip install pythonnet)",
        "warn_no_dll": "LibreHardwareMonitorLib.dll not found next to script",
        "warn_dll_err": "DLL load failed (check file Properties -> Unblock)",
        "warn_lhm_driver": "Motherboard sensor driver blocked (check PawnIO / Defender / Admin)",
        "about_title": "About",
        "about_prog": "Windows Hardware Telemetry Monitor",
        "about_author": "Author:",
        "about_email": "Email:",
        "about_ver": "Version:",
        "about_close": "Close",
    },
}


class GUITHREADINFO(ctypes.Structure):
    """WinAPI structure used to detect open dropdown/popup menus."""

    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate_if_needed() -> None:
    """Automatically restart with Administrator privileges (UAC) via ShellExecuteW."""
    if sys.platform != "win32":
        return
    if is_admin() or "--no-elevate" in sys.argv:
        return

    extra_args = [arg for arg in sys.argv[1:] if arg != "--no-elevate"]
    extra_args.append("--no-elevate")

    if getattr(sys, "frozen", False):
        executable = sys.executable
        args = extra_args
    else:
        executable = sys.executable
        script_path = os.path.abspath(__file__)
        args = [script_path] + extra_args

    params = subprocess.list2cmdline(args)
    working_dir = os.getcwd()

    try:
        # SW_SHOWNORMAL = 1; return value > 32 indicates the elevated process launched
        result = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            executable,
            params,
            working_dir,
            1,
        )
        if result > 32:
            sys.exit(0)
    except Exception:
        # Continue without admin privileges if UAC is declined or fails
        pass


def enum_to_name(val) -> str:
    """Safely resolve a .NET/pythonnet enum or Python enum value to its member name."""
    if val is None:
        return ""
    # In pythonnet 3.x, str(enum) may return an integer string or '<Enum.Member ...>';
    # calling .ToString() invokes the underlying .NET Enum.ToString() -> 'Fan', 'Temperature', etc.
    try:
        to_str = getattr(val, "ToString", None)
        if callable(to_str):
            text = str(to_str()).strip()
            if text and not text.isdigit():
                return text.split(".")[-1].strip()
    except Exception:
        pass
    name = getattr(val, "name", None)
    if isinstance(name, str) and name:
        return name.strip()
    text = str(val).strip()
    if "." in text:
        text = text.split(".")[-1]
    return text.strip("<> ")


def find_lhm_dll() -> Optional[str]:
    """Locate LibreHardwareMonitorLib.dll next to the script, in libs/, PyInstaller bundle, or common folders."""
    candidates: List[str] = []

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = sys._MEIPASS  # type: ignore[attr-defined]
        candidates.append(os.path.join(meipass, "LibreHardwareMonitorLib.dll"))
        candidates.append(os.path.join(meipass, "libs", "LibreHardwareMonitorLib.dll"))

    base_dir = os.path.dirname(os.path.abspath(__file__))
    cwd = os.getcwd()
    search_dirs = [
        base_dir,
        os.path.join(base_dir, "libs"),
        cwd,
        os.path.join(cwd, "libs"),
    ]
    for env_var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root_dir = os.environ.get(env_var)
        if root_dir:
            search_dirs.append(os.path.join(root_dir, "LibreHardwareMonitor"))
    search_dirs.append(r"C:\LibreHardwareMonitor")

    for folder in search_dirs:
        candidates.append(os.path.join(folder, "LibreHardwareMonitorLib.dll"))

    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def format_interval(ms: int, lang: str) -> str:
    t = TRANSLATIONS[lang]
    if ms < 1000:
        return f"{ms} {t['unit_ms']}"
    return f"{ms // 1000} {t['unit_s']}"


def format_window_size(width: int, height: int) -> str:
    return f"{width}×{height}"


def truncate_text(text: str, max_len: int) -> str:
    if max_len < 4:
        return text[:max_len]
    if len(text) <= max_len:
        return text
    return text[: max_len - 2] + ".."


def compute_best_grid(
    count: int,
    avail_w: int,
    avail_h: int,
    gap: int = 6,
) -> Tuple[int, int, int, int]:
    """
    Compute the optimal (cols, rows) grid and dynamic widget size (gauge_w, gauge_h)
    so that all `count` gauges fit on a single screen without scrollbars.
    """
    if count <= 0:
        return 1, 1, 224, 198

    usable_w = max(120, avail_w)
    usable_h = max(100, avail_h)

    best_score: Tuple[float, int, int] = (-1.0, -999999, 0)
    best_result = (1, count, 120, 100)

    for cols in range(1, count + 1):
        rows = math.ceil(count / cols)
        cell_w = (usable_w - gap * (cols - 1)) / cols
        cell_h = (usable_h - gap * (rows - 1)) / rows
        if cell_w <= 20 or cell_h <= 20:
            continue

        scale = min(cell_w / GAUGE_BASE_W, cell_h / GAUGE_BASE_H)
        wasted = cols * rows - count
        # Prioritize maximum gauge scale, then fewest empty grid cells
        score = (round(scale, 4), -wasted, cols)
        if score > best_score:
            best_score = score
            gw = max(56, min(int(cell_w), int(round(GAUGE_BASE_W * scale))))
            gh = max(50, min(int(cell_h), int(round(GAUGE_BASE_H * scale))))
            best_result = (cols, rows, gw, gh)

    return best_result


def extract_graph_series(snap: Dict, lang: str) -> List[Tuple[str, str, float, str]]:
    """
    Extract all telemetry parameters normalized to 0..100% for the unified multi-line graph.
    Returns a list of (key, label, normalized_pct, display_value).
    """
    t = TRANSLATIONS[lang]
    items: List[Tuple[str, str, float, str]] = []

    def norm(val: float, max_val: float) -> float:
        if max_val <= 0:
            return 0.0
        return max(0.0, min(100.0, (val / max_val) * 100.0))

    cpu_pct = float(snap.get("cpu_percent", 0.0))
    items.append(("load:cpu", t["lbl_cpu_total"], norm(cpu_pct, 100.0), f"{cpu_pct:.1f}%"))

    ram_pct = float(snap.get("ram_percent", 0.0))
    items.append(("load:ram", t["lbl_ram_usage"], norm(ram_pct, 100.0), f"{ram_pct:.1f}%"))

    for idx, (name, val) in enumerate(snap.get("gpu_loads", [])):
        v = float(val)
        items.append((f"load:gpu:{idx}:{name}", name, norm(v, 100.0), f"{v:.1f}%"))

    r_mbs = float(snap.get("disk_read_mbs", 0.0))
    w_mbs = float(snap.get("disk_write_mbs", 0.0))
    items.append(("load:disk_r", t["lbl_disk_read"], norm(r_mbs, 250.0), f"{r_mbs:.1f} {t['unit_mb_s']}"))
    items.append(("load:disk_w", t["lbl_disk_write"], norm(w_mbs, 250.0), f"{w_mbs:.1f} {t['unit_mb_s']}"))

    rx_kbs = float(snap.get("net_down_kbs", 0.0))
    tx_kbs = float(snap.get("net_up_kbs", 0.0))
    rx_mbs = rx_kbs / 1024.0
    tx_mbs = tx_kbs / 1024.0
    rx_txt = f"{rx_mbs:.1f} {t['unit_mb_s']}" if rx_kbs >= 1024.0 else f"{rx_kbs:.0f} {t['unit_kb_s']}"
    tx_txt = f"{tx_mbs:.1f} {t['unit_mb_s']}" if tx_kbs >= 1024.0 else f"{tx_kbs:.0f} {t['unit_kb_s']}"
    items.append(("load:net_rx", t["lbl_net_down"], norm(rx_mbs, 10.0), rx_txt))
    items.append(("load:net_tx", t["lbl_net_up"], norm(tx_mbs, 10.0), tx_txt))

    temps = snap.get("temps", {})
    for cat_key in ("cpu", "mobo", "ram", "gpu", "storage", "other"):
        for idx, (name, val) in enumerate(temps.get(cat_key, [])):
            v = float(val)
            items.append((f"temp:{cat_key}:{idx}:{name}", name, norm(v, 120.0), f"{v:.1f}°C"))

    for idx, (name, val) in enumerate(snap.get("fans", [])):
        v = float(val)
        if "(%)" in name:
            items.append((f"fan:{idx}:{name}", name, norm(v, 100.0), f"{v:.0f}%"))
        else:
            items.append((f"fan:{idx}:{name}", name, norm(v, 4000.0), f"{v:.0f} RPM"))

    for dev, used_pct, _used_gb, _total_gb in snap.get("disks", []):
        v = float(used_pct)
        items.append((f"disk:{dev}", f"{dev} ({t['lbl_disk_used_short']})", norm(v, 100.0), f"{v:.0f}%"))

    return items


class TelemetryCollector:
    """Background worker thread collecting telemetry directly via LibreHardwareMonitorLib.dll."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._interval_sec = 1.0
        self._thread: Optional[threading.Thread] = None

        self._is_admin = is_admin()
        self._lhm_computer = None
        self._lhm_sensor_types: Dict[str, object] = {}
        self._lhm_warn_key: str = ""
        self._dll_dir_handle = None

        self._wmi_searcher_cls = None
        self._wmi_failed_ns: set = set()

        self._nvml_ready = False
        self._nvml_count = 0

        self._prev_time = time.perf_counter()
        self._prev_disk = psutil.disk_io_counters()
        self._prev_net = psutil.net_io_counters()

        psutil.cpu_percent(interval=None)

        self._snapshot: Dict = {
            "backend": "psutil",
            "warn_key": "",
            "timestamp": "--:--:--",
            "cpu_percent": 0.0,
            "cpu_freq": 0.0,
            "ram_percent": 0.0,
            "ram_used_gb": 0.0,
            "ram_total_gb": 0.0,
            "disks": [],
            "disk_read_mbs": 0.0,
            "disk_write_mbs": 0.0,
            "net_down_kbs": 0.0,
            "net_up_kbs": 0.0,
            "gpu_loads": [],
            "temps": {
                "cpu": [],
                "mobo": [],
                "ram": [],
                "gpu": [],
                "storage": [],
                "other": [],
            },
            "fans": [],
        }

    def set_interval_ms(self, ms: int) -> None:
        self._interval_sec = max(0.1, ms / 1000.0)

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def get_snapshot(self) -> Dict:
        with self._lock:
            return dict(self._snapshot)

    def _init_lhm(self) -> None:
        """Load LibreHardwareMonitorLib.dll and open the hardware sensor session."""
        if not HAS_CLR:
            self._lhm_warn_key = "warn_no_clr"
            return

        dll_path = find_lhm_dll()
        if not dll_path:
            self._lhm_warn_key = "warn_no_dll"
            return

        try:
            dll_dir = os.path.dirname(dll_path)
            if dll_dir not in sys.path:
                sys.path.insert(0, dll_dir)
            if hasattr(os, "add_dll_directory"):
                try:
                    self._dll_dir_handle = os.add_dll_directory(dll_dir)
                except Exception:
                    pass

            try:
                clr.AddReference(dll_path)
            except Exception:
                clr.AddReference("LibreHardwareMonitorLib")

            from LibreHardwareMonitor import Hardware  # type: ignore[import-not-found]

            # Cache native .NET SensorType enum values so comparisons work across pythonnet 2.x/3.x
            sensor_type_enum = getattr(Hardware, "SensorType", None)
            if sensor_type_enum is not None:
                for member in ("Temperature", "Fan", "Control", "Load"):
                    val = getattr(sensor_type_enum, member, None)
                    if val is not None:
                        self._lhm_sensor_types[member] = val

            computer = Hardware.Computer()
            for flag_name, flag_val in (
                ("IsCpuEnabled", True),
                ("IsGpuEnabled", True),
                ("IsMemoryEnabled", True),
                ("IsMotherboardEnabled", True),
                ("IsControllerEnabled", True),
                ("IsStorageEnabled", True),
                ("IsPsuEnabled", True),
                ("IsBatteryEnabled", False),
                ("IsNetworkEnabled", False),  # Network is polled faster via psutil
            ):
                if hasattr(computer, flag_name):
                    setattr(computer, flag_name, flag_val)

            computer.Open()

            # Warm-up pass across all Hardware and SubHardware (SuperIO/EC chips often populate RPMs on 2nd update)
            for hw in computer.Hardware:
                self._warmup_lhm_node(hw)

            self._lhm_computer = computer
            self._lhm_warn_key = "" if self._is_admin else "warn_no_admin"
        except Exception:
            self._lhm_computer = None
            self._lhm_warn_key = "warn_dll_err"

    def _warmup_lhm_node(self, hw) -> None:
        """Safely update a hardware node and all SubHardware recursively during initialization."""
        try:
            hw.Update()
        except Exception:
            pass
        try:
            for sub in hw.SubHardware:
                self._warmup_lhm_node(sub)
        except Exception:
            pass

    def _close_lhm(self) -> None:
        if self._lhm_computer is not None:
            try:
                self._lhm_computer.Close()
            except Exception:
                pass
            self._lhm_computer = None
        if self._dll_dir_handle is not None:
            try:
                self._dll_dir_handle.close()
            except Exception:
                pass
            self._dll_dir_handle = None

    def _init_wmi_fallback(self) -> None:
        """Initialize .NET System.Management WMI searcher for fallback fan/temp polling."""
        if not HAS_CLR or sys.platform != "win32":
            return
        try:
            clr.AddReference("System.Management")
            from System.Management import ManagementObjectSearcher  # type: ignore[import-not-found]
            self._wmi_searcher_cls = ManagementObjectSearcher
        except Exception:
            self._wmi_searcher_cls = None

    def _init_nvml(self) -> None:
        if not HAS_NVML:
            return
        try:
            pynvml.nvmlInit()
            self._nvml_count = pynvml.nvmlDeviceGetCount()
            self._nvml_ready = self._nvml_count > 0
        except Exception:
            self._nvml_ready = False

    def _shutdown_nvml(self) -> None:
        if self._nvml_ready:
            try:
                pynvml.nvmlShutdown()
            except Exception:
                pass
            self._nvml_ready = False

    def _is_sensor_type(self, sensor_type, expected_name: str) -> bool:
        expected_enum = self._lhm_sensor_types.get(expected_name)
        if expected_enum is not None:
            try:
                if sensor_type == expected_enum:
                    return True
            except Exception:
                pass
        return enum_to_name(sensor_type).lower() == expected_name.lower()

    def _classify_hw(self, hw_type: str, identifier: str) -> str:
        ht = (hw_type or "").lower()
        ident = (identifier or "").lower()
        if "cpu" in ht or "/intelcpu/" in ident or "/amdcpu/" in ident:
            return "cpu"
        if (
            any(k in ht for k in ("motherboard", "mainboard", "superio", "embedded", "ec"))
            or "/lpc/" in ident
            or "/ec/" in ident
        ):
            return "mobo"
        if (
            any(k in ht for k in ("controller", "cooler", "aio", "water"))
            or any(k in ident for k in ("/nzxt/", "/corsair/", "/aqua", "/kraken/", "/commander/", "/hid/"))
        ):
            return "controller"
        if "psu" in ht or "/psu/" in ident:
            return "psu"
        if "memory" in ht or "ram" in ht or "/ram" in ident:
            return "ram"
        if "gpu" in ht or "nvidia" in ident or "amdgpu" in ident or "intelgpu" in ident:
            return "gpu"
        if "storage" in ht or "hdd" in ht or "/nvme/" in ident or "/hdd/" in ident:
            return "storage"
        return "other"

    @staticmethod
    def _is_primary_fan_name(name: str) -> bool:
        low = name.lower()
        return any(k in low for k in ("cpu", "pump", "aio", "gpu", "water", "opt"))

    @staticmethod
    def _format_fan_label(cat: str, s_name: str) -> str:
        fan_name = s_name.strip() or "Fan"
        low = fan_name.lower()
        if cat == "gpu" and "gpu" not in low:
            return f"GPU {fan_name}"
        if cat == "cpu" and "cpu" not in low:
            return f"CPU {fan_name}"
        if cat == "psu" and "psu" not in low:
            return f"PSU {fan_name}"
        return fan_name

    def _collect_lhm_node(
        self,
        hw,
        parent_cat: Optional[str],
        temps: Dict[str, List[Tuple[str, float]]],
        fans: List[Tuple[str, float]],
        gpu_loads: List[Tuple[str, float]],
        diag: Dict[str, int],
    ) -> None:
        """Recursively update and read sensors of a hardware node and all SubHardware (SuperIO, EC, controllers)."""
        # Do NOT abort on Update() errors: parent Motherboard nodes may throw while SuperIO SubHardware works
        try:
            hw.Update()
        except Exception:
            pass

        hw_type = enum_to_name(getattr(hw, "HardwareType", ""))
        hw_ident = str(getattr(hw, "Identifier", ""))
        hw_name = str(getattr(hw, "Name", ""))

        cat = self._classify_hw(hw_type, hw_ident)
        if cat == "other" and parent_cat:
            cat = parent_cat

        if cat == "mobo":
            diag["mobo_nodes"] = diag.get("mobo_nodes", 0) + 1
            if parent_cat == "mobo":
                diag["mobo_subhw"] = diag.get("mobo_subhw", 0) + 1

        temp_bucket = cat if cat in temps else "other"
        node_rpm_fans: List[Tuple[str, float, float]] = []
        node_ctrl_fans: List[Tuple[str, float]] = []

        try:
            sensors = list(hw.Sensors)
        except Exception:
            sensors = []

        for sensor in sensors:
            raw_val = getattr(sensor, "Value", None)
            if raw_val is None:
                continue
            try:
                val = float(raw_val)
            except (TypeError, ValueError):
                continue
            if not math.isfinite(val):
                continue

            s_type = getattr(sensor, "SensorType", None)
            s_name = str(getattr(sensor, "Name", "")).strip()

            if self._is_sensor_type(s_type, "Temperature"):
                if -20.0 < val < 150.0:
                    label = s_name
                    if temp_bucket in ("gpu", "storage") and hw_name:
                        short_hw = hw_name.split()[0]
                        if short_hw.lower() not in label.lower():
                            label = f"{short_hw} {label}"
                    temps[temp_bucket].append((label, val))

            elif self._is_sensor_type(s_type, "Fan"):
                if val >= 0.0:
                    raw_max = getattr(sensor, "Max", None)
                    try:
                        max_seen = float(raw_max) if raw_max is not None else val
                    except (TypeError, ValueError):
                        max_seen = val
                    fan_name = self._format_fan_label(cat, s_name)
                    node_rpm_fans.append((fan_name, val, max_seen))

            elif self._is_sensor_type(s_type, "Control"):
                if 0.0 <= val <= 100.0 and cat != "gpu":
                    low = s_name.lower()
                    is_fan_ctrl = (
                        cat in ("mobo", "controller", "psu")
                        or any(k in low for k in ("fan", "pump", "cpu", "chassis", "sys", "aio", "opt", "cool", "case"))
                    )
                    if is_fan_ctrl:
                        ctrl_name = self._format_fan_label(cat, s_name)
                        if "(%)" not in ctrl_name:
                            ctrl_name = f"{ctrl_name} (%)"
                        node_ctrl_fans.append((ctrl_name, val))

            elif self._is_sensor_type(s_type, "Load") and cat == "gpu":
                lname = s_name.lower()
                if any(k in lname for k in ("core", "d3d 3d", "memory")):
                    gpu_loads.append((s_name, val))

        # Keep active RPM fans; drop permanently-empty 0 RPM headers when active fans exist on the same chip
        if node_rpm_fans:
            has_active = any(v > 0.0 for _, v, _ in node_rpm_fans)
            has_seen = any(mx > 0.0 for _, _, mx in node_rpm_fans)
            if has_active or has_seen:
                for fname, val, max_seen in node_rpm_fans:
                    if val > 0.0 or max_seen > 0.0 or self._is_primary_fan_name(fname):
                        fans.append((fname, val))
            elif node_ctrl_fans and any(v > 0.0 for _, v in node_ctrl_fans):
                fans.extend(node_ctrl_fans)
            else:
                for fname, val, _max_seen in node_rpm_fans:
                    fans.append((fname, val))
        elif node_ctrl_fans:
            # Fallback to PWM Control (%) sensors when a motherboard/laptop/controller exposes no RPM tachometer
            fans.extend(node_ctrl_fans)

        try:
            sub_list = list(hw.SubHardware)
        except Exception:
            sub_list = []

        for sub in sub_list:
            self._collect_lhm_node(sub, cat, temps, fans, gpu_loads, diag)

    def _collect_wmi_fallback(
        self,
        temps: Dict[str, List[Tuple[str, float]]],
        fans: List[Tuple[str, float]],
    ) -> Optional[str]:
        """
        Query WMI namespaces (root\\LibreHardwareMonitor, root\\OpenHardwareMonitor, root\\CIMV2 Win32_Fan)
        when direct LHM DLL did not return CPU/motherboard fans.
        """
        if self._wmi_searcher_cls is None:
            return None

        # 1. Try running LibreHardwareMonitor / OpenHardwareMonitor WMI providers
        for ns, label in (
            (r"root\LibreHardwareMonitor", "WMI:LHM"),
            (r"root\OpenHardwareMonitor", "WMI:OHM"),
        ):
            if ns in self._wmi_failed_ns:
                continue
            try:
                searcher = self._wmi_searcher_cls(
                    ns,
                    "SELECT Name, SensorType, Value, Identifier FROM Sensor "
                    "WHERE SensorType = 'Fan' OR SensorType = 'Control' OR SensorType = 'Temperature'",
                )
                results = list(searcher.Get())
            except Exception:
                self._wmi_failed_ns.add(ns)
                continue

            if not results:
                continue

            wmi_rpm: List[Tuple[str, float]] = []
            wmi_ctrl: List[Tuple[str, float]] = []
            need_cpu_temp = len(temps["cpu"]) == 0
            need_mobo_temp = len(temps["mobo"]) == 0

            for obj in results:
                try:
                    s_type = str(obj["SensorType"] or "")
                    s_name = str(obj["Name"] or "").strip()
                    ident = str(obj["Identifier"] or "").lower()
                    raw_val = obj["Value"]
                    if raw_val is None:
                        continue
                    val = float(raw_val)
                    if not math.isfinite(val):
                        continue
                except Exception:
                    continue

                is_gpu = any(k in ident for k in ("nvidia", "amdgpu", "intelgpu", "/gpu"))
                if s_type == "Fan" and not is_gpu and val >= 0.0:
                    wmi_rpm.append((s_name or "Fan", val))
                elif s_type == "Control" and not is_gpu and 0.0 <= val <= 100.0:
                    cname = s_name if "(%)" in s_name else f"{s_name or 'Fan'} (%)"
                    wmi_ctrl.append((cname, val))
                elif s_type == "Temperature" and -20.0 < val < 150.0:
                    if need_cpu_temp and ("cpu" in ident):
                        temps["cpu"].append((s_name, val))
                    elif need_mobo_temp and ("/lpc/" in ident or "mainboard" in ident or "motherboard" in ident):
                        temps["mobo"].append((s_name, val))

            chosen = [f for f in wmi_rpm if f[1] > 0.0 or self._is_primary_fan_name(f[0])]
            if not chosen:
                chosen = wmi_rpm or wmi_ctrl
            if chosen:
                fans.extend(chosen)
                return label

        # 2. Fallback to standard Windows ACPI/SMBIOS Win32_Fan
        cimv2 = r"root\CIMV2"
        if cimv2 not in self._wmi_failed_ns:
            try:
                searcher = self._wmi_searcher_cls(cimv2, "SELECT Name, DesiredSpeed FROM Win32_Fan")
                found = False
                for idx, obj in enumerate(searcher.Get()):
                    try:
                        speed = obj["DesiredSpeed"]
                        name = str(obj["Name"] or f"System Fan #{idx + 1}").strip()
                        if speed is not None:
                            val = float(speed)
                            if math.isfinite(val) and val >= 0.0:
                                fans.append((name, val))
                                found = True
                    except Exception:
                        continue
                if found:
                    return "WMI:Win32_Fan"
            except Exception:
                self._wmi_failed_ns.add(cimv2)

        return None

    @staticmethod
    def _deduplicate_fans(fans: List[Tuple[str, float]]) -> List[Tuple[str, float]]:
        """Ensure every fan entry has a unique display name so gauge/graph keys never collide."""
        seen_counts: Dict[str, int] = {}
        unique: List[Tuple[str, float]] = []
        for name, val in fans:
            count = seen_counts.get(name, 0) + 1
            seen_counts[name] = count
            if count == 1:
                unique.append((name, val))
            else:
                if "(%)" in name:
                    base = name.replace("(%)", "").strip()
                    unique.append((f"{base} #{count} (%)", val))
                else:
                    unique.append((f"{name} #{count}", val))
        return unique

    def _run(self) -> None:
        self._init_lhm()
        self._init_wmi_fallback()
        self._init_nvml()

        try:
            while not self._stop_event.is_set():
                loop_start = time.perf_counter()
                data = self._collect_once()
                with self._lock:
                    self._snapshot = data

                elapsed = time.perf_counter() - loop_start
                sleep_time = max(0.02, self._interval_sec - elapsed)
                self._stop_event.wait(sleep_time)
        finally:
            self._close_lhm()
            self._shutdown_nvml()

    def _collect_once(self) -> Dict:
        now = time.perf_counter()
        dt = max(0.05, now - self._prev_time)
        self._prev_time = now

        # --- CPU and RAM ---
        cpu_pct = psutil.cpu_percent(interval=None)
        freq = psutil.cpu_freq()
        cpu_mhz = freq.current if freq else 0.0

        vm = psutil.virtual_memory()
        ram_pct = vm.percent
        ram_used_gb = vm.used / (1024 ** 3)
        ram_total_gb = vm.total / (1024 ** 3)

        # --- Disks (used space + I/O) ---
        disks = []
        for part in psutil.disk_partitions(all=False):
            if "cdrom" in part.opts or not part.fstype:
                continue
            try:
                usage = psutil.disk_usage(part.mountpoint)
                total_gb = usage.total / (1024 ** 3)
                used_gb = usage.used / (1024 ** 3)
                used_pct = (usage.used / usage.total) * 100.0 if usage.total > 0 else 0.0
                disks.append(
                    (
                        part.device.rstrip("\\"),
                        used_pct,
                        used_gb,
                        total_gb,
                    )
                )
            except (PermissionError, OSError):
                continue

        curr_disk = psutil.disk_io_counters()
        disk_read_mbs = 0.0
        disk_write_mbs = 0.0
        if curr_disk and self._prev_disk:
            r_diff = max(0, curr_disk.read_bytes - self._prev_disk.read_bytes)
            w_diff = max(0, curr_disk.write_bytes - self._prev_disk.write_bytes)
            disk_read_mbs = (r_diff / dt) / (1024 ** 2)
            disk_write_mbs = (w_diff / dt) / (1024 ** 2)
        self._prev_disk = curr_disk

        # --- Network ---
        curr_net = psutil.net_io_counters()
        net_down_kbs = 0.0
        net_up_kbs = 0.0
        if curr_net and self._prev_net:
            rx_diff = max(0, curr_net.bytes_recv - self._prev_net.bytes_recv)
            tx_diff = max(0, curr_net.bytes_sent - self._prev_net.bytes_sent)
            net_down_kbs = (rx_diff / dt) / 1024.0
            net_up_kbs = (tx_diff / dt) / 1024.0
        self._prev_net = curr_net

        # --- Direct sensor reading via LibreHardwareMonitorLib.dll ---
        temps: Dict[str, List[Tuple[str, float]]] = {
            "cpu": [],
            "mobo": [],
            "ram": [],
            "gpu": [],
            "storage": [],
            "other": [],
        }
        fans: List[Tuple[str, float]] = []
        gpu_loads: List[Tuple[str, float]] = []
        backends: List[str] = []
        diag: Dict[str, int] = {"mobo_nodes": 0, "mobo_subhw": 0}

        if self._lhm_computer is not None:
            backends.append("LibreHardwareMonitorLib.dll")
            for hw in self._lhm_computer.Hardware:
                self._collect_lhm_node(hw, None, temps, fans, gpu_loads, diag)

        # WMI fallback when direct LHM did not detect any CPU/motherboard/system fans
        has_non_gpu_fan = any("gpu" not in f[0].lower() for f in fans)
        if not has_non_gpu_fan:
            wmi_backend = self._collect_wmi_fallback(temps, fans)
            if wmi_backend:
                backends.append(wmi_backend)
                has_non_gpu_fan = any("gpu" not in f[0].lower() for f in fans)

        # Fallback / supplement via NVML (NVIDIA GPU)
        if self._nvml_ready:
            need_gpu_temp = len(temps["gpu"]) == 0
            need_gpu_load = len(gpu_loads) == 0
            need_gpu_fan = not any("gpu" in f[0].lower() for f in fans)
            if need_gpu_temp or need_gpu_load or need_gpu_fan:
                backends.append("NVML")
            for idx in range(self._nvml_count):
                try:
                    handle = pynvml.nvmlDeviceGetHandleByIndex(idx)
                    raw_name = pynvml.nvmlDeviceGetName(handle)
                    gname = raw_name.decode("utf-8") if isinstance(raw_name, bytes) else str(raw_name)
                    prefix = f"GPU{idx}" if self._nvml_count > 1 else "GPU"

                    if need_gpu_temp:
                        t_val = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                        temps["gpu"].append((f"{prefix} {gname}", float(t_val)))

                    if need_gpu_load:
                        util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                        mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                        gpu_loads.append((f"{prefix} Core", float(util.gpu)))
                        if mem_info.total > 0:
                            mem_pct = (mem_info.used / mem_info.total) * 100.0
                            gpu_loads.append((f"{prefix} VRAM", mem_pct))

                    if need_gpu_fan:
                        added_nvml_fan = False
                        if hasattr(pynvml, "nvmlDeviceGetNumFans") and hasattr(pynvml, "nvmlDeviceGetFanSpeed_v2"):
                            try:
                                num_fans = int(pynvml.nvmlDeviceGetNumFans(handle))
                                for fan_idx in range(num_fans):
                                    fan_pct = pynvml.nvmlDeviceGetFanSpeed_v2(handle, fan_idx)
                                    fan_label = (
                                        f"{prefix} Fan #{fan_idx + 1} (%)"
                                        if num_fans > 1
                                        else f"{prefix} Fan (%)"
                                    )
                                    fans.append((fan_label, float(fan_pct)))
                                    added_nvml_fan = True
                            except Exception:
                                pass
                        if not added_nvml_fan:
                            try:
                                fan_pct = pynvml.nvmlDeviceGetFanSpeed(handle)
                                fans.append((f"{prefix} Fan (%)", float(fan_pct)))
                            except Exception:
                                pass
                except Exception:
                    continue

        fans = self._deduplicate_fans(fans)

        if not backends:
            backends.append("psutil")

        warn_key = self._lhm_warn_key
        if (
            not warn_key
            and self._lhm_computer is not None
            and not has_non_gpu_fan
            and diag.get("mobo_nodes", 0) > 0
            and diag.get("mobo_subhw", 0) == 0
        ):
            warn_key = "warn_lhm_driver"

        return {
            "backend": " + ".join(backends),
            "warn_key": warn_key,
            "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
            "cpu_percent": cpu_pct,
            "cpu_freq": cpu_mhz,
            "ram_percent": ram_pct,
            "ram_used_gb": ram_used_gb,
            "ram_total_gb": ram_total_gb,
            "disks": disks,
            "disk_read_mbs": disk_read_mbs,
            "disk_write_mbs": disk_write_mbs,
            "net_down_kbs": net_down_kbs,
            "net_up_kbs": net_up_kbs,
            "gpu_loads": gpu_loads,
            "temps": temps,
            "fans": fans,
        }


class AviationGauge(tk.Canvas):
    """
    Scalable aviation-style analog dial gauge widget with a digital readout below.
    All elements (arcs, ticks, needle, fonts, LCD box) adapt dynamically to width x height.
    """

    def __init__(
        self,
        parent,
        title: str,
        gauge_type: str = "speedometer",
        min_val: float = 0.0,
        max_val: float = 100.0,
        dial_legend: str = "",
        tick_labels: Optional[List[str]] = None,
        minor_per_major: int = 4,
        zones: Optional[List[Tuple[float, float, str]]] = None,
        width: int = 224,
        height: int = 198,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=COLORS["panel_bg"],
            highlightthickness=0,
            bd=0,
        )
        self._width = width
        self._height = height
        self._scale = min(width / GAUGE_BASE_W, height / GAUGE_BASE_H)
        self._title = title
        self._gauge_type = gauge_type
        self._min_val = min_val
        self._max_val = max_val if max_val > min_val else min_val + 1.0
        self._dial_legend = dial_legend
        self._minor_per_major = minor_per_major

        s = self._scale
        # Center the proportional coordinate system inside the width x height rectangle
        self._ox = (width - GAUGE_BASE_W * s) / 2.0
        self._oy = (height - GAUGE_BASE_H * s) / 2.0

        if gauge_type == "fuel_level":
            self._cx = self._sx(112.0)
            self._cy = self._sy(122.0)
            self._radius = 74.0 * s
            self._start_deg = 170.0
            self._sweep_deg = 160.0
            self._needle_len = 58.0 * s
            self._tail_len = 10.0 * s
            self._lcd_top = self._sy(144.0)
            self._tick_labels = tick_labels or ["E", "1/4", "1/2", "3/4", "F"]
            self._zones = zones or [
                (0.00, 0.80, COLORS["accent"]),
                (0.80, 0.90, COLORS["warn"]),
                (0.90, 1.00, COLORS["danger"]),
            ]
        elif gauge_type == "fuel_temp":
            self._cx = self._sx(112.0)
            self._cy = self._sy(92.0)
            self._radius = 62.0 * s
            self._start_deg = 205.0
            self._sweep_deg = 230.0
            self._needle_len = 49.0 * s
            self._tail_len = 12.0 * s
            self._lcd_top = self._sy(148.0)
            self._tick_labels = tick_labels or ["0", "20", "40", "60", "80", "100", "120"]
            self._zones = zones or [
                (0.00, 0.25, COLORS["text_dim"]),
                (0.25, 0.54, COLORS["accent"]),
                (0.54, 0.625, COLORS["warn"]),
                (0.625, 1.00, COLORS["danger"]),
            ]
        elif gauge_type == "tachometer":
            self._cx = self._sx(112.0)
            self._cy = self._sy(92.0)
            self._radius = 62.0 * s
            self._start_deg = 225.0
            self._sweep_deg = 270.0
            self._needle_len = 49.0 * s
            self._tail_len = 12.0 * s
            self._lcd_top = self._sy(148.0)
            self._tick_labels = tick_labels or ["0", "1", "2", "3", "4"]
            self._zones = zones or [
                (0.00, 0.65, COLORS["accent"]),
                (0.65, 0.75, COLORS["warn"]),
                (0.75, 1.00, COLORS["danger"]),
            ]
        else:
            # speedometer
            self._cx = self._sx(112.0)
            self._cy = self._sy(92.0)
            self._radius = 62.0 * s
            self._start_deg = 225.0
            self._sweep_deg = 270.0
            self._needle_len = 49.0 * s
            self._tail_len = 12.0 * s
            self._lcd_top = self._sy(148.0)
            self._tick_labels = tick_labels or ["0", "20", "40", "60", "80", "100"]
            self._zones = zones or [
                (0.00, 0.75, COLORS["accent"]),
                (0.75, 0.90, COLORS["warn"]),
                (0.90, 1.00, COLORS["danger"]),
            ]

        self._bezel_id: int = 0
        self._lcd_rect_id: int = 0
        self._title_id: int = 0
        self._warn_led_id: int = 0
        self._needle_id: int = 0
        self._hub_id: int = 0
        self._value_text_id: int = 0
        self._sub_text_id: int = 0

        self._draw_static()
        self.set_value(min_val, "--", "")

    def _sx(self, x: float) -> float:
        return self._ox + x * self._scale

    def _sy(self, y: float) -> float:
        return self._oy + y * self._scale

    def _font_size(self, base_pt: float, min_pt: int = 6) -> int:
        return max(min_pt, int(round(base_pt * self._scale)))

    def _ratio_to_deg(self, ratio: float) -> float:
        clamped = max(0.0, min(1.0, ratio))
        return self._start_deg - clamped * self._sweep_deg

    def _polar(self, radius: float, deg: float) -> Tuple[float, float]:
        rad = math.radians(deg)
        return (
            self._cx + radius * math.cos(rad),
            self._cy - radius * math.sin(rad),
        )

    def _draw_static(self) -> None:
        w, h = self._width, self._height
        cx, cy, r = self._cx, self._cy, self._radius
        s = self._scale

        # Instrument housing filling the allocated area
        self._bezel_id = self.create_rectangle(
            1, 1, w - 2, h - 2,
            fill=COLORS["bezel_bg"],
            outline=COLORS["border"],
            width=1,
        )

        # Four corner mounting screws
        screw_pad = max(6.0, 10.0 * s)
        screw_r = max(2.0, 3.6 * s)
        if s >= 0.55:
            for sx, sy in (
                (screw_pad, screw_pad),
                (w - screw_pad, screw_pad),
                (screw_pad, h - screw_pad),
                (w - screw_pad, h - screw_pad),
            ):
                self.create_oval(
                    sx - screw_r, sy - screw_r, sx + screw_r, sy + screw_r,
                    fill=COLORS["dial_bg"],
                    outline=COLORS["screw"],
                    width=1,
                )
                d = max(1.0, screw_r * 0.55)
                self.create_line(sx - d, sy - d, sx + d, sy + d, fill=COLORS["screw"], width=1)

        # Instrument title at the top
        max_title_chars = max(10, int(round(23 * min(1.15, s + 0.15))))
        self._title_id = self.create_text(
            w / 2.0, self._sy(14.0),
            text=truncate_text(self._title, max_title_chars),
            fill=COLORS["text_dim"],
            font=("Segoe UI", self._font_size(8.5, 6), "bold"),
        )

        # Warning indicator LED (top-right)
        led_x, led_y = self._sx(206.0), self._sy(30.0)
        led_outer = max(3.0, 4.8 * s)
        led_inner = max(2.0, 3.0 * s)
        self.create_oval(
            led_x - led_outer, led_y - led_outer, led_x + led_outer, led_y + led_outer,
            fill=COLORS["dial_bg"],
            outline=COLORS["border"],
            width=1,
        )
        self._warn_led_id = self.create_oval(
            led_x - led_inner, led_y - led_inner, led_x + led_inner, led_y + led_inner,
            fill=COLORS["led_off"],
            outline="",
        )

        # Dial face background
        rim_pad = 4.0 * s
        inner_pad = 2.0 * s
        if self._gauge_type == "fuel_level":
            self.create_arc(
                cx - r - rim_pad, cy - r - rim_pad, cx + r + rim_pad, cy + r + rim_pad,
                start=0, extent=180,
                style=tk.CHORD,
                fill=COLORS["dial_bg"],
                outline=COLORS["border"],
                width=max(1, int(round(1.8 * s))),
            )
            self.create_arc(
                cx - r + inner_pad, cy - r + inner_pad, cx + r - inner_pad, cy + r - inner_pad,
                start=8, extent=164,
                style=tk.ARC,
                outline=COLORS["bar_bg"],
                width=max(1, int(round(1.5 * s))),
            )
        else:
            self.create_oval(
                cx - r - rim_pad, cy - r - rim_pad, cx + r + rim_pad, cy + r + rim_pad,
                fill=COLORS["dial_bg"],
                outline=COLORS["border"],
                width=max(1, int(round(1.8 * s))),
            )
            self.create_oval(
                cx - r + inner_pad, cy - r + inner_pad, cx + r - inner_pad, cy + r - inner_pad,
                fill="",
                outline=COLORS["bar_bg"],
                width=1,
            )

        # Colored scale zone arcs
        arc_r = r - 5.0 * s
        arc_w = max(2, int(round(3.8 * s)))
        for z_start, z_end, z_color in self._zones:
            deg_a = self._ratio_to_deg(z_start)
            deg_b = self._ratio_to_deg(z_end)
            extent = deg_a - deg_b
            if extent > 0:
                self.create_arc(
                    cx - arc_r, cy - arc_r, cx + arc_r, cy + arc_r,
                    start=deg_b,
                    extent=extent,
                    style=tk.ARC,
                    outline=z_color,
                    width=arc_w,
                )

        # Scale tick marks and numeric labels
        num_major = max(1, len(self._tick_labels) - 1)
        minor_step_count = self._minor_per_major if s >= 0.6 else 2
        total_steps = num_major * minor_step_count
        show_all_labels = s >= 0.62

        for step in range(total_steps + 1):
            ratio = step / total_steps
            deg = self._ratio_to_deg(ratio)
            is_major = (step % minor_step_count == 0)

            r_outer = r - 7.0 * s
            r_inner = r - ((15.5 if is_major else 11.5) * s)
            x1, y1 = self._polar(r_outer, deg)
            x2, y2 = self._polar(r_inner, deg)

            tick_color = COLORS["text"] if is_major else COLORS["text_dim"]
            if self._gauge_type == "fuel_level" and ratio >= 0.90:
                tick_color = COLORS["danger"]
            elif self._gauge_type != "fuel_level" and ratio >= 0.85:
                tick_color = COLORS["danger"]

            self.create_line(
                x1, y1, x2, y2,
                fill=tick_color,
                width=(max(1, int(round(1.8 * s))) if is_major else 1),
            )

            if is_major:
                lbl_idx = step // minor_step_count
                if not show_all_labels and lbl_idx % 2 == 1 and lbl_idx != num_major:
                    continue
                lbl_txt = self._tick_labels[lbl_idx]
                lbl_offset = (27.0 if len(lbl_txt) >= 3 else 24.0) * s
                lx, ly = self._polar(r - lbl_offset, deg)
                lbl_color = COLORS["text"]
                if self._gauge_type == "fuel_level" and lbl_txt == "F":
                    lbl_color = COLORS["danger"]
                base_lbl_pt = 6.5 if len(lbl_txt) >= 3 else 7.2
                self.create_text(
                    lx, ly,
                    text=lbl_txt,
                    fill=lbl_color,
                    font=("Consolas", self._font_size(base_lbl_pt, 5), "bold"),
                )

        # Instrument-specific aviation markings and icons
        self._draw_instrument_emblem()

        # Digital readout box below the dial
        lcd_top = self._lcd_top
        lcd_bot = self._sy(189.0)
        lcd_left = self._sx(20.0)
        lcd_right = self._sx(204.0)
        self._lcd_rect_id = self.create_rectangle(
            lcd_left, lcd_top, lcd_right, lcd_bot,
            fill=COLORS["lcd_bg"],
            outline=COLORS["border"],
            width=1,
        )
        self._value_text_id = self.create_text(
            w / 2.0, lcd_top + 13.0 * s,
            text="--",
            fill=COLORS["text"],
            font=("Consolas", self._font_size(10.0, 7), "bold"),
        )
        self._sub_text_id = self.create_text(
            w / 2.0, lcd_top + 29.0 * s,
            text="",
            fill=COLORS["text_dim"],
            font=("Consolas", self._font_size(7.2, 6)),
        )

        # Gauge needle (dynamic polygon)
        self._needle_id = self.create_polygon(
            cx, cy, cx, cy, cx, cy, cx, cy,
            fill=COLORS["text"],
            outline=COLORS["danger"],
            width=1,
        )
        # Center needle pivot cap
        hub_r = max(3.2, 5.8 * s)
        self._hub_id = self.create_oval(
            cx - hub_r, cy - hub_r, cx + hub_r, cy + hub_r,
            fill=COLORS["accent_dark"],
            outline=COLORS["text"],
            width=1,
        )

    def _draw_instrument_emblem(self) -> None:
        cx, cy = self._cx, self._cy
        s = self._scale

        if self._gauge_type == "fuel_level":
            if s >= 0.55:
                px, py = cx, cy - 25.0 * s
                self.create_rectangle(
                    px - 5.5 * s, py - 6.5 * s, px + 4.0 * s, py + 6.5 * s,
                    outline=COLORS["text_dim"], fill=COLORS["bar_bg"], width=1,
                )
                self.create_rectangle(
                    px - 3.5 * s, py - 4.5 * s, px + 2.0 * s, py - 0.8 * s,
                    outline=COLORS["accent"], fill=COLORS["dial_bg"], width=1,
                )
                self.create_line(
                    px + 4.0 * s, py - 3.5 * s,
                    px + 7.5 * s, py - 1.0 * s,
                    px + 7.5 * s, py + 4.5 * s,
                    px + 5.0 * s, py + 5.5 * s,
                    fill=COLORS["text_dim"], width=1,
                )
            self.create_text(
                cx, cy + 15.0 * s,
                text=self._dial_legend or "FUEL QTY",
                fill=COLORS["text_dim"],
                font=("Consolas", self._font_size(6.8, 5), "bold"),
            )

        elif self._gauge_type == "fuel_temp":
            if s >= 0.55:
                tx, ty = cx, cy - 20.0 * s
                self.create_line(
                    tx - 5.0 * s, ty - 6.5 * s, tx - 5.0 * s, ty + 3.0 * s,
                    fill=COLORS["text_dim"], width=max(1, int(round(1.8 * s))),
                )
                self.create_oval(
                    tx - 7.8 * s, ty + 1.0 * s, tx - 2.2 * s, ty + 6.6 * s,
                    fill=COLORS["danger"], outline=COLORS["text_dim"], width=1,
                )
                self.create_polygon(
                    tx + 5.0 * s, ty - 5.5 * s,
                    tx + 8.8 * s, ty + 2.0 * s,
                    tx + 5.0 * s, ty + 5.8 * s,
                    tx + 1.2 * s, ty + 2.0 * s,
                    fill=COLORS["accent"], outline=COLORS["text_dim"], width=1,
                )
            self.create_text(
                cx - 25.0 * s, cy + 28.0 * s,
                text="C", fill=COLORS["text_dim"],
                font=("Consolas", self._font_size(7.5, 5), "bold"),
            )
            self.create_text(
                cx + 25.0 * s, cy + 28.0 * s,
                text="H", fill=COLORS["danger"],
                font=("Consolas", self._font_size(7.5, 5), "bold"),
            )
            if s >= 0.62:
                self.create_text(
                    cx, cy + 40.0 * s,
                    text=self._dial_legend or "FUEL TEMP",
                    fill=COLORS["text_dim"],
                    font=("Consolas", self._font_size(6.4, 5), "bold"),
                )

        elif self._gauge_type == "tachometer":
            if s >= 0.55:
                ring_r = 19.0 * s
                self.create_oval(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r, outline=COLORS["bar_bg"], width=1)
                self.create_text(
                    cx, cy - 17.0 * s,
                    text="TACH", fill=COLORS["accent"],
                    font=("Consolas", self._font_size(6.8, 5), "bold"),
                )
            self.create_text(
                cx, cy + 30.0 * s,
                text=self._dial_legend or "RPM x1000",
                fill=COLORS["text_dim"],
                font=("Consolas", self._font_size(6.8, 5), "bold"),
            )

        else:
            if s >= 0.55:
                self.create_text(
                    cx, cy - 17.0 * s,
                    text="SPEED", fill=COLORS["accent"],
                    font=("Consolas", self._font_size(6.8, 5), "bold"),
                )
            self.create_text(
                cx, cy + 30.0 * s,
                text=self._dial_legend or "LOAD %",
                fill=COLORS["text_dim"],
                font=("Consolas", self._font_size(6.8, 5), "bold"),
            )

    def set_value(
        self,
        value: float,
        display_text: str,
        sub_text: str = "",
        critical: bool = False,
        warn: bool = False,
    ) -> None:
        ratio = (value - self._min_val) / (self._max_val - self._min_val)
        deg = self._ratio_to_deg(ratio)
        s = self._scale

        half_w = max(1.8, 3.1 * s)
        tip_x, tip_y = self._polar(self._needle_len, deg)
        tail_x, tail_y = self._polar(self._tail_len, deg + 180.0)
        left_x, left_y = self._polar(half_w, deg + 90.0)
        right_x, right_y = self._polar(half_w, deg - 90.0)

        self.coords(
            self._needle_id,
            tip_x, tip_y,
            left_x, left_y,
            tail_x, tail_y,
            right_x, right_y,
        )

        border_color = COLORS["danger"] if critical else COLORS["border"]
        self.itemconfig(self._bezel_id, outline=border_color)
        self.itemconfig(self._lcd_rect_id, outline=border_color)

        needle_fill = COLORS["danger"] if critical else COLORS["text"]
        needle_outline = COLORS["text"] if critical else COLORS["danger"]
        self.itemconfig(self._needle_id, fill=needle_fill, outline=needle_outline)

        led_color = COLORS["danger"] if critical else (COLORS["warn"] if warn else COLORS["led_off"])
        self.itemconfig(self._warn_led_id, fill=led_color)

        val_color = COLORS["danger"] if critical else (COLORS["warn"] if warn else COLORS["text"])
        lcd_top = self._lcd_top
        if sub_text:
            self.coords(self._value_text_id, self._width / 2.0, lcd_top + 13.5 * s)
            self.itemconfig(self._value_text_id, text=display_text, fill=val_color)
            self.coords(self._sub_text_id, self._width / 2.0, lcd_top + 29.0 * s)
            self.itemconfig(self._sub_text_id, text=sub_text)
        else:
            self.coords(self._value_text_id, self._width / 2.0, lcd_top + 20.5 * s)
            self.itemconfig(self._value_text_id, text=display_text, fill=val_color)
            self.itemconfig(self._sub_text_id, text="")


class ScreenSection(tk.Frame):
    """Fixed no-scrollbar screen container with auto-fitted gauge grid."""

    def __init__(self, parent, title: str) -> None:
        super().__init__(
            parent,
            bg=COLORS["panel_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )

        self.header_frame = tk.Frame(self, bg=COLORS["accent_dark"], height=26)
        self.header_frame.pack(fill="x", side="top")
        self.header_frame.pack_propagate(False)

        self.title_label = tk.Label(
            self.header_frame,
            text=title,
            bg=COLORS["accent_dark"],
            fg=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            padx=8,
        )
        self.title_label.pack(fill="both", expand=True)

        self.body = tk.Frame(self, bg=COLORS["panel_bg"])
        self.body.pack(fill="both", expand=True, padx=6, pady=6)
        self.body.pack_propagate(False)

        self.inner = tk.Frame(self.body, bg=COLORS["panel_bg"])
        self.inner.place(relx=0.5, rely=0.5, anchor="center")

    def set_title(self, text: str) -> None:
        self.title_label.config(text=text)

    def get_body_size(
        self,
        fallback_w: int = 996,
        fallback_h: int = 434,
        use_measured: bool = True,
    ) -> Tuple[int, int]:
        if use_measured:
            w = self.body.winfo_width()
            h = self.body.winfo_height()
            if w >= 100 and h >= 100:
                return w, h
        return max(120, fallback_w), max(100, fallback_h)


class GraphSection(tk.Frame):
    """Real-time multi-parameter line graph view with a side color legend and no scrollbars."""

    def __init__(self, parent, title: str, scale_hint: str, legend_title: str) -> None:
        super().__init__(
            parent,
            bg=COLORS["panel_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )

        self.header_frame = tk.Frame(self, bg=COLORS["accent_dark"], height=26)
        self.header_frame.pack(fill="x", side="top")
        self.header_frame.pack_propagate(False)

        self.title_label = tk.Label(
            self.header_frame,
            text=title,
            bg=COLORS["accent_dark"],
            fg=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            padx=8,
        )
        self.title_label.pack(side="left", fill="y")

        self.hint_label = tk.Label(
            self.header_frame,
            text=scale_hint,
            bg=COLORS["accent_dark"],
            fg=COLORS["text_dim"],
            font=("Consolas", 8),
            anchor="e",
            padx=8,
        )
        self.hint_label.pack(side="right", fill="y")

        self.body = tk.Frame(self, bg=COLORS["panel_bg"])
        self.body.pack(fill="both", expand=True, padx=6, pady=6)
        self.body.pack_propagate(False)

        self._legend_title = legend_title
        self.canvas = tk.Canvas(
            self.body,
            bg=COLORS["dial_bg"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

    def set_titles(self, title: str, scale_hint: str, legend_title: str) -> None:
        self.title_label.config(text=title)
        self.hint_label.config(text=scale_hint)
        self._legend_title = legend_title

    def render(
        self,
        series_meta: List[Tuple[str, str, str, str]],
        history: Dict[str, List[float]],
        width: int,
        height: int,
    ) -> None:
        """
        Render the multi-series rolling line graph on the left and the color legend on the right.
        series_meta: list of (key, label, color, display_value).
        """
        c = self.canvas
        c.delete("all")

        w = max(240, width)
        h = max(140, height)
        count = len(series_meta)

        # Allocate side legend width dynamically so every item fits without scrollbars
        legend_cols = 1 if count <= 14 else (2 if count <= 34 else 3)
        legend_w = min(int(w * 0.44), max(190, legend_cols * (155 if w < 860 else 175)))
        chart_right = max(140, w - legend_w - 8)

        pad_l = 36
        pad_r = 10
        pad_t = 14
        pad_b = 22
        plot_l = pad_l
        plot_r = max(plot_l + 60, chart_right - pad_r)
        plot_t = pad_t
        plot_b = max(plot_t + 60, h - pad_b)
        plot_w = plot_r - plot_l
        plot_h = plot_b - plot_t

        # Plot area frame
        c.create_rectangle(
            plot_l, plot_t, plot_r, plot_b,
            fill=COLORS["lcd_bg"],
            outline=COLORS["border"],
            width=1,
        )

        # Horizontal grid lines (0%, 25%, 50%, 75%, 100%)
        for pct in (0, 25, 50, 75, 100):
            y = plot_b - (pct / 100.0) * plot_h
            if 0 < pct < 100:
                c.create_line(plot_l + 1, y, plot_r - 1, y, fill=COLORS["bar_bg"], width=1)
            c.create_text(
                plot_l - 6, y,
                text=f"{pct}%",
                fill=COLORS["text_dim"],
                font=("Consolas", 7),
                anchor="e",
            )

        # Vertical grid lines
        v_steps = 6
        for i in range(1, v_steps):
            x = plot_l + (i / v_steps) * plot_w
            c.create_line(x, plot_t + 1, x, plot_b - 1, fill=COLORS["bar_bg"], width=1)

        c.create_text(
            plot_l, plot_b + 11,
            text=f"-{GRAPH_HISTORY_LEN}",
            fill=COLORS["text_dim"],
            font=("Consolas", 7),
            anchor="w",
        )
        c.create_text(
            plot_r, plot_b + 11,
            text="NOW",
            fill=COLORS["accent"],
            font=("Consolas", 7, "bold"),
            anchor="e",
        )

        # Draw series polylines
        max_pts = GRAPH_HISTORY_LEN
        for key, _label, color, _disp in series_meta:
            pts = history.get(key, [])
            if not pts:
                continue
            n = len(pts)
            coords: List[float] = []
            for idx, val in enumerate(pts):
                slot = (max_pts - n) + idx
                x = plot_l + (slot / max(1, max_pts - 1)) * plot_w
                y = plot_b - (max(0.0, min(100.0, val)) / 100.0) * plot_h
                coords.extend((x, y))
            if len(coords) >= 4:
                c.create_line(*coords, fill=color, width=1.6)
            elif len(coords) == 2:
                x, y = coords
                c.create_oval(x - 2, y - 2, x + 2, y + 2, fill=color, outline="")

        # Side color legend panel
        leg_l = chart_right + 4
        leg_r = w - 6
        leg_t = 6
        leg_b = h - 6
        c.create_rectangle(
            leg_l, leg_t, leg_r, leg_b,
            fill=COLORS["bezel_bg"],
            outline=COLORS["border"],
            width=1,
        )
        c.create_rectangle(
            leg_l, leg_t, leg_r, leg_t + 20,
            fill=COLORS["accent_dark"],
            outline=COLORS["border"],
            width=1,
        )
        c.create_text(
            leg_l + 6, leg_t + 10,
            text=self._legend_title,
            fill=COLORS["text"],
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        )

        if count == 0:
            return

        rows_per_col = max(1, math.ceil(count / legend_cols))
        inner_l = leg_l + 6
        inner_t = leg_t + 24
        inner_w = max(60, (leg_r - leg_l) - 12)
        inner_h = max(40, (leg_b - inner_t) - 4)
        col_w = inner_w / legend_cols
        row_h = inner_h / rows_per_col
        font_pt = 8 if row_h >= 20 else (7 if row_h >= 15 else 6)
        max_chars = max(8, int((col_w - 64) / max(4.5, font_pt * 0.72)))

        for idx, (_key, label, color, disp) in enumerate(series_meta):
            col = idx // rows_per_col
            row = idx % rows_per_col
            x0 = inner_l + col * col_w
            x1 = x0 + col_w - (6 if col < legend_cols - 1 else 0)
            ym = inner_t + row * row_h + row_h / 2.0

            c.create_line(x0, ym, x0 + 12, ym, fill=color, width=2.5)
            c.create_text(
                x0 + 16, ym,
                text=truncate_text(label, max_chars),
                fill=COLORS["text"],
                font=("Segoe UI", font_pt),
                anchor="w",
            )
            c.create_text(
                x1, ym,
                text=disp,
                fill=color,
                font=("Consolas", font_pt, "bold"),
                anchor="e",
            )


class SystemMonitorApp:
    """Main application window anchored at (0, 0) with selectable size, scalable aviation gauges, and graph mode."""

    GAUGE_GAP = 6

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.lang = "ru"
        self.refresh_ms = 1000
        self.win_width, self.win_height = DEFAULT_WINDOW_SIZE
        self.active_screen = "load"
        self.graph_mode = False
        self._closing = False
        self._after_id: Optional[str] = None
        self._pin_after_id: Optional[str] = None
        self._about_win: Optional[tk.Toplevel] = None
        self._hwnd: int = 0
        self._last_desktop_fg_hwnd: int = 0

        self._load_signature: Optional[Tuple] = None
        self._load_gauges: Dict[str, AviationGauge] = {}
        self._temp_signature: Optional[Tuple] = None
        self._temp_gauges: Dict[str, AviationGauge] = {}
        self._fan_signature: Optional[Tuple] = None
        self._fan_gauges: Dict[str, AviationGauge] = {}
        self._disk_signature: Optional[Tuple] = None
        self._disk_gauges: Dict[str, AviationGauge] = {}

        self._graph_history: Dict[str, List[float]] = {}
        self._graph_colors: Dict[str, str] = {}
        self._graph_last_series: List[Tuple[str, str, float, str]] = []

        self._screens: Dict[str, ScreenSection] = {}
        self._nav_buttons: Dict[str, tk.Button] = {}

        self._setup_winapi()
        self._setup_window()
        self._build_header()
        self._build_nav_bar()
        self._build_main_area()
        self._build_status_bar()

        self.root.bind("1", lambda _e: self.switch_screen("load"))
        self.root.bind("2", lambda _e: self.switch_screen("temp"))
        self.root.bind("3", lambda _e: self.switch_screen("fans"))
        self.root.bind("4", lambda _e: self.switch_screen("disks"))
        self.root.bind("g", lambda _e: self.toggle_graph_mode())
        self.root.bind("G", lambda _e: self.toggle_graph_mode())

        self.collector = TelemetryCollector()
        self.collector.set_interval_ms(self.refresh_ms)
        self.collector.start()

        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)
        self._schedule_refresh()
        self._schedule_pin_guard()

    def _setup_winapi(self) -> None:
        """Configure WinAPI argument/return types for 64-bit Windows compatibility."""
        self._user32 = None
        if sys.platform != "win32":
            return
        try:
            user32 = ctypes.windll.user32
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.GetWindowLongW.restype = ctypes.c_long
            user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
            user32.SetWindowLongW.restype = ctypes.c_long
            user32.SetWindowPos.argtypes = [
                wintypes.HWND,
                wintypes.HWND,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_uint,
            ]
            user32.SetWindowPos.restype = wintypes.BOOL
            user32.GetSystemMenu.argtypes = [wintypes.HWND, wintypes.BOOL]
            user32.GetSystemMenu.restype = wintypes.HMENU
            user32.DeleteMenu.argtypes = [wintypes.HMENU, ctypes.c_uint, ctypes.c_uint]
            user32.DeleteMenu.restype = wintypes.BOOL
            user32.IsIconic.argtypes = [wintypes.HWND]
            user32.IsIconic.restype = wintypes.BOOL
            user32.IsWindowVisible.argtypes = [wintypes.HWND]
            user32.IsWindowVisible.restype = wintypes.BOOL
            user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.ShowWindow.restype = wintypes.BOOL
            user32.GetForegroundWindow.argtypes = []
            user32.GetForegroundWindow.restype = wintypes.HWND
            user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
            user32.GetClassNameW.restype = ctypes.c_int
            user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
            user32.GetWindowThreadProcessId.restype = wintypes.DWORD
            user32.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(GUITHREADINFO)]
            user32.GetGUIThreadInfo.restype = wintypes.BOOL
            self._user32 = user32
        except Exception:
            self._user32 = None

    def _get_top_hwnd(self, widget: Optional[tk.Misc] = None) -> int:
        if not self._user32:
            return 0
        target = widget or self.root
        try:
            wid = target.winfo_id()
            parent = self._user32.GetParent(wid)
            return int(parent) if parent else int(wid)
        except Exception:
            return 0

    def _disable_minmax_buttons(self, hwnd: int) -> None:
        if not self._user32 or not hwnd:
            return
        try:
            style = self._user32.GetWindowLongW(hwnd, GWL_STYLE)
            new_style = style & ~WS_MAXIMIZEBOX & ~WS_MINIMIZEBOX
            self._user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)

            hmenu = self._user32.GetSystemMenu(hwnd, False)
            if hmenu:
                self._user32.DeleteMenu(hmenu, SC_MINIMIZE, MF_BYCOMMAND)
                self._user32.DeleteMenu(hmenu, SC_MAXIMIZE, MF_BYCOMMAND)
        except Exception:
            pass

    def _is_popup_menu_active(self) -> bool:
        """Check whether a dropdown/popup menu is currently open so the guard does not dismiss it."""
        if not self._user32 or not self._hwnd:
            return False
        try:
            pid = wintypes.DWORD(0)
            tid = self._user32.GetWindowThreadProcessId(self._hwnd, ctypes.byref(pid))
            info = GUITHREADINFO()
            info.cbSize = ctypes.sizeof(GUITHREADINFO)
            if self._user32.GetGUIThreadInfo(tid, ctypes.byref(info)):
                if info.flags & (GUI_INMENUMODE | GUI_POPUPMENUMODE):
                    return True
                if info.hwndMenuOwner:
                    return True
        except Exception:
            pass
        return False

    def _apply_window_geometry(self) -> None:
        w, h = self.win_width, self.win_height
        self.root.minsize(w, h)
        self.root.maxsize(w, h)
        self.root.geometry(f"{w}x{h}+0+0")
        self.root.resizable(False, False)

    def _setup_window(self) -> None:
        self.root.title(TRANSLATIONS[self.lang]["window_title"])
        self.root.configure(bg=COLORS["bg"])

        # Selected window size (1024x600 by default) anchored at top-left corner (0, 0)
        self._apply_window_geometry()

        # Keep always on top of other applications
        self.root.attributes("-topmost", True)
        self.root.update_idletasks()

        self._hwnd = self._get_top_hwnd(self.root)
        if self._user32 and self._hwnd:
            try:
                self._disable_minmax_buttons(self._hwnd)

                ex_style = self._user32.GetWindowLongW(self._hwnd, GWL_EXSTYLE)
                self._user32.SetWindowLongW(self._hwnd, GWL_EXSTYLE, ex_style | WS_EX_TOPMOST)

                self._user32.SetWindowPos(
                    self._hwnd,
                    wintypes.HWND(HWND_TOPMOST),
                    0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED | SWP_SHOWWINDOW,
                )
            except Exception:
                pass

        # Immediate anti-minimize guard (including Win+D / Win+M)
        self.root.bind("<Unmap>", self._on_window_unmap)

    def _on_window_unmap(self, event) -> None:
        if self._closing or event.widget is not self.root:
            return
        self.root.after(10, self._enforce_topmost_and_restore)

    def _enforce_topmost_and_restore(self) -> None:
        """
        Anti-minimize (including Win+D) guard that avoids touching Z-order during normal operation:
        keeps open dropdown menus intact and prevents the About dialog from flashing.
        """
        if self._closing:
            return

        was_hidden_or_iconic = False
        lost_topmost = False
        desktop_just_raised = False

        try:
            if self.root.state() != "normal":
                self.root.deiconify()
                self.root.state("normal")
                was_hidden_or_iconic = True
        except Exception:
            pass

        if self._user32:
            if not self._hwnd:
                self._hwnd = self._get_top_hwnd(self.root)
            if self._hwnd:
                try:
                    if self._user32.IsIconic(self._hwnd):
                        self._user32.ShowWindow(self._hwnd, SW_RESTORE)
                        was_hidden_or_iconic = True
                    if not self._user32.IsWindowVisible(self._hwnd):
                        self._user32.ShowWindow(self._hwnd, SW_SHOWNOACTIVATE)
                        was_hidden_or_iconic = True

                    ex_style = self._user32.GetWindowLongW(self._hwnd, GWL_EXSTYLE)
                    if not (ex_style & WS_EX_TOPMOST):
                        lost_topmost = True

                    # Detect focus switching to the Windows desktop (Win+D -> WorkerW / Progman)
                    fg_hwnd = self._user32.GetForegroundWindow()
                    fg_class = ""
                    if fg_hwnd:
                        buf = ctypes.create_unicode_buffer(64)
                        if self._user32.GetClassNameW(fg_hwnd, buf, 64) > 0:
                            fg_class = buf.value

                    if fg_class in ("WorkerW", "Progman"):
                        desktop_just_raised = (int(fg_hwnd) != self._last_desktop_fg_hwnd)
                        self._last_desktop_fg_hwnd = int(fg_hwnd)
                    else:
                        self._last_desktop_fg_hwnd = 0
                except Exception:
                    pass

        # Skip Z-order updates if the window is visible, topmost, and Win+D was not triggered
        if not (was_hidden_or_iconic or lost_topmost or desktop_just_raised):
            return

        # Do not dismiss an open dropdown menu unless the window was minimized or hidden
        if not was_hidden_or_iconic and not desktop_just_raised and self._is_popup_menu_active():
            return

        if self._user32 and self._hwnd:
            try:
                if was_hidden_or_iconic or desktop_just_raised:
                    self._user32.SetWindowPos(
                        self._hwnd,
                        wintypes.HWND(HWND_NOTOPMOST),
                        0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
                    )
                self._user32.SetWindowPos(
                    self._hwnd,
                    wintypes.HWND(HWND_TOPMOST),
                    0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
                )
            except Exception:
                pass
        else:
            try:
                self.root.attributes("-topmost", True)
            except Exception:
                pass

        # If the About dialog is open, raise it above the main window once
        if self._about_win and self._about_win.winfo_exists():
            try:
                about_hwnd = self._get_top_hwnd(self._about_win)
                if self._user32 and about_hwnd:
                    self._user32.SetWindowPos(
                        about_hwnd,
                        wintypes.HWND(HWND_TOPMOST),
                        0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
                    )
                else:
                    self._about_win.lift()
            except Exception:
                pass

    def _schedule_pin_guard(self) -> None:
        if self._closing:
            return
        self._enforce_topmost_and_restore()
        self._pin_after_id = self.root.after(150, self._schedule_pin_guard)

    def _build_header(self) -> None:
        header = tk.Frame(
            self.root,
            bg=COLORS["bg"],
            height=46,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        header.pack(fill="x", side="top", padx=6, pady=(6, 4))
        header.pack_propagate(False)

        self.lbl_app_title = tk.Label(
            header,
            text=TRANSLATIONS[self.lang]["header_title"],
            bg=COLORS["bg"],
            fg=COLORS["accent"],
            font=("Segoe UI", 12, "bold"),
            padx=10,
        )
        self.lbl_app_title.pack(side="left", fill="y")

        controls = tk.Frame(header, bg=COLORS["bg"])
        controls.pack(side="right", padx=8, pady=6)

        self.btn_exit = tk.Button(
            controls,
            text=TRANSLATIONS[self.lang]["btn_exit"],
            command=self.on_exit,
            bg=COLORS["danger_bg"],
            fg=COLORS["text"],
            activebackground=COLORS["danger_act"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["danger"],
            padx=12,
            pady=3,
            cursor="hand2",
        )
        self.btn_exit.pack(side="right", padx=(6, 0))

        self.btn_about = tk.Button(
            controls,
            text=TRANSLATIONS[self.lang]["btn_about"],
            command=self.open_about,
            bg=COLORS["panel_bg"],
            fg=COLORS["text"],
            activebackground=COLORS["accent_dark"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            padx=12,
            pady=3,
            cursor="hand2",
        )
        self.btn_about.pack(side="right", padx=4)

        self.btn_lang = tk.Button(
            controls,
            text=TRANSLATIONS[self.lang]["btn_lang"],
            command=self.toggle_language,
            bg=COLORS["panel_bg"],
            fg=COLORS["text"],
            activebackground=COLORS["accent_dark"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_lang.pack(side="right", padx=4)

        self.btn_graph = tk.Button(
            controls,
            text=TRANSLATIONS[self.lang]["btn_graph"],
            command=self.toggle_graph_mode,
            bg=COLORS["panel_bg"],
            fg=COLORS["text"],
            activebackground=COLORS["accent_dark"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_graph.pack(side="right", padx=4)

        self.refresh_btn = tk.Menubutton(
            controls,
            text=f"{format_interval(self.refresh_ms, self.lang)} ▼",
            bg=COLORS["panel_bg"],
            fg=COLORS["text"],
            activebackground=COLORS["accent_dark"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self.refresh_menu = tk.Menu(
            self.refresh_btn,
            tearoff=0,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            activebackground=COLORS["accent"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9),
        )
        self.refresh_btn.config(menu=self.refresh_menu)
        self._populate_refresh_menu()
        self.refresh_btn.pack(side="right", padx=(4, 10))

        self.lbl_refresh = tk.Label(
            controls,
            text=TRANSLATIONS[self.lang]["refresh_label"],
            bg=COLORS["bg"],
            fg=COLORS["text_dim"],
            font=("Segoe UI", 9),
        )
        self.lbl_refresh.pack(side="right", padx=(0, 4))

        self.size_btn = tk.Menubutton(
            controls,
            text=f"{format_window_size(self.win_width, self.win_height)} ▼",
            bg=COLORS["panel_bg"],
            fg=COLORS["text"],
            activebackground=COLORS["accent_dark"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            padx=8,
            pady=4,
            cursor="hand2",
        )
        self.size_menu = tk.Menu(
            self.size_btn,
            tearoff=0,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            activebackground=COLORS["accent"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9),
        )
        self.size_btn.config(menu=self.size_menu)
        self._populate_size_menu()
        self.size_btn.pack(side="right", padx=(4, 10))

        self.lbl_size = tk.Label(
            controls,
            text=TRANSLATIONS[self.lang]["size_label"],
            bg=COLORS["bg"],
            fg=COLORS["text_dim"],
            font=("Segoe UI", 9),
        )
        self.lbl_size.pack(side="right", padx=(0, 4))
        self._update_header_compact_mode()

    def _populate_refresh_menu(self) -> None:
        self.refresh_menu.delete(0, "end")
        for ms in REFRESH_OPTIONS_MS:
            lbl = format_interval(ms, self.lang)
            self.refresh_menu.add_command(
                label=lbl,
                command=lambda val=ms: self.on_change_refresh(val),
            )
        self.refresh_btn.config(text=f"{format_interval(self.refresh_ms, self.lang)} ▼")

    def _populate_size_menu(self) -> None:
        self.size_menu.delete(0, "end")
        for w, h in WINDOW_SIZE_OPTIONS:
            lbl = format_window_size(w, h)
            self.size_menu.add_command(
                label=lbl,
                command=lambda width=w, height=h: self.on_change_window_size(width, height),
            )
        self.size_btn.config(text=f"{format_window_size(self.win_width, self.win_height)} ▼")

    def _update_header_compact_mode(self) -> None:
        """Adapt header layout for narrow windows (800x480) so all controls fit without clipping."""
        compact = self.win_width <= 860
        self.lbl_app_title.config(font=("Segoe UI", 10 if compact else 12, "bold"))
        if compact:
            self.lbl_refresh.pack_forget()
            self.lbl_size.pack_forget()
        else:
            if not self.lbl_refresh.winfo_manager():
                self.lbl_refresh.pack(side="right", padx=(0, 4), after=self.refresh_btn)
            if not self.lbl_size.winfo_manager():
                self.lbl_size.pack(side="right", padx=(0, 4), after=self.size_btn)

    def _build_nav_bar(self) -> None:
        """Navigation bar for switching between the 4 instrument screens."""
        nav = tk.Frame(self.root, bg=COLORS["bg"], height=34)
        nav.pack(fill="x", side="top", padx=6, pady=(0, 4))
        nav.pack_propagate(False)

        t = TRANSLATIONS[self.lang]
        tabs = [
            ("load", t["tab_load"]),
            ("temp", t["tab_temp"]),
            ("fans", t["tab_fans"]),
            ("disks", t["tab_disks"]),
        ]
        for idx, (key, label) in enumerate(tabs):
            nav.grid_columnconfigure(idx, weight=1, uniform="nav")
            btn = tk.Button(
                nav,
                text=label,
                command=lambda k=key: self.switch_screen(k),
                bg=COLORS["panel_bg"],
                fg=COLORS["text_dim"],
                activebackground=COLORS["accent"],
                activeforeground=COLORS["text"],
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=COLORS["border"],
                cursor="hand2",
            )
            pad_l = 0 if idx == 0 else 3
            pad_r = 0 if idx == len(tabs) - 1 else 3
            btn.grid(row=0, column=idx, sticky="nsew", padx=(pad_l, pad_r))
            self._nav_buttons[key] = btn

        nav.grid_rowconfigure(0, weight=1)

    def _build_main_area(self) -> None:
        self.main_container = tk.Frame(self.root, bg=COLORS["bg"])
        self.main_container.pack(fill="both", expand=True, padx=6, pady=0)

        t = TRANSLATIONS[self.lang]
        self.sec_load = ScreenSection(self.main_container, t["sec_load"])
        self.sec_temp = ScreenSection(self.main_container, t["sec_temp"])
        self.sec_fans = ScreenSection(self.main_container, t["sec_fans"])
        self.sec_disks = ScreenSection(self.main_container, t["sec_disks"])
        self.sec_graph = GraphSection(
            self.main_container,
            t["sec_graph"],
            t["graph_scale_hint"],
            t["graph_legend"],
        )

        self._screens = {
            "load": self.sec_load,
            "temp": self.sec_temp,
            "fans": self.sec_fans,
            "disks": self.sec_disks,
        }
        self.switch_screen(self.active_screen)

    def _update_view_visibility(self) -> None:
        t = TRANSLATIONS[self.lang]
        if self.graph_mode:
            for sec in self._screens.values():
                sec.pack_forget()
            self.sec_graph.pack(fill="both", expand=True)
            self.btn_graph.config(
                text=t["btn_gauges"],
                bg=COLORS["accent_dark"],
                highlightbackground=COLORS["accent"],
            )
            for btn in self._nav_buttons.values():
                btn.config(
                    bg=COLORS["panel_bg"],
                    fg=COLORS["text_dim"],
                    highlightbackground=COLORS["border"],
                )
        else:
            self.sec_graph.pack_forget()
            for key, sec in self._screens.items():
                if key == self.active_screen:
                    sec.pack(fill="both", expand=True)
                else:
                    sec.pack_forget()
            self.btn_graph.config(
                text=t["btn_graph"],
                bg=COLORS["panel_bg"],
                highlightbackground=COLORS["border"],
            )
            for key, btn in self._nav_buttons.items():
                if key == self.active_screen:
                    btn.config(
                        bg=COLORS["accent_dark"],
                        fg=COLORS["text"],
                        highlightbackground=COLORS["accent"],
                    )
                else:
                    btn.config(
                        bg=COLORS["panel_bg"],
                        fg=COLORS["text_dim"],
                        highlightbackground=COLORS["border"],
                    )

    def toggle_graph_mode(self) -> None:
        self.graph_mode = not self.graph_mode
        self._update_view_visibility()
        if self.graph_mode:
            self._render_graph()

    def switch_screen(self, screen_key: str) -> None:
        if screen_key not in self._screens:
            return
        self.active_screen = screen_key
        self.graph_mode = False
        self._update_view_visibility()

    def _build_status_bar(self) -> None:
        bar = tk.Frame(
            self.root,
            bg=COLORS["bg"],
            height=24,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        bar.pack(fill="x", side="bottom", padx=6, pady=(4, 6))
        bar.pack_propagate(False)

        self.lbl_status_left = tk.Label(
            bar,
            text="",
            bg=COLORS["bg"],
            fg=COLORS["text_dim"],
            font=("Segoe UI", 8),
            anchor="w",
            padx=8,
        )
        self.lbl_status_left.pack(side="left", fill="y")

        self.lbl_status_right = tk.Label(
            bar,
            text="",
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=("Consolas", 8),
            anchor="e",
            padx=8,
        )
        self.lbl_status_right.pack(side="right", fill="y")

    def on_change_refresh(self, ms: int) -> None:
        self.refresh_ms = ms
        self.collector.set_interval_ms(ms)
        self.refresh_btn.config(text=f"{format_interval(ms, self.lang)} ▼")
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
        self._schedule_refresh()

    def on_change_window_size(self, width: int, height: int) -> None:
        if (width, height) == (self.win_width, self.win_height):
            return
        self.win_width = width
        self.win_height = height
        self._apply_window_geometry()
        self.size_btn.config(text=f"{format_window_size(width, height)} ▼")
        self._update_header_compact_mode()
        self.root.update_idletasks()

        self._load_signature = None
        self._temp_signature = None
        self._fan_signature = None
        self._disk_signature = None
        self._update_ui()

    def toggle_language(self) -> None:
        self.lang = "en" if self.lang == "ru" else "ru"
        t = TRANSLATIONS[self.lang]

        self.root.title(t["window_title"])
        self.lbl_app_title.config(text=t["header_title"])
        self.lbl_size.config(text=t["size_label"])
        self.lbl_refresh.config(text=t["refresh_label"])
        self.btn_lang.config(text=t["btn_lang"])
        self.btn_about.config(text=t["btn_about"])
        self.btn_exit.config(text=t["btn_exit"])

        self._nav_buttons["load"].config(text=t["tab_load"])
        self._nav_buttons["temp"].config(text=t["tab_temp"])
        self._nav_buttons["fans"].config(text=t["tab_fans"])
        self._nav_buttons["disks"].config(text=t["tab_disks"])

        self.sec_load.set_title(t["sec_load"])
        self.sec_temp.set_title(t["sec_temp"])
        self.sec_fans.set_title(t["sec_fans"])
        self.sec_disks.set_title(t["sec_disks"])
        self.sec_graph.set_titles(t["sec_graph"], t["graph_scale_hint"], t["graph_legend"])
        self._update_view_visibility()

        self._populate_refresh_menu()

        self._load_signature = None
        self._temp_signature = None
        self._fan_signature = None
        self._disk_signature = None
        self._update_ui()

        if self._about_win and self._about_win.winfo_exists():
            self._about_win.destroy()
            self.open_about()

    def open_about(self) -> None:
        if self._about_win and self._about_win.winfo_exists():
            self._about_win.lift()
            self._about_win.focus_force()
            return

        t = TRANSLATIONS[self.lang]
        win = tk.Toplevel(self.root)
        self._about_win = win
        win.title(t["about_title"])
        win.configure(bg=COLORS["bg"])
        win.resizable(False, False)
        win.transient(self.root)
        win.attributes("-topmost", True)
        win.grab_set()

        w, h = 420, 220
        x = self.root.winfo_x() + max(0, (self.win_width - w) // 2)
        y = self.root.winfo_y() + max(0, (self.win_height - h) // 2)
        win.geometry(f"{w}x{h}+{x}+{y}")

        win.update_idletasks()
        self._disable_minmax_buttons(self._get_top_hwnd(win))

        frame = tk.Frame(
            win,
            bg=COLORS["panel_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=2,
            padx=18,
            pady=14,
        )
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        tk.Label(
            frame,
            text=t["about_prog"],
            bg=COLORS["panel_bg"],
            fg=COLORS["accent"],
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        info_rows = [
            (t["about_author"], AUTHOR_NAME),
            (t["about_email"], AUTHOR_EMAILS),
            (t["about_ver"], APP_VERSION),
        ]
        for label_txt, val_txt in info_rows:
            row = tk.Frame(frame, bg=COLORS["panel_bg"])
            row.pack(fill="x", pady=3)
            tk.Label(
                row,
                text=label_txt,
                bg=COLORS["panel_bg"],
                fg=COLORS["text_dim"],
                font=("Segoe UI", 9, "bold"),
                width=17,
                anchor="w",
            ).pack(side="left")
            tk.Label(
                row,
                text=val_txt,
                bg=COLORS["panel_bg"],
                fg=COLORS["text"],
                font=("Consolas", 9),
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

        tk.Button(
            frame,
            text=t["about_close"],
            command=win.destroy,
            bg=COLORS["accent_dark"],
            fg=COLORS["text"],
            activebackground=COLORS["accent"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=18,
            pady=4,
            cursor="hand2",
        ).pack(side="bottom", pady=(12, 0))

    def _schedule_refresh(self) -> None:
        if self._closing:
            return
        self._update_ui()
        self._after_id = self.root.after(self.refresh_ms, self._schedule_refresh)

    def _update_ui(self) -> None:
        snap = self.collector.get_snapshot()
        t = TRANSLATIONS[self.lang]

        # --- Screen 1: Utilization (speedometers) ---
        self._update_load_screen(snap)

        # --- Screen 2: Temperatures (fuel temperature gauges) ---
        self._update_temps_screen(snap["temps"])

        # --- Screen 3: Fans (tachometers) ---
        self._update_fans_screen(snap["fans"])

        # --- Screen 4: Disk used space (fuel quantity gauges) ---
        self._update_disks_screen(snap["disks"])

        # --- Rolling history and Graph mode ---
        self._record_graph_sample(snap)
        if self.graph_mode:
            self._render_graph()

        # --- Status bar ---
        backend = snap["backend"]
        warn_key = snap["warn_key"]
        left_txt = f"{t['status_source']} {backend}"
        if warn_key and warn_key in t:
            left_txt += f"   |   {t[warn_key]}"

        self.lbl_status_left.config(
            text=left_txt,
            fg=COLORS["danger"] if warn_key else COLORS["text_dim"],
        )
        self.lbl_status_right.config(
            text=f"{t['status_updated']} {snap['timestamp']}  [{format_interval(self.refresh_ms, self.lang)}]"
        )

    def _place_in_grid(self, widget: tk.Widget, idx: int, cols: int) -> None:
        pad = self.GAUGE_GAP // 2
        widget.grid(
            row=idx // cols,
            column=idx % cols,
            padx=pad,
            pady=pad,
        )

    def _get_section_body_size(self, screen_key: str) -> Tuple[int, int]:
        sec = self._screens[screen_key]
        fallback_w = self.win_width - 28
        fallback_h = self.win_height - 166
        return sec.get_body_size(
            fallback_w=fallback_w,
            fallback_h=fallback_h,
            use_measured=(screen_key == self.active_screen),
        )

    def _update_load_screen(self, snap: Dict) -> None:
        t = TRANSLATIONS[self.lang]
        gpu_loads: List[Tuple[str, float]] = snap["gpu_loads"]
        avail_w, avail_h = self._get_section_body_size("load")
        total_count = 6 + (len(gpu_loads) if gpu_loads else 1)
        cols, _rows, gw, gh = compute_best_grid(total_count, avail_w, avail_h, self.GAUGE_GAP)

        sig = (self.lang, tuple(name for name, _ in gpu_loads), cols, gw, gh)

        if sig != self._load_signature:
            for w in self.sec_load.inner.winfo_children():
                w.destroy()
            self._load_gauges.clear()
            self._load_signature = sig

            slot = 0

            def add_speedometer(
                key: str,
                title: str,
                max_val: float,
                legend: str,
                tick_labels: List[str],
                zones: Optional[List[Tuple[float, float, str]]] = None,
            ) -> None:
                nonlocal slot
                gauge = AviationGauge(
                    self.sec_load.inner,
                    title=title,
                    gauge_type="speedometer",
                    min_val=0.0,
                    max_val=max_val,
                    dial_legend=legend,
                    tick_labels=tick_labels,
                    zones=zones,
                    width=gw,
                    height=gh,
                )
                self._place_in_grid(gauge, slot, cols)
                self._load_gauges[key] = gauge
                slot += 1

            add_speedometer("cpu", t["lbl_cpu_total"], 100.0, "CPU %", ["0", "20", "40", "60", "80", "100"])
            add_speedometer("ram", t["lbl_ram_usage"], 100.0, "RAM %", ["0", "20", "40", "60", "80", "100"])

            if gpu_loads:
                for idx, (name, _) in enumerate(gpu_loads):
                    add_speedometer(
                        f"gpu:{idx}:{name}",
                        name,
                        100.0,
                        "GPU %",
                        ["0", "20", "40", "60", "80", "100"],
                    )
            else:
                add_speedometer("gpu_none", t["lbl_gpu_load"], 100.0, "GPU %", ["0", "20", "40", "60", "80", "100"])

            disk_zones = [
                (0.00, 0.65, COLORS["accent"]),
                (0.65, 0.80, COLORS["warn"]),
                (0.80, 1.00, COLORS["danger"]),
            ]
            add_speedometer(
                "disk_r",
                t["lbl_disk_read"],
                250.0,
                t["unit_mb_s"],
                ["0", "50", "100", "150", "200", "250"],
                zones=disk_zones,
            )
            add_speedometer(
                "disk_w",
                t["lbl_disk_write"],
                250.0,
                t["unit_mb_s"],
                ["0", "50", "100", "150", "200", "250"],
                zones=disk_zones,
            )

            net_zones = [
                (0.00, 0.75, COLORS["accent"]),
                (0.75, 0.90, COLORS["warn"]),
                (0.90, 1.00, COLORS["danger"]),
            ]
            add_speedometer(
                "net_rx",
                t["lbl_net_down"],
                10.0,
                t["unit_mb_s"],
                ["0", "2", "4", "6", "8", "10"],
                zones=net_zones,
            )
            add_speedometer(
                "net_tx",
                t["lbl_net_up"],
                10.0,
                t["unit_mb_s"],
                ["0", "2", "4", "6", "8", "10"],
                zones=net_zones,
            )

        # Update speedometer readings
        cpu_pct = snap["cpu_percent"]
        cpu_mhz = snap["cpu_freq"]
        self._load_gauges["cpu"].set_value(
            cpu_pct,
            f"{cpu_pct:.1f} %",
            f"{cpu_mhz:.0f} {t['unit_mhz']}",
            critical=(cpu_pct >= 90.0),
            warn=(75.0 <= cpu_pct < 90.0),
        )

        ram_pct = snap["ram_percent"]
        self._load_gauges["ram"].set_value(
            ram_pct,
            f"{ram_pct:.1f} %",
            f"{snap['ram_used_gb']:.1f}/{snap['ram_total_gb']:.1f} {t['unit_gb']}",
            critical=(ram_pct >= 90.0),
            warn=(75.0 <= ram_pct < 90.0),
        )

        if gpu_loads:
            for idx, (name, val) in enumerate(gpu_loads):
                key = f"gpu:{idx}:{name}"
                if key in self._load_gauges:
                    self._load_gauges[key].set_value(
                        val,
                        f"{val:.1f} %",
                        "",
                        critical=(val >= 90.0),
                        warn=(75.0 <= val < 90.0),
                    )
        elif "gpu_none" in self._load_gauges:
            self._load_gauges["gpu_none"].set_value(0.0, "--", t["no_gpu_data"])

        r_mbs = snap["disk_read_mbs"]
        w_mbs = snap["disk_write_mbs"]
        self._load_gauges["disk_r"].set_value(
            r_mbs,
            f"{r_mbs:.2f} {t['unit_mb_s']}",
            "READ",
            critical=(r_mbs > 200.0),
            warn=(160.0 < r_mbs <= 200.0),
        )
        self._load_gauges["disk_w"].set_value(
            w_mbs,
            f"{w_mbs:.2f} {t['unit_mb_s']}",
            "WRITE",
            critical=(w_mbs > 200.0),
            warn=(160.0 < w_mbs <= 200.0),
        )

        rx_kbs = snap["net_down_kbs"]
        tx_kbs = snap["net_up_kbs"]
        rx_mbs = rx_kbs / 1024.0
        tx_mbs = tx_kbs / 1024.0
        rx_txt = f"{rx_mbs:.2f} {t['unit_mb_s']}" if rx_kbs >= 1024.0 else f"{rx_kbs:.1f} {t['unit_kb_s']}"
        tx_txt = f"{tx_mbs:.2f} {t['unit_mb_s']}" if tx_kbs >= 1024.0 else f"{tx_kbs:.1f} {t['unit_kb_s']}"
        self._load_gauges["net_rx"].set_value(rx_mbs, rx_txt, "↓ RX", critical=False)
        self._load_gauges["net_tx"].set_value(tx_mbs, tx_txt, "↑ TX", critical=False)

    def _update_temps_screen(self, temps: Dict[str, List[Tuple[str, float]]]) -> None:
        t = TRANSLATIONS[self.lang]
        cat_order = [
            ("cpu", t["cat_cpu"]),
            ("mobo", t["cat_mobo"]),
            ("ram", t["cat_ram"]),
            ("gpu", t["cat_gpu"]),
            ("storage", t["cat_storage"]),
            ("other", t["cat_other"]),
        ]

        # Collect all temperature sensors into a single auto-fitted grid without scrollbars
        flat_items: List[Tuple[str, str, str, float]] = []
        for cat_key, cat_title in cat_order:
            for idx, (name, val) in enumerate(temps.get(cat_key, [])):
                flat_items.append((f"{cat_key}:{idx}:{name}", name, cat_title, val))

        avail_w, avail_h = self._get_section_body_size("temp")
        cols, _rows, gw, gh = compute_best_grid(len(flat_items), avail_w, avail_h, self.GAUGE_GAP)
        sig = (self.lang, tuple(item[0] for item in flat_items), cols, gw, gh)

        if sig != self._temp_signature:
            for w in self.sec_temp.inner.winfo_children():
                w.destroy()
            self._temp_gauges.clear()
            self._temp_signature = sig

            if not flat_items:
                tk.Label(
                    self.sec_temp.inner,
                    text=t["no_temp_data"],
                    bg=COLORS["panel_bg"],
                    fg=COLORS["danger"],
                    font=("Segoe UI", 10, "bold"),
                    justify="center",
                    padx=16,
                    pady=20,
                ).pack()
                return

            for slot, (key, name, _cat_title, _val) in enumerate(flat_items):
                gauge = AviationGauge(
                    self.sec_temp.inner,
                    title=name,
                    gauge_type="fuel_temp",
                    min_val=0.0,
                    max_val=120.0,
                    dial_legend="FUEL TEMP °C",
                    tick_labels=["0", "20", "40", "60", "80", "100", "120"],
                    width=gw,
                    height=gh,
                )
                self._place_in_grid(gauge, slot, cols)
                self._temp_gauges[key] = gauge

        for key, _name, cat_title, val in flat_items:
            if key in self._temp_gauges:
                is_hot = val >= 75.0
                is_warm = 65.0 <= val < 75.0
                self._temp_gauges[key].set_value(
                    val,
                    f"{val:.1f} °C",
                    cat_title,
                    critical=is_hot,
                    warn=is_warm,
                )

    def _update_fans_screen(self, fans: List[Tuple[str, float]]) -> None:
        t = TRANSLATIONS[self.lang]
        avail_w, avail_h = self._get_section_body_size("fans")
        cols, _rows, gw, gh = compute_best_grid(len(fans), avail_w, avail_h, self.GAUGE_GAP)
        sig = (self.lang, tuple(name for name, _ in fans), cols, gw, gh)

        if sig != self._fan_signature:
            for w in self.sec_fans.inner.winfo_children():
                w.destroy()
            self._fan_gauges.clear()
            self._fan_signature = sig

            if not fans:
                tk.Label(
                    self.sec_fans.inner,
                    text=t["no_fan_data"],
                    bg=COLORS["panel_bg"],
                    fg=COLORS["danger"],
                    font=("Segoe UI", 10, "bold"),
                    justify="center",
                    padx=16,
                    pady=20,
                ).pack()
                return

            for idx, (name, _) in enumerate(fans):
                key = f"{idx}:{name}"
                is_pct = "(%)" in name
                if is_pct:
                    gauge = AviationGauge(
                        self.sec_fans.inner,
                        title=name,
                        gauge_type="tachometer",
                        min_val=0.0,
                        max_val=100.0,
                        dial_legend="FAN %",
                        tick_labels=["0", "20", "40", "60", "80", "100"],
                        zones=[
                            (0.00, 0.75, COLORS["accent"]),
                            (0.75, 0.90, COLORS["warn"]),
                            (0.90, 1.00, COLORS["danger"]),
                        ],
                        width=gw,
                        height=gh,
                    )
                else:
                    gauge = AviationGauge(
                        self.sec_fans.inner,
                        title=name,
                        gauge_type="tachometer",
                        min_val=0.0,
                        max_val=4000.0,
                        dial_legend="RPM x1000",
                        tick_labels=["0", "1", "2", "3", "4"],
                        minor_per_major=5,
                        zones=[
                            (0.00, 0.65, COLORS["accent"]),
                            (0.65, 0.75, COLORS["warn"]),
                            (0.75, 1.00, COLORS["danger"]),
                        ],
                        width=gw,
                        height=gh,
                    )
                self._place_in_grid(gauge, idx, cols)
                self._fan_gauges[key] = gauge

        for idx, (name, val) in enumerate(fans):
            key = f"{idx}:{name}"
            if key in self._fan_gauges:
                if "(%)" in name:
                    self._fan_gauges[key].set_value(
                        val,
                        f"{val:.0f} %",
                        "",
                        critical=(val >= 90.0),
                        warn=(75.0 <= val < 90.0),
                    )
                else:
                    self._fan_gauges[key].set_value(
                        val,
                        f"{val:.0f} RPM",
                        "",
                        critical=(val == 0.0 or val >= 3000.0),
                        warn=(2600.0 <= val < 3000.0),
                    )

    def _update_disks_screen(self, disks: List[Tuple[str, float, float, float]]) -> None:
        t = TRANSLATIONS[self.lang]
        avail_w, avail_h = self._get_section_body_size("disks")
        cols, _rows, gw, gh = compute_best_grid(len(disks), avail_w, avail_h, self.GAUGE_GAP)
        sig = (self.lang, tuple(d[0] for d in disks), cols, gw, gh)

        if sig != self._disk_signature:
            for w in self.sec_disks.inner.winfo_children():
                w.destroy()
            self._disk_gauges.clear()
            self._disk_signature = sig

            if not disks:
                tk.Label(
                    self.sec_disks.inner,
                    text=t["no_disk_data"],
                    bg=COLORS["panel_bg"],
                    fg=COLORS["text_dim"],
                    font=("Segoe UI", 10, "bold"),
                    justify="center",
                    padx=16,
                    pady=20,
                ).pack()
                return

            for idx, (dev, _, _, _) in enumerate(disks):
                gauge = AviationGauge(
                    self.sec_disks.inner,
                    title=dev,
                    gauge_type="fuel_level",
                    min_val=0.0,
                    max_val=100.0,
                    dial_legend="FUEL QTY",
                    tick_labels=["E", "1/4", "1/2", "3/4", "F"],
                    width=gw,
                    height=gh,
                )
                self._place_in_grid(gauge, idx, cols)
                self._disk_gauges[dev] = gauge

        for dev, used_pct, used_gb, total_gb in disks:
            if dev in self._disk_gauges:
                self._disk_gauges[dev].set_value(
                    used_pct,
                    f"{used_gb:.1f} {t['unit_gb']} ({used_pct:.0f}%)",
                    f"{t['lbl_used_of']} {total_gb:.0f} {t['unit_gb']}",
                    critical=(used_pct >= 90.0),
                    warn=(80.0 <= used_pct < 90.0),
                )

    def _record_graph_sample(self, snap: Dict) -> None:
        series = extract_graph_series(snap, self.lang)
        self._graph_last_series = series
        for key, _label, norm_val, _disp in series:
            if key not in self._graph_colors:
                color_idx = len(self._graph_colors) % len(GRAPH_PALETTE)
                self._graph_colors[key] = GRAPH_PALETTE[color_idx]
            hist = self._graph_history.setdefault(key, [])
            hist.append(norm_val)
            if len(hist) > GRAPH_HISTORY_LEN:
                del hist[:-GRAPH_HISTORY_LEN]

    def _render_graph(self) -> None:
        w = self.sec_graph.canvas.winfo_width()
        h = self.sec_graph.canvas.winfo_height()
        if w < 120 or h < 100:
            w = self.win_width - 28
            h = self.win_height - 166
        meta = [
            (key, label, self._graph_colors.get(key, GRAPH_PALETTE[0]), disp)
            for key, label, _norm_val, disp in self._graph_last_series
        ]
        self.sec_graph.render(meta, self._graph_history, w, h)

    def on_exit(self) -> None:
        self._closing = True
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
        if self._pin_after_id is not None:
            self.root.after_cancel(self._pin_after_id)
        self.collector.stop()
        self.root.destroy()


def main() -> None:
    elevate_if_needed()
    root = tk.Tk()
    SystemMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
