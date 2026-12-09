# Auto Typer by Cirwilius

🆓 **100% FREE & UNLIMITED** - No restrictions, no limits, no payments.

A complete auto-typing tool written in Python with a modern GUI, completely free and open source.

## ✨ Key Features

### 🎯 Core Functionality
- **Multiple typing methods:**
  - **SendKeys** - Simulates real keystrokes (more natural, detectable as human input)
  - **Ctrl+V** - Copy to clipboard and paste (faster for long texts)
- **Per-entry configuration:** Each text can have its own delay, random variation, and repetitions
- **Global repetitions:** Run the full cycle N times (0 = infinite)
- **Random variation:** Adds human-like typing with random delays

### 🔍 OCR & Screen Reader
- **Integrated OCR** - Extract text from images and screen (Tesseract/Windows OCR)
- **Screen reader** - Capture and read text from any window
- **Image text detection** - Convert screenshots to editable text

### 🖱️ Mouse Click Counter
- **Click tracking** - Counts left, right, and middle clicks
- **Real-time statistics** - Clicks per minute, totals, per session
- **Export data** - Save statistics to CSV/JSON
- **Hotkeys for control** - Start/pause/reset counter

### ⌨️ Text Shortcuts (Text Expander)
- **Abbreviation expansion** - Type "addr" → expands to your full address
- **Dynamic templates** - Date, time, clipboard, counter variables
- **Trigger on hotkey or delimiter** - Space, Tab, Enter, or custom combination
- **Import/Export** - Share your shortcuts in JSON

### ⌨️ Global Hotkeys
- **F9** - Start / Stop auto-typing
- **F10** - Pause / Resume auto-typing
- **F11** - Start / Stop click counter
- **F12** - Enable / Disable text shortcuts
- Fully customizable from settings

### 💾 Profile Management
- **Save/Load configuration** (JSON)
- **Import/Export entries** (JSON or TXT)
- **Entries from text file** (one line = one entry)
- **Complete profiles** - Auto-typing + OCR + Mouse + Shortcuts in one file

### 🖥️ Interface & Usability
- Modern tabbed interface (Auto Typer, OCR, Mouse Counter, Shortcuts, Settings, About)
- Entry list with preview, editing, reordering
- Context menu (right-click)
- Real-time progress bar and status
- **Minimize to system tray**
- Optional minimized start
- **Dark/Light theme support** with instant switching

### ⚙️ Advanced Configuration
- Delay before start (to switch windows)
- Keyboard language
- Auto-start options
- Auto-save last session

## 📋 Requirements

- **Python 3.8+**
- Windows 10/11 (for global hotkeys and system tray)

## 🚀 Quick Start

```bash
# 1. Clone or download the files
# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
python auto_typer.py
```

Or simply run `run_auto_typer.bat` or `Run-AutoTyper.ps1` (auto-installs dependencies).

## 📦 Dependencies

| Library | Purpose |
|---------|---------|
| `pynput` | Low-level keyboard/mouse control |
| `keyboard` | Global system hotkeys |
| `pyperclip` | Clipboard access |
| `pystray` | System tray icon |
| `pillow` | Tray icon generation / Image processing |
| `pytesseract` | OCR (Tesseract wrapper) |
| `opencv-python` | Image processing for OCR |
| `mss` | Fast screen capture |

## ⌨️ Basic Usage

1. **Add texts** → Click "[+] Add" or "[I] Import"
2. **Configure delays** → Adjust global delay or per-entry
3. **Choose method** → SendKeys (natural) or Ctrl+V (fast)
4. **Press F9** → Switch to target window (3s default delay)
5. **F10 to pause** → F9 to stop completely

## 📁 File Structure

```
auto_typer.py          # Main application
requirements.txt       # Python dependencies
run_auto_typer.bat     # Windows launcher (batch)
Run-AutoTyper.ps1      # Windows launcher (PowerShell)
README.md              # This file
icon.ico               # Application icon
autotyper_settings.json # Saved config (auto-generated)
```

## 💾 Profile Format (JSON)

```json
[
  {
    "text": "Hello world
Second line",
    "delay": 0.05,
    "variation": 0.02,
    "repeat": 3
  },
  {
    "text": "Another entry",
    "delay": 0.1,
    "variation": 0.05,
    "repeat": 1
  }
]
```

## 📝 Plain Text Format (TXT)

```
First line of text
Second entry
Third entry with multiple
lines if using add dialog
```

## 🔨 Compile to Executable (Optional)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --icon=icon.ico --name "AutoTyperByCirwilius" auto_typer.py
```

The executable will be in `dist/AutoTyperByCirwilius.exe`

## 📄 License

**MIT License** - Free for educational, personal, and commercial use.

## ⚠️ Notes

- **Requires administrator privileges** for global hotkeys on some Windows configurations
- **Antivirus** may flag `keyboard` and `pynput` as false positives (legitimate automation libraries)
- For best compatibility, run as administrator if hotkeys don't work

## 🗺️ Roadmap

- [ ] Macro recording
- [ ] Linux/macOS support
- [x] Dark/Light themes
- [ ] Portable mode (no installation)
- [ ] Profile cloud sync
- [ ] Plugin system for extensions

---

**Auto Typer by Cirwilius** - Your free, unlimited, open-source auto-typing tool
