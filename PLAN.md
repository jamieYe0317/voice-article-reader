# ReadOrb — Phase 1 Plan

## Mission
A reading companion for people who struggle with reading — ADHD, dyslexia,
vision impairment, or anyone who wants to *listen* instead. Not a tool.
A presence. Something alive on your screen that's ready to read for you.

---

## Brand Differentiator: The Breathing Orb

Every other TTS app looks like a media player or a settings panel.
ReadOrb is a **living, floating companion** — a soft glowing orb that
breathes on your screen, waiting patiently. No menus. No tabs. No
cognitive load. It's just *there*, and when you need it, it reads.

**Why this matters for the audience:**
- ADHD: Minimal UI = minimal distraction. One gesture to start.
- Vision: Large, glowing target. Hard to lose on screen.
- Anxiety around reading: The breathing is calming. It says "no rush."
- Non-stigmatizing: It looks *cool*, not clinical.

---

## UX Flow

### State 1: The Orb (Resting)
```
    ╭───────╮
    │       │   ← Soft glowing circle, ~64px
    │  ◉    │   ← Gentle breathing animation (color pulse, 3s cycle)
    │       │   ← Always-on-top, draggable anywhere on screen
    ╰───────╯
```
- Frameless, floating, always visible
- Draggable — hold and move anywhere
- Breathing animation: gentle color oscillation (soft teal ↔ muted teal)
- **Calm palette**: muted teal (#4ECDC4) — associated with focus & clarity

### State 2: Text Captured (Clipboard Aware)
```
    ╭───────╮
    │       │   ← Orb brightens / ripple effect
    │  ◉ ✦  │   ← Small sparkle or dot appears: "I see your text"
    │       │   ← Click to expand and read
    ╰───────╯
```
- App monitors clipboard in the background (every ~750ms)
- When user selects + copies text (Ctrl+C) anywhere, the orb **reacts**
- Subtle glow change signals: "I noticed, click me to read"
- Zero friction: select text → copy → click orb → listening

### State 3: Expanded Reader
```
    ╭──────────────────────────────────╮
    │  ◉ ReadOrb              ── ×    │  ← Orb icon + title + collapse/close
    │─────────────────────────────────│
    │                                  │
    │  "The quick brown fox jumped     │  ← Captured text displayed
    │   over the lazy dog. She had     │  ← Current sentence highlighted
    │   been running for hours..."     │     during reading
    │                                  │
    │─────────────────────────────────│
    │   ▶ Read    ■ Stop     ⏐▒▒░░│  ← Play/Stop + speed slider
    │─────────────────────────────────│
    │   📄 Open PDF                    │  ← File picker for PDFs
    ╰──────────────────────────────────╯
```
- Smooth expand from orb → rounded panel (~400x350)
- Shows clipboard text (editable — user can tweak before reading)
- During reading: current sentence subtly highlighted
- Controls: Read, Stop, Speed slider
- PDF button opens file picker → extracts text → fills the panel
- Collapse button shrinks back to the orb

### State 4: Reading Active
```
    ╭───────╮
    │       │   ← Orb pulses in rhythm with speech
    │  ◉ ~  │   ← Animated "sound wave" or rhythmic breathing
    │       │   ← Click to expand and see progress / stop
    ╰───────╯
```
- If user collapses during reading, the orb stays alive
- Breathing shifts to a "speaking" rhythm (faster, wave-like)
- Click to expand and see text / stop / adjust speed
- Click orb again (or Stop) to halt

---

## Interaction Model

| User Action | App Response |
|---|---|
| Selects + copies text anywhere | Orb glows brighter ("I see it") |
| Clicks the orb (with clipboard text) | Expands → shows text → auto-starts reading |
| Clicks the orb (no new text) | Expands → shows last text or empty state |
| Clicks "Open PDF" | File picker → extracts text → fills panel |
| Drags the orb | Moves smoothly across screen |
| Clicks Stop | Speech stops, orb returns to calm breathing |
| Clicks collapse (─) | Panel shrinks back to orb |

---

## Technical Implementation

### Architecture
```
main.py                  ← Entry point
├── orb.py               ← Floating orb: breathing animation, drag, expand/collapse
├── reader_panel.py      ← Expanded UI: text display, controls, PDF button
├── tts_engine.py        ← TTS engine (extracted from current main.py)
├── clipboard_monitor.py ← Clipboard polling + change detection
├── pdf_reader.py        ← PDF text extraction (PyMuPDF)
└── theme.py             ← Color palette, fonts, animation constants
```

### Key Technical Decisions

| Component | Approach |
|---|---|
| Frameless orb | `overrideredirect(True)` + Canvas circle |
| Breathing animation | `after()` loop, sinusoidal color interpolation, ~3s cycle |
| Drag | Bind `<Button-1>` + `<B1-Motion>` on canvas |
| Expand/collapse | Animate `geometry()` transition from 64x64 → 400x350 |
| Clipboard monitoring | `self.clipboard_get()` polled every 750ms, diff check |
| PDF extraction | `PyMuPDF (fitz)` — fast, handles most PDFs |
| Sentence highlighting | Tag-based highlighting in CTkTextbox during TTS |
| Speaking animation | Faster breathing cycle + color shift while TTS active |

### New Dependencies
```
PyMuPDF          # PDF text extraction
```

### Color Palette (Accessibility-First)
```
Orb resting:     #4ECDC4 → #3BA99E  (soft teal, breathing range)
Orb noticed:     #7EDFD8            (brighter teal, "I see your text")
Orb speaking:    #F4A261 → #E08B4A  (warm amber, "I'm reading for you")
Panel background: #1A1A2E           (deep navy, easy on eyes)
Text:             #E8E8E8           (soft white, not harsh)
Highlight:        #F4A261 at 30%    (warm glow on current sentence)
```

---

## What This Is NOT
- Not a browser extension (it's system-wide)
- Not a traditional TTS app with menus and settings
- Not overwhelming — the default state is a single, silent, breathing circle

---

## Build Order

1. **Extract TTS engine** into `tts_engine.py` (from existing code)
2. **Build the breathing orb** — frameless window, canvas circle, animation loop, drag
3. **Add clipboard monitoring** — detect copied text, orb reacts
4. **Build the expanded panel** — text display, Read/Stop, speed slider
5. **Wire expand/collapse** — orb ↔ panel transitions
6. **Add PDF support** — file picker + PyMuPDF extraction
7. **Add sentence highlighting** — track current sentence during reading
8. **Polish** — animation timing, colors, edge cases
