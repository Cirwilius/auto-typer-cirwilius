#!/usr/bin/env python3
"""
Auto Typer by Cirwilius - Free & Unlimited Auto Typing Tool
Features:
- Multiple text entries with individual settings
- Configurable typing speed and delays
- Hotkey support (F9 to start/stop, F10 to pause/resume, F11 mouse counter, F12 text shortcuts)
- Multiple typing methods (SendKeys, Ctrl+V paste)
- System tray support
- Save/Load profiles (JSON)
- Random delay variation for natural typing
- OCR / Screen Reader (Tesseract)
- Mouse Click Counter
- Text Shortcuts / Abbreviation Expander
- Cloud Sync (Multi-provider profile synchronization)
- Plugin System (Extensible architecture)
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import json
import os
import sys
import threading
import time
import random
import keyboard
import pyperclip
from pynput import keyboard as pynput_keyboard
from pynput.keyboard import Controller as KeyboardController
from pynput import mouse as pynput_mouse
import pystray
from PIL import Image, ImageDraw, ImageGrab
import ctypes
from ctypes import wintypes
import datetime
import re
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None  # requests no instalado: la sincronización en la nube no estará disponible

# Optional imports for OCR
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    import mss
    MSS_AVAILABLE = True
except ImportError:
    MSS_AVAILABLE = False


def is_portable_mode():
    """Check if running in portable mode (portable_mode file exists next to executable/script)."""
    # Check if running as frozen executable (PyInstaller)
    if getattr(sys, 'frozen', False):
        base_path = Path(sys.executable).parent
    else:
        # Running as script
        base_path = Path(__file__).parent
    
    portable_marker = base_path / "portable_mode"
    return portable_marker.exists()


def get_settings_path():
    """Get the appropriate settings file path based on portable mode."""
    if is_portable_mode():
        # Portable mode: store settings next to executable
        if getattr(sys, 'frozen', False):
            base_path = Path(sys.executable).parent
        else:
            base_path = Path(__file__).parent
        return base_path / "autotyper_settings.json"
    else:
        # Standard mode: store in user's config directory
        if sys.platform == "win32":
            config_dir = Path(os.getenv("APPDATA", Path.home())) / "AutoTyperByCirwilius"
        else:
            config_dir = Path.home() / ".config" / "autotyperbycirwilius"
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir / "autotyper_settings.json"

# Windows API for SendInput
user32 = ctypes.windll.user32
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004


class ThemeManager:
    """Manages dark/light themes for the application."""
    
    THEMES = {
        "light": {
            "bg": "#f0f0f0",
            "fg": "#000000",
            "select_bg": "#0078d7",
            "select_fg": "#ffffff",
            "entry_bg": "#ffffff",
            "entry_fg": "#000000",
            "button_bg": "#e1e1e1",
            "button_fg": "#000000",
            "frame_bg": "#f0f0f0",
            "label_bg": "#f0f0f0",
            "text_bg": "#ffffff",
            "text_fg": "#000000",
            "tree_bg": "#ffffff",
            "tree_fg": "#000000",
            "tree_heading_bg": "#e1e1e1",
            "tree_heading_fg": "#000000",
            "scrollbar_bg": "#e1e1e1",
            "progress_bg": "#e1e1e1",
            "progress_fg": "#0078d7",
            "notebook_bg": "#f0f0f0",
            "notebook_tab_bg": "#e1e1e1",
            "notebook_tab_fg": "#000000",
            "notebook_tab_selected_bg": "#0078d7",
            "notebook_tab_selected_fg": "#ffffff",
            "menu_bg": "#ffffff",
            "menu_fg": "#000000",
            "tooltip_bg": "#ffffe0",
            "tooltip_fg": "#000000",
        },
        "dark": {
            "bg": "#1e1e1e",
            "fg": "#d4d4d4",
            "select_bg": "#094771",
            "select_fg": "#ffffff",
            "entry_bg": "#2d2d2d",
            "entry_fg": "#d4d4d4",
            "button_bg": "#333333",
            "button_fg": "#d4d4d4",
            "frame_bg": "#1e1e1e",
            "label_bg": "#1e1e1e",
            "text_bg": "#1e1e1e",
            "text_fg": "#d4d4d4",
            "tree_bg": "#252526",
            "tree_fg": "#d4d4d4",
            "tree_heading_bg": "#333333",
            "tree_heading_fg": "#d4d4d4",
            "scrollbar_bg": "#333333",
            "progress_bg": "#333333",
            "progress_fg": "#007acc",
            "notebook_bg": "#1e1e1e",
            "notebook_tab_bg": "#2d2d2d",
            "notebook_tab_fg": "#d4d4d4",
            "notebook_tab_selected_bg": "#007acc",
            "notebook_tab_selected_fg": "#ffffff",
            "menu_bg": "#2d2d2d",
            "menu_fg": "#d4d4d4",
            "tooltip_bg": "#333333",
            "tooltip_fg": "#d4d4d4",
        }
    }
    
    def __init__(self):
        self.current_theme = "light"
        self.observers = []
    
    def get_theme(self, theme_name=None):
        """Get theme colors by name."""
        name = theme_name or self.current_theme
        return self.THEMES.get(name, self.THEMES["light"])
    
    def set_theme(self, theme_name):
        """Set current theme and notify observers."""
        if theme_name in self.THEMES:
            self.current_theme = theme_name
            self._notify_observers()
    
    def toggle_theme(self):
        """Toggle between light and dark theme."""
        self.set_theme("dark" if self.current_theme == "light" else "light")
    
    def add_observer(self, callback):
        """Add a callback to be notified of theme changes."""
        if callback not in self.observers:
            self.observers.append(callback)
    
    def remove_observer(self, callback):
        """Remove an observer callback."""
        if callback in self.observers:
            self.observers.remove(callback)
    
    def _notify_observers(self):
        """Notify all observers of theme change."""
        for callback in self.observers:
            try:
                callback(self.get_theme())
            except Exception:
                pass


# Global theme manager instance
theme_manager = ThemeManager()


class AutoTyperCore:
    def __init__(self):
        self.running = False
        self.paused = False
        self.current_entry_index = 0
        self.entries = []
        self.typing_method = "sendkeys"
        self.global_delay = 0.05
        self.global_delay_variation = 0.02
        self.entry_delay = 1.0
        self.repeat_count = 1
        self.current_repeat = 0
        self.hotkey_start_stop = "f9"
        self.hotkey_pause = "f10"
        self.keyboard_controller = KeyboardController()
        self.listener = None

    def add_entry(self, text, delay=None, variation=None, repeat=1):
        entry = {
            "text": text,
            "delay": delay if delay is not None else self.global_delay,
            "variation": variation if variation is not None else self.global_delay_variation,
            "repeat": repeat
        }
        self.entries.append(entry)

    def clear_entries(self):
        self.entries.clear()

    def type_text_sendkeys(self, text, delay, variation):
        for char in text:
            if not self.running or self.paused:
                while self.paused and self.running:
                    time.sleep(0.1)
                if not self.running:
                    break

            actual_delay = delay + random.uniform(-variation, variation)
            actual_delay = max(0.001, actual_delay)

            if char == '\n':
                self.keyboard_controller.press(pynput_keyboard.Key.enter)
                self.keyboard_controller.release(pynput_keyboard.Key.enter)
            elif char == '\t':
                self.keyboard_controller.press(pynput_keyboard.Key.tab)
                self.keyboard_controller.release(pynput_keyboard.Key.tab)
            else:
                self.keyboard_controller.type(char)

            time.sleep(actual_delay)

    def type_text_ctrlv(self, text, delay, variation):
        if not self.running:
            return

        pyperclip.copy(text)
        time.sleep(0.1)

        with self.keyboard_controller.pressed(pynput_keyboard.Key.ctrl):
            self.keyboard_controller.press('v')
            self.keyboard_controller.release('v')

        time.sleep(delay + random.uniform(-variation, variation))

    def type_entry(self, entry):
        for _ in range(entry["repeat"]):
            if not self.running:
                break
            while self.paused and self.running:
                time.sleep(0.1)
            if not self.running:
                break

            if self.typing_method == "sendkeys":
                self.type_text_sendkeys(entry["text"], entry["delay"], entry["variation"])
            else:
                self.type_text_ctrlv(entry["text"], entry["delay"], entry["variation"])

    def run_typing(self):
        self.current_repeat = 0
        max_repeats = self.repeat_count if self.repeat_count > 0 else float('inf')

        while self.running and self.current_repeat < max_repeats:
            for i, entry in enumerate(self.entries):
                if not self.running:
                    break
                while self.paused and self.running:
                    time.sleep(0.1)
                if not self.running:
                    break

                self.current_entry_index = i
                self.type_entry(entry)

                if i < len(self.entries) - 1 and self.running:
                    time.sleep(self.entry_delay)

            self.current_repeat += 1
            if self.current_repeat < max_repeats and self.running:
                time.sleep(self.entry_delay)

        self.running = False
        self.on_typing_finished()

    def start(self):
        if not self.entries:
            return False
        self.running = True
        self.paused = False
        self.typing_thread = threading.Thread(target=self.run_typing, daemon=True)
        self.typing_thread.start()
        return True

    def stop(self):
        self.running = False
        self.paused = False

    def pause(self):
        self.paused = not self.paused

    def on_typing_finished(self):
        pass


class OCREngine:
    def __init__(self):
        self.tesseract_path = self.find_tesseract()
        self.last_capture = None

    def find_tesseract(self):
        # Common Tesseract installation paths on Windows
        paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Users\{}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe".format(os.getenv("USERNAME", "")),
            "tesseract"  # In PATH
        ]
        for path in paths:
            if os.path.exists(path) or path == "tesseract":
                return path
        return None

    def is_available(self):
        return TESSERACT_AVAILABLE and self.tesseract_path is not None and CV2_AVAILABLE

    def capture_screen(self, region=None):
        """Capture screen region using mss"""
        if not MSS_AVAILABLE:
            # Fallback to PIL
            if region:
                return ImageGrab.grab(bbox=region)
            return ImageGrab.grab()

        with mss.mss() as sct:
            if region:
                monitor = {"left": region[0], "top": region[1],
                          "width": region[2], "height": region[3]}
            else:
                monitor = sct.monitors[1]  # Primary monitor
            screenshot = sct.grab(monitor)
            img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            return img

    def preprocess_image(self, image):
        """Preprocess image for better OCR"""
        if not CV2_AVAILABLE:
            return image

        # Convert PIL to OpenCV
        img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Apply threshold
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # Denoise
        denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)

        # Convert back to PIL
        return Image.fromarray(denoised)

    def extract_text(self, image, lang="spa+eng"):
        """Extract text from image using Tesseract"""
        if not self.is_available():
            return "OCR no disponible. Instala: pytesseract, opencv-python, tesseract-ocr"

        try:
            if pytesseract.pytesseract.tesseract_cmd != self.tesseract_path:
                pytesseract.pytesseract.tesseract_cmd = self.tesseract_path

            # Preprocess
            processed = self.preprocess_image(image)

            # Extract text
            text = pytesseract.image_to_string(processed, lang=lang)
            return text.strip()
        except Exception as e:
            return f"Error OCR: {e}"

    def extract_text_from_region(self, region, lang="spa+eng"):
        """Capture region and extract text"""
        image = self.capture_screen(region)
        self.last_capture = image
        return self.extract_text(image, lang)


class MouseClickCounter:
    def __init__(self):
        self.running = False
        self.listener = None
        self.stats = {
            "left": 0,
            "right": 0,
            "middle": 0,
            "total": 0,
            "start_time": None,
            "clicks_per_minute": 0
        }
        self.lock = threading.Lock()
        self.update_thread = None

    def on_click(self, x, y, button, pressed):
        if not pressed:
            return
        with self.lock:
            if button == pynput_mouse.Button.left:
                self.stats["left"] += 1
            elif button == pynput_mouse.Button.right:
                self.stats["right"] += 1
            elif button == pynput_mouse.Button.middle:
                self.stats["middle"] += 1
            self.stats["total"] += 1

    def start(self):
        if self.running:
            return
        self.running = True
        self.stats = {"left": 0, "right": 0, "middle": 0, "total": 0,
                      "start_time": time.time(), "clicks_per_minute": 0}
        self.listener = pynput_mouse.Listener(on_click=self.on_click)
        self.listener.start()
        self.update_thread = threading.Thread(target=self._update_cpm, daemon=True)
        self.update_thread.start()

    def stop(self):
        self.running = False
        if self.listener:
            self.listener.stop()
            self.listener = None

    def reset(self):
        with self.lock:
            self.stats = {"left": 0, "right": 0, "middle": 0, "total": 0,
                          "start_time": time.time(), "clicks_per_minute": 0}

    def get_stats(self):
        with self.lock:
            return self.stats.copy()

    def _update_cpm(self):
        while self.running:
            time.sleep(1)
            with self.lock:
                elapsed = time.time() - self.stats["start_time"]
                if elapsed > 0:
                    self.stats["clicks_per_minute"] = (self.stats["total"] / elapsed) * 60

    def export_stats(self, format="json"):
        stats = self.get_stats()
        if format == "json":
            return json.dumps(stats, indent=2)
        elif format == "csv":
            return "Button,Count\nLeft,{}\nRight,{}\nMiddle,{}\nTotal,{}\nCPM,{:.1f}".format(
                stats["left"], stats["right"], stats["middle"], stats["total"], stats["clicks_per_minute"])


class TextShortcut:
    def __init__(self, trigger, replacement, description=""):
        self.trigger = trigger
        self.replacement = replacement
        self.description = description
        self.enabled = True
        self.case_sensitive = False
        self.match_whole_word = True
        self.trigger_on_delimiter = True  # Trigger on space, tab, enter


class TextShortcutManager:
    def __init__(self):
        self.shortcuts = []
        self.enabled = False
        self.listener = None
        self.buffer = ""
        self.last_key_time = 0
        self.delimiters = {' ', '\t', '\n', '\r'}

    def add_shortcut(self, trigger, replacement, description="", case_sensitive=False, match_whole_word=True):
        shortcut = TextShortcut(trigger, replacement, description)
        shortcut.case_sensitive = case_sensitive
        shortcut.match_whole_word = match_whole_word
        self.shortcuts.append(shortcut)

    def remove_shortcut(self, index):
        if 0 <= index < len(self.shortcuts):
            self.shortcuts.pop(index)

    def clear_shortcuts(self):
        self.shortcuts.clear()

    def find_match(self, text):
        """Find matching shortcut in text buffer"""
        for shortcut in self.shortcuts:
            if not shortcut.enabled:
                continue

            if shortcut.case_sensitive:
                search_text = text
                search_trigger = shortcut.trigger
            else:
                search_text = text.lower()
                search_trigger = shortcut.trigger.lower()

            if shortcut.match_whole_word:
                # Check if buffer ends with trigger
                if search_text.endswith(search_trigger):
                    # Check word boundary
                    before = search_text[:-len(search_trigger)]
                    if not before or before[-1] in ' \t\n\r.,;:!?':
                        return shortcut
            else:
                if search_trigger in search_text:
                    return shortcut
        return None

    def expand_shortcut(self, shortcut):
        """Return the replacement text"""
        replacement = shortcut.replacement

        # Handle variables
        now = datetime.datetime.now()
        replacement = replacement.replace("{date}", now.strftime("%Y-%m-%d"))
        replacement = replacement.replace("{time}", now.strftime("%H:%M:%S"))
        replacement = replacement.replace("{datetime}", now.strftime("%Y-%m-%d %H:%M:%S"))
        replacement = replacement.replace("{clipboard}", pyperclip.paste())

        return replacement

    def process_key(self, key):
        """Process a key press for shortcut expansion"""
        if not self.enabled:
            return None

        # Handle special keys
        if key == pynput_keyboard.Key.space:
            char = ' '
        elif key == pynput_keyboard.Key.tab:
            char = '\t'
        elif key == pynput_keyboard.Key.enter:
            char = '\n'
        elif key == pynput_keyboard.Key.backspace:
            if self.buffer:
                self.buffer = self.buffer[:-1]
            return None
        elif hasattr(key, 'char') and key.char:
            char = key.char
        else:
            return None

        self.buffer += char

        # Keep buffer reasonable size
        if len(self.buffer) > 100:
            self.buffer = self.buffer[-100:]

        # Check for shortcut match
        shortcut = self.find_match(self.buffer)
        if shortcut and (shortcut.trigger_on_delimiter and char in self.delimiters or not shortcut.trigger_on_delimiter):
            # Remove trigger from buffer
            trigger_len = len(shortcut.trigger)
            if trigger_len <= len(self.buffer):
                self.buffer = self.buffer[:-trigger_len]
            return self.expand_shortcut(shortcut)

        return None

    def start(self):
        self.enabled = True
        self.buffer = ""

    def stop(self):
        self.enabled = False
        self.buffer = ""

    def import_shortcuts(self, data):
        """Import shortcuts from JSON"""
        self.shortcuts = []
        for item in data:
            if isinstance(item, dict) and "trigger" in item and "replacement" in item:
                self.add_shortcut(
                    item["trigger"],
                    item["replacement"],
                    item.get("description", ""),
                    item.get("case_sensitive", False),
                    item.get("match_whole_word", True)
                )

    def export_shortcuts(self):
        """Export shortcuts to JSON"""
        return [
            {
                "trigger": s.trigger,
                "replacement": s.replacement,
                "description": s.description,
                "case_sensitive": s.case_sensitive,
                "match_whole_word": s.match_whole_word,
                "enabled": s.enabled
            }
            for s in self.shortcuts
        ]

class MacroAction:
    """Represents a single action in a macro (keystroke, mouse click, delay, etc.)"""
    def __init__(self, action_type, **kwargs):
        self.action_type = action_type  # 'key_press', 'key_release', 'mouse_click', 'mouse_move', 'delay', 'scroll'
        self.timestamp = 0  # Relative timestamp in seconds from macro start
        self.data = kwargs  # Action-specific data

    def to_dict(self):
        return {
            "action_type": self.action_type,
            "timestamp": self.timestamp,
            "data": self.data
        }

    @classmethod
    def from_dict(cls, data):
        action = cls(data["action_type"], **data["data"])
        action.timestamp = data["timestamp"]
        return action


class Macro:
    """Represents a complete macro with metadata and actions"""
    def __init__(self, name="", description=""):
        self.name = name
        self.description = description
        self.actions = []
        self.created_at = datetime.datetime.now().isoformat()
        self.modified_at = datetime.datetime.now().isoformat()
        self.hotkey = ""  # Optional hotkey to trigger this macro
        self.repeat_count = 1
        self.repeat_delay = 1.0  # Delay between repetitions in seconds

    def add_action(self, action):
        self.actions.append(action)
        self.modified_at = datetime.datetime.now().isoformat()

    def duration(self):
        """Get total duration of macro in seconds"""
        if not self.actions:
            return 0
        return self.actions[-1].timestamp

    def to_dict(self):
        return {
            "name": self.name,
            "description": self.description,
            "actions": [a.to_dict() for a in self.actions],
            "created_at": self.created_at,
            "modified_at": self.modified_at,
            "hotkey": self.hotkey,
            "repeat_count": self.repeat_count,
            "repeat_delay": self.repeat_delay
        }

    @classmethod
    def from_dict(cls, data):
        macro = cls(data.get("name", ""), data.get("description", ""))
        macro.actions = [MacroAction.from_dict(a) for a in data.get("actions", [])]
        macro.created_at = data.get("created_at", macro.created_at)
        macro.modified_at = data.get("modified_at", macro.modified_at)
        macro.hotkey = data.get("hotkey", "")
        macro.repeat_count = data.get("repeat_count", 1)
        macro.repeat_delay = data.get("repeat_delay", 1.0)
        return macro

    def total_actions(self):
        return len(self.actions)


class CloudSyncManager:
    """Manages cloud synchronization of profiles and settings"""
    def __init__(self, app_ref):
        self.app = app_ref
        self.enabled = False
        self.provider = "none"  # "google_drive", "onedrive", "dropbox", "custom", "none"
        self.sync_interval = 300  # seconds (5 minutes)
        self.auto_sync = False
        self.last_sync = None
        self.sync_thread = None
        self.syncing = False
        
        # Provider-specific settings
        self.provider_config = {
            "google_drive": {"client_id": "", "client_secret": "", "refresh_token": "", "folder_id": ""},
            "onedrive": {"client_id": "", "client_secret": "", "refresh_token": "", "folder_path": "/Apps/AutoTyperByCirwilius"},
            "dropbox": {"access_token": "", "folder_path": "/AutoTyperByCirwilius"},
            "custom": {"url": "", "api_key": "", "headers": {}}
        }
        
        self.sync_thread = None
        self.stop_sync = False
        
    def is_configured(self):
        """Check if cloud sync is properly configured"""
        if self.provider == "none":
            return False
        config = self.provider_config.get(self.provider, {})
        if self.provider == "google_drive":
            return bool(config.get("client_id") and config.get("client_secret") and config.get("refresh_token"))
        elif self.provider == "onedrive":
            return bool(config.get("client_id") and config.get("refresh_token"))
        elif self.provider == "dropbox":
            return bool(config.get("access_token"))
        elif self.provider == "custom":
            return bool(config.get("url"))
        return False

    def start_auto_sync(self):
        """Start automatic background synchronization"""
        if self.syncing or not self.enabled or not self.auto_sync:
            return
        if not self.is_configured():
            return
        
        self.stop_sync = False
        self.sync_thread = threading.Thread(target=self._sync_worker, daemon=True)
        self.sync_thread.start()

    def stop_auto_sync(self):
        """Stop automatic background synchronization"""
        self.stop_sync = True
        if self.sync_thread and self.sync_thread.is_alive():
            self.sync_thread.join(timeout=5)

    def _sync_worker(self):
        """Background worker for periodic sync"""
        while not self.stop_sync and self.enabled and self.auto_sync:
            self.perform_sync()
            for _ in range(self.sync_interval):
                if self.stop_sync:
                    break
                time.sleep(1)

    def perform_sync(self):
        """Perform a single sync operation (upload/download)"""
        if self.syncing or not self.enabled:
            return False
        
        if not self.is_configured():
            return False
        
        self.syncing = True
        try:
            # Try to upload local changes
            upload_success = self.upload_profile()
            # Try to download remote changes
            download_success = self.download_profile()
            
            if upload_success or download_success:
                self.last_sync = datetime.datetime.now().isoformat()
                if self.app.on_sync_status:
                    self.app.on_sync_status("success", "Sync completed successfully")
                return True
            else:
                if self.app.on_sync_status:
                    self.app.on_sync_status("warning", "No changes to sync")
                return False
        except Exception as e:
            if self.app.on_sync_status:
                self.app.on_sync_status("error", f"Sync failed: {e}")
            return False
        finally:
            self.syncing = False

    def upload_profile(self):
        """Upload local profile to cloud storage"""
        if not self.is_configured():
            return False
        
        try:
            # Export current profile
            profile = self.app.export_full_profile_dict()
            if not profile:
                return False
            
            profile_json = json.dumps(profile, indent=2, ensure_ascii=False)
            
            if self.provider == "google_drive":
                return self._upload_google_drive(profile_json)
            elif self.provider == "onedrive":
                return self._upload_onedrive(profile_json)
            elif self.provider == "dropbox":
                return self._upload_dropbox(profile_json)
            elif self.provider == "custom":
                return self._upload_custom(profile_json)
        except Exception as e:
            print(f"Upload error: {e}")
        return False

    def download_profile(self):
        """Download profile from cloud storage"""
        if not self.is_configured():
            return False
        
        try:
            profile_json = None
            
            if self.provider == "google_drive":
                profile_json = self._download_google_drive()
            elif self.provider == "onedrive":
                profile_json = self._download_onedrive()
            elif self.provider == "dropbox":
                profile_json = self._download_dropbox()
            elif self.provider == "custom":
                profile_json = self._download_custom()
            
            if profile_json:
                profile = json.loads(profile_json)
                # Check if remote is newer
                remote_time = profile.get("timestamp", "")
                local_path = get_settings_path()
                local_time = ""
                if os.path.exists(local_path):
                    with open(local_path, 'r', encoding='utf-8') as f:
                        local_data = json.load(f)
                        local_time = local_data.get("timestamp", "")
                
                if not local_time or remote_time > local_time:
                    # Remote is newer, apply it
                    if "settings" in profile:
                        self.app.apply_settings(profile.get("settings", {}))
                    if "auto_typer_entries" in profile:
                        self.app.core.clear_entries()
                        for entry in profile.get("auto_typer_entries", []):
                            self.app.core.add_entry(
                                entry["text"],
                                entry.get("delay"),
                                entry.get("variation"),
                                entry.get("repeat", 1)
                            )
                        self.app.refresh_entries_list()
                    if "shortcuts" in profile:
                        self.app.shortcut_manager.import_shortcuts(profile.get("shortcuts", []))
                        self.app.refresh_shortcuts_list()
                    if "mouse_sessions" in profile:
                        self.app.mouse_sessions = profile.get("mouse_sessions", [])
                        self.app.refresh_mouse_history()
                    if "macros" in profile:
                        try:
                            self.app.macro_list = [Macro.from_dict(m) for m in profile.get("macros", []) if isinstance(m, dict)]
                            self.app.refresh_macros_list()
                            self.app.save_macros_to_disk()
                        except Exception as e:
                            print(f"Error importing macros from sync: {e}")
                    return True
            return False
        except Exception as e:
            print(f"Download error: {e}")
        return False

    # ---- Google Drive (REST API v3, OAuth refresh token) ----
    GOOGLE_FILE_NAME = "autotyper_profile.json"

    def _google_access_token(self):
        cfg = self.provider_config["google_drive"]
        try:
            resp = requests.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": cfg.get("client_id", ""),
                    "client_secret": cfg.get("client_secret", ""),
                    "refresh_token": cfg.get("refresh_token", ""),
                    "grant_type": "refresh_token",
                },
                timeout=30,
            )
            if resp.status_code != 200:
                print(f"Google token error {resp.status_code}: {resp.text[:200]}")
                return None
            return resp.json().get("access_token")
        except Exception as e:
            print(f"Google token error: {e}")
            return None

    def _google_find_file(self, access_token):
        """Return the Drive file id of the synced profile, or None."""
        cfg = self.provider_config["google_drive"]
        query = f"name = '{self.GOOGLE_FILE_NAME}' and trashed = false"
        folder_id = (cfg.get("folder_id") or "").strip()
        if folder_id:
            query += f" and '{folder_id}' in parents"
        try:
            resp = requests.get(
                "https://www.googleapis.com/drive/v3/files",
                headers={"Authorization": f"Bearer {access_token}"},
                params={"q": query, "fields": "files(id,name,modifiedTime)", "pageSize": 1},
                timeout=30,
            )
            if resp.status_code != 200:
                print(f"Google find error {resp.status_code}: {resp.text[:200]}")
                return None
            files = resp.json().get("files", [])
            return files[0]["id"] if files else None
        except Exception as e:
            print(f"Google find error: {e}")
            return None

    def _upload_google_drive(self, data):
        token = self._google_access_token()
        if not token:
            return False
        try:
            headers = {"Authorization": f"Bearer {token}"}
            file_id = self._google_find_file(token)
            if file_id:
                resp = requests.patch(
                    f"https://www.googleapis.com/upload/drive/v3/files/{file_id}?uploadType=media",
                    data=data.encode("utf-8"),
                    headers={**headers, "Content-Type": "application/json"},
                    timeout=60,
                )
                if resp.status_code != 200:
                    print(f"Google upload error {resp.status_code}: {resp.text[:300]}")
                    return False
                return True
            # Create new file (multipart upload)
            folder_id = (self.provider_config["google_drive"].get("folder_id") or "").strip()
            metadata = {"name": self.GOOGLE_FILE_NAME}
            if folder_id:
                metadata["parents"] = [folder_id]
            boundary = "----AutoTyperBoundary%d" % int(time.time() * 1000)
            body = (
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{json.dumps(metadata)}\r\n"
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                f"{data}\r\n"
                f"--{boundary}--\r\n"
            ).encode("utf-8")
            resp = requests.post(
                "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart",
                data=body,
                headers={**headers, "Content-Type": f"multipart/related; boundary={boundary}"},
                timeout=60,
            )
            if resp.status_code != 200:
                print(f"Google create error {resp.status_code}: {resp.text[:300]}")
                return False
            return True
        except Exception as e:
            print(f"Google upload error: {e}")
            return False

    def _download_google_drive(self):
        token = self._google_access_token()
        if not token:
            return None
        try:
            file_id = self._google_find_file(token)
            if not file_id:
                return None  # Nothing uploaded yet
            resp = requests.get(
                f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media",
                headers={"Authorization": f"Bearer {token}"},
                timeout=60,
            )
            if resp.status_code == 200:
                return resp.text
            print(f"Google download error {resp.status_code}: {resp.text[:200]}")
            return None
        except Exception as e:
            print(f"Google download error: {e}")
            return None

    # ---- OneDrive (Microsoft Graph API, OAuth refresh token) ----
    ONEDRIVE_FILE_NAME = "autotyper_profile.json"

    def _onedrive_access_token(self):
        cfg = self.provider_config["onedrive"]
        try:
            data = {
                "client_id": cfg.get("client_id", ""),
                "refresh_token": cfg.get("refresh_token", ""),
                "grant_type": "refresh_token",
                "scope": "offline_access Files.ReadWrite",
            }
            if cfg.get("client_secret"):
                data["client_secret"] = cfg["client_secret"]
            resp = requests.post(
                "https://login.microsoftonline.com/common/oauth2/v2.0/token",
                data=data,
                timeout=30,
            )
            if resp.status_code != 200:
                print(f"OneDrive token error {resp.status_code}: {resp.text[:200]}")
                return None
            return resp.json().get("access_token")
        except Exception as e:
            print(f"OneDrive token error: {e}")
            return None

    def _onedrive_item_path(self):
        folder = (self.provider_config["onedrive"].get("folder_path") or "/Apps/AutoTyperByCirwilius").strip().strip("/")
        return f"/{folder}/{self.ONEDRIVE_FILE_NAME}" if folder else f"/{self.ONEDRIVE_FILE_NAME}"

    def _upload_onedrive(self, data):
        token = self._onedrive_access_token()
        if not token:
            return False
        try:
            path = self._onedrive_item_path()
            resp = requests.put(
                f"https://graph.microsoft.com/v1.0/me/drive/root:{path}:/content",
                data=data.encode("utf-8"),
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                timeout=60,
            )
            if resp.status_code in (200, 201):
                return True
            print(f"OneDrive upload error {resp.status_code}: {resp.text[:300]}")
            return False
        except Exception as e:
            print(f"OneDrive upload error: {e}")
            return False

    def _download_onedrive(self):
        token = self._onedrive_access_token()
        if not token:
            return None
        try:
            path = self._onedrive_item_path()
            resp = requests.get(
                f"https://graph.microsoft.com/v1.0/me/drive/root:{path}:/content",
                headers={"Authorization": f"Bearer {token}"},
                timeout=60,
            )
            if resp.status_code == 200:
                return resp.text
            if resp.status_code == 404:
                return None  # Nothing uploaded yet
            print(f"OneDrive download error {resp.status_code}: {resp.text[:200]}")
            return None
        except Exception as e:
            print(f"OneDrive download error: {e}")
            return None

    # ---- Dropbox (HTTP API v2, access token) ----
    DROPBOX_FILE_NAME = "autotyper_profile.json"

    def _dropbox_file_path(self):
        folder = (self.provider_config["dropbox"].get("folder_path") or "/AutoTyperByCirwilius").strip()
        if not folder.startswith("/"):
            folder = "/" + folder
        folder = folder.rstrip("/")
        return f"{folder}/{self.DROPBOX_FILE_NAME}"

    def _upload_dropbox(self, data):
        token = self.provider_config["dropbox"].get("access_token", "")
        if not token:
            return False
        try:
            arg = json.dumps({
                "path": self._dropbox_file_path(),
                "mode": "overwrite",
                "autorename": False,
                "mute": True,
            })
            resp = requests.post(
                "https://content.dropboxapi.com/2/files/upload",
                data=data.encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {token}",
                    "Dropbox-API-Arg": arg,
                    "Content-Type": "application/octet-stream",
                },
                timeout=60,
            )
            if resp.status_code != 200:
                print(f"Dropbox upload error {resp.status_code}: {resp.text[:300]}")
                return False
            return True
        except Exception as e:
            print(f"Dropbox upload error: {e}")
            return False

    def _download_dropbox(self):
        token = self.provider_config["dropbox"].get("access_token", "")
        if not token:
            return None
        try:
            arg = json.dumps({"path": self._dropbox_file_path()})
            resp = requests.post(
                "https://content.dropboxapi.com/2/files/download",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Dropbox-API-Arg": arg,
                },
                timeout=60,
            )
            if resp.status_code == 200:
                return resp.text
            if resp.status_code == 409:
                return None  # File not found (path/not_found)
            print(f"Dropbox download error {resp.status_code}: {resp.text[:300]}")
            return None
        except Exception as e:
            print(f"Dropbox download error: {e}")
            return None

    def test_connection(self):
        """Check the configured provider credentials. Returns (ok: bool, message: str)."""
        try:
            if self.provider == "custom":
                cfg = self.provider_config["custom"]
                url = (cfg.get("url") or "").strip()
                if not url:
                    return False, "Configura la URL del endpoint primero."
                headers = dict(cfg.get("headers", {}))
                if cfg.get("api_key"):
                    headers["Authorization"] = f"Bearer {cfg['api_key']}"
                resp = requests.get(url, headers=headers, timeout=15)
                if resp.status_code < 400:
                    return True, f"El servidor respondio HTTP {resp.status_code}."
                return False, f"El servidor respondio HTTP {resp.status_code}."
            elif self.provider == "dropbox":
                token = self.provider_config["dropbox"].get("access_token", "")
                if not token:
                    return False, "Falta el token de acceso de Dropbox."
                resp = requests.post(
                    "https://api.dropboxapi.com/2/users/get_current_account",
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                    data="{}",
                    timeout=30,
                )
                if resp.status_code == 200:
                    info = resp.json()
                    name = (info.get("name") or {}).get("display_name") or info.get("email") or "cuenta"
                    return True, f"Conectado a Dropbox como {name}."
                return False, f"Dropbox respondio HTTP {resp.status_code}: {resp.text[:200]}"
            elif self.provider == "google_drive":
                token = self._google_access_token()
                if not token:
                    return False, "No se pudo obtener el access token. Revisa client_id, client_secret y refresh_token."
                resp = requests.get(
                    "https://www.googleapis.com/drive/v3/about",
                    params={"fields": "user(displayName,emailAddress)"},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=30,
                )
                if resp.status_code == 200:
                    user = resp.json().get("user", {})
                    who = user.get("emailAddress") or user.get("displayName") or "usuario"
                    return True, f"Conectado a Google Drive como {who}."
                return False, f"Google Drive respondio HTTP {resp.status_code}: {resp.text[:200]}"
            elif self.provider == "onedrive":
                token = self._onedrive_access_token()
                if not token:
                    return False, "No se pudo obtener el access token. Revisa client_id, client_secret y refresh_token."
                resp = requests.get(
                    "https://graph.microsoft.com/v1.0/me/drive",
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=30,
                )
                if resp.status_code == 200:
                    return True, "Conectado a OneDrive."
                return False, f"OneDrive respondio HTTP {resp.status_code}: {resp.text[:200]}"
            return False, "Proveedor no configurado."
        except Exception as e:
            return False, f"Error de conexion: {e}"

    def _upload_custom(self, data):
        """Upload to custom HTTP endpoint"""
        if not self.provider_config["custom"].get("url"):
            return False
        try:
            headers = self.provider_config["custom"].get("headers", {})
            headers["Content-Type"] = "application/json"
            if self.provider_config["custom"].get("api_key"):
                headers["Authorization"] = f"Bearer {self.provider_config['custom']['api_key']}"
            
            response = requests.post(
                self.provider_config["custom"]["url"],
                data=data,
                headers=headers,
                timeout=30
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Custom upload error: {e}")
        return False

    def _download_custom(self):
        """Download from custom HTTP endpoint"""
        if not self.provider_config["custom"].get("url"):
            return None
        try:
            headers = self.provider_config["custom"].get("headers", {})
            if self.provider_config["custom"].get("api_key"):
                headers["Authorization"] = f"Bearer {self.provider_config['custom']['api_key']}"
            
            response = requests.get(
                self.provider_config["custom"]["url"],
                headers=headers,
                timeout=30
            )
            if response.status_code == 200:
                return response.text
        except Exception as e:
            print(f"Custom download error: {e}")
        return None

    def export_full_profile_dict(self):
        """Export current state as dict (used by upload)"""
        return {
            "version": "1.0",
            "timestamp": datetime.datetime.now().isoformat(),
            "settings": {
                "hotkeys": {k: v.get() for k, v in self.app.hotkey_vars.items()},
                "method": self.app.method_var.get(),
                "global_delay": self.app.global_delay_var.get(),
                "variation": self.app.variation_var.get(),
                "entry_delay": self.app.entry_delay_var.get(),
                "repeat_count": self.app.repeat_var.get(),
                "startup_delay": self.app.startup_delay_var.get(),
                "minimize_tray": self.app.minimize_tray_var.get(),
                "start_minimized": self.app.start_minimized_var.get(),
                "auto_start": self.app.auto_start_var.get(),
                "auto_start_mouse": self.app.auto_start_mouse_var.get(),
                "auto_start_shortcuts": self.app.auto_start_shortcuts_var.get(),
                "keyboard_lang": self.app.keyboard_lang_var.get(),
                "tesseract_path": self.app.tesseract_path_var.get(),
                "default_ocr_lang": self.app.default_ocr_lang_var.get(),
                "theme": self.app.theme_var.get(),
                "cloud_sync_provider": self.app.cloud_sync_provider_var.get(),
                "cloud_auto_sync": self.app.cloud_auto_sync_var.get()
            },
            "auto_typer_entries": [
                {"text": e["text"], "delay": e["delay"], "variation": e["variation"], "repeat": e["repeat"]}
                for e in self.app.core.entries
            ],
            "shortcuts": self.app.shortcut_manager.export_shortcuts(),
            "mouse_sessions": self.app.mouse_sessions,
            "macros": [m.to_dict() for m in self.app.macro_list]
        }


class Plugin:
    """Base class for all Auto Typer plugins."""
    
    # Plugin metadata (override in subclasses)
    name = "Base Plugin"
    version = "1.0.0"
    description = "Base plugin class"
    author = "Unknown"
    enabled = True
    
    def __init__(self, app=None):
        self.app = app
        self.is_active = False
    
    def initialize(self):
        """Called when plugin is loaded. Override for setup."""
        self.is_active = True
    
    def shutdown(self):
        """Called when plugin is unloaded. Override for cleanup."""
        self.is_active = False
    
    def get_settings_widget(self, parent):
        """Return a settings widget (frame) for this plugin. Override if needed."""
        return None
    
    def on_typing_start(self, entry):
        """Called before auto-typing starts."""
        pass
    
    def on_typing_finish(self):
        """Called after auto-typing finishes."""
        pass
    
    def on_macro_record(self, action):
        """Called when a macro action is recorded."""
        pass
    
    def on_macro_play(self, action):
        """Called when a macro action is played."""
        pass
    
    def on_hotkey(self, hotkey_name):
        """Called when a hotkey is pressed."""
        pass
    
    def to_dict(self):
        """Serialize plugin state to dict."""
        return {
            "name": self.name,
            "version": self.version,
            "enabled": self.enabled,
            "active": self.is_active
        }


class PluginManager:
    """Manages plugin loading, unloading, and lifecycle."""
    
    def __init__(self, app=None):
        self.app = app
        self.plugins = []
        self.plugin_dir = self._get_plugin_dir()
    
    def _get_plugin_dir(self):
        """Get the plugins directory."""
        if getattr(sys, 'frozen', False):
            base = Path(sys.executable).parent
        else:
            base = Path(__file__).parent
        plugin_dir = base / "plugins"
        return plugin_dir
    
    def ensure_plugin_dir(self):
        """Create plugins directory if it doesn't exist."""
        try:
            self.plugin_dir.mkdir(parents=True, exist_ok=True)
            return True
        except Exception:
            return False
    
    def discover_plugins(self):
        """Discover all available plugins in the plugins directory."""
        discovered = []
        if not self.plugin_dir.exists():
            return discovered
        
        for item in sorted(self.plugin_dir.iterdir()):
            if item.is_dir() and (item / "plugin.json").exists():
                try:
                    with open(item / "plugin.json", 'r', encoding='utf-8') as f:
                        meta = json.load(f)
                    meta["path"] = str(item)
                    discovered.append(meta)
                except Exception:
                    pass
        
        return discovered
    
    def load_plugin(self, plugin_path):
        """Load a plugin from a directory path."""
        plugin_path = Path(plugin_path)
        plugin_file = plugin_path / "plugin.py"
        
        if not plugin_file.exists():
            return None, "plugin.py not found"
        
        try:
            # Import plugin module dynamically
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                f"plugin_{plugin_path.name}", 
                str(plugin_file)
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find the Plugin subclass in the module
            plugin_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type) and 
                    issubclass(attr, Plugin) and 
                    attr is not Plugin):
                    plugin_class = attr
                    break
            
            if plugin_class is None:
                return None, "No Plugin subclass found"
            
            plugin_instance = plugin_class(self.app)
            plugin_instance.initialize()
            
            # Load metadata if plugin.json exists
            meta_file = plugin_path / "plugin.json"
            if meta_file.exists():
                try:
                    with open(meta_file, 'r', encoding='utf-8') as f:
                        meta = json.load(f)
                    plugin_instance.name = meta.get("name", plugin_instance.name)
                    plugin_instance.version = meta.get("version", plugin_instance.version)
                    plugin_instance.description = meta.get("description", plugin_instance.description)
                    plugin_instance.author = meta.get("author", plugin_instance.author)
                except Exception:
                    pass
            
            self.plugins.append(plugin_instance)
            return plugin_instance, None
            
        except Exception as e:
            return None, str(e)
    
    def unload_plugin(self, plugin_instance):
        """Unload a plugin instance."""
        if plugin_instance in self.plugins:
            try:
                plugin_instance.shutdown()
            except Exception:
                pass
            self.plugins.remove(plugin_instance)
            return True
        return False
    
    def unload_all(self):
        """Unload all plugins."""
        for plugin in self.plugins[:]:
            try:
                plugin.shutdown()
            except Exception:
                pass
        self.plugins.clear()
    
    def get_plugin_settings_widgets(self, parent):
        """Get settings widgets from all enabled plugins that provide them."""
        widgets = []
        for plugin in self.plugins:
            if plugin.enabled and plugin.is_active:
                try:
                    widget = plugin.get_settings_widget(parent)
                    if widget:
                        widgets.append((plugin.name, widget))
                except Exception:
                    pass
        return widgets
    
    def broadcast_event(self, event_name, *args, **kwargs):
        """Broadcast an event to all enabled plugins."""
        for plugin in self.plugins:
            if not plugin.enabled or not plugin.is_active:
                continue
            try:
                method = getattr(plugin, event_name, None)
                if callable(method):
                    method(*args, **kwargs)
            except Exception:
                pass
    
    def to_dict(self):
        """Serialize plugin manager state."""
        return {
            "discovered": self.discover_plugins(),
            "loaded": [p.to_dict() for p in self.plugins]
        }


