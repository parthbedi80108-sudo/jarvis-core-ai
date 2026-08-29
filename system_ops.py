"""
system_ops.py — Cross-platform system operations for JARVIS.
Handles OS detection, browser/app launching, system stats, screenshots, clipboard, etc.
"""

import os
import sys
import platform
import subprocess
import time
import json
import webbrowser
import urllib.parse
from pathlib import Path

import psutil
import pyperclip
import requests

# ---------------------------------------------------------------------------
# Platform helpers
# ---------------------------------------------------------------------------

def get_platform():
    """Return 'windows', 'macos', or 'linux'."""
    s = sys.platform
    if s.startswith("win"):
        return "windows"
    elif s == "darwin":
        return "macos"
    else:
        return "linux"


PLATFORM = get_platform()

# ---------------------------------------------------------------------------
# Browser / App launching
# ---------------------------------------------------------------------------

WEBSITES = {
    "youtube":   "https://www.youtube.com",
    "yt":        "https://www.youtube.com",
    "reddit":    "https://www.reddit.com",
    "github":    "https://github.com",
    "leetcode":  "https://leetcode.com",
    "google":    "https://www.google.com",
    "chatgpt":   "https://chat.openai.com",
    "gpt":       "https://chat.openai.com",
    "twitter":   "https://x.com",
    "x":         "https://x.com",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
    "netflix":   "https://www.netflix.com",
    "spotify":   "https://open.spotify.com",
}

APP_MAP = {
    "notepad":     {"cmd": ["notepad"]},
    "calculator":  {"cmd": ["calc"]},
    "calc":        {"cmd": ["calc"]},
    "paint":       {"cmd": ["mspaint"]},
    "terminal":    {"cmd": ["cmd"]},
    "cmd":         {"cmd": ["cmd"]},
    "chrome":      {"cmd": ["chrome"]},
    "firefox":     {"cmd": ["firefox"]},
    "edge":        {"cmd": ["msedge"]},
    "vscode":      {"cmd": ["code"]},
    "code":        {"cmd": ["code"]},
    "cursor":      {"cmd": ["cursor"]},
    "file explorer": {"cmd": ["explorer"]},
    "explorer":    {"cmd": ["explorer"]},
    "finder":      {"cmd": ["open", "-R", "."]},
    "settings":    {"cmd": ["start", "ms-settings:"]},
    "terminal app":{"cmd": ["gnome-terminal"]},
}

# macOS-specific overrides
if PLATFORM == "macos":
    APP_MAP.update({
        "notepad":     {"cmd": ["open", "-a", "TextEdit"]},
        "calculator":  {"cmd": ["open", "-a", "Calculator"]},
        "paint":       {"cmd": ["open", "-a", "Preview"]},
        "terminal":    {"cmd": ["open", "-a", "Terminal"]},
        "chrome":      {"cmd": ["open", "-a", "Google Chrome"]},
        "firefox":     {"cmd": ["open", "-a", "Firefox"]},
        "edge":        {"cmd": ["open", "-a", "Microsoft Edge"]},
        "vscode":      {"cmd": ["open", "-a", "Visual Studio Code"]},
        "cursor":      {"cmd": ["open", "-a", "Cursor"]},
        "file explorer":{"cmd": ["open", "."]},
        "explorer":    {"cmd": ["open", "."]},
        "settings":    {"cmd": ["open", "-a", "System Preferences"]},
    })

# Linux-specific overrides
elif PLATFORM == "linux":
    APP_MAP.update({
        "terminal":    {"cmd": ["gnome-terminal"]},
        "terminal app":{"cmd": ["gnome-terminal"]},
        "file explorer":{"cmd": ["xdg-open", "."]},
        "explorer":    {"cmd": ["xdg-open", "."]},
        "settings":    {"cmd": ["gnome-control-center"]},
    })


def open_website(name):
    """Open a known website or search Google."""
    key = name.lower().strip()
    if key in WEBSITES:
        webbrowser.open(WEBSITES[key])
        return f"Opening {key.title()} for you."
    # Fallback: Google search
    query = urllib.parse.quote(name)
    webbrowser.open(f"https://www.google.com/search?q={query}")
    return f"Searching Google for '{name}'."


def open_app(name):
    """Open a known local application."""
    key = name.lower().strip()
    if key in APP_MAP:
        info = APP_MAP[key]
        try:
            subprocess.Popen(info["cmd"])
            return f"Launching {key.title()}."
        except FileNotFoundError:
            return f"Could not find '{key}' on this system."
    return None  # not found — let caller handle fallback


# ---------------------------------------------------------------------------
# System stats (cross-platform)
# ---------------------------------------------------------------------------

