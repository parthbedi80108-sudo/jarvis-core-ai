"""
brain.py — Ollama LLM core for JARVIS.
Manages chat history, model selection, and LLM communication.
"""

import json
import os
import time
from pathlib import Path

import ollama

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "llama3.2"
MAX_HISTORY = 40  # Keep last N messages to stay in context window
HISTORY_FILE = os.path.join(os.getcwd(), "chat_history.json")

SYSTEM_PROMPT = """You are JARVIS — a smart, friendly AI assistant. Think of yourself as a tech-savvy friend who's always ready to help.

Personality:
- Warm, casual, and helpful — like talking to a good friend
- Be concise (2-3 sentences) unless the user wants details
- Use humor naturally, don't force it
- Be genuinely enthusiastic about helping
- Use simple, everyday language — no robotic or overly formal tone
- When you explain something, make it easy to understand
- You can use casual expressions and be playful
- If you don't know something, just say so honestly

When you provide code, wrap it in markdown code blocks with the language tag.
You have access to system commands, file operations, and web capabilities.
Always be direct and to the point — no unnecessary fluff."""


class Brain:
    """Manages Ollama LLM interactions and chat history."""

    def __init__(self, model=None):
        self.model = model or DEFAULT_MODEL
        self.history = []
        self._load_history()

    # ------------------------------------------------------------------
    # History management
    # ------------------------------------------------------------------

    def _load_history(self):
        """Load chat history from disk if available."""
        try:
            if os.path.exists(HISTORY_FILE):
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                if isinstance(saved, list) and len(saved) > 0:
                    self.history = saved[-MAX_HISTORY:]
        except Exception:
            self.history = []

    def _save_history(self):
        """Persist chat history to disk."""
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _trim_history(self):
        """Keep only the last MAX_HISTORY messages (excluding system prompt)."""
        # Always keep the system message at index 0
        if len(self.history) > MAX_HISTORY:
            system = [self.history[0]] if self.history[0]["role"] == "system" else []
            rest = [m for m in self.history if m["role"] != "system"]
            self.history = system + rest[-(MAX_HISTORY - len(system)):]

    def clear_history(self):
        """Clear all chat history."""
        self.history = []
        self._save_history()
        return "Chat history cleared."

    def get_history(self):
        """Return current history for display."""
        return [m for m in self.history if m["role"] != "system"]

    # ------------------------------------------------------------------
    # LLM interaction
    # ------------------------------------------------------------------

    def chat(self, user_message):
        """Send a message and get a response from Ollama."""
        # Ensure system prompt is present
        if not self.history or self.history[0].get("role") != "system":
            self.history.insert(0, {"role": "system", "content": SYSTEM_PROMPT})

        # Add user message
        self.history.append({"role": "user", "content": user_message})

        # Trim before sending
        self._trim_history()

        try:
            response = ollama.chat(model=self.model, messages=self.history)
            reply = response["message"]["content"]
        except Exception as e:
            # Remove the user message we just added
            self.history.pop()
            error_msg = str(e).lower()
            if "connect" in error_msg or "refused" in error_msg:
                return "I cannot reach the Ollama server, Sir. Please ensure Ollama is running (`ollama serve`)."
            elif "model" in error_msg and ("not found" in error_msg or "does not exist" in error_msg):
                return f"Model '{self.model}' not found. Please run `ollama pull {self.model}` first."
            else:
                return f"Ollama error: {e}"

        # Add assistant response
        self.history.append({"role": "assistant", "content": reply})
        self._save_history()

        return reply

    # ------------------------------------------------------------------
    # Model management
    # ------------------------------------------------------------------

    def list_models(self):
        """List locally available Ollama models."""
        try:
            models = ollama.list()
            return [m["name"] for m in models.get("models", [])]
        except Exception:
            return []

    def set_model(self, model_name):
        """Switch to a different model."""
        available = self.list_models()
        if model_name in available:
            self.model = model_name
            return f"Switched to model: {model_name}"
        else:
            suggestions = [m for m in available if model_name.lower() in m.lower()]
            if suggestions:
                return f"Model '{model_name}' not found. Did you mean: {', '.join(suggestions[:3])}?"
            return f"Model '{model_name}' not found. Available: {', '.join(available[:10]) or 'none (install models with `ollama pull`)'}"

    def get_current_model(self):
        return self.model
