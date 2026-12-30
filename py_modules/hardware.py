"""Détection matérielle locale multi-plateforme : Linux / SteamOS, Windows et macOS."""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from typing import Any


def _run_cmd(cmd: list[str], timeout: int = 5) -> str:
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _read_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read().strip()
    except OSError:
        return ""


def _is_dedicated_gpu(name: str) -> bool:
    low = name.lower()
    if any(k in low for k in ("rtx", "gtx", "rx ", "radeon pro", "arc a", "arc b")):
        return True
    if "nvidia" in low and "tegra" not in low:
        return True
    if "radeon" in low and not any(
        igpu in low for igpu in ("vega", "graphics", "raphael", "phoenix", "rembrandt", "barcelo")
    ):
        return True
    return False


def _clean_cpu_name(name: str) -> str:
    cleaned = re.sub(r"\((R|TM|r|tm)\)", "", name or "")
    return re.sub(r"\s+", " ", cleaned).strip() or "Processeur inconnu"


# ---------------- Linux / SteamOS ---------------- #

def _detect_linux_cpu() -> dict[str, Any]:
    cpuinfo = _read_file("/proc/cpuinfo")
    model = ""
    threads = 0
    max_mhz = 0.0

    for line in cpuinfo.splitlines():
        if ":" not in line:
            continue
        key, value = [p.strip() for p in line.split(":", 1)]
        if key == "model name" and not model:
            model = value
        elif key == "processor":
            threads += 1
        elif key == "cpu MHz":
            try:
                mhz = float(value)
                if mhz > max_mhz:
                    max_mhz = mhz
            except ValueError:
                pass

    if not model:
        lscpu_out = _run_cmd(["lscpu"])
        for line in lscpu_out.splitlines():
            low = line.lower()
            if low.startswith("model name:") or low.startswith("nom de modèle"):
                model = line.split(":", 1)[1].strip()
                break

    if not model:
        model = platform.processor() or "Unknown CPU"

    cores = threads or os.cpu_count() or 0
    freq_ghz = round(max_mhz / 1000.0, 2) if max_mhz > 0 else None
    return {
        "name": _clean_cpu_name(model),
        "threads": threads or os.cpu_count() or 0,
        "cores": cores,
        "freq_ghz": freq_ghz,
    }


def _detect_linux_ram_gb() -> float:
    meminfo = _read_file("/proc/meminfo")
    for line in meminfo.splitlines():
        if line.startswith("MemTotal:"):
            parts = line.split()
            if len(parts) >= 2:
                return round(float(parts[1]) / (1024.0 * 1024.0), 1)
    return 0.0


def _detect_linux_gpus() -> list[dict[str, Any]]:
    gpus: list[dict[str, Any]] = []
    seen: set[str] = set()

    lspci_out = _run_cmd(["lspci"])
    for line in lspci_out.splitlines():
        if not any(
            marker in line
            for marker in ("VGA compatible controller", "3D controller", "Display controller")
        ):
            continue
        desc = line.split(":", 2)[-1].strip() if line.count(":") >= 2 else line
        desc = re.sub(r"\s*\(rev\s+[0-9a-fA-F]+\)\s*$", "", desc).strip()
        if desc and desc not in seen:
            seen.add(desc)
            gpus.append({"name": desc, "dedicated": _is_dedicated_gpu(desc)})

    if not gpus:
        glx_out = _run_cmd(["glxinfo", "-B"])
        for line in glx_out.splitlines():
            if "Device:" in line or "OpenGL renderer string:" in line:
                desc = line.split(":", 1)[1].strip()
                desc = re.sub(r"\s*\([^)]*\)\s*$", "", desc).strip()
                if desc and desc not in seen:
                    seen.add(desc)
                    gpus.append({"name": desc, "dedicated": _is_dedicated_gpu(desc)})
                    break

    gpus.sort(key=lambda g: (0 if g["dedicated"] else 1))
    return gpus or [{"name": "Unknown GPU", "dedicated": False}]


def _detect_linux_os() -> dict[str, Any]:
    pretty = "Linux"
    os_id = "linux"
    for line in _read_file("/etc/os-release").splitlines():
        if line.startswith("PRETTY_NAME="):
            pretty = line.split("=", 1)[1].strip().strip('"')
        elif line.startswith("ID="):
            os_id = line.split("=", 1)[1].strip().strip('"').lower()
    return {
        "name": pretty,
        "id": os_id,
        "platform": "linux",
        "kernel": platform.release(),
        "is_steamos": "steamos" in os_id or "bazzite" in os_id or "holo" in pretty.lower(),
    }


def _detect_linux_form_factor() -> str:
    ps_dir = "/sys/class/power_supply"
    if os.path.isdir(ps_dir):
        for entry in os.listdir(ps_dir):
            if entry.startswith("BAT"):
                return "laptop"
    chassis = _read_file("/sys/class/dmi/id/chassis_type")
    if chassis in {"8", "9", "10", "11", "14", "30", "31", "32"}:
        return "laptop"
    return "desktop"


def _detect_storage_gb(path: str) -> dict[str, Any]:
    try:
        usage = shutil.disk_usage(path)
        return {
            "path": path,
            "total_gb": round(usage.total / (1024**3), 1),
            "free_gb": round(usage.free / (1024**3), 1),
        }
    except OSError:
        return {"path": path, "total_gb": 0.0, "free_gb": 0.0}


# ---------------- Windows ---------------- #