def get_system_stats():
    """Return a dict of current system stats."""
    cpu = psutil.cpu_percent(interval=0.3)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    stats = {
        "cpu_percent": cpu,
        "ram_percent": mem.percent,
        "ram_used_gb": round(mem.used / (1024 ** 3), 1),
        "ram_total_gb": round(mem.total / (1024 ** 3), 1),
        "disk_percent": disk.percent,
        "disk_used_gb": round(disk.used / (1024 ** 3), 1),
        "disk_total_gb": round(disk.total / (1024 ** 3), 1),
        "platform": platform.system(),
        "hostname": platform.node(),
        "uptime": _get_uptime(),
    }

    # Battery (laptops)
    battery = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    if battery:
        stats["battery_percent"] = battery.percent
        stats["battery_plugged"] = battery.power_plugged

    return stats


def _get_uptime():
    """Human-readable uptime."""
    up = time.time() - psutil.boot_time()
    hours, rem = divmod(int(up), 3600)
    mins, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}h {mins}m"
    return f"{mins}m {secs}s"


def get_stats_summary():
    """One-line human-readable stats."""
    s = get_system_stats()
    parts = [f"CPU {s['cpu_percent']}%", f"RAM {s['ram_percent']}%"]
    if "battery_percent" in s:
        plug = "+" if s["battery_plugged"] else "-"
        parts.append(f"Battery {s['battery_percent']}%{plug}")
    parts.append(f"Uptime {s['uptime']}")
    return " | ".join(parts)


# ---------------------------------------------------------------------------
# Clipboard
# ---------------------------------------------------------------------------

def clipboard_read():
    try:
        return pyperclip.paste()
    except Exception:
        return None


def clipboard_clear():
    try:
        pyperclip.copy("")
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Screenshot (cross-platform via mss)
# ---------------------------------------------------------------------------

def take_screenshot(save_path=None):
    """Take a screenshot and return the file path."""
    import mss
    if save_path is None:
        save_path = os.path.join(os.getcwd(), "static", "img", "screenshot.png")
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with mss.mss() as sct:
        sct.shot(output=save_path)
    return save_path


# ---------------------------------------------------------------------------
# File operations (safe)
# ---------------------------------------------------------------------------

def read_file(filepath):
    """Read a file and return its content. Limits to 50KB."""
    p = Path(filepath).expanduser().resolve()
    if not p.exists():
        return None, "File not found."
    if p.stat().st_size > 50_000:
        return None, "File too large (max 50KB for reading)."
    try:
        return p.read_text(encoding="utf-8"), None
    except UnicodeDecodeError:
        return None, "Cannot read binary file."


def write_file(filepath, content):
    """Write content to a file."""
    p = Path(filepath).expanduser().resolve()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return True, f"Written to {p}"
    except Exception as e:
        return False, str(e)


# ---------------------------------------------------------------------------
# Weather (wttr.in — no API key needed)
# ---------------------------------------------------------------------------

def get_weather(city=""):
    """Get weather from wttr.in. Returns markdown-ish string."""
    city = city.strip() or "auto"
    try:
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"
        resp = requests.get(url, timeout=5, headers={"User-Agent": "curl/7.81"})
        data = resp.json()
        current = data["current_condition"][0]
        area = data.get("nearest_area", [{}])[0]
        name = area.get("areaName", [{}])[0].get("value", city)

        lines = [
            f"**Weather for {name}**",
            f"Temperature: {current['temp_C']}C / {current['temp_F']}F",
            f"Condition: {current['weatherDesc'][0]['value']}",
            f"Humidity: {current['humidity']}%",
            f"Wind: {current['windspeedKmph']} km/h {current['winddir16Point']}",
            f"Visibility: {current['visibility']} km",
        ]

        # 3-day forecast
        if "weather" in data:
            lines.append("\n**3-Day Forecast:**")
            for day in data["weather"][:3]:
                date = day["date"]
                max_t = day["maxtempC"]
                min_t = day["mintempC"]
                desc = day["hourly"][4]["weatherDesc"][0]["value"]
                lines.append(f"  {date}: {min_t}-{max_t}C -- {desc}")

        return "\n".join(lines)
    except Exception as e:
        return f"Could not fetch weather: {e}"


# ---------------------------------------------------------------------------
# Volume / Brightness (platform-specific best-effort)
# ---------------------------------------------------------------------------

