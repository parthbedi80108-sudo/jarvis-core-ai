"""
commands.py — Extensible command registry for JARVIS.
Each command is a handler function that returns a response string or None.
"""

import os
import re
import time
import threading
import platform
from datetime import datetime, timedelta
from pathlib import Path

import system_ops


class CommandRegistry:
    """Registry of slash-commands and natural-language command patterns."""

    def __init__(self):
        self.commands = {}        # name -> {handler, description, examples, type}
        self.patterns = []        # [(regex, handler)] for NL matching
        self._reminders = []      # active reminders
        self._register_builtins()

    # ------------------------------------------------------------------
    # Registration API
    # ------------------------------------------------------------------

    def register(self, name, handler, description="", examples=None, cmd_type="slash"):
        """Register a command handler.

        cmd_type: 'slash' (matches /name), 'nl' (natural language regex), 'both'
        """
        self.commands[name.lower()] = {
            "handler": handler,
            "description": description,
            "examples": examples or [],
            "type": cmd_type,
        }

    def register_pattern(self, regex, handler):
        """Register a natural language pattern handler."""
        self.patterns.append((re.compile(regex, re.IGNORECASE), handler))

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def execute(self, text):
        """Try to match and execute a command. Returns response string or None."""
        t = text.strip()

        # 1. Slash commands: /command args
        if t.startswith("/"):
            parts = t[1:].split(maxsplit=1)
            cmd_name = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""
            if cmd_name in self.commands:
                try:
                    return self.commands[cmd_name]["handler"](args)
                except Exception as e:
                    return f"Command error: {e}"

        # 2. Natural language patterns
        for regex, handler in self.patterns:
            m = regex.match(t)
            if m:
                try:
                    return handler(m)
                except Exception as e:
                    return f"Command error: {e}"

        # 3. Bare command name (no slash) — check if text starts with a known command
        words = t.lower().split()
        if words and words[0] in self.commands:
            args = " ".join(words[1:])
            try:
                return self.commands[words[0]]["handler"](args)
            except Exception as e:
                return f"Command error: {e}"

        return None  # No command matched — fall through to LLM

    def list_commands(self):
        """Return a formatted list of available commands."""
        lines = ["**Available Commands:**\n"]
        for name, info in sorted(self.commands.items()):
            examples = ", ".join(info["examples"][:2]) if info["examples"] else ""
            lines.append(f"- **/{name}** -- {info['description']}")
            if examples:
                lines.append(f"  Examples: {examples}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Built-in commands
    # ------------------------------------------------------------------

    def _register_builtins(self):

        # --- /help ---
        def cmd_help(args):
            return self.list_commands()
        self.register("help", cmd_help, "Show all available commands", ["help", "/commands"])

        # --- /clear ---
        def cmd_clear(args):
            return "use_brain_clear"
        self.register("clear", cmd_clear, "Clear chat history", ["clear"])

        # --- /model ---
        def cmd_model(args):
            return ("use_brain_model:" + args.strip()) if args.strip() else "use_brain_model_info"
        self.register("model", cmd_model, "Switch or show current model", ["model llama3.2", "model"])

        # --- /system ---
        def cmd_system(args):
            stats = system_ops.get_system_stats()
            lines = [
                f"**System Status** ({stats['platform']} -- {stats['hostname']})",
                f"CPU: **{stats['cpu_percent']}%**",
                f"RAM: **{stats['ram_percent']}%** ({stats['ram_used_gb']} / {stats['ram_total_gb']} GB)",
                f"Disk: **{stats['disk_percent']}%** ({stats['disk_used_gb']} / {stats['disk_total_gb']} GB)",
                f"Uptime: **{stats['uptime']}**",
            ]
            if "battery_percent" in stats:
                plug = "Charging" if stats["battery_plugged"] else "On battery"
                lines.append(f"Battery: **{stats['battery_percent']}%** ({plug})")
            return "\n".join(lines)
        self.register("system", cmd_system, "Show system stats (CPU, RAM, disk, battery)", ["system", "/stats"])

        # --- /processes ---
        def cmd_processes(args):
            n = int(args.strip()) if args.strip().isdigit() else 10
            return system_ops.list_processes(min(n, 30))
        self.register("processes", cmd_processes, "List top processes by CPU", ["processes", "processes 15"])

        # --- /open ---
        def cmd_open(args):
            if not args.strip():
                return "What would you like to open? Try `/open chrome` or `/open youtube`."
            target = args.strip()
            # Check websites first
            if target.lower() in system_ops.WEBSITES:
                return system_ops.open_website(target)
            # Check apps
            result = system_ops.open_app(target)
            if result:
                return result
            # Fallback: search
            return system_ops.open_website(target)
        self.register("open", cmd_open, "Open an app or website", ["open chrome", "open youtube", "open github"])

        # --- /search ---
        def cmd_search(args):
            if not args.strip():
                return "What would you like to search for? Try `/search python flask tutorial`."
            return system_ops.open_website(args.strip())
        self.register("search", cmd_search, "Search Google", ["search python tips", "search how to train a dog"])

        # --- /weather ---
        def cmd_weather(args):
            return system_ops.get_weather(args)
        self.register("weather", cmd_weather, "Get weather forecast", ["weather", "weather london", "weather tokyo"])

        # --- /volume ---
        def cmd_volume(args):
            action = args.strip().lower() or "up"
            return system_ops.set_volume(action)
        self.register("volume", cmd_volume, "Control system volume", ["volume up", "volume down", "volume mute", "volume max"])

        # --- /brightness ---
        def cmd_brightness(args):
            action = args.strip().lower() or "up"
            return system_ops.set_brightness(action)
        self.register("brightness", cmd_brightness, "Control screen brightness", ["brightness up", "brightness 70"])

        # --- /clipboard ---
        def cmd_clipboard(args):
            action = (args.strip().lower() or "read")
            if action in ("clear", "clear clipboard"):
                system_ops.clipboard_clear()
                return "Clipboard cleared."
            content = system_ops.clipboard_read()
            if content:
                preview = content[:500] + "..." if len(content) > 500 else content
                return f"**Clipboard:**\n```\n{preview}\n```"
            return "Clipboard is empty."
        self.register("clipboard", cmd_clipboard, "Read or clear clipboard", ["clipboard", "clipboard clear"])

        # --- /screenshot ---
        def cmd_screenshot(args):
            path = system_ops.take_screenshot()
            return f"Screenshot saved. You can view it at `/static/img/screenshot.png`"
        self.register("screenshot", cmd_screenshot, "Take a screenshot", ["screenshot"])

        # --- /read ---
        def cmd_read(args):
            if not args.strip():
                return "Usage: `/read path/to/file`"
            content, error = system_ops.read_file(args.strip())
            if error:
                return error
            if len(content) > 2000:
                content = content[:2000] + "\n... (truncated)"
            return f"**Contents of `{args.strip()}`:**\n```\n{content}\n```"
        self.register("read", cmd_read, "Read a file", ["read ./main.py", "read ~/.bashrc"])

        # --- /write ---
        def cmd_write(args):
            # Format: /write path content
            parts = args.strip().split(" ", 1)
            if len(parts) < 2:
                return "Usage: `/write path/to/file content here`"
            filepath = parts[0]
            content = parts[1]
            success, msg = system_ops.write_file(filepath, content)
            return msg
        self.register("write", cmd_write, "Write content to a file", ["write test.txt Hello World"])

        # --- /run ---
        def cmd_run(args):
            if not args.strip():
                return "Usage: `/run print('Hello World')`"
            import subprocess as sp
            try:
                result = sp.run(
                    ["python3", "-c", args.strip()],
                    capture_output=True, text=True, timeout=10
                )
                output = result.stdout.strip()
                if result.returncode != 0 and not output:
                    output = result.stderr.strip()
                if not output:
                    output = "(no output)"
                if len(output) > 2000:
                    output = output[:2000] + "\n... (truncated)"
                return f"**Output:**\n```\n{output}\n```"
            except sp.TimeoutExpired:
                return "Code execution timed out (10s limit)."
            except FileNotFoundError:
                return "Python3 not found. Try `python` instead."
            except Exception as e:
                return f"Execution error: {e}"
        self.register("run", cmd_run, "Execute a Python snippet", ["run print(2+2)", "run import os; print(os.getcwd())"])

        # --- /remind ---
        def cmd_remind(args):
            m = re.match(r"(\d+)\s*(s|sec|m|min|h|hr|hour|min)s?\s+(.+)", args.strip())
            if not m:
                return "Usage: `/remind 5m Take a break` or `/remind 30s Check oven`"
            amount = int(m.group(1))
            unit = m.group(2)
            msg = m.group(3)
            seconds = {"s": 1, "sec": 1, "m": 60, "min": 60, "h": 3600, "hr": 3600, "hour": 3600}[unit]
            total = amount * seconds

            def _notify():
                self._reminders.append({"message": msg, "time": datetime.now() + timedelta(seconds=total)})
                time.sleep(total)
                if msg in [r["message"] for r in self._reminders]:
                    # In a real app, we'd push a notification; for now store it
                    pass

            t = threading.Thread(target=_notify, daemon=True)
            t.start()
            when = datetime.now() + timedelta(seconds=total)
            return f"Reminder set for **{when.strftime('%H:%M:%S')}**: \"{msg}\""
        self.register("remind", cmd_remind, "Set a timer/reminder", ["remind 5m Take a break", "remind 30s Check oven"])

        # --- Natural language: brightness ---
        self.register_pattern(
            r"(?:turn|set|increase|decrease|lower|raise|make)\s+(?:the\s+)?brightness\s+(to\s+)?(\w+)",
            lambda m: system_ops.set_brightness(m.group(1))
        )
        self.register_pattern(
            r"brightness\s+(up|down|max|min|\d+)",
            lambda m: system_ops.set_brightness(m.group(1))
        )

        # --- Natural language: volume ---
        self.register_pattern(
            r"(?:turn|set|increase|decrease|lower|raise|mute|unmute)\s+(?:the\s+)?volume",
            lambda m: system_ops.set_volume("mute" if "mute" in m.group(0) else ("unmute" if "unmute" in m.group(0) else "up"))
        )
        self.register_pattern(
            r"volume\s+(up|down|mute|unmute|max)",
            lambda m: system_ops.set_volume(m.group(1))
        )

        # --- Natural language: open ---
        self.register_pattern(
            r"^(?:open|launch|start|go to|show me)\s+(.+)$",
            lambda m: system_ops.open_website(m.group(1)) if m.group(1).lower() in system_ops.WEBSITES
            else (system_ops.open_app(m.group(1)) or system_ops.open_website(m.group(1)))
        )

        # --- Natural language: screenshot ---
        self.register_pattern(
            r"^(?:take a |capture a )?screenshot$",
            lambda m: self.commands["screenshot"]["handler"]("")
        )

        # --- Natural language: system status ---
        self.register_pattern(
            r"^(?:system|computer)\s+(?:status|info|stats|information)$",
            lambda m: self.commands["system"]["handler"]("")
        )

        # --- Natural language: weather ---
        self.register_pattern(
            r"^(?:what(?:'s| is) (?:the )?)?weather(?:\s+(?:like|in|for)\s+(.+))?$",
            lambda m: self.commands["weather"]["handler"](m.group(1) or "")
        )

        # --- Natural language: processes ---
        self.register_pattern(
            r"^(?:show|list|what(?:'s| are))\s+(?:the\s+)?(?:running\s+)?process(?:es|ing)?$",
            lambda m: self.commands["processes"]["handler"]("")
        )

        # --- Natural language: clipboard ---
        self.register_pattern(
            r"^(?:read|get|show|what(?:'s| is) (?:in )?)(?:the )?clipboard$",
            lambda m: self.commands["clipboard"]["handler"]("")
        )

        # --- Natural language: help ---
        self.register_pattern(
            r"^(?:what can you do|help|commands|what are (?:your )?commands)$",
            lambda m: self.commands["help"]["handler"]("")
        )

        # --- Natural language: clear ---
        self.register_pattern(
            r"^(?:clear|reset)\s*(?:chat|history|conversation)?$",
            lambda m: self.commands["clear"]["handler"]("")
        )