def _ps_json(script: str) -> Any:
    out = _run_cmd(
        ["powershell", "-NoProfile", "-Command", f"{script} | ConvertTo-Json -Compress"],
        timeout=8,
    )
    if not out:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return None


def _detect_windows_hardware() -> dict[str, Any]:
    cpu_data = _ps_json("Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed")
    if isinstance(cpu_data, dict):
        cpu_name = _clean_cpu_name(str(cpu_data.get("Name") or platform.processor() or "Unknown CPU"))
        cores = int(cpu_data.get("NumberOfCores") or os.cpu_count() or 0)
        threads = int(cpu_data.get("NumberOfLogicalProcessors") or cores)
        mhz = float(cpu_data.get("MaxClockSpeed") or 0)
        freq_ghz = round(mhz / 1000.0, 2) if mhz > 0 else None
    else:
        cpu_name = _clean_cpu_name(platform.processor() or "Unknown CPU")
        cores = os.cpu_count() or 0
        threads = cores
        freq_ghz = None

    ram_gb = 0.0
    cs_data = _ps_json("Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory")
    if isinstance(cs_data, dict) and cs_data.get("TotalPhysicalMemory"):
        ram_gb = round(float(cs_data["TotalPhysicalMemory"]) / (1024**3), 1)
    else:
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
                ram_gb = round(stat.ullTotalPhys / (1024**3), 1)
        except Exception:
            pass

    gpu_data = _ps_json("Get-CimInstance Win32_VideoController | Select-Object Name")
    gpus: list[dict[str, Any]] = []
    items = gpu_data if isinstance(gpu_data, list) else ([gpu_data] if isinstance(gpu_data, dict) else [])
    for item in items:
        name = str(item.get("Name") or "").strip()
        if name:
            gpus.append({"name": name, "dedicated": _is_dedicated_gpu(name)})
    gpus.sort(key=lambda g: (0 if g["dedicated"] else 1))
    if not gpus:
        gpus = [{"name": "Unknown GPU", "dedicated": False}]

    batt = _ps_json("Get-CimInstance Win32_Battery | Select-Object -First 1 Name")
    form_factor = "laptop" if batt else "desktop"

    drive = os.environ.get("SystemDrive", "C:") + "\\"
    return {
        "cpu": {"name": cpu_name, "threads": threads, "cores": cores, "freq_ghz": freq_ghz},
        "ram_gb": ram_gb,
        "gpu": gpus[0],
        "all_gpus": gpus,
        "storage": _detect_storage_gb(drive),
        "os": {
            "name": f"Windows {platform.release()}",
            "id": "windows",
            "platform": "windows",
            "kernel": platform.version(),
            "is_steamos": False,
        },
        "form_factor": form_factor,
    }


# ---------------- macOS ---------------- #

def _detect_macos_hardware() -> dict[str, Any]:
    cpu_name = _run_cmd(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor() or "Apple Silicon"
    cores = int(_run_cmd(["sysctl", "-n", "hw.physicalcpu"]) or os.cpu_count() or 0)
    threads = int(_run_cmd(["sysctl", "-n", "hw.logicalcpu"]) or cores)

    mem_bytes = _run_cmd(["sysctl", "-n", "hw.memsize"])
    ram_gb = round(float(mem_bytes) / (1024**3), 1) if mem_bytes.isdigit() else 0.0

    gpus: list[dict[str, Any]] = []
    disp = _run_cmd(["system_profiler", "SPDisplaysDataType"], timeout=8)
    for line in disp.splitlines():
        m = re.search(r"Chipset Model:\s*(.+)", line)
        if m:
            name = m.group(1).strip()
            gpus.append({"name": name, "dedicated": _is_dedicated_gpu(name) or "apple m" in name.lower()})
    gpus.sort(key=lambda g: (0 if g["dedicated"] else 1))
    if not gpus:
        if "apple m" in cpu_name.lower():
            gpus = [{"name": cpu_name, "dedicated": True}]
        else:
            gpus = [{"name": "Unknown GPU", "dedicated": False}]

    hw_model = _run_cmd(["sysctl", "-n", "hw.model"]).lower()
    form_factor = "laptop" if "macbook" in hw_model else "desktop"

    os_name = _run_cmd(["sw_vers", "-productName"]) or "macOS"
    os_ver = _run_cmd(["sw_vers", "-productVersion"]) or platform.mac_ver()[0]
    return {
        "cpu": {"name": _clean_cpu_name(cpu_name), "threads": threads, "cores": cores, "freq_ghz": None},
        "ram_gb": ram_gb,
        "gpu": gpus[0],
        "all_gpus": gpus,
        "storage": _detect_storage_gb(os.path.expanduser("~")),
        "os": {
            "name": f"{os_name} {os_ver}".strip(),
            "id": "macos",
            "platform": "macos",
            "kernel": platform.release(),
            "is_steamos": False,
        },
        "form_factor": form_factor,
    }


def detect_hardware() -> dict[str, Any]:
    """Détecte automatiquement le matériel sur Linux / SteamOS, Windows ou macOS."""
    if sys.platform.startswith("win"):
        return _detect_windows_hardware()
    if sys.platform == "darwin":
        return _detect_macos_hardware()

    gpus = _detect_linux_gpus()
    home = os.path.expanduser("~")
    return {
        "cpu": _detect_linux_cpu(),
        "ram_gb": _detect_linux_ram_gb(),
        "gpu": gpus[0],
        "all_gpus": gpus,
        "storage": _detect_storage_gb(home if os.path.exists(home) else "/"),
        "os": _detect_linux_os(),
        "form_factor": _detect_linux_form_factor(),
    }
