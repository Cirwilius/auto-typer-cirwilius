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

### 🎬 Macro Recorder
- **Record keyboard & mouse** - Capture keystrokes, mouse clicks, movements, and scrolls
- **Playback with timing** - Faithful reproduction with original timing
- **Configurable repetition** - Repeat macros N times with custom delay
- **Hotkey triggers** - Assign hotkeys to macros for instant access
- **Import/Export** - Share macros in JSON format

### ⌨️ Global Hotkeys
- **F7** - Start / Stop macro recording
- **F8** - Play / Stop macro
- **F9** - Start / Stop auto-typing
- **F10** - Pause / Resume auto-typing
- **F11** - Start / Stop click counter
- **F12** - Enable / Disable text shortcuts
- Fully customizable from settings

### 💾 Profile Management
- **Save/Load configuration** (JSON)
- **Import/Export entries** (JSON or TXT)
- **Entries from text file** (one line = one entry)
- **Complete profiles** - Auto-typing + OCR + Mouse + Shortcuts + Macros in one file

### ☁️ Cloud Sync
- **Multi-provider support** - Google Drive, OneDrive, Dropbox (OAuth/token-based, no extra SDKs required) or a custom HTTP endpoint
- **Auto-sync** - Automatic background synchronization every 5 minutes
- **Manual sync** - One-click sync button in settings
- **Connection test** - Built-in "Probar conexión" (Test connection) button validates your credentials before you rely on sync
- **Conflict resolution** - Newer timestamp wins (local vs remote)
- **Profile versioning** - Timestamp-based conflict resolution
- **Complete profiles** - Sync includes auto-typer entries, shortcuts, macros, and settings

**How to configure each provider** (Settings tab → Sincronización en la Nube → Configurar Proveedor):

| Provider | What you need |
|----------|----------------|
| **Dropbox** | An access token from a [Dropbox App](https://www.dropbox.com/developers/apps) with `files.content.read` + `files.content.write` permissions |
| **Google Drive** | An OAuth **desktop** client (Google Cloud Console → Credentials) with the Drive API enabled, plus a refresh token |
| **OneDrive** | An app registration in Microsoft Entra with delegated `Files.ReadWrite` permission, plus a refresh token |
| **Custom HTTP** | Any endpoint that accepts `POST` (upload) and `GET` (download) with an optional `Authorization: Bearer <key>` header |

The profile is stored as a single `autotyper_profile.json` file inside the provider/folder you configure. Your tokens are stored in the local settings file (`autotyper_settings.json`) — treat that file as sensitive.

### 🧩 Plugin System
- **Extensible architecture** - Load custom plugins dynamically from the `plugins/` folder
- **Event hooks** - Plugins can react to typing, macros, and hotkey events
- **Settings widgets** - Plugins can inject their own settings UI
- **Lifecycle management** - Load/unload/reload plugins at runtime
- **Example plugin** - Built-in example to get started quickly

### 🖥️ Interface & Usability
- Modern tabbed interface (Auto Typer, OCR, Mouse Counter, Shortcuts, Macros, Plugins, Settings, About)
- Entry list with preview, editing, reordering
- Context menu (right-click)
- Real-time progress bar and status
- **Minimize to system tray**
- Optional minimized start
- **Dark/Light theme support** with instant switching
- **Portable mode** - Run as standalone executable without installation

### ⚙️ Advanced Configuration
- Delay before start (to switch windows)
- Keyboard language
- Auto-start options
- Auto-save last session

## 📋 Requirements

- **Python 3.8+**
- Windows 10/11 (for global hotkeys and system tray)

## 🚀 Quick Start

### Option 1: Download the ready-to-use app (recommended, Windows only)
1. Go to [Releases](https://github.com/Cirwilius/auto-typer-cirwilius/releases)
2. Download **`AutoTyperByCirwilius.exe`** (portable, no installation needed) or **`AutoTyperByCirwilius_Portable.zip`** (same exe plus launcher scripts)
3. Run it. No admin rights required.

> **Windows SmartScreen:** the executable is not yet code-signed, so SmartScreen may warn about an "unknown publisher". Click **More info → Run anyway**. The full source code is public in this repository, and every release includes SHA-256 checksums you can verify against the file you downloaded.

### Option 2: From Source (Python required)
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
auto_typer.py              # Main application
requirements.txt           # Python dependencies
run_auto_typer.bat         # Windows launcher (batch)
Run-AutoTyper.ps1          # Windows launcher (PowerShell)
build_portable.py          # Build script for portable executable
README.md                  # This file
SECURITY.md                # Security policy & reporting
LICENSE                    # MIT license
icon.ico                   # Application icon
autotyper_settings.json    # Saved config (auto-generated)
portable_mode              # Empty file - enables portable mode (auto-generated)

# Portable Distribution (generated by build_portable.py):
AutoTyperByCirwilius.exe   # Standalone executable
Run_Portable.bat           # Portable launcher (batch)
Run_Portable.ps1           # Portable launcher (PowerShell)
portable_mode              # Enables portable mode
```

## 💾 Profile Format (JSON)

```json
[
  {
    "text": "Hello world\nSecond line",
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

## 🔒 Privacy & Security

Auto Typer is designed to run fully locally. Here is exactly what it does and does not do:

**What the app can do (by design):**
- Send keystrokes and mouse events to other windows (that is its purpose) via the `keyboard`/`pynput` libraries
- Read the clipboard (for the Ctrl+V typing method) and the screen (for OCR/screen capture features, via local Tesseract or Windows OCR)
- Listen for global hotkeys (F7–F12 by default)

**What the app does NOT do:**
- No telemetry, analytics, crash reporting, or usage statistics of any kind
- No keyboard logging is stored or transmitted — keystrokes are only sent to the target window, never recorded
- No data leaves your machine **except** when you explicitly configure Cloud Sync

**Cloud Sync caveat:** when you enable it, your full profile — saved texts, text shortcuts, macros, and settings — is uploaded to the provider you choose (Dropbox, Google Drive, OneDrive, or your own HTTP server). Credentials (tokens) are stored in plain text in `autotyper_settings.json` next to the app — protect that file like a password. Sync is disabled by default and only activates when you configure it.

**Plugins:** plugins are arbitrary Python code loaded from the `plugins/` folder. Only install plugins you trust, exactly as you would with any other code.

**Permissions:** the app may request administrator privileges so global hotkeys work in elevated windows; it runs fine without them for normal use. See [SECURITY.md](SECURITY.md) for how to report security issues.

**Honesty note:** this project has not undergone an independent security audit. The source code is public so you can verify everything above yourself.

## 📄 License

**MIT License** - Free for educational, personal, and commercial use.

## ⚠️ Notes

- **Requires administrator privileges** for global hotkeys on some Windows configurations
- **Antivirus** may flag `keyboard` and `pynput` as false positives (legitimate automation libraries)
- Windows SmartScreen may warn about the unsigned executable — see [Releases](https://github.com/Cirwilius/auto-typer-cirwilius/releases) for SHA-256 checksums to verify your download
- For best compatibility, run as administrator if hotkeys don't work

## 🗺️ Roadmap

- [x] Macro recording (record/playback, JSON import/export, cloud sync)
- [x] Profile cloud sync (Dropbox, Google Drive, OneDrive, custom HTTP)
- [x] Plugin system for extensions
- [x] Dark/Light themes
- [x] Portable mode (no installation)
- [ ] Code signing / official installer (reputation with Windows SmartScreen)
- [ ] Linux/macOS support

---

**Auto Typer by Cirwilius** - Your free, unlimited, open-source auto-typing tool