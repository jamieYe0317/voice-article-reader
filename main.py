"""
Voice Article Reader — Phase 1 MVP
Floating always-on-top widget that captures highlighted text via
simulated Ctrl+C and reads it aloud with pyttsx3.

Works with ANY application on Windows — the widget never steals
keyboard focus, so Ctrl+C always reaches the app with selected text.
Also supports a global hotkey (Ctrl+Shift+R) for hands-free use.
"""

import ctypes
import ctypes.wintypes as wintypes
import re
import threading
import time

import customtkinter as ctk
import keyboard
import pyperclip
import pyttsx3

# ── Win32 constants & setup ─────────────────────────────────────

user32 = ctypes.windll.user32

GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_APPWINDOW = 0x00040000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008

user32.GetWindowLongW.restype = ctypes.c_long
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]


def _make_click_through(tk_widget) -> None:
    """Apply WS_EX_NOACTIVATE so clicking the widget won't steal
    focus from whatever app the user selected text in."""
    frame_hwnd = tk_widget.winfo_id()
    top_hwnd = user32.GetParent(frame_hwnd) or frame_hwnd
    style = user32.GetWindowLongW(top_hwnd, GWL_EXSTYLE)
    new_style = (style | WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
    user32.SetWindowLongW(top_hwnd, GWL_EXSTYLE, new_style)


# ── Text capture ────────────────────────────────────────────────

def get_active_text() -> str:
    """Simulate Ctrl+C on the currently focused window and return
    whatever lands on the clipboard."""
    old_clipboard = pyperclip.paste()
    pyperclip.copy("")
    time.sleep(0.05)
    keyboard.send("ctrl+c")
    time.sleep(0.25)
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
    HEIGHT = 140

    def __init__(self):
        super().__init__()

        self.title("Voice Reader")
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.overrideredirect(True)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # ── dragging state ──────────────────────────────────────
        self._drag_x = 0
        self._drag_y = 0
        self.bind("<ButtonPress-1>", self._start_drag)
        self.bind("<B1-Motion>", self._on_drag)

        self._build_ui()
        self.tts = TTSEngine()

        # Apply WS_EX_NOACTIVATE after the window is mapped
        self.after(200, self._apply_no_activate)

        # Register global hotkey: Ctrl+Shift+R
        keyboard.add_hotkey("ctrl+shift+r", self._hotkey_read, suppress=True)

    def _apply_no_activate(self) -> None:
        """Make this window not steal focus when clicked."""
        _make_click_through(self)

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
        self.status_label.pack(pady=(0, 2))

        hotkey_label = ctk.CTkLabel(
            self, text="Hotkey: Ctrl+Shift+R",
            font=ctk.CTkFont(size=10), text_color="#666666",
        )
        hotkey_label.pack(pady=(0, 6))

    # ── drag handling ───────────────────────────────────────────

    def _start_drag(self, event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event) -> None:
        x = self.winfo_x() + event.x - self._drag_x
        y = self.winfo_y() + event.y - self._drag_y
        self.geometry(f"+{x}+{y}")

    # ── core read logic ─────────────────────────────────────────

    def _do_read(self) -> None:
        """Capture highlighted text and start TTS."""
        self.status_label.configure(text="Capturing text...")
        self.update()

        text = get_active_text()

        if not text or not text.strip():
            self.status_label.configure(text="No text selected!")
            return

        word_count = len(text.split())
        self.status_label.configure(text=f"Reading ({word_count} words)...")
        self.tts.speak(text)

    # ── button / hotkey callbacks ───────────────────────────────

    def _on_read(self) -> None:
        self._do_read()

    def _hotkey_read(self) -> None:
        """Called from the keyboard hotkey thread — schedule on the
        main tkinter thread."""
        self.after(0, self._do_read)

    def _on_stop(self) -> None:
        self.tts.stop()
        self.status_label.configure(text="Stopped.")

    def _on_close(self) -> None:
        keyboard.remove_hotkey("ctrl+shift+r")
        self.tts.stop()
        self.destroy()


# ── Entry point ──────────────────────────────────────────────────

if __name__ == "__main__":
    app = FloatingReader()
    app.mainloop()