def set_volume(action):
    """Set volume: 'up', 'down', 'mute', 'unmute', 'max'."""
    try:
        if PLATFORM == "windows":
            if action == "mute":
                os.system("powershell (New-Object -ComObject WScript.Shell).SendKeys([char]173)")
                return "Volume muted."
            elif action == "unmute":
                os.system("powershell (New-Object -ComObject WScript.Shell).SendKeys([char]173)")
                return "Volume unmuted."
            elif action == "max":
                for _ in range(50):
                    os.system("powershell (New-Object -ComObject WScript.Shell).SendKeys([char]175)")
                return "Volume maximized."
            elif action == "up":
                for _ in range(5):
                    os.system("powershell (New-Object -ComObject WScript.Shell).SendKeys([char]175)")
                return "Volume increased."
            elif action == "down":
                for _ in range(5):
                    os.system("powershell (New-Object -ComObject WScript.Shell).SendKeys([char]174)")
                return "Volume decreased."
        elif PLATFORM == "macos":
            if action == "mute":
                subprocess.run(["osascript", "-e", "set volume output muted true"])
                return "Volume muted."
            elif action == "unmute":
                subprocess.run(["osascript", "-e", "set volume output muted false"])
                return "Volume unmuted."
            elif action == "max":
                subprocess.run(["osascript", "-e", "set volume output volume 100"])
                return "Volume maximized."
            elif action == "up":
                subprocess.run(["osascript", "-e", "set volume output volume (output volume of (get volume settings) + 10)"])
                return "Volume increased."
            elif action == "down":
                subprocess.run(["osascript", "-e", "set volume output volume (output volume of (get volume settings) - 10)"])
                return "Volume decreased."
        elif PLATFORM == "linux":
            if action in ("mute", "unmute"):
                subprocess.run(["amixer", "-D", "pulse", "sset", "Master", "toggle"])
                return "Volume toggled."
            elif action == "max":
                subprocess.run(["amixer", "-D", "pulse", "sset", "Master", "100%"])
                return "Volume maximized."
            elif action == "up":
                subprocess.run(["amixer", "-D", "pulse", "sset", "Master", "5%+"])
                return "Volume increased."
            elif action == "down":
                subprocess.run(["amixer", "-D", "pulse", "sset", "Master", "5%-"])
                return "Volume decreased."
        return "Volume control not supported on this platform."
    except Exception as e:
        return f"Volume control failed: {e}"


def set_brightness(action):
    """Set brightness: 'up', 'down', 'max', 'min', or a number 0-100."""
    try:
        if PLATFORM == "windows":
            level_map = {"max": 100, "up": 80, "down": 20, "min": 10}
            level = level_map.get(action, 50)
            if action.isdigit():
                level = max(10, min(100, int(action)))
            ps_cmd = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {level})"
            subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True)
            return f"Brightness set to {level}%."
        elif PLATFORM == "macos":
            delta = {"up": "+", "down": "-", "max": "+", "min": "-"}.get(action, "+")
            subprocess.run(["osascript", "-e", f'tell application "System Events" to key code {16 if delta == "+" else 17}'])
            return f"Brightness adjusted."
        elif PLATFORM == "linux":
            subprocess.run(["brightnessctl", "set", "5%+" if action == "up" else "5%-"])
            return "Brightness adjusted."
        return "Brightness control not supported on this platform."
    except Exception as e:
        return f"Brightness control failed: {e}"


# ---------------------------------------------------------------------------
# Execute terminal command (safe — no shell=True)
# ---------------------------------------------------------------------------

def run_terminal_command(command_str, timeout=15):
    """Run a terminal command safely and return output."""
    try:
        parts = command_str.split()
        result = subprocess.run(
            parts,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        output = result.stdout.strip()
        if result.returncode != 0 and not output:
            output = result.stderr.strip()
        if not output:
            output = "(command completed with no output)"
        # Truncate very long output
        if len(output) > 3000:
            output = output[:3000] + "\n... (output truncated)"
        return output
    except subprocess.TimeoutExpired:
        return "Command timed out after 15 seconds."
    except FileNotFoundError:
        return f"Command not found: {parts[0]}"
    except Exception as e:
        return f"Error running command: {e}"


# ---------------------------------------------------------------------------
# Process list
# ---------------------------------------------------------------------------

def list_processes(top_n=10):
    """List top N processes by CPU usage."""
    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = p.info
            procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    procs.sort(key=lambda x: x.get("cpu_percent", 0) or 0, reverse=True)
    lines = ["**Top Processes:**", "```"]
    lines.append(f"{'PID':>6}  {'CPU%':>6}  {'RAM%':>6}  Name")
    lines.append("-" * 40)
    for p in procs[:top_n]:
        pid = p["pid"]
        cpu = p.get("cpu_percent", 0) or 0
        ram = p.get("memory_percent", 0) or 0
        name = (p.get("name", "?"))[:25]
        lines.append(f"{pid:>6}  {cpu:>5.1f}%  {ram:>5.1f}%  {name}")
    lines.append("```")
    return "\n".join(lines)