class MacroRecorder:
    """Records and plays back macros with keyboard and mouse actions"""
    def __init__(self):
        self.recording = False
        self.playing = False
        self.current_macro = None
        self.start_time = 0
        self.last_event_time = 0
        
        # Listeners
        self.keyboard_listener = None
        self.mouse_listener = None
        
        # For playback
        self.playback_thread = None
        self.stop_playback = False
        
        # Callback for UI updates
        self.on_status_change = None

    def start_recording(self, macro_name="New Macro", description=""):
        """Start recording a new macro"""
        if self.recording or self.playing:
            return False
        
        self.recording = True
        self.current_macro = Macro()
        self.current_macro.name = macro_name
        self.start_time = time.time()
        self.last_event_time = 0
        
        # Start keyboard listener
        self.keyboard_listener = pynput_keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release
        )
        self.keyboard_listener.start()
        
        # Start mouse listener
        self.mouse_listener = pynput_mouse.Listener(
            on_click=self._on_mouse_click,
            on_move=self._on_mouse_move,
            on_scroll=self._on_mouse_scroll
        )
        self.mouse_listener.start()
        
        if self.on_status_change:
            self.on_status_change("recording", "Recording started...")
        return True

    def stop_recording(self):
        """Stop recording and return the macro"""
        if not self.recording:
            return None
        
        self.recording = False
        
        # Stop listeners
        if self.keyboard_listener:
            self.keyboard_listener.stop()
            self.keyboard_listener = None
        if self.mouse_listener:
            self.mouse_listener.stop()
            self.mouse_listener = None
        
        macro = self.current_macro
        self.current_macro = None
        
        if self.on_status_change:
            self.on_status_change("idle", f"Recording stopped. {macro.total_actions()} actions recorded.")
        
        return macro

    def _on_key_press(self, key):
        if not self.recording:
            return
        current_time = time.time() - self.start_time
        try:
            key_str = key.char if hasattr(key, 'char') and key.char else str(key)
        except:
            key_str = str(key)
        action = MacroAction("key_press", key=key_str)
        action.timestamp = time.time() - self.start_time
        self.current_macro.add_action(action)
        # Notify plugins
        if self.app and hasattr(self.app, 'plugin_manager'):
            try:
                self.app.plugin_manager.broadcast_event("on_macro_record", action.to_dict())
            except Exception:
                pass

    def _on_key_release(self, key):
        if not self.recording:
            return
        try:
            key_str = key.char if hasattr(key, 'char') and key.char else str(key)
        except:
            key_str = str(key)
        action = MacroAction("key_release", key=key_str)
        action.timestamp = time.time() - self.start_time
        self.current_macro.add_action(action)

    def _on_mouse_click(self, x, y, button, pressed):
        if not self.recording:
            return
        button_str = str(button)
        action = MacroAction("mouse_click", x=x, y=y, button=str(button), pressed=pressed)
        action.timestamp = time.time() - self.start_time
        self.current_macro.add_action(action)

    def _on_mouse_move(self, x, y):
        if not self.recording:
            return
        # Only record mouse moves occasionally to avoid too many events
        current_time = time.time() - self.start_time
        if current_time - self.last_event_time > 0.05:  # 50ms minimum interval
            action = MacroAction("mouse_move", x=x, y=y)
            action.timestamp = current_time
            self.current_macro.add_action(action)
            self.last_event_time = current_time

    def _on_mouse_scroll(self, x, y, dx, dy):
        if not self.recording:
            return
        action = MacroAction("scroll", x=x, y=y, dx=dx, dy=dy)
        action.timestamp = time.time() - self.start_time
        self.current_macro.add_action(action)

    def play_macro(self, macro, repeat_count=None, repeat_delay=None):
        """Play back a macro"""
        if self.playing or self.recording:
            return False
        
        if not macro or not macro.actions:
            return False
        
        self.playing = True
        self.stop_playback = False
        
        count = repeat_count if repeat_count is not None else macro.repeat_count
        delay = repeat_delay if repeat_delay is not None else macro.repeat_delay
        
        self.stop_playback = False
        self.playback_thread = threading.Thread(
            target=self._playback_worker,
            args=(macro, count, delay),
            daemon=True
        )
        self.playback_thread.start()
        return True

    def stop_playback(self):
        self.stop_playback = True
        if self.playback_thread and self.playback_thread.is_alive():
            self.playback_thread.join(timeout=2)
        self.playing = False

    def _playback_worker(self, macro, count, delay):
        keyboard_ctrl = KeyboardController()
        mouse_ctrl = pynput_mouse.Controller()
        
        for repetition in range(count):
            if self.stop_playback:
                break
            
            if self.on_status_change:
                self.on_status_change("playing", f"Playing macro... (repetition {repetition + 1}/{count})")
            
            start_time = time.time()
            last_timestamp = 0
            
            for action in macro.actions:
                if self.stop_playback:
                    break
                
                # Wait for the correct timestamp
                wait_time = action.timestamp - last_timestamp
                if wait_time > 0:
                    time.sleep(wait_time)
                last_timestamp = action.timestamp
                
                # Execute action
                try:
                    if action.action_type == "key_press":
                        key = action.data.get("key", "")
                        self._press_key(keyboard_ctrl, key)
                    elif action.action_type == "key_release":
                        key = action.data.get("key", "")
                        self._release_key(keyboard_ctrl, key)
                    elif action.action_type == "mouse_click":
                        x, y = action.data.get("x", 0), action.data.get("y", 0)
                        button = action.data.get("button", "Button.left")
                        pressed = action.data.get("pressed", True)
                        mouse_btn = self._parse_button(button)
                        if pressed:
                            mouse_ctrl.position = (x, y)
                            mouse_ctrl.press(mouse_btn)
                        else:
                            mouse_ctrl.release(mouse_btn)
                    elif action.action_type == "mouse_move":
                        x, y = action.data.get("x", 0), action.data.get("y", 0)
                        mouse_ctrl.position = (x, y)
                    elif action.action_type == "scroll":
                        dx, dy = action.data.get("dx", 0), action.data.get("dy", 0)
                        mouse_ctrl.scroll(action.data.get("dx", 0), action.data.get("dy", 0))
                    elif action.action_type == "delay":
                        time.sleep(action.data.get("duration", 0))
                except Exception as e:
                    print(f"Playback error: {e}")
            
            # Delay between repetitions
            if repetition < count - 1 and not self.stop_playback:
                time.sleep(delay)
        
        self.playing = False
        if self.on_status_change:
            self.on_status_change("idle", "Playback finished" if not self.stop_playback else "Playback stopped")

    def _parse_button(self, button_str):
        """Parse button string to pynput mouse button"""
        button_map = {
            "Button.left": pynput_mouse.Button.left,
            "Button.right": pynput_mouse.Button.right,
            "Button.middle": pynput_mouse.Button.middle,
        }
        return button_map.get(button_str, pynput_mouse.Button.left)

    def _press_key(self, controller, key_str):
        """Press a key from string representation"""
        try:
            if len(key_str) == 1:
                controller.press(key_str)
            else:
                # Special keys
                key_map = {
                    "Key.enter": pynput_keyboard.Key.enter,
                    "Key.tab": pynput_keyboard.Key.tab,
                    "Key.space": pynput_keyboard.Key.space,
                    "Key.backspace": pynput_keyboard.Key.backspace,
                    "Key.delete": pynput_keyboard.Key.delete,
                    "Key.escape": pynput_keyboard.Key.esc,
                    "Key.shift": pynput_keyboard.Key.shift,
                    "Key.ctrl": pynput_keyboard.Key.ctrl,
                    "Key.alt": pynput_keyboard.Key.alt,
                    "Key.cmd": pynput_keyboard.Key.cmd,
                    "Key.up": pynput_keyboard.Key.up,
                    "Key.down": pynput_keyboard.Key.down,
                    "Key.left": pynput_keyboard.Key.left,
                    "Key.right": pynput_keyboard.Key.right,
                    "Key.f1": pynput_keyboard.Key.f1,
                    "Key.f2": pynput_keyboard.Key.f2,
                    "Key.f3": pynput_keyboard.Key.f3,
                    "Key.f4": pynput_keyboard.Key.f4,
                    "Key.f5": pynput_keyboard.Key.f5,
                    "Key.f6": pynput_keyboard.Key.f6,
                    "Key.f7": pynput_keyboard.Key.f7,
                    "Key.f8": pynput_keyboard.Key.f8,
                    "Key.f9": pynput_keyboard.Key.f9,
                    "Key.f10": pynput_keyboard.Key.f10,
                    "Key.f11": pynput_keyboard.Key.f11,
                    "Key.f12": pynput_keyboard.Key.f12,
                }
                key = key_map.get(key_str, key_str)
                keyboard_ctrl.press(key)
        except Exception as e:
            print(f"Key press error: {e}")

    def _release_key(self, controller, key_str):
        try:
            if len(key_str) == 1:
                controller.release(key_str)
            else:
                key_map = {
                    "Key.enter": pynput_keyboard.Key.enter,
                    "Key.tab": pynput_keyboard.Key.tab,
                    "Key.space": pynput_keyboard.Key.space,
                    "Key.backspace": pynput_keyboard.Key.backspace,
                    "Key.delete": pynput_keyboard.Key.delete,
                    "Key.escape": pynput_keyboard.Key.esc,
                    "Key.shift": pynput_keyboard.Key.shift,
                    "Key.ctrl": pynput_keyboard.Key.ctrl,
                    "Key.alt": pynput_keyboard.Key.alt,
                    "Key.cmd": pynput_keyboard.Key.cmd,
                    "Key.up": pynput_keyboard.Key.up,
                    "Key.down": pynput_keyboard.Key.down,
                    "Key.left": pynput_keyboard.Key.left,
                    "Key.right": pynput_keyboard.Key.right,
                    "Key.f1": pynput_keyboard.Key.f1,
                    "Key.f2": pynput_keyboard.Key.f2,
                    "Key.f3": pynput_keyboard.Key.f3,
                    "Key.f4": pynput_keyboard.Key.f4,
                    "Key.f5": pynput_keyboard.Key.f5,
                    "Key.f6": pynput_keyboard.Key.f6,
                    "Key.f7": pynput_keyboard.Key.f7,
                    "Key.f8": pynput_keyboard.Key.f8,
                    "Key.f9": pynput_keyboard.Key.f9,
                    "Key.f10": pynput_keyboard.Key.f10,
                    "Key.f11": pynput_keyboard.Key.f11,
                    "Key.f12": pynput_keyboard.Key.f12,
                }
                key = key_map.get(key_str, key_str)
                controller.release(key)
        except Exception as e:
            print(f"Key release error: {e}")


class AutoTyperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Typer by Cirwilius")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        # Set icon
        try:
            self.root.iconbitmap(default="icon.ico")
        except:
            pass

        self.core = AutoTyperCore()
        self.core.on_typing_finished = self.on_typing_finished

        self.ocr_engine = OCREngine()
        self.mouse_counter = MouseClickCounter()
        self.shortcut_manager = TextShortcutManager()
        self.macro_recorder = MacroRecorder()
        self.macro_recorder.on_status_change = self.on_macro_status_change
        
        # Plugin Manager
        self.plugin_manager = PluginManager(self)
        
        # Macro list (recorded macros)
        self.macro_list = []
        
        # Cloud Sync Manager
        self.cloud_sync = CloudSyncManager(self)
        self.cloud_sync.on_sync_status = self.on_sync_status

        self.tray_icon = None
        self.tray_thread = None
        self.minimized_to_tray = False

        # Theme variable
        self.theme_var = tk.StringVar(value="light")
        
        # Cloud Sync variables
        self.cloud_sync_provider_var = tk.StringVar(value="none")
        self.cloud_auto_sync_var = tk.BooleanVar(value=False)
        self.cloud_sync_status_var = tk.StringVar(value="Desactivado")

        self.create_widgets()
        self.setup_hotkeys()
        self.setup_tray()
        self.load_settings()

        # Register as theme observer
        theme_manager.add_observer(self.on_theme_change)
        
        # Apply initial theme
        self.apply_theme()

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_widgets(self):
        # Main notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Tab 1: Auto Typer
        self.tab_typer = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_typer, text="Auto Typer")
        self.create_typer_tab()

        # Tab 2: OCR
        self.tab_ocr = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_ocr, text="OCR / Lector")
        self.create_ocr_tab()

        # Tab 3: Mouse Counter
        self.tab_mouse = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_mouse, text="Contador Clics")
        self.create_mouse_tab()

        # Tab 4: Text Shortcuts
        self.tab_shortcuts = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_shortcuts, text="Atajos Texto")
        self.create_shortcuts_tab()

        # Tab 5: Settings
        self.tab_settings = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_settings, text="Configuración")
        self.create_settings_tab()

        # Tab 6: Macros
        self.tab_macros = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_macros, text="Macros")
        self.create_macro_tab()

        # Tab 7: Plugins
        self.tab_plugins = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_plugins, text="Plugins")
        self.create_plugins_tab()

        # Tab 8: About
        self.tab_about = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_about, text="Acerca de")
        self.create_about_tab()

    def create_typer_tab(self):
        # Top frame - Controls
        control_frame = ttk.LabelFrame(self.tab_typer, text="Controles", padding=10)
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        # Buttons row
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X, pady=5)

        self.btn_start = ttk.Button(btn_frame, text="[▶] Iniciar (F9)", command=self.start_typing, style="Accent.TButton")
        self.btn_start.pack(side=tk.LEFT, padx=5)

        self.btn_pause = ttk.Button(btn_frame, text="[||] Pausar (F10)", command=self.pause_typing, state=tk.DISABLED)
        self.btn_pause.pack(side=tk.LEFT, padx=5)

        self.btn_stop = ttk.Button(btn_frame, text="[■] Detener", command=self.stop_typing, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=5)

        # Status
        self.status_var = tk.StringVar(value="Listo")
        self.status_label = ttk.Label(control_frame, textvariable=self.status_var, font=("Segoe UI", 10, "bold"))
        self.status_label.pack(anchor=tk.W, pady=5)

        # Progress
        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(control_frame, variable=self.progress_var, maximum=100)
        self.progress.pack(fill=tk.X, pady=5)

        # Current entry info
        self.entry_info_var = tk.StringVar(value="")
        ttk.Label(control_frame, textvariable=self.entry_info_var).pack(anchor=tk.W)

        # Middle frame - Text Entries
        entries_frame = ttk.LabelFrame(self.tab_typer, text="Entradas de Texto", padding=10)
        entries_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Toolbar for entries
        toolbar = ttk.Frame(entries_frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))

        ttk.Button(toolbar, text="[+] Añadir", command=self.add_entry_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[E] Editar", command=self.edit_entry).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[X] Eliminar", command=self.delete_entry).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[I] Importar", command=self.import_entries).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[S] Exportar", command=self.export_entries).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[C] Limpiar Todo", command=self.clear_all_entries).pack(side=tk.LEFT, padx=2)

        # Entries listbox with scrollbar
        list_frame = ttk.Frame(entries_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("#", "Texto (preview)", "Delay (s)", "Variación", "Repeticiones")
        self.entries_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)

        for col in columns:
            self.entries_tree.heading(col, text=col)
            if col == "#":
                self.entries_tree.column(col, width=40, anchor=tk.CENTER)
            elif col == "Texto (preview)":
                self.entries_tree.column(col, width=350)
            else:
                self.entries_tree.column(col, width=100, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.entries_tree.yview)
        self.entries_tree.configure(yscrollcommand=scrollbar.set)

        self.entries_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Bind double-click to edit
        self.entries_tree.bind("<Double-1>", lambda e: self.edit_entry())
        self.entries_tree.bind("<Delete>", lambda e: self.delete_entry())

        # Context menu
        self.create_context_menu()

        # Bottom frame - Quick settings
        quick_frame = ttk.LabelFrame(self.tab_typer, text="Configuración Rápida", padding=10)
        quick_frame.pack(fill=tk.X, padx=10, pady=5)

        # Typing method
        ttk.Label(quick_frame, text="Método:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.method_var = tk.StringVar(value="sendkeys")
        ttk.Radiobutton(quick_frame, text="SendKeys (tecla a tecla)", variable=self.method_var, value="sendkeys", command=self.update_method).grid(row=0, column=1, sticky=tk.W)
        ttk.Radiobutton(quick_frame, text="Ctrl+V (pegado)", variable=self.method_var, value="ctrlv", command=self.update_method).grid(row=0, column=2, sticky=tk.W)

        # Global delay
        ttk.Label(quick_frame, text="Delay global (s):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.global_delay_var = tk.DoubleVar(value=0.05)
        ttk.Spinbox(quick_frame, from_=0.001, to=10, increment=0.01, textvariable=self.global_delay_var, width=10, command=self.update_global_delay).grid(row=1, column=1, sticky=tk.W, pady=5)

        # Variation
        ttk.Label(quick_frame, text="Variación aleatoria (s):").grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        self.variation_var = tk.DoubleVar(value=0.02)
        ttk.Spinbox(quick_frame, from_=0, to=5, increment=0.01, textvariable=self.variation_var, width=10, command=self.update_variation).grid(row=1, column=3, sticky=tk.W, pady=5)

        # Entry delay
        ttk.Label(quick_frame, text="Delay entre entradas (s):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.entry_delay_var = tk.DoubleVar(value=1.0)
        ttk.Spinbox(quick_frame, from_=0, to=60, increment=0.1, textvariable=self.entry_delay_var, width=10, command=self.update_entry_delay).grid(row=2, column=1, sticky=tk.W, pady=5)

        # Repeat count
        ttk.Label(quick_frame, text="Repeticiones globales (0=∞):").grid(row=2, column=2, sticky=tk.W, padx=5, pady=5)
        self.repeat_var = tk.IntVar(value=1)
        ttk.Spinbox(quick_frame, from_=0, to=9999, increment=1, textvariable=self.repeat_var, width=10, command=self.update_repeat).grid(row=2, column=3, sticky=tk.W, pady=5)

    def create_ocr_tab(self):
        # Status frame
        status_frame = ttk.LabelFrame(self.tab_ocr, text="Estado OCR", padding=10)
        status_frame.pack(fill=tk.X, padx=10, pady=5)

        self.ocr_status_var = tk.StringVar()
        self.update_ocr_status()
        ttk.Label(status_frame, textvariable=self.ocr_status_var, font=("Segoe UI", 9)).pack(anchor=tk.W)

        if not self.ocr_engine.is_available():
            ttk.Button(status_frame, text="Instalar Tesseract OCR", command=self.install_tesseract_guide).pack(anchor=tk.W, pady=5)

        # Capture options
        capture_frame = ttk.LabelFrame(self.tab_ocr, text="Captura y Extracción", padding=10)
        capture_frame.pack(fill=tk.X, padx=10, pady=5)

        # Region selection
        region_frame = ttk.Frame(capture_frame)
        region_frame.pack(fill=tk.X, pady=5)

        ttk.Label(region_frame, text="Región (x,y,w,h):").pack(side=tk.LEFT, padx=5)
        self.ocr_region_var = tk.StringVar(value="pantalla completa")
        ttk.Entry(region_frame, textvariable=self.ocr_region_var, width=30).pack(side=tk.LEFT, padx=5)
        ttk.Button(region_frame, text="Seleccionar Región", command=self.select_ocr_region).pack(side=tk.LEFT, padx=5)
        ttk.Button(region_frame, text="Capturar Completa", command=lambda: self.ocr_region_var.set("pantalla completa")).pack(side=tk.LEFT, padx=5)

        # Language
        lang_frame = ttk.Frame(capture_frame)
        lang_frame.pack(fill=tk.X, pady=5)
        ttk.Label(lang_frame, text="Idioma:").pack(side=tk.LEFT, padx=5)
        self.ocr_lang_var = tk.StringVar(value="spa+eng")
        ttk.Combobox(lang_frame, textvariable=self.ocr_lang_var, values=["spa+eng", "eng", "spa", "fra", "deu", "ita", "por", "chi_sim", "jpn", "kor"], width=15, state="readonly").pack(side=tk.LEFT, padx=5)

        # Buttons
        btn_frame = ttk.Frame(capture_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="📸 Capturar y Leer", command=self.capture_and_ocr, style="Accent.TButton").pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📋 Copiar Texto", command=self.copy_ocr_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="💾 Guardar Texto", command=self.save_ocr_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📥 Añadir a Auto-Typer", command=self.add_ocr_to_typer).pack(side=tk.LEFT, padx=5)

        # Result area
        result_frame = ttk.LabelFrame(self.tab_ocr, text="Texto Extraído", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.ocr_text_widget = scrolledtext.ScrolledText(result_frame, wrap=tk.WORD, height=15)
        self.ocr_text_widget.pack(fill=tk.BOTH, expand=True)

        # Last capture preview
        preview_frame = ttk.LabelFrame(self.tab_ocr, text="Vista Previa Captura", padding=10)
        preview_frame.pack(fill=tk.X, padx=10, pady=5)

        self.ocr_preview_label = ttk.Label(preview_frame, text="Sin captura")
        self.ocr_preview_label.pack()

    def create_mouse_tab(self):
        # Status frame
        status_frame = ttk.LabelFrame(self.tab_mouse, text="Estado del Contador", padding=10)
        status_frame.pack(fill=tk.X, padx=10, pady=5)

        # Control buttons
        btn_frame = ttk.Frame(status_frame)
        btn_frame.pack(fill=tk.X, pady=5)

        self.mouse_btn_start = ttk.Button(btn_frame, text="[▶] Iniciar (F11)", command=self.toggle_mouse_counter, style="Accent.TButton")
        self.mouse_btn_start.pack(side=tk.LEFT, padx=5)

        ttk.Button(btn_frame, text="[↻] Reiniciar", command=self.reset_mouse_counter).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📋 Copiar Stats", command=self.copy_mouse_stats).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="💾 Exportar JSON", command=lambda: self.export_mouse_stats("json")).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="💾 Exportar CSV", command=lambda: self.export_mouse_stats("csv")).pack(side=tk.LEFT, padx=5)

        # Stats display
        stats_frame = ttk.LabelFrame(self.tab_mouse, text="Estadísticas en Tiempo Real", padding=10)
        stats_frame.pack(fill=tk.X, padx=10, pady=5)

        self.mouse_stats_vars = {
            "total": tk.StringVar(value="Total: 0"),
            "left": tk.StringVar(value="Izquierdo: 0"),
            "right": tk.StringVar(value="Derecho: 0"),
            "middle": tk.StringVar(value="Central: 0"),
            "cpm": tk.StringVar(value="CPM: 0.0"),
            "elapsed": tk.StringVar(value="Tiempo: 00:00:00")
        }

        for i, (key, var) in enumerate(self.mouse_stats_vars.items()):
            row = i // 3
            col = i % 3
            ttk.Label(stats_frame, textvariable=var, font=("Segoe UI", 11, "bold")).grid(row=row, column=col, padx=15, pady=5, sticky=tk.W)

        # Session history
        history_frame = ttk.LabelFrame(self.tab_mouse, text="Historial de Sesiones", padding=10)
        history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("Fecha", "Duración", "Total", "Izq", "Der", "Cent", "CPM")
        self.mouse_history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.mouse_history_tree.heading(col, text=col)
            self.mouse_history_tree.column(col, width=100, anchor=tk.CENTER)
        self.mouse_history_tree.pack(fill=tk.BOTH, expand=True)

        self.mouse_sessions = []

        # Update timer
        self.update_mouse_stats_timer()

    def create_shortcuts_tab(self):
        # Toolbar
        toolbar = ttk.Frame(self.tab_shortcuts)
        toolbar.pack(fill=tk.X, padx=10, pady=5)

        self.shortcuts_btn_toggle = ttk.Button(toolbar, text="[▶] Activar (F12)", command=self.toggle_shortcuts, style="Accent.TButton")
        self.shortcuts_btn_toggle.pack(side=tk.LEFT, padx=5)

        ttk.Button(toolbar, text="[+] Añadir", command=self.add_shortcut_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[E] Editar", command=self.edit_shortcut).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[X] Eliminar", command=self.delete_shortcut).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[I] Importar", command=self.import_shortcuts).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[S] Exportar", command=self.export_shortcuts).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[C] Limpiar", command=self.clear_shortcuts).pack(side=tk.LEFT, padx=2)

        # Shortcuts list
        list_frame = ttk.LabelFrame(self.tab_shortcuts, text="Atajos de Texto Configurados", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("#", "Atajo", "Expansión", "Descripción", "Opciones")
        self.shortcuts_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=12)
        for col in columns:
            self.shortcuts_tree.heading(col, text=col)
            if col == "#":
                self.shortcuts_tree.column(col, width=40, anchor=tk.CENTER)
            elif col == "Atajo":
                self.shortcuts_tree.column(col, width=120, anchor=tk.CENTER)
            elif col == "Expansión":
                self.shortcuts_tree.column(col, width=250)
            elif col == "Descripción":
                self.shortcuts_tree.column(col, width=200)
            else:
                self.shortcuts_tree.column(col, width=120, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.shortcuts_tree.yview)
        self.shortcuts_tree.configure(yscrollcommand=scrollbar.set)
        self.shortcuts_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.shortcuts_tree.bind("<Double-1>", lambda e: self.edit_shortcut())
        self.shortcuts_tree.bind("<Delete>", lambda e: self.delete_shortcut())

        # Context menu for shortcuts
        self.create_shortcuts_context_menu()

        # Variables reference
        ref_frame = ttk.LabelFrame(self.tab_shortcuts, text="Variables Disponibles en Expansiones", padding=10)
        ref_frame.pack(fill=tk.X, padx=10, pady=5)

        vars_text = "{date} = Fecha actual (YYYY-MM-DD)  |  {time} = Hora actual (HH:MM:SS)  |  {datetime} = Fecha y hora  |  {clipboard} = Contenido del portapapeles"
        ttk.Label(ref_frame, text=vars_text, font=("Consolas", 8), wraplength=800).pack(anchor=tk.W)

        self.refresh_shortcuts_list()

    def create_plugins_tab(self):
        """Create the Plugins tab with plugin management UI."""
        # Toolbar
        toolbar = ttk.Frame(self.tab_plugins)
        toolbar.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(toolbar, text="[Actualizar]", command=self.refresh_plugins_list).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Abrir Carpeta]", command=self.open_plugins_folder).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Crear Ejemplo]", command=self.create_example_plugin).pack(side=tk.LEFT, padx=2)
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=5, fill=tk.Y)
        ttk.Button(toolbar, text="[Activar]", command=self.enable_selected_plugin).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Desactivar]", command=self.disable_selected_plugin).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[Descargar]", command=self.unload_selected_plugin).pack(side=tk.LEFT, padx=2)

        # Info label
        self.plugins_info_var = tk.StringVar(value="Plugins cargados: 0")
        ttk.Label(self.tab_plugins, textvariable=self.plugins_info_var, font=("Segoe UI", 9, "italic")).pack(anchor=tk.W, padx=10, pady=2)

        # Plugin list
        list_frame = ttk.LabelFrame(self.tab_plugins, text="Plugins Disponibles", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("#", "Nombre", "Versión", "Autor", "Estado", "Descripción")
        self.plugins_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=12)
        for col in columns:
            self.plugins_tree.heading(col, text=col)
            if col == "#":
                self.plugins_tree.column(col, width=40, anchor=tk.CENTER)
            elif col == "Nombre":
                self.plugins_tree.column(col, width=150)
            elif col == "Versión":
                self.plugins_tree.column(col, width=80, anchor=tk.CENTER)
            elif col == "Autor":
                self.plugins_tree.column(col, width=120)
            elif col == "Estado":
                self.plugins_tree.column(col, width=90, anchor=tk.CENTER)
            elif col == "Descripción":
                self.plugins_tree.column(col, width=250)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.plugins_tree.yview)
        self.plugins_tree.configure(yscrollcommand=scrollbar.set)
        self.plugins_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.plugins_tree.bind("<Double-1>", lambda e: self.enable_selected_plugin())
        self.plugins_tree.bind("<Delete>", lambda e: self.unload_selected_plugin())

        # Initial refresh
        self.refresh_plugins_list()

    def refresh_plugins_list(self):
        """Refresh the plugins list from discovery."""
        if not hasattr(self, 'plugins_tree'):
            return
        for item in self.plugins_tree.get_children():
            self.plugins_tree.delete(item)

        discovered = self.plugin_manager.discover_plugins()
        loaded_names = {p.name for p in self.plugin_manager.plugins}

        for i, plugin in enumerate(discovered):
            status = "Cargado" if plugin.get("name", "") in loaded_names else "Disponible"
            self.plugins_tree.insert("", tk.END, values=(
                i + 1,
                plugin.get("name", "?"),
                plugin.get("version", "?"),
                plugin.get("author", "?"),
                status,
                plugin.get("description", "")
            ))

        self.plugins_info_var.set(f"Plugins descubiertos: {len(discovered)} | Cargados: {len(self.plugin_manager.plugins)}")

    def open_plugins_folder(self):
        """Open the plugins directory in file explorer."""
        self.plugin_manager.ensure_plugin_dir()
        try:
            if sys.platform == "win32":
                os.startfile(str(self.plugin_manager.plugin_dir))
            elif sys.platform == "darwin":
                os.system(f'open "{self.plugin_manager.plugin_dir}"')
            else:
                os.system(f'xdg-open "{self.plugin_manager.plugin_dir}"')
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la carpeta: {e}")

    def create_example_plugin(self):
        """Create an example plugin to demonstrate the plugin API."""
        self.plugin_manager.ensure_plugin_dir()
        example_dir = self.plugin_manager.plugin_dir / "example_plugin"
        example_dir.mkdir(parents=True, exist_ok=True)

        # plugin.json
        meta = {
            "name": "Example Plugin",
            "version": "1.0.0",
            "author": "Cirwilius",
            "description": "Plugin de ejemplo que demuestra la API de plugins"
        }
        with open(example_dir / "plugin.json", 'w', encoding='utf-8') as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)

        # plugin.py
        plugin_code = '''#!/usr/bin/env python3
"""Example Plugin - Demuestra la API de plugins de Auto Typer by Cirwilius"""

# Importar la clase base Plugin desde la app principal
# En una app congelada, Plugin está disponible en __main__
try:
    from __main__ import Plugin
except ImportError:
    # Fallback: definir clase mínima si no se puede importar
    class Plugin:
        name = "Example Plugin"
        version = "1.0.0"
        description = "Plugin de ejemplo"
        author = "Cirwilius"
        enabled = True
        def __init__(self, app=None):
            self.app = app
            self.is_active = False
        def initialize(self):
            self.is_active = True
        def shutdown(self):
            self.is_active = False


class ExamplePlugin(Plugin):
    """Plugin de ejemplo que cuenta caracteres escritos."""

    def __init__(self, app=None):
        super().__init__(app)
        self.name = "Example Plugin"
        self.version = "1.0.0"
        self.description = "Plugin de ejemplo: registra eventos de typing"
        self.author = "Cirwilius"
        self.char_count = 0

    def initialize(self):
        super().initialize()
        print(f"[ExamplePlugin] Inicializado - app: {self.app}")

    def shutdown(self):
        super().shutdown()
        print("[ExamplePlugin] Desactivado")

    def on_typing_start(self, entry):
        print(f"[ExamplePlugin] Typing iniciado: {entry.get('text', '')[:30]}...")

    def on_typing_finish(self):
        self.char_count += 1
        print(f"[ExamplePlugin] Typing finalizado (total: {self.char_count})")

    def on_hotkey(self, hotkey_name):
        print(f"[ExamplePlugin] Hotkey presionado: {hotkey_name}")

    def get_settings_widget(self, parent):
        """Retorna un widget de configuración para este plugin."""
        frame = ttk.LabelFrame(parent, text=" Ejemplo Plugin ", padding=10)
        
        ttk.Label(frame, text="Contador de sesiones:").pack(side=tk.LEFT)
        ttk.Label(frame, text=str(self.char_count)).pack(side=tk.LEFT, padx=5)
        
        return frame
'''
        with open(example_dir / "plugin.py", 'w', encoding='utf-8') as f:
            f.write(plugin_code)

        messagebox.showinfo("Plugin Creado", 
            f"Plugin de ejemplo creado en:\n{example_dir}\n\n"
            "Presiona [Actualizar] para verlo y [Activar] para cargarlo.")
        self.refresh_plugins_list()

    def enable_selected_plugin(self):
        """Load/enable the selected plugin."""
        selection = self.plugins_tree.selection()
        if not selection:
            messagebox.showwarning("Advertencia", "Selecciona un plugin primero")
            return
        item = selection[0]
        values = self.plugins_tree.item(item, "values")
        plugin_name = values[1]

        # Find the plugin in discovered list
        discovered = {p.get("name", ""): p for p in self.plugin_manager.discover_plugins()}
        if plugin_name not in discovered:
            messagebox.showerror("Error", "Plugin no encontrado")
            return

        plugin_path = discovered[plugin_name].get("path", "")
        plugin_instance, error = self.plugin_manager.load_plugin(plugin_path)

        if error:
            messagebox.showerror("Error al Cargar", f"No se pudo cargar el plugin:\n{error}")
            return

        if plugin_instance:
            messagebox.showinfo("Plugin Cargado", f"'{plugin_name}' cargado correctamente")
            self.refresh_plugins_list()

    def disable_selected_plugin(self):
        """Disable/unload the selected plugin."""
        selection = self.plugins_tree.selection()
        if not selection:
            messagebox.showwarning("Advertencia", "Selecciona un plugin primero")
            return
        item = selection[0]
        values = self.plugins_tree.item(item, "values")
        plugin_name = values[1]

        for plugin in self.plugin_manager.plugins[:]:
            if plugin.name == plugin_name:
                self.plugin_manager.unload_plugin(plugin)
                messagebox.showinfo("Plugin Desactivado", f"'{plugin_name}' desactivado")
                self.refresh_plugins_list()
                return

        messagebox.showinfo("Info", f"'{plugin_name}' no estaba cargado")

    def unload_selected_plugin(self):
        """Alias for disable_selected_plugin (for tree Delete binding)."""
        self.disable_selected_plugin()

    def create_settings_tab(self):
        # Hotkeys
        hotkey_frame = ttk.LabelFrame(self.tab_settings, text="Teclas de Acceso Rápido", padding=10)
        hotkey_frame.pack(fill=tk.X, padx=10, pady=10)

        hotkeys = [
            ("Iniciar/Detener Auto-Typer:", "f9", "typer_start"),
            ("Pausar/Reanudar Auto-Typer:", "f10", "typer_pause"),
            ("Iniciar/Detener Contador Clics:", "f11", "mouse_start"),
            ("Activar/Desactivar Atajos Texto:", "f12", "shortcuts_toggle"),
            ("Iniciar/Detener Grabación Macro:", "f7", "macro_record"),
            ("Reproducir/Detener Macro:", "f8", "macro_play")
        ]

        self.hotkey_vars = {}
        for i, (label, default, key) in enumerate(hotkeys):
            ttk.Label(hotkey_frame, text=label).grid(row=i, column=0, sticky=tk.W, padx=5, pady=5)
            var = tk.StringVar(value=default)
            self.hotkey_vars[key] = var
            ttk.Entry(hotkey_frame, textvariable=var, width=15).grid(row=i, column=1, sticky=tk.W, padx=5, pady=5)
            ttk.Button(hotkey_frame, text="Cambiar", command=lambda k=key: self.change_hotkey(k)).grid(row=i, column=2, padx=5, pady=5)

        # Startup options
        startup_frame = ttk.LabelFrame(self.tab_settings, text="Opciones de Inicio", padding=10)
        startup_frame.pack(fill=tk.X, padx=10, pady=10)

        self.minimize_tray_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(startup_frame, text="Minimizar a bandeja del sistema al cerrar", variable=self.minimize_tray_var).pack(anchor=tk.W, pady=2)

        self.start_minimized_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(startup_frame, text="Iniciar minimizado en bandeja", variable=self.start_minimized_var).pack(anchor=tk.W, pady=2)

        self.auto_start_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(startup_frame, text="Iniciar auto-typing automáticamente al abrir", variable=self.auto_start_var).pack(anchor=tk.W, pady=2)

        self.auto_start_mouse_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(startup_frame, text="Iniciar contador de clics automáticamente", variable=self.auto_start_mouse_var).pack(anchor=tk.W, pady=2)

        self.auto_start_shortcuts_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(startup_frame, text="Activar atajos de texto automáticamente", variable=self.auto_start_shortcuts_var).pack(anchor=tk.W, pady=2)

        # OCR Settings
        ocr_frame = ttk.LabelFrame(self.tab_settings, text="Configuración OCR", padding=10)
        ocr_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(ocr_frame, text="Ruta Tesseract (opcional):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.tesseract_path_var = tk.StringVar(value=self.ocr_engine.tesseract_path or "")
        ttk.Entry(ocr_frame, textvariable=self.tesseract_path_var, width=50).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Button(ocr_frame, text="Buscar", command=self.browse_tesseract_path).grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(ocr_frame, text="Idioma por defecto:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.default_ocr_lang_var = tk.StringVar(value="spa+eng")
        ttk.Combobox(ocr_frame, textvariable=self.default_ocr_lang_var, values=["spa+eng", "eng", "spa", "fra", "deu", "ita", "por", "chi_sim", "jpn", "kor"], width=15, state="readonly").grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        # Advanced
        advanced_frame = ttk.LabelFrame(self.tab_settings, text="Avanzado", padding=10)
        advanced_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(advanced_frame, text="Tiempo de espera antes de iniciar (s):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.startup_delay_var = tk.DoubleVar(value=3.0)
        ttk.Spinbox(advanced_frame, from_=0, to=60, increment=0.5, textvariable=self.startup_delay_var, width=10).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(advanced_frame, text="Idioma del teclado:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.keyboard_lang_var = tk.StringVar(value="auto")
        ttk.Combobox(advanced_frame, textvariable=self.keyboard_lang_var, values=["auto", "es-ES", "en-US", "en-GB"], width=15, state="readonly").grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        # Theme
        ttk.Label(advanced_frame, text="Tema:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.theme_var = tk.StringVar(value="light")
        theme_combo = ttk.Combobox(advanced_frame, textvariable=self.theme_var, values=["light", "dark"], width=15, state="readonly")
        theme_combo.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        theme_combo.bind("<<ComboboxSelected>>", self.on_theme_change)

        # Cloud Sync
        ttk.Label(advanced_frame, text="Sincronización en la Nube:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        self.cloud_sync_provider_var = tk.StringVar(value="none")
        cloud_combo = ttk.Combobox(advanced_frame, textvariable=self.cloud_sync_provider_var, values=["none", "custom", "dropbox", "onedrive", "google_drive"], width=15, state="readonly")
        cloud_combo.grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)
        cloud_combo.bind("<<ComboboxSelected>>", self.on_cloud_provider_change)
        
        ttk.Label(advanced_frame, text="Auto-sync:").grid(row=4, column=0, sticky=tk.W, padx=5, pady=5)
        self.cloud_auto_sync_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(advanced_frame, text="Sincronizar automáticamente cada 5 min", variable=self.cloud_auto_sync_var, command=self.on_cloud_auto_sync_change).grid(row=4, column=1, sticky=tk.W, padx=5, pady=5)
        
        ttk.Label(advanced_frame, text="Estado:").grid(row=5, column=0, sticky=tk.W, padx=5, pady=5)
        self.cloud_sync_status_var = tk.StringVar(value="Desactivado")
        ttk.Label(advanced_frame, textvariable=self.cloud_sync_status_var, font=("Segoe UI", 9, "italic")).grid(row=5, column=1, sticky=tk.W, padx=5, pady=5)
        
        # Cloud Config Button
        ttk.Button(advanced_frame, text="⚙ Configurar Proveedor", command=self.configure_cloud_provider).grid(row=6, column=0, columnspan=2, pady=5)

        # Buttons
        btn_frame = ttk.Frame(self.tab_settings)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(btn_frame, text="[S] Guardar Configuración", command=self.save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[L] Cargar Configuración", command=self.load_settings_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[E] Exportar Perfil Completo", command=self.export_full_profile).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[I] Importar Perfil Completo", command=self.import_full_profile).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[R] Restablecer Predeterminados", command=self.reset_settings).pack(side=tk.LEFT, padx=5)

    def on_theme_change(self, event=None):
        """Handle theme change from combobox or theme manager."""
        theme_name = self.theme_var.get()
        theme_manager.set_theme(theme_name)
        self.apply_theme()

    def apply_theme(self):
        """Apply current theme to all widgets."""
        theme = theme_manager.get_theme()
        style = ttk.Style()
        
        # Configure root window
        self.root.configure(bg=theme["bg"])
        
        # Configure ttk styles
        style.configure(".", 
            background=theme["bg"],
            foreground=theme["fg"],
            selectbackground=theme["select_bg"],
            selectforeground=theme["select_fg"],
        )
        
        style.configure("TFrame", background=theme["frame_bg"])
        style.configure("TLabel", background=theme["label_bg"], foreground=theme["fg"])
        style.configure("TButton", background=theme["button_bg"], foreground=theme["button_fg"])
        style.configure("TCheckbutton", background=theme["frame_bg"], foreground=theme["fg"])
        style.configure("TRadiobutton", background=theme["frame_bg"], foreground=theme["fg"])
        style.configure("TEntry", fieldbackground=theme["entry_bg"], foreground=theme["entry_fg"])
        style.configure("TCombobox", fieldbackground=theme["entry_bg"], foreground=theme["entry_fg"])
        style.configure("TSpinbox", fieldbackground=theme["entry_bg"], foreground=theme["entry_fg"])
        
        style.configure("TNotebook", background=theme["notebook_bg"], tabmargins=[2, 5, 2, 0])
        style.configure("TNotebook.Tab", 
            background=theme["notebook_tab_bg"], 
            foreground=theme["notebook_tab_fg"],
            padding=[10, 5])
        style.map("TNotebook.Tab",
            background=[("selected", theme["notebook_tab_selected_bg"])],
            foreground=[("selected", theme["notebook_tab_selected_fg"])]
        )
        
        style.configure("TProgressbar", 
            background=theme["progress_fg"],
            troughcolor=theme["progress_bg"])
        
        style.configure("Treeview",
            background=theme["tree_bg"],
            foreground=theme["tree_fg"],
            fieldbackground=theme["tree_bg"])
        style.configure("Treeview.Heading",
            background=theme["tree_heading_bg"],
            foreground=theme["tree_heading_fg"])
        style.map("Treeview",
            background=[("selected", theme["select_bg"])],
            foreground=[("selected", theme["select_fg"])])
        
        style.configure("Vertical.TScrollbar", 
            background=theme["scrollbar_bg"],
            troughcolor=theme["bg"])
        style.configure("Horizontal.TScrollbar", 
            background=theme["scrollbar_bg"],
            troughcolor=theme["bg"])
        
        # Update text widgets
        self._update_text_widgets(theme)
        
        # Update menu colors if needed
        self._update_menus(theme)

    # Cloud Sync methods
    def on_cloud_provider_change(self, event=None):
        """Handle cloud provider change from combobox."""
        provider = self.cloud_sync_provider_var.get()
        self.cloud_sync.provider = provider
        if provider != "none" and self.cloud_sync.is_configured():
            self.cloud_sync_status_var.set("Configurado")
        elif provider != "none":
            self.cloud_sync_status_var.set("Requiere configuración")
        else:
            self.cloud_sync_status_var.set("Desactivado")

    def on_cloud_auto_sync_change(self):
        """Handle auto-sync checkbox change."""
        self.cloud_sync.auto_sync = self.cloud_auto_sync_var.get()
        if self.cloud_auto_sync_var.get():
            self.cloud_sync.start_auto_sync()
            self.cloud_sync_status_var.set("Auto-sync activado")
        else:
            self.cloud_sync.stop_auto_sync()
            if self.cloud_sync.enabled:
                self.cloud_sync_status_var.set("Activado (manual)")
            else:
                self.cloud_sync_status_var.set("Desactivado")

    def test_cloud_connection(self):
        """Test the configured cloud provider credentials."""
        provider = self.cloud_sync_provider_var.get()
        if provider == "none":
            messagebox.showinfo("Sincronización", "Selecciona un proveedor primero.")
            return
        self.cloud_sync.provider = provider
        ok, message = self.cloud_sync.test_connection()
        if ok:
            messagebox.showinfo("Conexión correcta", message)
        else:
            messagebox.showerror("Error de conexión", message)

    def configure_cloud_provider(self):
        """Open configuration dialog for the selected cloud provider."""
        provider = self.cloud_sync_provider_var.get()
        if provider == "none":
            messagebox.showinfo("Información", "Seleccione un proveedor de nube primero")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Configurar {provider.replace('_', ' ').title()}")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (500 // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (400 // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Provider-specific configuration
        if provider == "google_drive":
            self._create_google_drive_config(dialog)
        elif provider == "onedrive":
            self._create_onedrive_config(dialog)
        elif provider == "dropbox":
            self._create_dropbox_config(dialog)
        elif provider == "custom":
            self._create_custom_config(dialog)
        
        ttk.Label(dialog, text="Aviso: el perfil sincronizado puede incluir textos guardados, atajos y ajustes.\n"
                  "Solo se envia a tu propio proveedor o servidor.",
                  font=("Segoe UI", 8), foreground="#a06000", justify="center").pack(pady=(5, 0))
        ttk.Button(dialog, text="[T] Probar conexión", command=self.test_cloud_connection).pack(pady=(5, 0))
        ttk.Button(dialog, text="Cerrar", command=dialog.destroy).pack(pady=10)

    def _create_google_drive_config(self, dialog):
        """Create Google Drive configuration UI"""
        ttk.Label(dialog, text="Configuración de Google Drive", font=("Segoe UI", 12, "bold")).pack(pady=10)
        ttk.Label(dialog, text="Requiere un cliente OAuth de Google Cloud (tipo 'App de escritorio')\ncon la Google Drive API habilitada.",
                  font=("Segoe UI", 8), foreground="gray", justify="center").pack()

        ttk.Label(dialog, text="Client ID:").pack(anchor=tk.W, padx=10, pady=(15, 0))
        client_id_var = tk.StringVar(value=self.cloud_sync.provider_config["google_drive"].get("client_id", ""))
        ttk.Entry(dialog, textvariable=client_id_var, width=60).pack(padx=10, pady=2, fill=tk.X)

        ttk.Label(dialog, text="Client Secret:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        secret_var = tk.StringVar(value=self.cloud_sync.provider_config["google_drive"].get("client_secret", ""))
        ttk.Entry(dialog, textvariable=secret_var, width=60, show="*").pack(padx=10, pady=2, fill=tk.X)

        ttk.Label(dialog, text="Refresh Token:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        refresh_var = tk.StringVar(value=self.cloud_sync.provider_config["google_drive"].get("refresh_token", ""))
        ttk.Entry(dialog, textvariable=refresh_var, width=60, show="*").pack(padx=10, pady=2, fill=tk.X)

        ttk.Label(dialog, text="ID de carpeta de Drive (opcional):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        folder_var = tk.StringVar(value=self.cloud_sync.provider_config["google_drive"].get("folder_id", ""))
        ttk.Entry(dialog, textvariable=folder_var, width=60).pack(padx=10, pady=2, fill=tk.X)

        def save():
            cfg = self.cloud_sync.provider_config["google_drive"]
            cfg["client_id"] = client_id_var.get().strip()
            cfg["client_secret"] = secret_var.get().strip()
            cfg["refresh_token"] = refresh_var.get().strip()
            cfg["folder_id"] = folder_var.get().strip()
            messagebox.showinfo("Guardado", "Configuración de Google Drive guardada")

        ttk.Button(dialog, text="Guardar", command=save).pack(pady=15)

    def _create_onedrive_config(self, dialog):
        """Create OneDrive configuration UI"""
        ttk.Label(dialog, text="Configuración de OneDrive", font=("Segoe UI", 12, "bold")).pack(pady=10)
        ttk.Label(dialog, text="Requiere un registro de aplicación en Microsoft Entra (Azure AD)\ncon permiso delegado Files.ReadWrite.",
                  font=("Segoe UI", 8), foreground="gray", justify="center").pack()

        ttk.Label(dialog, text="Client ID (Application ID):").pack(anchor=tk.W, padx=10, pady=(15, 0))
        client_id_var = tk.StringVar(value=self.cloud_sync.provider_config["onedrive"].get("client_id", ""))
        ttk.Entry(dialog, textvariable=client_id_var, width=60).pack(padx=10, pady=2, fill=tk.X)

        ttk.Label(dialog, text="Client Secret (opcional para clientes públicos):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        secret_var = tk.StringVar(value=self.cloud_sync.provider_config["onedrive"].get("client_secret", ""))
        ttk.Entry(dialog, textvariable=secret_var, width=60, show="*").pack(padx=10, pady=2, fill=tk.X)

        ttk.Label(dialog, text="Refresh Token:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        refresh_var = tk.StringVar(value=self.cloud_sync.provider_config["onedrive"].get("refresh_token", ""))
        ttk.Entry(dialog, textvariable=refresh_var, width=60, show="*").pack(padx=10, pady=2, fill=tk.X)

        ttk.Label(dialog, text="Ruta de carpeta en OneDrive:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        folder_var = tk.StringVar(value=self.cloud_sync.provider_config["onedrive"].get("folder_path", "/Apps/AutoTyperByCirwilius"))
        ttk.Entry(dialog, textvariable=folder_var, width=60).pack(padx=10, pady=2, fill=tk.X)

        def save():
            cfg = self.cloud_sync.provider_config["onedrive"]
            cfg["client_id"] = client_id_var.get().strip()
            cfg["client_secret"] = secret_var.get().strip()
            cfg["refresh_token"] = refresh_var.get().strip()
            cfg["folder_path"] = folder_var.get().strip() or "/Apps/AutoTyperByCirwilius"
            messagebox.showinfo("Guardado", "Configuración de OneDrive guardada")

        ttk.Button(dialog, text="Guardar", command=save).pack(pady=15)

    def _create_dropbox_config(self, dialog):
        """Create Dropbox configuration UI"""
        ttk.Label(dialog, text="Configuración de Dropbox", font=("Segoe UI", 12, "bold")).pack(pady=10)
        ttk.Label(dialog, text="Crea una app en dropbox.com/developers con permisos\nfiles.content.write y files.content.read y genera un access token.",
                  font=("Segoe UI", 8), foreground="gray", justify="center").pack()

        ttk.Label(dialog, text="Token de acceso:").pack(anchor=tk.W, padx=10, pady=(15, 0))
        token_var = tk.StringVar(value=self.cloud_sync.provider_config["dropbox"].get("access_token", ""))
        ttk.Entry(dialog, textvariable=token_var, width=60, show="*").pack(padx=10, pady=2, fill=tk.X)

        ttk.Label(dialog, text="Ruta de carpeta:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        folder_var = tk.StringVar(value=self.cloud_sync.provider_config["dropbox"].get("folder_path", "/AutoTyperByCirwilius"))
        ttk.Entry(dialog, textvariable=folder_var, width=60).pack(padx=10, pady=2, fill=tk.X)

        def save():
            cfg = self.cloud_sync.provider_config["dropbox"]
            cfg["access_token"] = token_var.get().strip()
            cfg["folder_path"] = folder_var.get().strip() or "/AutoTyperByCirwilius"
            messagebox.showinfo("Guardado", "Configuración de Dropbox guardada")

        ttk.Button(dialog, text="Guardar", command=save).pack(pady=15)

    def _create_custom_config(self, dialog):
        """Create custom HTTP endpoint configuration UI"""
        ttk.Label(dialog, text="Configuración de Endpoint Personalizado", font=("Segoe UI", 12, "bold")).pack(pady=10)
        
        ttk.Label(dialog, text="URL del endpoint:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        url_var = tk.StringVar(value=self.cloud_sync.provider_config["custom"].get("url", ""))
        ttk.Entry(dialog, textvariable=url_var, width=60).pack(padx=10, pady=5, fill=tk.X)
        
        ttk.Label(dialog, text="API Key (opcional):").pack(anchor=tk.W, padx=10, pady=(20, 0))
        api_key_var = tk.StringVar(value=self.cloud_sync.provider_config["custom"].get("api_key", ""))
        ttk.Entry(dialog, textvariable=api_key_var, width=60, show="*").pack(padx=10, pady=5, fill=tk.X)
        
        ttk.Label(dialog, text="Headers adicionales (JSON, opcional):").pack(anchor=tk.W, padx=10, pady=(20, 0))
        headers_text = tk.Text(dialog, width=60, height=5)
        headers_text.pack(padx=10, pady=5)
        headers_text.insert(tk.END, json.dumps(self.cloud_sync.provider_config["custom"].get("headers", {}), indent=2))
        
        def save():
            self.cloud_sync.provider_config["custom"]["url"] = url_var.get()
            self.cloud_sync.provider_config["custom"]["api_key"] = api_key_var.get()
            try:
                headers = json.loads(headers_text.get("1.0", tk.END).strip())
                self.cloud_sync.provider_config["custom"]["headers"] = headers
            except:
                pass
            messagebox.showinfo("Guardado", "Configuración personalizada guardada")
        
        ttk.Button(dialog, text="Guardar", command=save).pack(pady=20)

    def on_sync_status(self, status, message):
        """Callback for sync status updates."""
        self.root.after(0, lambda: self.cloud_sync_status_var.set(message))
        if "error" in status or "failed" in message.lower():
            self.root.after(0, lambda: messagebox.showerror("Error de Sincronización", message))
        elif "success" in status or "completed" in message.lower():
            self.root.after(0, lambda: self.cloud_sync_status_var.set("Sincronizado correctamente"))

    def sync_now(self):
        """Manually trigger a sync operation."""
        if not self.cloud_sync.enabled:
            messagebox.showwarning("Advertencia", "La sincronización en la nube está desactivada")
            return
        if not self.cloud_sync.is_configured():
            messagebox.showwarning("Advertencia", "Configure un proveedor de nube primero")
            return
        
        def do_sync():
            self.cloud_sync_status_var.set("Sincronizando...")
            success = self.cloud_sync.perform_sync()
            if success:
                self.cloud_sync_status_var.set("Sincronización completada")
            else:
                self.cloud_sync_status_var.set("Sin cambios o error")
        
        threading.Thread(target=do_sync, daemon=True).start()

    def _update_text_widgets(self, theme):
        """Update all scrolledtext widgets with theme colors."""
        def update_widget(widget):
            if isinstance(widget, (scrolledtext.ScrolledText, tk.Text)):
                try:
                    widget.configure(
                        bg=theme["text_bg"],
                        fg=theme["text_fg"],
                        insertbackground=theme["fg"],  # cursor color
                        selectbackground=theme["select_bg"],
                        selectforeground=theme["select_fg"]
                    )
                except Exception:
                    pass
            try:
                for child in widget.winfo_children():
                    update_widget(child)
            except Exception:
                pass

        update_widget(self.root)

    def _update_menus(self, theme):
        """Update menu colors."""
        def update_menu(menu):
            try:
                menu.configure(
                    bg=theme["menu_bg"],
                    fg=theme["menu_fg"],
                    activebackground=theme["select_bg"],
                    activeforeground=theme["select_fg"]
                )
                for i in range(menu.index("end") + 1):
                    try:
                        submenu = menu.nametowidget(menu.entrycget(i, "menu"))
                        if isinstance(submenu, tk.Menu):
                            update_menu(submenu)
                    except Exception:
                        pass
            except Exception:
                pass

        try:
            if hasattr(self.root, "menu") and self.root.menu:
                update_menu(self.root.menu)
        except Exception:
            pass

    def create_about_tab(self):
        """Build the About tab."""
        about_text = """
        Auto Typer by Cirwilius
        ========================

        Version: 1.0.0
        Developed with Python + Tkinter

        FREE & UNLIMITED - No restrictions

        Features:
        - Auto-typing with multiple methods (SendKeys, Ctrl+V)
        - Integrated OCR / Screen Reader (Tesseract)
        - Mouse click counter with statistics
        - Text Shortcut expander (Text Expander)
        - Macro recording and playback (keyboard + mouse)
        - Cloud sync (Google Drive, OneDrive, Dropbox, Custom)
        - Extensible plugin system
        - Global hotkey support
        - Configurable delay with random variation
        - Multiple text entries with per-entry settings
        - Entry and global cycle repetition (0 = infinite)
        - Minimize to system tray
        - Save/load complete profiles (JSON)
        - Modern, friendly interface
        - Open source and portable

        Default hotkeys:
        - F7  - Start/Stop macro recording
        - F8  - Play/Stop macro
        - F9  - Start/Stop Auto-Typer
        - F10 - Pause/Resume Auto-Typer
        - F11 - Start/Stop Click Counter
        - F12 - Enable/Disable Text Shortcuts

        Typing methods:
        - SendKeys: Simulates real keystrokes (more natural)
        - Ctrl+V:   Copy to clipboard and paste (faster for long texts)

        Libraries used:
        - tkinter       - GUI
        - pynput        - Keyboard/mouse control
        - keyboard      - Global hotkeys
        - pyperclip     - Clipboard
        - pystray       - System tray
        - PIL/Pillow    - Tray icon / OCR
        - pytesseract   - OCR (Tesseract wrapper)
        - opencv-python - Image processing
        - mss           - Fast screen capture
        - requests      - HTTP (cloud sync)

        (c) 2024 - Auto Typer by Cirwilius
        """

        text_widget = scrolledtext.ScrolledText(self.tab_about, wrap=tk.WORD, padx=10, pady=10)
        text_widget.pack(fill=tk.BOTH, expand=True)
        text_widget.insert(tk.END, about_text)
        text_widget.config(state=tk.DISABLED)

    def create_context_menu(self):
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="[E] Editar", command=self.edit_entry)
        self.context_menu.add_command(label="[X] Eliminar", command=self.delete_entry)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="[^] Subir", command=lambda: self.move_entry(-1))
        self.context_menu.add_command(label="[v] Bajar", command=lambda: self.move_entry(1))
        self.context_menu.add_separator()
        self.context_menu.add_command(label="[C] Copiar texto", command=self.copy_entry_text)
        self.context_menu.add_command(label="[D] Duplicar", command=self.duplicate_entry)

        self.entries_tree.bind("<Button-3>", self.show_context_menu)

    def create_shortcuts_context_menu(self):
        self.shortcuts_context_menu = tk.Menu(self.root, tearoff=0)
        self.shortcuts_context_menu.add_command(label="[E] Editar", command=self.edit_shortcut)
        self.shortcuts_context_menu.add_command(label="[X] Eliminar", command=self.delete_shortcut)
        self.shortcuts_context_menu.add_separator()
        self.shortcuts_context_menu.add_command(label="[^] Subir", command=lambda: self.move_shortcut(-1))
        self.shortcuts_context_menu.add_command(label="[v] Bajar", command=lambda: self.move_shortcut(1))
        self.shortcuts_context_menu.add_separator()
        self.shortcuts_context_menu.add_command(label="[C] Copiar", command=self.copy_shortcut)
        self.shortcuts_context_menu.add_command(label="[D] Duplicar", command=self.duplicate_shortcut)
        self.shortcuts_context_menu.add_separator()
        self.shortcuts_context_menu.add_command(label="[T] Probar", command=self.test_shortcut)

        self.shortcuts_tree.bind("<Button-3>", self.show_shortcuts_context_menu)

    def show_context_menu(self, event):
        item = self.entries_tree.identify_row(event.y)
        if item:
            self.entries_tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def show_shortcuts_context_menu(self, event):
        item = self.shortcuts_tree.identify_row(event.y)
        if item:
            self.shortcuts_tree.selection_set(item)
            self.shortcuts_context_menu.post(event.x_root, event.y_root)

    # Entry management
    def add_entry_dialog(self, initial_text="", initial_delay=None, initial_variation=None, initial_repeat=1):
        dialog = tk.Toplevel(self.root)
        dialog.title("Añadir Entrada de Texto")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (500 // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (400 // 2)
        dialog.geometry(f"+{x}+{y}")

        ttk.Label(dialog, text="Texto a escribir:").pack(anchor=tk.W, padx=10, pady=(10, 0))

        text_frame = ttk.Frame(dialog)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        text_widget = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, height=10)
        text_widget.pack(fill=tk.BOTH, expand=True)
        text_widget.insert(tk.END, initial_text)

        opt_frame = ttk.LabelFrame(dialog, text="Opciones", padding=10)
        opt_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(opt_frame, text="Delay (s):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        delay_var = tk.DoubleVar(value=initial_delay if initial_delay is not None else self.global_delay_var.get())
        ttk.Spinbox(opt_frame, from_=0.001, to=10, increment=0.01, textvariable=delay_var, width=10).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(opt_frame, text="Variación (s):").grid(row=0, column=2, sticky=tk.W, padx=5, pady=5)
        variation_var = tk.DoubleVar(value=initial_variation if initial_variation is not None else self.variation_var.get())
        ttk.Spinbox(opt_frame, from_=0, to=5, increment=0.01, textvariable=variation_var, width=10).grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)

        ttk.Label(opt_frame, text="Repeticiones:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        repeat_var = tk.IntVar(value=initial_repeat)
        ttk.Spinbox(opt_frame, from_=1, to=9999, increment=1, textvariable=repeat_var, width=10).grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        def save_entry():
            text = text_widget.get("1.0", tk.END).rstrip('\n')
            if not text:
                messagebox.showwarning("Advertencia", "El texto no puede estar vacío")
                return

            entry = {
                "text": text,
                "delay": delay_var.get(),
                "variation": variation_var.get(),
                "repeat": repeat_var.get()
            }
            self.core.add_entry(**entry)
            self.refresh_entries_list()
            dialog.destroy()

        ttk.Button(btn_frame, text="Guardar", command=save_entry).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)

    def edit_entry(self):
        selection = self.entries_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.entries_tree.index(item)
        entry = self.core.entries[index]

        self.add_entry_dialog(
            initial_text=entry["text"],
            initial_delay=entry["delay"],
            initial_variation=entry["variation"],
            initial_repeat=entry["repeat"]
        )
        self.core.entries.pop(index)
        self.refresh_entries_list()

    def delete_entry(self):
        selection = self.entries_tree.selection()
        if not selection:
            return
        if messagebox.askyesno("Confirmar", "¿Eliminar la(s) entrada(s) seleccionada(s)?"):
            for item in selection:
                index = self.entries_tree.index(item)
                self.core.entries.pop(index)
            self.refresh_entries_list()

    def clear_all_entries(self):
        if self.core.entries and messagebox.askyesno("Confirmar", "¿Eliminar todas las entradas?"):
            self.core.clear_entries()
            self.refresh_entries_list()

    def move_entry(self, direction):
        selection = self.entries_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.entries_tree.index(item)
        new_index = index + direction
        if 0 <= new_index < len(self.core.entries):
            self.core.entries[index], self.core.entries[new_index] = self.core.entries[new_index], self.core.entries[index]
            self.refresh_entries_list()
            children = self.entries_tree.get_children()
            if children:
                self.entries_tree.selection_set(children[new_index])
                self.entries_tree.see(children[new_index])

    def copy_entry_text(self):
        selection = self.entries_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.entries_tree.index(item)
        entry = self.core.entries[index]
        pyperclip.copy(entry["text"])
        self.status_var.set("Texto copiado al portapapeles")

    def duplicate_entry(self):
        selection = self.entries_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.entries_tree.index(item)
        entry = self.core.entries[index].copy()
        self.core.entries.insert(index + 1, entry)
        self.refresh_entries_list()

    def import_entries(self):
        file_path = filedialog.askopenfilename(
            title="Importar entradas",
            filetypes=[("JSON files", "*.json"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            if file_path.endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, list):
                    for entry in data:
                        if isinstance(entry, dict) and "text" in entry:
                            self.core.add_entry(
                                entry["text"],
                                entry.get("delay"),
                                entry.get("variation"),
                                entry.get("repeat", 1)
                            )
                    self.refresh_entries_list()
                    messagebox.showinfo("Éxito", f"Se importaron {len(data)} entradas")
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                for line in lines:
                    line = line.rstrip('\n')
                    if line:
                        self.core.add_entry(line)
                self.refresh_entries_list()
                messagebox.showinfo("Éxito", f"Se importaron {len(lines)} entradas")
        except Exception as e:
            messagebox.showerror("Error", f"Error al importar: {e}")

    def export_entries(self):
        if not self.core.entries:
            messagebox.showwarning("Advertencia", "No hay entradas para exportar")
            return

        file_path = filedialog.asksaveasfilename(
            title="Exportar entradas",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            if file_path.endswith('.json'):
                data = []
                for entry in self.core.entries:
                    data.append({
                        "text": entry["text"],
                        "delay": entry["delay"],
                        "variation": entry["variation"],
                        "repeat": entry["repeat"]
                    })
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
            else:
                with open(file_path, 'w', encoding='utf-8') as f:
                    for entry in self.core.entries:
                        f.write(entry["text"] + '\n')
            messagebox.showinfo("Éxito", "Entradas exportadas correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar: {e}")

    def refresh_entries_list(self):
        for item in self.entries_tree.get_children():
            self.entries_tree.delete(item)

        for i, entry in enumerate(self.core.entries):
            preview = entry["text"][:80].replace('\n', '\\n').replace('\t', '\\t')
            if len(entry["text"]) > 80:
                preview += "..."
            self.entries_tree.insert("", tk.END, values=(
                i + 1,
                preview,
                f"{entry['delay']:.3f}",
                f"{entry['variation']:.3f}",
                entry["repeat"]
            ))

    # OCR methods
    def update_ocr_status(self):
        if self.ocr_engine.is_available():
            self.ocr_status_var.set(f"✅ OCR Disponible - Tesseract: {self.ocr_engine.tesseract_path}")
        else:
            missing = []
            if not TESSERACT_AVAILABLE:
                missing.append("pytesseract")
            if not CV2_AVAILABLE:
                missing.append("opencv-python")
            if not MSS_AVAILABLE:
                missing.append("mss")
            if self.ocr_engine.tesseract_path is None:
                missing.append("tesseract-ocr (ejecutable)")
            self.ocr_status_var.set(f"❌ OCR No Disponible - Faltan: {', '.join(missing)}")

    def install_tesseract_guide(self):
        guide = """Para usar OCR, necesitas instalar:

1. Tesseract OCR (ejecutable):
   - Descarga: https://github.com/UB-Mannheim/tesseract/wiki
   - O usa: winget install UB-Mannheim.TesseractOCR

2. Dependencias Python (ya en requirements.txt):
   pip install pytesseract opencv-python mss

3. Reinicia la aplicación después de instalar Tesseract."""
        messagebox.showinfo("Guía de Instalación OCR", guide)

    def browse_tesseract_path(self):
        path = filedialog.askopenfilename(
            title="Seleccionar tesseract.exe",
            filetypes=[("Ejecutable", "*.exe"), ("Todos", "*.*")]
        )
        if path:
            self.tesseract_path_var.set(path)
            self.ocr_engine.tesseract_path = path
            self.update_ocr_status()

    def select_ocr_region(self):
        messagebox.showinfo("Seleccionar Región", 
            "Función de selección de región:\n\n"
            "1. Cambia a la ventana que quieres capturar\n"
            "2. Presiona Win+Shift+S (herramienta recortes Windows)\n"
            "3. Selecciona la región\n"
            "4. Las coordenadas se copiarán al portapapeles\n\n"
            "Formato: x,y,ancho,alto\n\n"
            "O usa la captura de pantalla completa.")

    def capture_and_ocr(self):
        self.ocr_text_widget.delete("1.0", tk.END)
        self.ocr_text_widget.insert(tk.END, "Capturando y procesando...")

        def do_ocr():
            try:
                lang = self.ocr_lang_var.get() or self.default_ocr_lang_var.get()
                region = None
                if self.ocr_region_var.get() != "pantalla completa":
                    try:
                        coords = list(map(int, self.ocr_region_var.get().split(',')))
                        if len(coords) == 4:
                            region = tuple(coords)
                    except:
                        pass

                text = self.ocr_engine.extract_text_from_region(region, lang)

                # Update UI in main thread
                self.root.after(0, lambda: self._update_ocr_result(text))

            except Exception as e:
                self.root.after(0, lambda: self._update_ocr_result(f"Error: {e}"))

        threading.Thread(target=do_ocr, daemon=True).start()

    def _update_ocr_result(self, text):
        self.ocr_text_widget.delete("1.0", tk.END)
        self.ocr_text_widget.insert(tk.END, text)

        # Update preview if we have a capture
        if self.ocr_engine.last_capture:
            # Create thumbnail for preview
            thumb = self.ocr_engine.last_capture.copy()
            thumb.thumbnail((300, 200))
            # Note: In a real app, you'd show the image. For now, just show dimensions.
            self.ocr_preview_label.config(text=f"Captura: {self.ocr_engine.last_capture.size[0]}x{self.ocr_engine.last_capture.size[1]} px")

    def copy_ocr_text(self):
        text = self.ocr_text_widget.get("1.0", tk.END).strip()
        if text:
            pyperclip.copy(text)
            messagebox.showinfo("Copiado", "Texto copiado al portapapeles")
        else:
            messagebox.showwarning("Advertencia", "No hay texto para copiar")

    def save_ocr_text(self):
        text = self.ocr_text_widget.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Advertencia", "No hay texto para guardar")
            return

        file_path = filedialog.asksaveasfilename(
            title="Guardar texto OCR",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                messagebox.showinfo("Éxito", "Texto guardado correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"Error al guardar: {e}")

    def add_ocr_to_typer(self):
        text = self.ocr_text_widget.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Advertencia", "No hay texto para añadir")
            return

        self.core.add_entry(text)
        self.refresh_entries_list()
        self.notebook.select(self.tab_typer)
        messagebox.showinfo("Añadido", "Texto OCR añadido a Auto-Typer")

    # Mouse Counter methods
    def toggle_mouse_counter(self):
        if self.mouse_counter.running:
            self.mouse_counter.stop()
            self.mouse_btn_start.config(text="[▶] Iniciar (F11)")
            self.mouse_sessions.append(self.mouse_counter.get_stats())
            self.refresh_mouse_history()
        else:
            self.mouse_counter.start()
            self.mouse_btn_start.config(text="[■] Detener (F11)")

    def reset_mouse_counter(self):
        self.mouse_counter.reset()
        self.update_mouse_stats_display()

    def update_mouse_stats_display(self):
        stats = self.mouse_counter.get_stats()
        self.mouse_stats_vars["total"].set(f"Total: {stats['total']}")
        self.mouse_stats_vars["left"].set(f"Izquierdo: {stats['left']}")
        self.mouse_stats_vars["right"].set(f"Derecho: {stats['right']}")
        self.mouse_stats_vars["middle"].set(f"Central: {stats['middle']}")
        self.mouse_stats_vars["cpm"].set(f"CPM: {stats['clicks_per_minute']:.1f}")

        elapsed = int(time.time() - stats['start_time']) if stats['start_time'] else 0
        h, rem = divmod(elapsed, 3600)
        m, s = divmod(rem, 60)
        self.mouse_stats_vars["elapsed"].set(f"Tiempo: {h:02d}:{m:02d}:{s:02d}")

    def update_mouse_stats_timer(self):
        if self.mouse_counter.running:
            self.update_mouse_stats_display()
        self.root.after(1000, self.update_mouse_stats_timer)

    def copy_mouse_stats(self):
        stats = self.mouse_counter.get_stats()
        text = f"Total: {stats['total']}\nIzquierdo: {stats['left']}\nDerecho: {stats['right']}\nCentral: {stats['middle']}\nCPM: {stats['clicks_per_minute']:.1f}"
        pyperclip.copy(text)
        messagebox.showinfo("Copiado", "Estadísticas copiadas al portapapeles")

    def export_mouse_stats(self, format):
        stats = self.mouse_counter.get_stats()
        if format == "json":
            text = json.dumps(stats, indent=2)
        else:
            text = "Button,Count\nLeft,{}\nRight,{}\nMiddle,{}\nTotal,{}\nCPM,{:.1f}".format(
                stats["left"], stats["right"], stats["middle"], stats["total"], stats["clicks_per_minute"])

        file_path = filedialog.asksaveasfilename(
            title=f"Exportar estadísticas ({format.upper()})",
            defaultextension=f".{format}",
            filetypes=[(f"{format.upper()} files", f"*.{format}"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                messagebox.showinfo("Éxito", f"Estadísticas exportadas como {format.upper()}")
            except Exception as e:
                messagebox.showerror("Error", f"Error al exportar: {e}")

    def refresh_mouse_history(self):
        for item in self.mouse_history_tree.get_children():
            self.mouse_history_tree.delete(item)

        for session in self.mouse_sessions:
            elapsed = int(time.time() - session['start_time']) if session['start_time'] else 0
            h, rem = divmod(elapsed, 3600)
            m, s = divmod(rem, 60)
            duration = f"{h:02d}:{m:02d}:{s:02d}"
            date_str = datetime.datetime.fromtimestamp(session['start_time']).strftime("%Y-%m-%d %H:%M:%S") if session['start_time'] else "N/A"

            self.mouse_history_tree.insert("", tk.END, values=(
                date_str,
                duration,
                session['total'],
                session['left'],
                session['right'],
                session['middle'],
                f"{session['clicks_per_minute']:.1f}"
            ))

    # Shortcuts methods
    def toggle_shortcuts(self):
        if self.shortcut_manager.enabled:
            self.shortcut_manager.stop()
            self.shortcuts_btn_toggle.config(text="[▶] Activar (F12)")
        else:
            self.shortcut_manager.start()
            self.shortcuts_btn_toggle.config(text="[■] Desactivar (F12)")

    # Macro control methods
    def start_macro_recording(self):
        if self.macro_recorder.recording:
            return
        if self.macro_recorder.playing:
            messagebox.showwarning("Advertencia", "Detenga la reproducción antes de grabar")
            return
        if self.macro_recorder.start_recording("Nuevo Macro"):
            self.macro_btn_record.config(text="[■] Detener Grabación (F7)")
            self.macro_btn_play.config(state=tk.DISABLED)
            self.macro_btn_stop.config(state=tk.NORMAL)
            self.status_var.set("[●] Grabando macro...")

    def stop_macro_recording(self):
        if not self.macro_recorder.recording:
            return
        macro = self.macro_recorder.stop_recording()
        if macro and macro.total_actions() > 0:
            self.macro_recorder.current_macro = macro
            self.macro_list.append(macro)
            self.refresh_macros_list()
            self.save_macros_to_disk()
        self.macro_btn_record.config(text="[●] Grabar (F7)")
        self.macro_btn_play.config(state=tk.NORMAL)
        self.macro_btn_stop.config(state=tk.DISABLED)
        self.status_var.set("[OK] Grabación completada")

    def play_last_macro(self):
        macro = None
        if self.macro_list:
            macro = self.macro_list[-1]
        elif getattr(self.macro_recorder, "current_macro", None):
            macro = self.macro_recorder.current_macro
        if macro is None:
            messagebox.showwarning("Advertencia", "No hay macro para reproducir")
            return
        if self.macro_recorder.recording:
            messagebox.showwarning("Advertencia", "Detenga la grabación antes de reproducir")
            return
        if self.macro_recorder.play_macro(self.macro_recorder.current_macro):
            self.macro_btn_play.config(text="[■] Detener Reproducción (F8)")
            self.macro_btn_record.config(state=tk.DISABLED)
            self.macro_btn_stop.config(state=tk.NORMAL)

    def stop_macro_playback(self):
        if self.macro_recorder.playing:
            self.macro_recorder.stop_playback()
            self.macro_btn_play.config(text="[▶] Reproducir (F8)")
            self.macro_btn_record.config(state=tk.NORMAL)
            self.macro_btn_stop.config(state=tk.DISABLED)

    def play_selected_macro(self):
        """Play the macro selected in the list."""
        macro = self.get_selected_macro()
        if macro is None:
            messagebox.showwarning("Advertencia", "Selecciona un macro de la lista")
            return
        if macro.total_actions() == 0:
            messagebox.showwarning("Advertencia", "Este macro no tiene acciones")
            return
        if self.macro_recorder.recording:
            messagebox.showwarning("Advertencia", "Detenga la grabacion antes de reproducir")
            return
        if self.macro_recorder.play_macro(macro):
            self.macro_btn_play.config(text="[■] Detener Reproduccion (F8)")
            self.macro_btn_record.config(state=tk.DISABLED)
            self.macro_btn_stop.config(state=tk.NORMAL)

    def stop_macro(self):
        """Stop macro playback (toolbar stop button)."""
        self.stop_macro_playback()

    def on_macro_status_change(self, state, message):
        """Callback for macro recorder status changes"""
        self.root.after(0, lambda: self.status_var.set(message))
        if state == "recording":
            self.macro_btn_record.config(text="[■] Detener Grabación (F7)")
            self.macro_btn_play.config(state=tk.DISABLED)
            self.macro_btn_stop.config(state=tk.NORMAL)
        elif state == "playing":
            self.macro_btn_play.config(text="[■] Detener Reproducción (F8)")
            self.macro_btn_record.config(state=tk.DISABLED)
            self.macro_btn_stop.config(state=tk.NORMAL)
        elif state == "idle":
            self.macro_btn_record.config(text="[●] Grabar (F7)")
            self.macro_btn_play.config(text="[▶] Reproducir (F8)", state=tk.NORMAL)
            self.macro_btn_stop.config(state=tk.DISABLED)

    def add_shortcut_dialog(self, initial_trigger="", initial_replacement="", initial_description="",
                            initial_case_sensitive=False, initial_match_whole_word=True, edit_index=None):
        dialog = tk.Toplevel(self.root)
        dialog.title("Añadir Atajo de Texto" if edit_index is None else "Editar Atajo de Texto")
        dialog.geometry("500x350")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (500 // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (350 // 2)
        dialog.geometry(f"+{x}+{y}")

        # Trigger
        ttk.Label(dialog, text="Atajo (trigger):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        trigger_var = tk.StringVar(value=initial_trigger)
        ttk.Entry(dialog, textvariable=trigger_var, width=50, font=("Consolas", 10)).pack(padx=10, pady=5, fill=tk.X)

        # Replacement
        ttk.Label(dialog, text="Expansión:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        replacement_var = tk.StringVar(value=initial_replacement)
        replacement_entry = ttk.Entry(dialog, textvariable=replacement_var, width=50, font=("Consolas", 10))
        replacement_entry.pack(padx=10, pady=5, fill=tk.X)

        # Description
        ttk.Label(dialog, text="Descripción (opcional):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        desc_var = tk.StringVar(value=initial_description)
        ttk.Entry(dialog, textvariable=desc_var, width=50).pack(padx=10, pady=5, fill=tk.X)

        # Options
        opt_frame = ttk.LabelFrame(dialog, text="Opciones", padding=10)
        opt_frame.pack(fill=tk.X, padx=10, pady=5)

        case_var = tk.BooleanVar(value=initial_case_sensitive)
        ttk.Checkbutton(opt_frame, text="Sensible a mayúsculas", variable=case_var).pack(anchor=tk.W)

        whole_var = tk.BooleanVar(value=initial_match_whole_word)
        ttk.Checkbutton(opt_frame, text="Coincidir palabra completa", variable=whole_var).pack(anchor=tk.W)

        delimiter_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opt_frame, text="Activar con delimitador (espacio, tab, enter)", variable=delimiter_var).pack(anchor=tk.W)

        # Variables help
        help_text = "Variables: {date} {time} {datetime} {clipboard}"
        ttk.Label(opt_frame, text=help_text, font=("Consolas", 8), foreground="gray").pack(anchor=tk.W, pady=5)

        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        def save_shortcut():
            trigger = trigger_var.get().strip()
            replacement = replacement_var.get()
            if not trigger:
                messagebox.showwarning("Advertencia", "El atajo no puede estar vacío")
                return
            if not replacement:
                messagebox.showwarning("Advertencia", "La expansión no puede estar vacía")
                return

            if edit_index is not None:
                # Edit existing
                shortcut = self.shortcut_manager.shortcuts[edit_index]
                shortcut.trigger = trigger
                shortcut.replacement = replacement
                shortcut.description = desc_var.get().strip()
                shortcut.case_sensitive = case_var.get()
                shortcut.match_whole_word = whole_var.get()
                shortcut.trigger_on_delimiter = delimiter_var.get()
            else:
                # Add new
                self.shortcut_manager.add_shortcut(
                    trigger, replacement, desc_var.get().strip(),
                    case_var.get(), whole_var.get()
                )
                self.shortcut_manager.shortcuts[-1].trigger_on_delimiter = delimiter_var.get()

            self.refresh_shortcuts_list()
            dialog.destroy()

        ttk.Button(btn_frame, text="Guardar", command=save_shortcut).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)

    def edit_shortcut(self):
        selection = self.shortcuts_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.shortcuts_tree.index(item)
        shortcut = self.shortcut_manager.shortcuts[index]

        self.add_shortcut_dialog(
            initial_trigger=shortcut.trigger,
            initial_replacement=shortcut.replacement,
            initial_description=shortcut.description,
            initial_case_sensitive=shortcut.case_sensitive,
            initial_match_whole_word=shortcut.match_whole_word,
            edit_index=index
        )

    def delete_shortcut(self):
        selection = self.shortcuts_tree.selection()
        if not selection:
            return
        if messagebox.askyesno("Confirmar", "¿Eliminar el/los atajo(s) seleccionado(s)?"):
            for item in selection:
                index = self.shortcuts_tree.index(item)
                self.shortcut_manager.remove_shortcut(index)
            self.refresh_shortcuts_list()

    def clear_shortcuts(self):
        if self.shortcut_manager.shortcuts and messagebox.askyesno("Confirmar", "¿Eliminar todos los atajos?"):
            self.shortcut_manager.clear_shortcuts()
            self.refresh_shortcuts_list()

    def move_shortcut(self, direction):
        selection = self.shortcuts_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.shortcuts_tree.index(item)
        new_index = index + direction
        if 0 <= new_index < len(self.shortcut_manager.shortcuts):
            self.shortcut_manager.shortcuts[index], self.shortcut_manager.shortcuts[new_index] = \
                self.shortcut_manager.shortcuts[new_index], self.shortcut_manager.shortcuts[index]
            self.refresh_shortcuts_list()
            children = self.shortcuts_tree.get_children()
            if children:
                self.shortcuts_tree.selection_set(children[new_index])
                self.shortcuts_tree.see(children[new_index])

    def copy_shortcut(self):
        selection = self.shortcuts_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.shortcuts_tree.index(item)
        shortcut = self.shortcut_manager.shortcuts[index]
        text = f"Atajo: {shortcut.trigger}\nExpansión: {shortcut.replacement}"
        pyperclip.copy(text)
        messagebox.showinfo("Copiado", "Atajo copiado al portapapeles")

    def duplicate_shortcut(self):
        selection = self.shortcuts_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.shortcuts_tree.index(item)
        shortcut = self.shortcut_manager.shortcuts[index]
        self.shortcut_manager.add_shortcut(
            shortcut.trigger + "_copy",
            shortcut.replacement,
            shortcut.description,
            shortcut.case_sensitive,
            shortcut.match_whole_word
        )
        self.refresh_shortcuts_list()

    def test_shortcut(self):
        selection = self.shortcuts_tree.selection()
        if not selection:
            return
        item = selection[0]
        index = self.shortcuts_tree.index(item)
        shortcut = self.shortcut_manager.shortcuts[index]
        expanded = self.shortcut_manager.expand_shortcut(shortcut)
        messagebox.showinfo("Prueba de Expansión", f"Atajo: {shortcut.trigger}\n\nExpansión resultante:\n{expanded}")

    def import_shortcuts(self):
        file_path = filedialog.askopenfilename(
            title="Importar atajos",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, list):
                self.shortcut_manager.import_shortcuts(data)
                self.refresh_shortcuts_list()
                messagebox.showinfo("Éxito", f"Se importaron {len(data)} atajos")
        except Exception as e:
            messagebox.showerror("Error", f"Error al importar: {e}")

    def export_shortcuts(self):
        if not self.shortcut_manager.shortcuts:
            messagebox.showwarning("Advertencia", "No hay atajos para exportar")
            return

        file_path = filedialog.asksaveasfilename(
            title="Exportar atajos",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            data = self.shortcut_manager.export_shortcuts()
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Éxito", "Atajos exportados correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar: {e}")

    def refresh_shortcuts_list(self):
        for item in self.shortcuts_tree.get_children():
            self.shortcuts_tree.delete(item)

        for i, shortcut in enumerate(self.shortcut_manager.shortcuts):
            opts = []
            if shortcut.case_sensitive:
                opts.append("Aa")
            if shortcut.match_whole_word:
                opts.append("Palabra")
            if shortcut.trigger_on_delimiter:
                opts.append("Delimitador")
            if not shortcut.enabled:
                opts.append("OFF")

            preview = shortcut.replacement[:60].replace('\n', '\\n')
            if len(shortcut.replacement) > 60:
                preview += "..."

            self.shortcuts_tree.insert("", tk.END, values=(
                i + 1,
                shortcut.trigger,
                preview,
                shortcut.description or "-",
                " ".join(opts) if opts else "-"
            ))

    def create_macro_tab(self):
        # Toolbar
        toolbar = ttk.Frame(self.tab_macros)
        toolbar.pack(fill=tk.X, padx=10, pady=5)

        self.macro_btn_record = ttk.Button(toolbar, text="[●] Grabar (F7)", command=self.start_macro_recording, style="Accent.TButton")
        self.macro_btn_record.pack(side=tk.LEFT, padx=5)

        self.macro_btn_play = ttk.Button(toolbar, text="[▶] Reproducir (F8)", command=self.play_selected_macro, state=tk.DISABLED)
        self.macro_btn_play.pack(side=tk.LEFT, padx=5)

        self.macro_btn_stop = ttk.Button(toolbar, text="[■] Detener", command=self.stop_macro, state=tk.DISABLED)
        self.macro_btn_stop.pack(side=tk.LEFT, padx=5)

        ttk.Button(toolbar, text="[+] Nuevo", command=self.new_macro_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[E] Editar", command=self.edit_macro).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[X] Eliminar", command=self.delete_macro).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[I] Importar", command=self.import_macros).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[S] Exportar", command=self.export_macros).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[C] Limpiar", command=self.clear_macros).pack(side=tk.LEFT, padx=2)

        # Macros list
        list_frame = ttk.LabelFrame(self.tab_macros, text="Macros Grabados", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("#", "Nombre", "Descripción", "Acciones", "Duración (s)", "Tecla", "Repeticiones")
        self.macros_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=12)
        for col in columns:
            self.macros_tree.heading(col, text=col)
            if col == "#":
                self.macros_tree.column(col, width=40, anchor=tk.CENTER)
            elif col == "Nombre":
                self.macros_tree.column(col, width=150)
            elif col == "Descripción":
                self.macros_tree.column(col, width=200)
            elif col == "Acciones":
                self.macros_tree.column(col, width=80, anchor=tk.CENTER)
            elif col == "Duración (s)":
                self.macros_tree.column(col, width=100, anchor=tk.CENTER)
            elif col == "Tecla":
                self.macros_tree.column(col, width=80, anchor=tk.CENTER)
            elif col == "Repeticiones":
                self.macros_tree.column(col, width=80, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.macros_tree.yview)
        self.macros_tree.configure(yscrollcommand=scrollbar.set)
        self.macros_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.macros_tree.bind("<Double-1>", lambda e: self.edit_macro())
        self.macros_tree.bind("<Delete>", lambda e: self.delete_macro())

        # Context menu for macros
        self.create_macros_context_menu()

        self.refresh_macros_list()

    def create_macros_context_menu(self):
        self.macros_context_menu = tk.Menu(self.root, tearoff=0)
        self.macros_context_menu.add_command(label="[E] Editar", command=self.edit_macro)
        self.macros_context_menu.add_command(label="[X] Eliminar", command=self.delete_macro)
        self.macros_context_menu.add_separator()
        self.macros_context_menu.add_command(label="[▶] Reproducir", command=self.play_selected_macro)
        self.macros_context_menu.add_command(label="[✎] Cambiar tecla", command=self.change_macro_hotkey)
        self.macros_context_menu.add_separator()
        self.macros_context_menu.add_command(label="[C] Copiar", command=self.copy_macro)
        self.macros_context_menu.add_command(label="[D] Duplicar", command=self.duplicate_macro)
        self.macros_context_menu.add_separator()
        self.macros_context_menu.add_command(label="[T] Probar reproducción", command=self.test_macro_playback)

        self.macros_tree.bind("<Button-3>", self.show_macros_context_menu)

    def show_macros_context_menu(self, event):
        item = self.macros_tree.identify_row(event.y)
        if item:
            self.macros_tree.selection_set(item)
            self.macros_context_menu.post(event.x_root, event.y_root)

    def refresh_macros_list(self):
        """Refresh the macro list from self.macro_list."""
        if not hasattr(self, "macros_tree"):
            return
        for item in self.macros_tree.get_children():
            self.macros_tree.delete(item)

        for i, macro in enumerate(getattr(self, "macro_list", [])):
            duration = macro.duration()
            self.macros_tree.insert("", tk.END, values=(
                i + 1,
                macro.name,
                macro.description or "-",
                macro.total_actions(),
                f"{duration:.2f}",
                macro.hotkey or "-",
                macro.repeat_count
            ))

    def get_selected_macro_index(self):
        """Return the index of the selected macro, or None."""
        selection = self.macros_tree.selection()
        if not selection:
            return None
        return self.macros_tree.index(selection[0])

    def get_selected_macro(self):
        """Return the selected Macro object, or None."""
        index = self.get_selected_macro_index()
        if index is not None and 0 <= index < len(self.macro_list):
            return self.macro_list[index]
        return None

    def new_macro_dialog(self, initial_name="", initial_description="", initial_hotkey="",
                         initial_repeat=1, initial_delay=1.0, edit_index=None):
        """Create or edit macro metadata."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Nuevo Macro" if edit_index is None else "Editar Macro")
        dialog.geometry("500x380")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (500 // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (380 // 2)
        dialog.geometry(f"+{x}+{y}")

        ttk.Label(dialog, text="Nombre del macro:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        name_var = tk.StringVar(value="Nuevo Macro" if not initial_name else initial_name)
        ttk.Entry(dialog, textvariable=name_var, width=50).pack(padx=10, pady=5, fill=tk.X)

        ttk.Label(dialog, text="Descripcion (opcional):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        desc_var = tk.StringVar(value=initial_description)
        ttk.Entry(dialog, textvariable=desc_var, width=50).pack(padx=10, pady=5, fill=tk.X)

        ttk.Label(dialog, text="Tecla de acceso rapido (opcional):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        hotkey_var = tk.StringVar(value=initial_hotkey)
        hotkey_entry = ttk.Entry(dialog, textvariable=hotkey_var, width=20, justify=tk.CENTER)
        hotkey_entry.pack(padx=10, pady=5)
        hotkey_entry.focus()

        def on_key(event):
            key = event.keysym.lower()
            if event.state & 0x4:
                key = "ctrl+" + key
            if event.state & 0x8:
                key = "alt+" + key
            if event.state & 0x1:
                key = "shift+" + key
            hotkey_var.set(key)
            return "break"

        hotkey_entry.bind("<Key>", on_key)

        opt_frame = ttk.LabelFrame(dialog, text="Opciones de Repeticion", padding=10)
        opt_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(opt_frame, text="Repeticiones (0=infinito):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        repeat_var = tk.IntVar(value=initial_repeat)
        ttk.Spinbox(opt_frame, from_=0, to=9999, increment=1, textvariable=repeat_var, width=10).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(opt_frame, text="Delay entre repeticiones (s):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        delay_var = tk.DoubleVar(value=initial_delay)
        ttk.Spinbox(opt_frame, from_=0, to=60, increment=0.1, textvariable=delay_var, width=10).grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        def save_macro():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Advertencia", "El nombre no puede estar vacio")
                return

            if edit_index is not None and 0 <= edit_index < len(self.macro_list):
                macro = self.macro_list[edit_index]
                macro.name = name
                macro.description = desc_var.get().strip()
                macro.hotkey = hotkey_var.get().strip()
                macro.repeat_count = repeat_var.get()
                macro.repeat_delay = delay_var.get()
                macro.modified_at = datetime.datetime.now().isoformat()
            else:
                macro = Macro(name, desc_var.get().strip())
                macro.hotkey = hotkey_var.get().strip()
                macro.repeat_count = repeat_var.get()
                macro.repeat_delay = delay_var.get()
                self.macro_list.append(macro)

            self.refresh_macros_list()
            self.save_macros_to_disk()
            dialog.destroy()

        ttk.Button(btn_frame, text="Guardar", command=save_macro).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)

    def edit_macro(self):
        """Edit the selected macro metadata."""
        index = self.get_selected_macro_index()
        if index is None:
            messagebox.showwarning("Advertencia", "Selecciona un macro primero")
            return
        macro = self.macro_list[index]
        self.new_macro_dialog(
            initial_name=macro.name,
            initial_description=macro.description,
            initial_hotkey=macro.hotkey,
            initial_repeat=macro.repeat_count,
            initial_delay=macro.repeat_delay,
            edit_index=index
        )

    def delete_macro(self):
        """Delete the selected macro(s)."""
        selection = self.macros_tree.selection()
        if not selection:
            messagebox.showwarning("Advertencia", "Selecciona un macro primero")
            return
        if not messagebox.askyesno("Confirmar", "Eliminar el/los macro(s) seleccionado(s)?"):
            return

        indices = sorted((self.macros_tree.index(i) for i in selection), reverse=True)
        for idx in indices:
            if 0 <= idx < len(self.macro_list):
                self.macro_list.pop(idx)
        self.refresh_macros_list()
        self.save_macros_to_disk()

    def clear_macros(self):
        """Delete all macros."""
        if not self.macro_list:
            return
        if not messagebox.askyesno("Confirmar", "Eliminar TODOS los macros?"):
            return
        self.macro_list.clear()
        self.refresh_macros_list()
        self.save_macros_to_disk()

    def copy_macro(self):
        """Copy the selected macro to the clipboard as JSON."""
        macro = self.get_selected_macro()
        if macro is None:
            messagebox.showwarning("Advertencia", "Selecciona un macro primero")
            return
        pyperclip.copy(json.dumps(macro.to_dict(), indent=2, ensure_ascii=False))
        messagebox.showinfo("Copiado", "Macro copiado al portapapeles (JSON)")

    def duplicate_macro(self):
        """Duplicate the selected macro."""
        index = self.get_selected_macro_index()
        if index is None:
            messagebox.showwarning("Advertencia", "Selecciona un macro primero")
            return
        source = self.macro_list[index]
        clone = Macro.from_dict(source.to_dict())
        clone.name = source.name + " (copia)"
        clone.created_at = datetime.datetime.now().isoformat()
        clone.modified_at = datetime.datetime.now().isoformat()
        self.macro_list.insert(index + 1, clone)
        self.refresh_macros_list()
        self.save_macros_to_disk()
        messagebox.showinfo("Duplicado", f"'{source.name}' duplicado")

    def change_macro_hotkey(self):
        """Change the hotkey of the selected macro."""
        index = self.get_selected_macro_index()
        if index is None:
            messagebox.showwarning("Advertencia", "Selecciona un macro primero")
            return
        macro = self.macro_list[index]

        dialog = tk.Toplevel(self.root)
        dialog.title("Cambiar Tecla del Macro")
        dialog.geometry("320x160")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text=f"Macro: {macro.name}").pack(pady=(15, 5))

        var = tk.StringVar(value=macro.hotkey or "")
        entry = ttk.Entry(dialog, textvariable=var, font=("Consolas", 12), justify=tk.CENTER)
        entry.pack(pady=10)
        entry.focus()

        def on_key(event):
            key = event.keysym.lower()
            if event.state & 0x4:
                key = "ctrl+" + key
            if event.state & 0x8:
                key = "alt+" + key
            if event.state & 0x1:
                key = "shift+" + key
            var.set(key)
            return "break"

        entry.bind("<Key>", on_key)

        def save():
            macro.hotkey = var.get().strip()
            macro.modified_at = datetime.datetime.now().isoformat()
            self.refresh_macros_list()
            self.save_macros_to_disk()
            dialog.destroy()

        ttk.Button(dialog, text="Guardar", command=save).pack(pady=10)

    def test_macro_playback(self):
        """Play the selected macro once to test it."""
        macro = self.get_selected_macro()
        if macro is None:
            messagebox.showwarning("Advertencia", "Selecciona un macro primero")
            return
        if macro.total_actions() == 0:
            messagebox.showwarning("Advertencia", "Este macro no tiene acciones")
            return
        if self.macro_recorder.recording:
            messagebox.showwarning("Advertencia", "Detenga la grabacion antes de reproducir")
            return

        self.macro_recorder.play_macro(macro, repeat_count=1, repeat_delay=0.5)
        self.on_macro_status_change("playing", "Probando macro...")

    def import_macros(self):
        """Import macros from a JSON file."""
        file_path = filedialog.askopenfilename(
            title="Importar macros",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            macros = data if isinstance(data, list) else data.get("macros", [])
            count = 0
            for item in macros:
                if isinstance(item, dict) and "actions" in item:
                    self.macro_list.append(Macro.from_dict(item))
                    count += 1

            self.refresh_macros_list()
            self.save_macros_to_disk()
            messagebox.showinfo("Exito", f"Se importaron {count} macros")
        except Exception as e:
            messagebox.showerror("Error", f"Error al importar: {e}")

    def export_macros(self):
        """Export all macros to a JSON file."""
        if not self.macro_list:
            messagebox.showwarning("Advertencia", "No hay macros para exportar")
            return

        file_path = filedialog.asksaveasfilename(
            title="Exportar macros",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            data = [m.to_dict() for m in self.macro_list]
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Exito", f"{len(data)} macros exportados correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar: {e}")

    def save_macros_to_disk(self):
        """Persist the macro list next to the app settings file."""
        try:
            macro_file = get_settings_path().parent / "macros.json"
            macro_file.parent.mkdir(parents=True, exist_ok=True)
            with open(macro_file, "w", encoding="utf-8") as f:
                json.dump([m.to_dict() for m in self.macro_list], f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando macros: {e}")

    def load_macros_from_disk(self):
        """Load the macro list from disk."""
        try:
            macro_file = get_settings_path().parent / "macros.json"
            if macro_file.exists():
                with open(macro_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.macro_list = [Macro.from_dict(d) for d in data if isinstance(d, dict)]
        except Exception as e:
            print(f"Error cargando macros: {e}")

    # Settings methods
    def update_method(self):
        self.core.typing_method = self.method_var.get()

    def update_global_delay(self):
        self.core.global_delay = self.global_delay_var.get()

    def update_variation(self):
        self.core.global_delay_variation = self.variation_var.get()

    def update_entry_delay(self):
        self.core.entry_delay = self.entry_delay_var.get()

    def update_repeat(self):
        self.core.repeat_count = self.repeat_var.get()

    def start_typing(self):
        if not self.core.entries:
            messagebox.showwarning("Advertencia", "No hay entradas de texto configuradas")
            return

        # Apply current settings to core
        self.core.typing_method = self.method_var.get()
        self.core.global_delay = self.global_delay_var.get()
        self.core.global_delay_variation = self.variation_var.get()
        self.core.entry_delay = self.entry_delay_var.get()
        self.core.repeat_count = self.repeat_var.get()

        # Startup delay
        delay = self.startup_delay_var.get()
        if delay > 0:
            self.status_var.set(f"Iniciando en {delay:.1f} segundos... Cambie a la ventana objetivo")
            self.root.after(int(delay * 1000), self._do_start)
        else:
            self._do_start()

    def _do_start(self):
        """Start typing and notify plugins."""
        # Notify plugins
        if hasattr(self, 'plugin_manager'):
            first_entry = self.core.entries[0] if self.core.entries else {}
            self.plugin_manager.broadcast_event("on_typing_start", first_entry)
        if self.core.start():
            self.btn_start.config(state=tk.DISABLED)
            self.btn_pause.config(state=tk.NORMAL)
            self.btn_stop.config(state=tk.NORMAL)
            self.status_var.set("[...] Escribiendo...")
            self.animate_progress()

    def pause_typing(self):
        self.core.pause()
        if self.core.paused:
            self.btn_pause.config(text="[▶] Reanudar (F10)")
            self.status_var.set("[||] Pausado")
        else:
            self.btn_pause.config(text="[||] Pausar (F10)")
            self.status_var.set("[...] Escribiendo...")

    def stop_typing(self):
        self.core.stop()
        self.btn_start.config(state=tk.NORMAL)
        self.btn_pause.config(state=tk.DISABLED, text="[||] Pausar (F10)")
        self.btn_stop.config(state=tk.DISABLED)
        self.status_var.set("[■] Detenido")
        self.progress_var.set(0)
        self.entry_info_var.set("")

    def on_typing_finished(self):
        self.root.after(0, self._on_typing_finished_ui)

    def _on_typing_finished_ui(self):
        self.btn_start.config(state=tk.NORMAL)
        self.btn_pause.config(state=tk.DISABLED, text="[||] Pausar (F10)")
        self.btn_stop.config(state=tk.DISABLED)
        # Notify plugins
        if hasattr(self, 'plugin_manager'):
            self.plugin_manager.broadcast_event("on_typing_finish")
        self.status_var.set("[OK] Completado")
        self.progress_var.set(100)
        self.entry_info_var.set("")

    def animate_progress(self):
        if self.core.running:
            total_chars = sum(len(e["text"]) * e["repeat"] for e in self.core.entries)
            if total_chars > 0:
                current_progress = (self.core.current_entry_index / len(self.core.entries)) * 100
                self.progress_var.set(current_progress)
                current_entry = self.core.entries[self.core.current_entry_index] if self.core.current_entry_index < len(self.core.entries) else None
                if current_entry:
                    self.entry_info_var.set(f"Entrada {self.core.current_entry_index + 1}/{len(self.core.entries)} | Repetición {self.core.current_repeat + 1}/{self.core.repeat_count if self.core.repeat_count > 0 else '∞'}")
            self.root.after(100, self.animate_progress)
        else:
            self.progress_var.set(100)

    def setup_hotkeys(self):
        # Use keyboard library for global hotkeys
        try:
            keyboard.add_hotkey(self.hotkey_vars["typer_start"].get(), self.hotkey_typer_start_stop)
            keyboard.add_hotkey(self.hotkey_vars["typer_pause"].get(), self.hotkey_typer_pause_resume)
            keyboard.add_hotkey(self.hotkey_vars["mouse_start"].get(), self.hotkey_mouse_start_stop)
            keyboard.add_hotkey(self.hotkey_vars["shortcuts_toggle"].get(), self.hotkey_shortcuts_toggle)
        except Exception as e:
            print(f"Error setting up hotkeys: {e}")

    def hotkey_typer_start_stop(self):
        if hasattr(self, 'plugin_manager'):
            self.plugin_manager.broadcast_event("on_hotkey", "typer_start_stop")
        if self.core.running:
            self.root.after(0, self.stop_typing)
        else:
            self.root.after(0, self.start_typing)

    def hotkey_typer_pause_resume(self):
        if hasattr(self, 'plugin_manager'):
            self.plugin_manager.broadcast_event("on_hotkey", "typer_pause_resume")
        if self.core.running:
            self.root.after(0, self.pause_typing)

    def hotkey_mouse_start_stop(self):
        self.root.after(0, self.toggle_mouse_counter)

    def hotkey_shortcuts_toggle(self):
        self.root.after(0, self.toggle_shortcuts)

    def hotkey_macro_record(self):
        if self.macro_recorder.recording:
            self.root.after(0, self.stop_macro_recording)
        else:
            self.root.after(0, self.start_macro_recording)

    def hotkey_macro_play(self):
        if self.macro_recorder.playing:
            self.root.after(0, self.stop_macro_playback)
        else:
            self.root.after(0, self.play_last_macro)

    def change_hotkey(self, which):
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Cambiar tecla - {which.replace('_', ' ').title()}")
        dialog.geometry("300x150")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="Presione la nueva tecla o combinación...\n(Ej: f9, ctrl+shift+a, alt+f1)").pack(pady=20)

        var = tk.StringVar()
        entry = ttk.Entry(dialog, textvariable=var, font=("Consolas", 12), justify=tk.CENTER)
        entry.pack(pady=10)
        entry.focus()

        def on_key(event):
            key = event.keysym.lower()
            if event.state & 0x4:  # Control
                key = "ctrl+" + key
            if event.state & 0x8:  # Alt
                key = "alt+" + key
            if event.state & 0x1:  # Shift
                key = "shift+" + key
            var.set(key)
            return "break"

        entry.bind("<Key>", on_key)

        def save():
            new_hotkey = var.get().strip()
            if new_hotkey:
                try:
                    keyboard.remove_hotkey(self.hotkey_vars[which].get())
                    self.hotkey_vars[which].set(new_hotkey)
                    keyboard.add_hotkey(new_hotkey, getattr(self, f"hotkey_{which}"))
                    dialog.destroy()
                except Exception as e:
                    messagebox.showerror("Error", f"Tecla inválida: {e}")

        ttk.Button(dialog, text="Guardar", command=save).pack(pady=10)

    def setup_tray(self):
        # Create tray icon image
        image = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle([8, 20, 56, 44], fill=(52, 152, 219), outline=(41, 128, 185), width=2)
        for i in range(4):
            x = 12 + i * 11
            draw.rectangle([x, 24, x+8, 40], fill=(255, 255, 255), outline=(200, 200, 200))

        self.tray_icon = pystray.Icon(
            "auto_typer",
            image,
            "Auto Typer by Cirwilius",
            menu=pystray.Menu(
                pystray.MenuItem("Mostrar", self.show_window, default=True),
                pystray.MenuItem("Auto-Typer: Iniciar/Detener (F9)", self.hotkey_typer_start_stop),
                pystray.MenuItem("Auto-Typer: Pausar/Reanudar (F10)", self.hotkey_typer_pause_resume),
                pystray.MenuItem("Contador Clics: Iniciar/Detener (F11)", self.hotkey_mouse_start_stop),
                pystray.MenuItem("Atajos Texto: Activar/Desactivar (F12)", self.hotkey_shortcuts_toggle),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Salir", self.quit_app)
            )
        )

    def show_window(self):
        self.root.after(0, self._show_window)

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.minimized_to_tray = False

    def hide_to_tray(self):
        self.root.withdraw()
        self.minimized_to_tray = True
        if self.tray_icon and not self.tray_icon.visible:
            self.tray_thread = threading.Thread(target=self.tray_icon.run, daemon=True)
            self.tray_thread.start()

    def on_close(self):
        if self.minimize_tray_var.get():
            self.hide_to_tray()
        else:
            self.quit_app()

    def quit_app(self):
        self.core.stop()
        self.mouse_counter.stop()
        self.shortcut_manager.stop()
        # Unload all plugins
        if hasattr(self, 'plugin_manager'):
            self.plugin_manager.unload_all()
        if self.tray_icon:
            self.tray_icon.stop()
        keyboard.unhook_all()
        self.root.quit()
        self.root.destroy()
        sys.exit(0)

    def save_settings(self):
        settings = {
            "hotkeys": {k: v.get() for k, v in self.hotkey_vars.items()},
            "method": self.method_var.get(),
            "global_delay": self.global_delay_var.get(),
            "variation": self.variation_var.get(),
            "entry_delay": self.entry_delay_var.get(),
            "repeat_count": self.repeat_var.get(),
            "startup_delay": self.startup_delay_var.get(),
            "minimize_tray": self.minimize_tray_var.get(),
            "start_minimized": self.start_minimized_var.get(),
            "auto_start": self.auto_start_var.get(),
            "auto_start_mouse": self.auto_start_mouse_var.get(),
            "auto_start_shortcuts": self.auto_start_shortcuts_var.get(),
            "keyboard_lang": self.keyboard_lang_var.get(),
            "tesseract_path": self.tesseract_path_var.get(),
            "default_ocr_lang": self.default_ocr_lang_var.get(),
            "theme": self.theme_var.get(),
            "cloud_sync_provider": self.cloud_sync_provider_var.get(),
            "cloud_auto_sync": self.cloud_auto_sync_var.get()
        }

        file_path = filedialog.asksaveasfilename(
            title="Guardar configuración",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, indent=2)
                messagebox.showinfo("Éxito", "Configuración guardada")
            except Exception as e:
                messagebox.showerror("Error", f"Error al guardar: {e}")

    def load_settings_dialog(self):
        file_path = filedialog.askopenfilename(
            title="Cargar configuración",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            self.load_settings_from_file(file_path)

    def load_settings_from_file(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                settings = json.load(f)
            self.apply_settings(settings)
            messagebox.showinfo("Éxito", "Configuración cargada")
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar: {e}")

    def load_settings(self):
        default_path = get_settings_path()
        if os.path.exists(default_path):
            self.load_settings_from_file(default_path)

    def apply_settings(self, settings):
        # Hotkeys
        for k, v in settings.get("hotkeys", {}).items():
            if k in self.hotkey_vars:
                self.hotkey_vars[k].set(v)

        self.method_var.set(settings.get("method", "sendkeys"))
        self.global_delay_var.set(settings.get("global_delay", 0.05))
        self.variation_var.set(settings.get("variation", 0.02))
        self.entry_delay_var.set(settings.get("entry_delay", 1.0))
        self.repeat_var.set(settings.get("repeat_count", 1))
        self.startup_delay_var.set(settings.get("startup_delay", 3.0))
        self.minimize_tray_var.set(settings.get("minimize_tray", True))
        self.start_minimized_var.set(settings.get("start_minimized", False))
        self.auto_start_var.set(settings.get("auto_start", False))
        self.auto_start_mouse_var.set(settings.get("auto_start_mouse", False))
        self.auto_start_shortcuts_var.set(settings.get("auto_start_shortcuts", False))
        self.keyboard_lang_var.set(settings.get("keyboard_lang", "auto"))
        self.tesseract_path_var.set(settings.get("tesseract_path", self.ocr_engine.tesseract_path or ""))
        self.default_ocr_lang_var.set(settings.get("default_ocr_lang", "spa+eng"))
        self.theme_var.set(settings.get("theme", "light"))
        self.cloud_sync_provider_var.set(settings.get("cloud_sync_provider", "none"))
        self.cloud_auto_sync_var.set(settings.get("cloud_auto_sync", False))

        # Re-setup hotkeys
        keyboard.unhook_all()
        self.setup_hotkeys()

        # Apply theme
        theme_manager.set_theme(self.theme_var.get())
        self.apply_theme()

        # Update core
        self.update_method()
        self.update_global_delay()
        self.update_variation()
        self.update_entry_delay()
        self.update_repeat()

        # Update OCR engine path
        if self.tesseract_path_var.get():
            self.ocr_engine.tesseract_path = self.tesseract_path_var.get()
            self.update_ocr_status()

    def export_full_profile(self):
        profile = {
            "version": "1.0",
            "timestamp": datetime.datetime.now().isoformat(),
            "settings": {
                "hotkeys": {k: v.get() for k, v in self.hotkey_vars.items()},
                "method": self.method_var.get(),
                "global_delay": self.global_delay_var.get(),
                "variation": self.variation_var.get(),
                "entry_delay": self.entry_delay_var.get(),
                "repeat_count": self.repeat_var.get(),
                "startup_delay": self.startup_delay_var.get(),
                "minimize_tray": self.minimize_tray_var.get(),
                "start_minimized": self.start_minimized_var.get(),
                "auto_start": self.auto_start_var.get(),
                "auto_start_mouse": self.auto_start_mouse_var.get(),
                "auto_start_shortcuts": self.auto_start_shortcuts_var.get(),
                "keyboard_lang": self.keyboard_lang_var.get(),
                "tesseract_path": self.tesseract_path_var.get(),
                "default_ocr_lang": self.default_ocr_lang_var.get(),
                "theme": self.theme_var.get(),
                "cloud_sync_provider": self.cloud_sync_provider_var.get(),
                "cloud_auto_sync": self.cloud_auto_sync_var.get()
            },
            "auto_typer_entries": [
                {"text": e["text"], "delay": e["delay"], "variation": e["variation"], "repeat": e["repeat"]}
                for e in self.core.entries
            ],
            "shortcuts": self.shortcut_manager.export_shortcuts(),
            "mouse_sessions": self.mouse_sessions,
            "macros": [m.to_dict() for m in self.macro_list]
        }

        file_path = filedialog.asksaveasfilename(
            title="Exportar Perfil Completo",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(profile, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("Éxito", "Perfil completo exportado correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"Error al exportar: {e}")

    def import_full_profile(self):
        file_path = filedialog.askopenfilename(
            title="Importar Perfil Completo",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                profile = json.load(f)

            # Import settings
            if "settings" in profile:
                self.apply_settings(profile["settings"])

            # Import auto-typer entries
            if "auto_typer_entries" in profile:
                self.core.clear_entries()
                for entry in profile["auto_typer_entries"]:
                    self.core.add_entry(
                        entry["text"],
                        entry.get("delay"),
                        entry.get("variation"),
                        entry.get("repeat", 1)
                    )
                self.refresh_entries_list()

            # Import shortcuts
            if "shortcuts" in profile:
                self.shortcut_manager.import_shortcuts(profile["shortcuts"])
                self.refresh_shortcuts_list()

            # Import mouse sessions
            if "mouse_sessions" in profile:
                self.mouse_sessions = profile["mouse_sessions"]
                self.refresh_mouse_history()

            # Import macros
            if "macros" in profile:
                self.macro_list = [Macro.from_dict(m) for m in profile["macros"] if isinstance(m, dict)]
                self.refresh_macros_list()
                self.save_macros_to_disk()

            messagebox.showinfo("Éxito", "Perfil completo importado correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al importar perfil: {e}")

    def reset_settings(self):
        if messagebox.askyesno("Confirmar", "¿Restablecer toda la configuración a valores predeterminados?"):
            self.apply_settings({})
            self.core.clear_entries()
            self.shortcut_manager.clear_shortcuts()
            self.mouse_sessions = []
            self.refresh_entries_list()
            self.refresh_shortcuts_list()
            self.refresh_mouse_history()
            messagebox.showinfo("Listo", "Configuración restablecida")


def main():
    # Check for admin rights (optional, for global hotkeys)
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except:
        is_admin = False

    root = tk.Tk()

    # Set DPI awareness for Windows
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    # Style
    style = ttk.Style()
    style.theme_use('vista' if sys.platform == 'win32' else 'clam')

    # Configure accent button style
    style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))

    app = AutoTyperApp(root)

    # Handle start minimized
    if app.start_minimized_var.get():
        root.withdraw()
        app.minimized_to_tray = True
        app.tray_thread = threading.Thread(target=app.tray_icon.run, daemon=True)
        app.tray_thread.start()
    else:
        root.deiconify()

    # Auto start
    if app.auto_start_var.get() and app.core.entries:
        root.after(1000, app.start_typing)
    if app.auto_start_mouse_var.get():
        root.after(1500, app.toggle_mouse_counter)
    if app.auto_start_shortcuts_var.get():
        root.after(2000, app.toggle_shortcuts)

    root.mainloop()


if __name__ == "__main__":
    main()