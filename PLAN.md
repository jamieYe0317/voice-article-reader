# Voice Article Reader - Upgrade Plan

## Current State
- Single-file Python desktop app (`main.py`, 158 lines)
- customtkinter GUI with pyttsx3 offline TTS
- Manual paste-only text input
- Floating always-on-top widget (420x350)

---

## Proposed Enhancements

### 1. URL Article Extraction
**What:** Add a URL input field. Paste a URL, click "Fetch", and the app extracts the article text automatically.
- Uses `newspaper3k` or `trafilatura` to extract clean article text from web pages
- Strips ads, navbars, footers — keeps only the main content
- Shows article title and word count before reading

**New dependency:** `trafilatura` (lightweight, accurate article extraction)

---

### 2. PDF Text Extraction
**What:** Add a "Open File" button that opens a file picker. Supports PDF files.
- Uses `PyMuPDF (fitz)` to extract text from PDF pages
- Handles multi-page PDFs, preserving reading order
- Displays extracted text in the text area for review/editing before reading

**New dependency:** `PyMuPDF`

---

### 3. File Support Beyond PDF
**What:** Extend the file picker to also support:
- `.txt` — plain text files
- `.docx` — Word documents (using `python-docx`)
- `.epub` — eBooks (using `ebooklib` + `BeautifulSoup`)

**New dependencies:** `python-docx`, `ebooklib`, `beautifulsoup4`

---

### 4. Tabbed/Mode UI Redesign
**What:** Replace the single text area with a mode selector or tabs:
- **Paste** mode — current behavior (paste text manually)
- **URL** mode — enter a URL to fetch article
- **File** mode — open a local file (PDF, DOCX, TXT, EPUB)

Each mode has its own input area, but all feed into the same text display + TTS engine.

---

### 5. Reading Controls & Progress
**What:** Add richer playback controls:
- **Pause / Resume** — pause mid-sentence and continue
- **Speed slider** — adjust reading speed (100–300 WPM)
- **Progress indicator** — show which sentence / percentage is being read
- **Skip forward / back** — jump to next or previous sentence

---

### 6. Reading History / Bookmarks
**What:** Save previously read articles for quick re-access.
- Simple JSON-based local storage
- List of recent articles with title, source, date
- Resume reading from where you left off

---

## Suggested Implementation Order

| Phase | Items | Complexity |
|-------|-------|------------|
| **Phase 1** | #4 (Tabbed UI) + #1 (URL fetch) + #2 (PDF) | Medium |
| **Phase 2** | #3 (DOCX, TXT, EPUB support) | Low-Medium |
| **Phase 3** | #5 (Pause/Resume, Speed, Progress) | Medium |
| **Phase 4** | #6 (History/Bookmarks) | Low |

---

## Questions for You
- Which of these features do you want? All of them, or a subset?
- Any priority order you'd prefer?
- Should the window size grow, or stay compact?
- Any other content sources you have in mind (e.g., clipboard monitoring, RSS feeds)?
