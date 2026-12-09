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
"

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

# Windows API for SendInput
user32 = ctypes.windll.user32
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004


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
        paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Users\{}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe".format(os.getenv("USERNAME", "")),
            "tesseract"
        ]
        for path in paths:
            if os.path.exists(path) or path == "tesseract":
                return path
        return None

    def is_available(self):
        return TESSERACT_AVAILABLE and self.tesseract_path is not None and CV2_AVAILABLE

    def capture_screen(self, region=None):
        if not MSS_AVAILABLE:
            if region:
                return ImageGrab.grab(bbox=region)
            return ImageGrab.grab()

        with mss.mss() as sct:
            if region:
                monitor = {"left": region[0], "top": region[1],
                          "width": region[2], "height": region[3]}
            else:
                monitor = sct.monitors[1]
            screenshot = sct.grab(monitor)
            img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            return img

    def preprocess_image(self, image):
        if not CV2_AVAILABLE:
            return image

        img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)
        return Image.fromarray(denoised)

    def extract_text(self, image, lang="spa+eng"):
        if not self.is_available():
            return "OCR no disponible. Instala: pytesseract, opencv-python, tesseract-ocr"

        try:
            if pytesseract.pytesseract.tesseract_cmd != self.tesseract_path:
                pytesseract.pytesseract.tesseract_cmd = self.tesseract_path

            processed = self.preprocess_image(image)
            text = pytesseract.image_to_string(processed, lang=lang)
            return text.strip()
        except Exception as e:
            return f"Error OCR: {e}"

    def extract_text_from_region(self, region, lang="spa+eng"):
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
            return "Button,Count
Left,{}
Right,{}
Middle,{}
Total,{}
CPM,{:.1f}".format(
                stats["left"], stats["right"], stats["middle"], stats["total"], stats["clicks_per_minute"])


class TextShortcut:
    def __init__(self, trigger, replacement, description=""):
        self.trigger = trigger
        self.replacement = replacement
        self.description = description
        self.enabled = True
        self.case_sensitive = False
        self.match_whole_word = True
        self.trigger_on_delimiter = True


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
                if search_text.endswith(search_trigger):
                    before = search_text[:-len(search_trigger)]
                    if not before or before[-1] in ' \t\n\r.,;:!?':
                        return shortcut
            else:
                if search_trigger in search_text:
                    return shortcut
        return None

    def expand_shortcut(self, shortcut):
        replacement = shortcut.replacement
        now = datetime.datetime.now()
        replacement = replacement.replace("{date}", now.strftime("%Y-%m-%d"))
        replacement = replacement.replace("{time}", now.strftime("%H:%M:%S"))
        replacement = replacement.replace("{datetime}", now.strftime("%Y-%m-%d %H:%M:%S"))
        replacement = replacement.replace("{clipboard}", pyperclip.paste())
        return replacement

    def process_key(self, key):
        if not self.enabled:
            return None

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

        if len(self.buffer) > 100:
            self.buffer = self.buffer[-100:]

        shortcut = self.find_match(self.buffer)
        if shortcut and (shortcut.trigger_on_delimiter and char in self.delimiters or not shortcut.trigger_on_delimiter):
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


class AutoTyperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Typer by Cirwilius")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        try:
            self.root.iconbitmap(default="icon.ico")
        except:
            pass

        self.core = AutoTyperCore()
        self.core.on_typing_finished = self.on_typing_finished

        self.ocr_engine = OCREngine()
        self.mouse_counter = MouseClickCounter()
        self.shortcut_manager = TextShortcutManager()

        self.tray_icon = None
        self.tray_thread = None
        self.minimized_to_tray = False

        self.create_widgets()
        self.setup_hotkeys()
        self.setup_tray()
        self.load_settings()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_widgets(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.tab_typer = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_typer, text="Auto Typer")
        self.create_typer_tab()

        self.tab_ocr = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_ocr, text="OCR / Lector")
        self.create_ocr_tab()

        self.tab_mouse = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_mouse, text="Contador Clics")
        self.create_mouse_tab()

        self.tab_shortcuts = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_shortcuts, text="Atajos Texto")
        self.create_shortcuts_tab()

        self.tab_settings = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_settings, text="Configuración")
        self.create_settings_tab()

        self.tab_about = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_about, text="Acerca de")
        self.create_about_tab()

    def create_typer_tab(self):
        control_frame = ttk.LabelFrame(self.tab_typer, text="Controles", padding=10)
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X, pady=5)

        self.btn_start = ttk.Button(btn_frame, text="[▶] Iniciar (F9)", command=self.start_typing, style="Accent.TButton")
        self.btn_start.pack(side=tk.LEFT, padx=5)

        self.btn_pause = ttk.Button(btn_frame, text="[||] Pausar (F10)", command=self.pause_typing, state=tk.DISABLED)
        self.btn_pause.pack(side=tk.LEFT, padx=5)

        self.btn_stop = ttk.Button(btn_frame, text="[■] Detener", command=self.stop_typing, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=5)

        self.status_var = tk.StringVar(value="Listo")
        self.status_label = ttk.Label(control_frame, textvariable=self.status_var, font=("Segoe UI", 10, "bold"))
        self.status_label.pack(anchor=tk.W, pady=5)

        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(control_frame, variable=self.progress_var, maximum=100)
        self.progress.pack(fill=tk.X, pady=5)

        self.entry_info_var = tk.StringVar(value="")
        ttk.Label(control_frame, textvariable=self.entry_info_var).pack(anchor=tk.W)

        entries_frame = ttk.LabelFrame(self.tab_typer, text="Entradas de Texto", padding=10)
        entries_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        toolbar = ttk.Frame(entries_frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))

        ttk.Button(toolbar, text="[+] Añadir", command=self.add_entry_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[E] Editar", command=self.edit_entry).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[X] Eliminar", command=self.delete_entry).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[I] Importar", command=self.import_entries).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[S] Exportar", command=self.export_entries).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="[C] Limpiar Todo", command=self.clear_all_entries).pack(side=tk.LEFT, padx=2)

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

        self.entries_tree.bind("<Double-1>", lambda e: self.edit_entry())
        self.entries_tree.bind("<Delete>", lambda e: self.delete_entry())

        self.create_context_menu()

        quick_frame = ttk.LabelFrame(self.tab_typer, text="Configuración Rápida", padding=10)
        quick_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(quick_frame, text="Método:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.method_var = tk.StringVar(value="sendkeys")
        ttk.Radiobutton(quick_frame, text="SendKeys (tecla a tecla)", variable=self.method_var, value="sendkeys", command=self.update_method).grid(row=0, column=1, sticky=tk.W)
        ttk.Radiobutton(quick_frame, text="Ctrl+V (pegado)", variable=self.method_var, value="ctrlv", command=self.update_method).grid(row=0, column=2, sticky=tk.W)

        ttk.Label(quick_frame, text="Delay global (s):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.global_delay_var = tk.DoubleVar(value=0.05)
        ttk.Spinbox(quick_frame, from_=0.001, to=10, increment=0.01, textvariable=self.global_delay_var, width=10, command=self.update_global_delay).grid(row=1, column=1, sticky=tk.W, pady=5)

        ttk.Label(quick_frame, text="Variación aleatoria (s):").grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        self.variation_var = tk.DoubleVar(value=0.02)
        ttk.Spinbox(quick_frame, from_=0, to=5, increment=0.01, textvariable=self.variation_var, width=10, command=self.update_variation).grid(row=1, column=3, sticky=tk.W, pady=5)

        ttk.Label(quick_frame, text="Delay entre entradas (s):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.entry_delay_var = tk.DoubleVar(value=1.0)
        ttk.Spinbox(quick_frame, from_=0, to=60, increment=0.1, textvariable=self.entry_delay_var, width=10, command=self.update_entry_delay).grid(row=2, column=1, sticky=tk.W, pady=5)

        ttk.Label(quick_frame, text="Repeticiones globales (0=∞):").grid(row=2, column=2, sticky=tk.W, padx=5, pady=5)
        self.repeat_var = tk.IntVar(value=1)
        ttk.Spinbox(quick_frame, from_=0, to=9999, increment=1, textvariable=self.repeat_var, width=10, command=self.update_repeat).grid(row=2, column=3, sticky=tk.W, pady=5)

    def create_ocr_tab(self):
        status_frame = ttk.LabelFrame(self.tab_ocr, text="Estado OCR", padding=10)
        status_frame.pack(fill=tk.X, padx=10, pady=5)

        self.ocr_status_var = tk.StringVar()
        self.update_ocr_status()
        ttk.Label(status_frame, textvariable=self.ocr_status_var, font=("Segoe UI", 9)).pack(anchor=tk.W)

        if not self.ocr_engine.is_available():
            ttk.Button(status_frame, text="Instalar Tesseract OCR", command=self.install_tesseract_guide).pack(anchor=tk.W, pady=5)

        capture_frame = ttk.LabelFrame(self.tab_ocr, text="Captura y Extracción", padding=10)
        capture_frame.pack(fill=tk.X, padx=10, pady=5)

        region_frame = ttk.Frame(capture_frame)
        region_frame.pack(fill=tk.X, pady=5)

        ttk.Label(region_frame, text="Región (x,y,w,h):").pack(side=tk.LEFT, padx=5)
        self.ocr_region_var = tk.StringVar(value="pantalla completa")
        ttk.Entry(region_frame, textvariable=self.ocr_region_var, width=30).pack(side=tk.LEFT, padx=5)
        ttk.Button(region_frame, text="Seleccionar Región", command=self.select_ocr_region).pack(side=tk.LEFT, padx=5)
        ttk.Button(region_frame, text="Capturar Completa", command=lambda: self.ocr_region_var.set("pantalla completa")).pack(side=tk.LEFT, padx=5)

        lang_frame = ttk.Frame(capture_frame)
        lang_frame.pack(fill=tk.X, pady=5)
        ttk.Label(lang_frame, text="Idioma:").pack(side=tk.LEFT, padx=5)
        self.ocr_lang_var = tk.StringVar(value="spa+eng")
        ttk.Combobox(lang_frame, textvariable=self.ocr_lang_var, values=["spa+eng", "eng", "spa", "fra", "deu", "ita", "por", "chi_sim", "jpn", "kor"], width=15, state="readonly").pack(side=tk.LEFT, padx=5)

        btn_frame = ttk.Frame(capture_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="📸 Capturar y Leer", command=self.capture_and_ocr, style="Accent.TButton").pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📋 Copiar Texto", command=self.copy_ocr_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="💾 Guardar Texto", command=self.save_ocr_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📥 Añadir a Auto-Typer", command=self.add_ocr_to_typer).pack(side=tk.LEFT, padx=5)

        result_frame = ttk.LabelFrame(self.tab_ocr, text="Texto Extraído", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.ocr_text_widget = scrolledtext.ScrolledText(result_frame, wrap=tk.WORD, height=15)
        self.ocr_text_widget.pack(fill=tk.BOTH, expand=True)

        preview_frame = ttk.LabelFrame(self.tab_ocr, text="Vista Previa Captura", padding=10)
        preview_frame.pack(fill=tk.X, padx=10, pady=5)

        self.ocr_preview_label = ttk.Label(preview_frame, text="Sin captura")
        self.ocr_preview_label.pack()

    def create_mouse_tab(self):
        status_frame = ttk.LabelFrame(self.tab_mouse, text="Estado del Contador", padding=10)
        status_frame.pack(fill=tk.X, padx=10, pady=5)

        btn_frame = ttk.Frame(status_frame)
        btn_frame.pack(fill=tk.X, pady=5)

        self.mouse_btn_start = ttk.Button(btn_frame, text="[▶] Iniciar (F11)", command=self.toggle_mouse_counter, style="Accent.TButton")
        self.mouse_btn_start.pack(side=tk.LEFT, padx=5)

        ttk.Button(btn_frame, text="[↻] Reiniciar", command=self.reset_mouse_counter).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📋 Copiar Stats", command=self.copy_mouse_stats).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="💾 Exportar JSON", command=lambda: self.export_mouse_stats("json")).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="💾 Exportar CSV", command=lambda: self.export_mouse_stats("csv")).pack(side=tk.LEFT, padx=5)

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

        history_frame = ttk.LabelFrame(self.tab_mouse, text="Historial de Sesiones", padding=10)
        history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("Fecha", "Duración", "Total", "Izq", "Der", "Cent", "CPM")
        self.mouse_history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.mouse_history_tree.heading(col, text=col)
            self.mouse_history_tree.column(col, width=100, anchor=tk.CENTER)
        self.mouse_history_tree.pack(fill=tk.BOTH, expand=True)

        self.mouse_sessions = []

        self.update_mouse_stats_timer()

    def create_shortcuts_tab(self):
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

        self.create_shortcuts_context_menu()

        ref_frame = ttk.LabelFrame(self.tab_shortcuts, text="Variables Disponibles en Expansiones", padding=10)
        ref_frame.pack(fill=tk.X, padx=10, pady=5)

        vars_text = "{date} = Fecha actual (YYYY-MM-DD)  |  {time} = Hora actual (HH:MM:SS)  |  {datetime} = Fecha y hora  |  {clipboard} = Contenido del portapapeles"
        ttk.Label(ref_frame, text=vars_text, font=("Consolas", 8), wraplength=800).pack(anchor=tk.W)

        self.refresh_shortcuts_list()

    def create_settings_tab(self):
        hotkey_frame = ttk.LabelFrame(self.tab_settings, text="Teclas de Acceso Rápido", padding=10)
        hotkey_frame.pack(fill=tk.X, padx=10, pady=10)

        hotkeys = [
            ("Iniciar/Detener Auto-Typer:", "f9", "typer_start"),
            ("Pausar/Reanudar Auto-Typer:", "f10", "typer_pause"),
            ("Iniciar/Detener Contador Clics:", "f11", "mouse_start"),
            ("Activar/Desactivar Atajos Texto:", "f12", "shortcuts_toggle")
        ]

        self.hotkey_vars = {}
        for i, (label, default, key) in enumerate(hotkeys):
            ttk.Label(hotkey_frame, text=label).grid(row=i, column=0, sticky=tk.W, padx=5, pady=5)
            var = tk.StringVar(value=default)
            self.hotkey_vars[key] = var
            ttk.Entry(hotkey_frame, textvariable=var, width=15).grid(row=i, column=1, sticky=tk.W, padx=5, pady=5)
            ttk.Button(hotkey_frame, text="Cambiar", command=lambda k=key: self.change_hotkey(k)).grid(row=i, column=2, padx=5, pady=5)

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

        ocr_frame = ttk.LabelFrame(self.tab_settings, text="Configuración OCR", padding=10)
        ocr_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(ocr_frame, text="Ruta Tesseract (opcional):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.tesseract_path_var = tk.StringVar(value=self.ocr_engine.tesseract_path or "")
        ttk.Entry(ocr_frame, textvariable=self.tesseract_path_var, width=50).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Button(ocr_frame, text="Buscar", command=self.browse_tesseract_path).grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(ocr_frame, text="Idioma por defecto:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.default_ocr_lang_var = tk.StringVar(value="spa+eng")
        ttk.Combobox(ocr_frame, textvariable=self.default_ocr_lang_var, values=["spa+eng", "eng", "spa", "fra", "deu", "ita", "por", "chi_sim", "jpn", "kor"], width=15, state="readonly").grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        advanced_frame = ttk.LabelFrame(self.tab_settings, text="Avanzado", padding=10)
        advanced_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(advanced_frame, text="Tiempo de espera antes de iniciar (s):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.startup_delay_var = tk.DoubleVar(value=3.0)
        ttk.Spinbox(advanced_frame, from_=0, to=60, increment=0.5, textvariable=self.startup_delay_var, width=10).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(advanced_frame, text="Idioma del teclado:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.keyboard_lang_var = tk.StringVar(value="auto")
        ttk.Combobox(advanced_frame, textvariable=self.keyboard_lang_var, values=["auto", "es-ES", "en-US", "en-GB"], width=15, state="readonly").grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        btn_frame = ttk.Frame(self.tab_settings)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(btn_frame, text="[S] Guardar Configuración", command=self.save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[L] Cargar Configuración", command=self.load_settings_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[E] Exportar Perfil Completo", command=self.export_full_profile).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[I] Importar Perfil Completo", command=self.import_full_profile).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="[R] Restablecer Predeterminados", command=self.reset_settings).pack(side=tk.LEFT, padx=5)

    def create_about_tab(self):
        about_text = """
        Auto Typer by Cirwilius
        ========================

        Versión: 1.0.0
        Desarrollado con Python + Tkinter

        🆓 100% GRATUITO E ILIMITADO - Sin restricciones

        Características:
        • Auto-typing con múltiples métodos (SendKeys, Ctrl+V)
        • OCR / Lector de pantalla integrado (Tesseract)
        • Contador de clics del mouse con estadísticas
        • Atajos de texto expandibles (Text Shortcuts)
        • Soporte para teclas de acceso rápido (hotkeys)
        • Delay configurable con variación aleatoria
        • Múltiples entradas de texto con configuración individual
        • Repetición de entradas y ciclos globales (0 = infinito)
        • Minimizado a bandeja del sistema
        • Guardar/cargar perfiles completos (JSON)
        • Interfaz moderna y fácil de usar
        • Código abierto y portable

        Teclas por defecto:
        • F9 - Iniciar/Detener Auto-Typer
        • F10 - Pausar/Reanudar Auto-Typer
        • F11 - Iniciar/Detener Contador Clics
        • F12 - Activar/Desactivar Atajos Texto

        Métodos de escritura:
        • SendKeys: Simula pulsaciones reales de teclas (más natural)
        • Ctrl+V: Copia al portapapeles y pega (más rápido para textos largos)

        Librerías utilizadas:
        • tkinter - Interfaz gráfica
        • pynput - Control de teclado/mouse
        • keyboard - Hotkeys globales
        • pyperclip - Portapapeles
        • pystray - Bandeja del sistema
        • PIL/Pillow - Imagen para bandeja / OCR
        • pytesseract - OCR (Tesseract wrapper)
        • opencv-python - Procesamiento de imágenes
        • mss - Captura de pantalla rápida

        © 2024 - Auto Typer by Cirwilius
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

                self.root.after(0, lambda: self._update_ocr_result(text))

            except Exception as e:
                self.root.after(0, lambda: self._update_ocr_result(f"Error: {e}"))

        threading.Thread(target=do_ocr, daemon=True).start()

    def _update_ocr_result(self, text):
        self.ocr_text_widget.delete("1.0", tk.END)
        self.ocr_text_widget.insert(tk.END, text)

        if self.ocr_engine.last_capture:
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

    def toggle_shortcuts(self):
        if self.shortcut_manager.enabled:
            self.shortcut_manager.stop()
            self.shortcuts_btn_toggle.config(text="[▶] Activar (F12)")
        else:
            self.shortcut_manager.start()
            self.shortcuts_btn_toggle.config(text="[■] Desactivar (F12)")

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

        ttk.Label(dialog, text="Atajo (trigger):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        trigger_var = tk.StringVar(value=initial_trigger)
        ttk.Entry(dialog, textvariable=trigger_var, width=50, font=("Consolas", 10)).pack(padx=10, pady=5, fill=tk.X)

        ttk.Label(dialog, text="Expansión:").pack(anchor=tk.W, padx=10, pady=(10, 0))
        replacement_var = tk.StringVar(value=initial_replacement)
        replacement_entry = ttk.Entry(dialog, textvariable=replacement_var, width=50, font=("Consolas", 10))
        replacement_entry.pack(padx=10, pady=5, fill=tk.X)

        ttk.Label(dialog, text="Descripción (opcional):").pack(anchor=tk.W, padx=10, pady=(10, 0))
        desc_var = tk.StringVar(value=initial_description)
        ttk.Entry(dialog, textvariable=desc_var, width=50).pack(padx=10, pady=5, fill=tk.X)

        opt_frame = ttk.LabelFrame(dialog, text="Opciones", padding=10)
        opt_frame.pack(fill=tk.X, padx=10, pady=5)

        case_var = tk.BooleanVar(value=initial_case_sensitive)
        ttk.Checkbutton(opt_frame, text="Sensible a mayúsculas", variable=case_var).pack(anchor=tk.W)

        whole_var = tk.BooleanVar(value=initial_match_whole_word)
        ttk.Checkbutton(opt_frame, text="Coincidir palabra completa", variable=whole_var).pack(anchor=tk.W)

        delimiter_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opt_frame, text="Activar con delimitador (espacio, tab, enter)", variable=delimiter_var).pack(anchor=tk.W)

        help_text = "Variables: {date} {time} {datetime} {clipboard}"
        ttk.Label(opt_frame, text=help_text, font=("Consolas", 8), foreground="gray").pack(anchor=tk.W, pady=5)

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
                shortcut = self.shortcut_manager.shortcuts[edit_index]
                shortcut.trigger = trigger
                shortcut.replacement = replacement
                shortcut.description = desc_var.get().strip()
                shortcut.case_sensitive = case_var.get()
                shortcut.match_whole_word = whole_var.get()
                shortcut.trigger_on_delimiter = delimiter_var.get()
            else:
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
            self.shortcut_manager.shortcuts[index], self.shortcut_manager.shortcuts[new_index] =                 self.shortcut_manager.shortcuts[new_index], self.shortcut_manager.shortcuts[index]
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

        self.core.typing_method = self.method_var.get()
        self.core.global_delay = self.global_delay_var.get()
        self.core.global_delay_variation = self.variation_var.get()
        self.core.entry_delay = self.entry_delay_var.get()
        self.core.repeat_count = self.repeat_var.get()

        delay = self.startup_delay_var.get()
        if delay > 0:
            self.status_var.set(f"Iniciando en {delay:.1f} segundos... Cambie a la ventana objetivo")
            self.root.after(int(delay * 1000), self._do_start)
        else:
            self._do_start()

    def _do_start(self):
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
        try:
            keyboard.add_hotkey(self.hotkey_vars["typer_start"].get(), self.hotkey_typer_start_stop)
            keyboard.add_hotkey(self.hotkey_vars["typer_pause"].get(), self.hotkey_typer_pause_resume)
            keyboard.add_hotkey(self.hotkey_vars["mouse_start"].get(), self.hotkey_mouse_start_stop)
            keyboard.add_hotkey(self.hotkey_vars["shortcuts_toggle"].get(), self.hotkey_shortcuts_toggle)
        except Exception as e:
            print(f"Error setting up hotkeys: {e}")

    def hotkey_typer_start_stop(self):
        if self.core.running:
            self.root.after(0, self.stop_typing)
        else:
            self.root.after(0, self.start_typing)

    def hotkey_typer_pause_resume(self):
        if self.core.running:
            self.root.after(0, self.pause_typing)

    def hotkey_mouse_start_stop(self):
        self.root.after(0, self.toggle_mouse_counter)

    def hotkey_shortcuts_toggle(self):
        self.root.after(0, self.toggle_shortcuts)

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
            "default_ocr_lang": self.default_ocr_lang_var.get()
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
        default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "autotyper_settings.json")
        if os.path.exists(default_path):
            self.load_settings_from_file(default_path)

    def apply_settings(self, settings):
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

        keyboard.unhook_all()
        self.setup_hotkeys()

        self.update_method()
        self.update_global_delay()
        self.update_variation()
        self.update_entry_delay()
        self.update_repeat()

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
                "default_ocr_lang": self.default_ocr_lang_var.get()
            },
            "auto_typer_entries": [
                {"text": e["text"], "delay": e["delay"], "variation": e["variation"], "repeat": e["repeat"]}
                for e in self.core.entries
            ],
            "shortcuts": self.shortcut_manager.export_shortcuts(),
            "mouse_sessions": self.mouse_sessions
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

            if "settings" in profile:
                self.apply_settings(profile["settings"])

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

            if "shortcuts" in profile:
                self.shortcut_manager.import_shortcuts(profile["shortcuts"])
                self.refresh_shortcuts_list()

            if "mouse_sessions" in profile:
                self.mouse_sessions = profile["mouse_sessions"]
                self.refresh_mouse_history()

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
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except:
        is_admin = False

    root = tk.Tk()

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    style = ttk.Style()
    style.theme_use('vista' if sys.platform == 'win32' else 'clam')

    style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))

    app = AutoTyperApp(root)

    if app.start_minimized_var.get():
        root.withdraw()
        app.minimized_to_tray = True
        app.tray_thread = threading.Thread(target=app.tray_icon.run, daemon=True)
        app.tray_thread.start()
    else:
        root.deiconify()

    if app.auto_start_var.get() and app.core.entries:
        root.after(1000, app.start_typing)
    if app.auto_start_mouse_var.get():
        root.after(1500, app.toggle_mouse_counter)
    if app.auto_start_shortcuts_var.get():
        root.after(2000, app.toggle_shortcuts)

    root.mainloop()


if __name__ == "__main__":
    main()
