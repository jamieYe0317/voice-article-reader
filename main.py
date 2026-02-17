"""
Voice Article Reader — Phase 1 MVP
Floating always-on-top widget that captures highlighted text via
simulated Ctrl+C and reads it aloud with pyttsx3.

Windows-only: uses ctypes to track and restore the previously
active window so Ctrl+C reaches the right application.
"""

import ctypes
import re
import threading
import time

import customtkinter as ctk
import keyboard
import pyperclip
import pyttsx3

user32 = ctypes.windll.user32


# ── Window focus helpers (Windows) ──────────────────────────────

def get_foreground_window() -> int:
    """Return the HWND of the current foreground window."""
    return user32.GetForegroundWindow()


def set_foreground_window(hwnd: int) -> None:
    """Bring *hwnd* to the foreground."""
    user32.SetForegroundWindow(hwnd)


# ── Text capture ────────────────────────────────────────────────

def get_active_text(target_hwnd: int) -> str:
    """Switch focus to *target_hwnd*, simulate Ctrl+C, and return
    whatever lands on the clipboard."""
    old_clipboard = pyperclip.paste()
    pyperclip.copy("")

    # Give focus back to the app that had the selection
    set_foreground_window(target_hwnd)
    time.sleep(0.15)

    keyboard.send("ctrl+c")
    time.sleep(0.20)

    text = pyperclip.paste()
    if not text:
        pyperclip.copy(old_clipboard)
    return text


# ── TTS engine (runs in its own thread) ─────────────────────────

class TTSEngine:
    def __init__(self):
        self._stop_flag = threading.Event()
        self._thread: threading.Thread | None = None

    def speak(self, text: str) -> None:
        self.stop()
        self._stop_flag.clear()
        self._thread = threading.Thread(target=self._run, args=(text,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_flag.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

    def _run(self, text: str) -> None:
        engine = pyttsx3.init()
        engine.setProperty("rate", 180)

        sentences = [p for p in re.split(r'(?<=[.!?])\s+', text.strip()) if p]
        for sentence in sentences:
            if self._stop_flag.is_set():
                break
            engine.say(sentence)
            engine.runAndWait()

        engine.stop()

    @property
    def is_speaking(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


# ── GUI ──────────────────────────────────────────────────────────

class FloatingReader(ctk.CTk):
    WIDTH = 280
    HEIGHT = 120

    def __init__(self):
        super().__init__()

        self.title("Voice Reader")
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.overrideredirect(True)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # ── track the last non-self foreground window ───────────
        self._last_active_hwnd: int = 0
        self._my_hwnd: int = 0

        # ── dragging state ──────────────────────────────────────
        self._drag_x = 0
        self._drag_y = 0
        self.bind("<ButtonPress-1>", self._start_drag)
        self.bind("<B1-Motion>", self._on_drag)

        self._build_ui()
        self.tts = TTSEngine()

        # Once the window is drawn, grab our own HWND and start polling
        self.after(200, self._init_hwnd_tracking)

    # ── HWND polling ────────────────────────────────────────────

    def _init_hwnd_tracking(self) -> None:
        self._my_hwnd = get_foreground_window()
        self._poll_foreground()

    def _poll_foreground(self) -> None:
        """Every 250 ms, check which window is in the foreground.
        If it isn't *us*, remember it — that's where the user's
        selected text lives."""
        hwnd = get_foreground_window()
        if hwnd and hwnd != self._my_hwnd:
            self._last_active_hwnd = hwnd
        self.after(250, self._poll_foreground)

    # ── UI construction ─────────────────────────────────────────

    def _build_ui(self) -> None:
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=8, pady=(6, 0))

        ctk.CTkLabel(
            title_frame, text="Voice Reader",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            title_frame, text="X", width=28, height=28,
            fg_color="transparent", hover_color="#c0392b",
            command=self._on_close,
        ).pack(side="right")

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(expand=True, fill="both", padx=8, pady=8)

        ctk.CTkButton(
            btn_frame, text="Read", width=110, height=36,
            command=self._on_read,
        ).pack(side="left", expand=True, padx=(0, 4))

        ctk.CTkButton(
            btn_frame, text="Stop", width=110, height=36,
            fg_color="#c0392b", hover_color="#e74c3c",
            command=self._on_stop,
        ).pack(side="right", expand=True, padx=(4, 0))

        self.status_label = ctk.CTkLabel(
            self, text="Highlight text, then press Read",
            font=ctk.CTkFont(size=11), text_color="gray",
        )
        self.status_label.pack(pady=(0, 6))

    # ── drag handling ───────────────────────────────────────────

    def _start_drag(self, event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event) -> None:
        x = self.winfo_x() + event.x - self._drag_x
        y = self.winfo_y() + event.y - self._drag_y
        self.geometry(f"+{x}+{y}")

    # ── button callbacks ────────────────────────────────────────

    def _on_read(self) -> None:
        if not self._last_active_hwnd:
            self.status_label.configure(text="No target window found!")
            return

        self.status_label.configure(text="Capturing text...")
        self.update()

        text = get_active_text(self._last_active_hwnd)

        if not text or not text.strip():
            self.status_label.configure(text="No text selected!")
            return

        print(f"\n-- Captured text ({len(text)} chars) --")
        print(text[:500])

        self.status_label.configure(text="Reading...")
        self.tts.speak(text)

    def _on_stop(self) -> None:
        self.tts.stop()
        self.status_label.configure(text="Stopped.")

    def _on_close(self) -> None:
        self.tts.stop()
        self.destroy()


# ── Entry point ──────────────────────────────────────────────────

if __name__ == "__main__":
    app = FloatingReader()
    app.mainloop()
