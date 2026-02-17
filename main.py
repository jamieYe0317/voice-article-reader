"""
Voice Article Reader — Phase 1 MVP
Floating widget with a text area: paste any text and have it read
aloud from start to finish using pyttsx3.
"""

import re
import threading

import customtkinter as ctk
import pyttsx3


# ── TTS engine (runs in its own thread) ─────────────────────────

class TTSEngine:
    def __init__(self, on_done=None):
        self._stop_flag = threading.Event()
        self._thread: threading.Thread | None = None
        self._on_done = on_done          # callback when speech finishes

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

        # Split into sentences so we can check the stop flag between them
        sentences = [s for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s]
        if not sentences:
            sentences = [text.strip()]

        for sentence in sentences:
            if self._stop_flag.is_set():
                break
            engine.say(sentence)
            engine.runAndWait()

        engine.stop()
        if self._on_done and not self._stop_flag.is_set():
            self._on_done()

    @property
    def is_speaking(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


# ── GUI ──────────────────────────────────────────────────────────

class FloatingReader(ctk.CTk):
    WIDTH = 420
    HEIGHT = 350

    def __init__(self):
        super().__init__()

        self.title("Voice Reader")
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.resizable(True, True)
        self.minsize(300, 250)
        self.attributes("-topmost", True)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self.tts = TTSEngine(on_done=lambda: self.after(0, self._on_speech_done))

    # ── UI construction ─────────────────────────────────────────

    def _build_ui(self) -> None:
        # Title bar
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=10, pady=(8, 0))

        ctk.CTkLabel(
            title_frame, text="Voice Reader",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="left")

        # Text area
        self.textbox = ctk.CTkTextbox(self, wrap="word", font=ctk.CTkFont(size=13))
        self.textbox.pack(fill="both", expand=True, padx=10, pady=8)
        self.textbox.insert("1.0", "Paste your text here, then press Read.")
        self.textbox.bind("<FocusIn>", self._clear_placeholder)

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=(0, 4))

        self.read_btn = ctk.CTkButton(
            btn_frame, text="Read", height=36,
            command=self._on_read,
        )
        self.read_btn.pack(side="left", expand=True, fill="x", padx=(0, 4))

        self.stop_btn = ctk.CTkButton(
            btn_frame, text="Stop", height=36,
            fg_color="#c0392b", hover_color="#e74c3c",
            command=self._on_stop,
        )
        self.stop_btn.pack(side="right", expand=True, fill="x", padx=(4, 0))

        # Status
        self.status_label = ctk.CTkLabel(
            self, text="Paste text above, then press Read",
            font=ctk.CTkFont(size=11), text_color="gray",
        )
        self.status_label.pack(pady=(0, 8))

    # ── helpers ─────────────────────────────────────────────────

    _placeholder_cleared = False

    def _clear_placeholder(self, _event=None) -> None:
        if not self._placeholder_cleared:
            self._placeholder_cleared = True
            self.textbox.delete("1.0", "end")

    # ── callbacks ───────────────────────────────────────────────

    def _on_read(self) -> None:
        text = self.textbox.get("1.0", "end").strip()

        if not text or text == "Paste your text here, then press Read.":
            self.status_label.configure(text="No text to read!")
            return

        word_count = len(text.split())
        self.status_label.configure(text=f"Reading... ({word_count} words)")
        self.read_btn.configure(state="disabled")
        self.tts.speak(text)

    def _on_speech_done(self) -> None:
        self.status_label.configure(text="Done!")
        self.read_btn.configure(state="normal")

    def _on_stop(self) -> None:
        self.tts.stop()
        self.status_label.configure(text="Stopped.")
        self.read_btn.configure(state="normal")


# ── Entry point ──────────────────────────────────────────────────

if __name__ == "__main__":
    app = FloatingReader()
    app.mainloop()
