"""
Voice Article Reader — Phase 1 MVP
Floating always-on-top widget that captures highlighted text via
simulated Ctrl+C and reads it aloud with pyttsx3.
"""

import threading
import time

import customtkinter as ctk
import keyboard
import pyperclip
import pyttsx3


# ── Text capture ────────────────────────────────────────────────

def get_active_text() -> str:
    """Simulate Ctrl+C on whatever text the user has highlighted,
    then return the clipboard contents."""
    old_clipboard = pyperclip.paste()          # save current clipboard
    pyperclip.copy("")                         # clear it
    time.sleep(0.05)
    keyboard.send("ctrl+c")                    # copy selection
    time.sleep(0.15)                           # wait for OS to update clipboard
    text = pyperclip.paste()
    if not text:                               # nothing was selected
        pyperclip.copy(old_clipboard)          # restore old clipboard
    return text


# ── TTS engine (runs in its own thread) ─────────────────────────

class TTSEngine:
    def __init__(self):
        self._lock = threading.Lock()
        self._stop_flag = threading.Event()
        self._thread: threading.Thread | None = None

    def speak(self, text: str) -> None:
        self.stop()                            # cancel any ongoing speech
        self._stop_flag.clear()
        self._thread = threading.Thread(target=self._run, args=(text,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_flag.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

    def _run(self, text: str) -> None:
        engine = pyttsx3.init()
        engine.setProperty("rate", 180)        # words per minute

        # Speak sentence-by-sentence so we can honour stop requests.
        sentences = _split_sentences(text)
        for sentence in sentences:
            if self._stop_flag.is_set():
                break
            engine.say(sentence)
            engine.runAndWait()

        engine.stop()

    @property
    def is_speaking(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


def _split_sentences(text: str) -> list[str]:
    """Rough sentence splitter so we can interrupt between sentences."""
    import re
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    return [p for p in parts if p]


# ── GUI ──────────────────────────────────────────────────────────

class FloatingReader(ctk.CTk):
    WIDTH = 280
    HEIGHT = 120

    def __init__(self):
        super().__init__()

        # ── window chrome ───────────────────────────────────────
        self.title("Voice Reader")
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.overrideredirect(True)             # borderless window

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # ── dragging state ──────────────────────────────────────
        self._drag_x = 0
        self._drag_y = 0
        self.bind("<ButtonPress-1>", self._start_drag)
        self.bind("<B1-Motion>", self._on_drag)

        # ── layout ──────────────────────────────────────────────
        self._build_ui()

        # ── TTS engine ──────────────────────────────────────────
        self.tts = TTSEngine()

    # ── UI construction ─────────────────────────────────────────

    def _build_ui(self) -> None:
        # Title bar area
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=8, pady=(6, 0))

        title_label = ctk.CTkLabel(
            title_frame, text="Voice Reader", font=ctk.CTkFont(size=13, weight="bold"),
        )
        title_label.pack(side="left")

        close_btn = ctk.CTkButton(
            title_frame, text="✕", width=28, height=28,
            fg_color="transparent", hover_color="#c0392b",
            command=self._on_close,
        )
        close_btn.pack(side="right")

        # Button area
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(expand=True, fill="both", padx=8, pady=8)

        self.read_btn = ctk.CTkButton(
            btn_frame, text="▶  Read", width=110, height=36,
            command=self._on_read,
        )
        self.read_btn.pack(side="left", expand=True, padx=(0, 4))

        self.stop_btn = ctk.CTkButton(
            btn_frame, text="■  Stop", width=110, height=36,
            fg_color="#c0392b", hover_color="#e74c3c",
            command=self._on_stop,
        )
        self.stop_btn.pack(side="right", expand=True, padx=(4, 0))

        # Status label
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
        self.status_label.configure(text="Capturing text…")
        self.update()

        text = get_active_text()
        if not text.strip():
            self.status_label.configure(text="No text selected!")
            return

        print(f"\n── Captured text ({len(text)} chars) ──")
        print(text[:500], "…" if len(text) > 500 else "")

        self.status_label.configure(text="Reading…")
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
