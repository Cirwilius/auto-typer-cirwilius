#!/usr/bin/env python3
"""
Auto Typer by Cirwilius - Free & Unlimited Auto Typing Tool
Features:
- Multiple text entries with individual settings
- Configurable typing speed and delays
- Hotkey support (F9 to start/stop, F10 to pause/resume)
- Multiple typing methods (SendKeys, Ctrl+V paste)
- System tray support
- Save/Load profiles (JSON)
- Random delay variation for natural typing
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
import pystray
from PIL import Image, ImageDraw
import ctypes
from ctypes import wintypes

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

class AutoTyperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Typer by Cirwilius")
        self.root.geometry("800x650")
        self.root.minsize(700, 550)
        try:
            self.root.iconbitmap(default="icon.ico")
        except:
            pass
        self.core = AutoTyperCore()
        self.core.on_typing_finished = self.on_typing_finished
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
        self.tab_main = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_main, text="Auto Typer")
        self.create_main_tab()
        self.tab_settings = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_settings, text="Configuración")
        self.create_settings_tab()
        self.tab_about = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_about, text="Acerca de")
        self.create_about_tab()
        
    def create_main_tab(self):
        control_frame = ttk.LabelFrame(self.tab_main, text="Controles", padding=10)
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
        entries_frame = ttk.LabelFrame(self.tab_main, text="Entradas de Texto", padding=10)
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
                self.entries_tree.column(col, width=300)
            else:
                self.entries_tree.column(col, width=100, anchor=tk.CENTER)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.entries_tree.yview)
        self.entries_tree.configure(yscrollcommand=scrollbar.set)
        self.entries_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.entries_tree.bind("<Double-1>", lambda e: self.edit_entry())
        self.entries_tree.bind("<Delete>", lambda e: self.delete_entry())
        self.create_context_menu()
        quick_frame = ttk.LabelFrame(self.tab_main, text="Configuración Rápida", padding=10)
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
        
    def create_settings_tab(self):
        hotkey_frame = ttk.LabelFrame(self.tab_settings, text="Teclas de Acceso Rápido", padding=10)
        hotkey_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(hotkey_frame, text="Iniciar/Detener:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.hotkey_start_var = tk.StringVar(value="f9")
        ttk.Entry(hotkey_frame, textvariable=self.hotkey_start_var, width=15).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Button(hotkey_frame, text="Cambiar", command=lambda: self.change_hotkey("start")).grid(row=0, column=2, padx=5, pady=5)
        ttk.Label(hotkey_frame, text="Pausar/Reanudar:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.hotkey_pause_var = tk.StringVar(value="f10")
        ttk.Entry(hotkey_frame, textvariable=self.hotkey_pause_var, width=15).grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Button(hotkey_frame, text="Cambiar", command=lambda: self.change_hotkey("pause")).grid(row=1, column=2, padx=5, pady=5)
        startup_frame = ttk.LabelFrame(self.tab_settings, text="Opciones de Inicio", padding=10)
        startup_frame.pack(fill=tk.X, padx=10, pady=10)
        self.minimize_tray_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(startup_frame, text="Minimizar a bandeja del sistema al cerrar", variable=self.minimize_tray_var).pack(anchor=tk.W, pady=2)
        self.start_minimized_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(startup_frame, text="Iniciar minimizado en bandeja", variable=self.start_minimized_var).pack(anchor=tk.W, pady=2)
        self.auto_start_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(startup_frame, text="Iniciar auto-typing automáticamente al abrir", variable=self.auto_start_var).pack(anchor=tk.W, pady=2)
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
        • Soporte para teclas de acceso rápido (hotkeys)
        • Delay configurable con variación aleatoria
        • Múltiples entradas de texto con configuración individual
        • Repetición de entradas y ciclos globales (0 = infinito)
        • Minimizado a bandeja del sistema
        • Guardar/cargar perfiles (JSON)
        • Interfaz moderna y fácil de usar
        • Código abierto y portable
        
        Teclas por defecto:
        • F9 - Iniciar/Detener
        • F10 - Pausar/Reanudar
        
        Métodos de escritura:
        • SendKeys: Simula pulsaciones reales de teclas (más natural)
        • Ctrl+V: Copia al portapapeles y pega (más rápido para textos largos)
        
        Librerías utilizadas:
        • tkinter - Interfaz gráfica
        • pynput - Control de teclado/mouse
        • keyboard - Hotkeys globales
        • pyperclip - Portapapeles
        • pystray - Bandeja del sistema
        • PIL/Pillow - Imagen para bandeja
        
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
        
    def show_context_menu(self, event):
        item = self.entries_tree.identify_row(event.y)
        if item:
            self.entries_tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
            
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
            keyboard.add_hotkey(self.hotkey_start_var.get(), self.hotkey_start_stop)
            keyboard.add_hotkey(self.hotkey_pause_var.get(), self.hotkey_pause_resume)
        except Exception as e:
            print(f"Error setting up hotkeys: {e}")
            
    def hotkey_start_stop(self):
        if self.core.running:
            self.root.after(0, self.stop_typing)
        else:
            self.root.after(0, self.start_typing)
            
    def hotkey_pause_resume(self):
        if self.core.running:
            self.root.after(0, self.pause_typing)
            
    def change_hotkey(self, which):
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Cambiar tecla - {'Iniciar/Detener' if which == 'start' else 'Pausar/Reanudar'}")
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
                    if which == "start":
                        keyboard.remove_hotkey(self.hotkey_start_var.get())
                        self.hotkey_start_var.set(new_hotkey)
                        keyboard.add_hotkey(new_hotkey, self.hotkey_start_stop)
                    else:
                        keyboard.remove_hotkey(self.hotkey_pause_var.get())
                        self.hotkey_pause_var.set(new_hotkey)
                        keyboard.add_hotkey(new_hotkey, self.hotkey_pause_resume)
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
                pystray.MenuItem("Iniciar/Detener (F9)", self.hotkey_start_stop),
                pystray.MenuItem("Pausar/Reanudar (F10)", self.hotkey_pause_resume),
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
        if self.tray_icon:
            self.tray_icon.stop()
        keyboard.unhook_all()
        self.root.quit()
        self.root.destroy()
        sys.exit(0)
        
    def save_settings(self):
        settings = {
            "hotkey_start": self.hotkey_start_var.get(),
            "hotkey_pause": self.hotkey_pause_var.get(),
            "method": self.method_var.get(),
            "global_delay": self.global_delay_var.get(),
            "variation": self.variation_var.get(),
            "entry_delay": self.entry_delay_var.get(),
            "repeat_count": self.repeat_var.get(),
            "startup_delay": self.startup_delay_var.get(),
            "minimize_tray": self.minimize_tray_var.get(),
            "start_minimized": self.start_minimized_var.get(),
            "auto_start": self.auto_start_var.get(),
            "keyboard_lang": self.keyboard_lang_var.get()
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
        self.hotkey_start_var.set(settings.get("hotkey_start", "f9"))
        self.hotkey_pause_var.set(settings.get("hotkey_pause", "f10"))
        self.method_var.set(settings.get("method", "sendkeys"))
        self.global_delay_var.set(settings.get("global_delay", 0.05))
        self.variation_var.set(settings.get("variation", 0.02))
        self.entry_delay_var.set(settings.get("entry_delay", 1.0))
        self.repeat_var.set(settings.get("repeat_count", 1))
        self.startup_delay_var.set(settings.get("startup_delay", 3.0))
        self.minimize_tray_var.set(settings.get("minimize_tray", True))
        self.start_minimized_var.set(settings.get("start_minimized", False))
        self.auto_start_var.set(settings.get("auto_start", False))
        self.keyboard_lang_var.set(settings.get("keyboard_lang", "auto"))
        keyboard.unhook_all()
        self.setup_hotkeys()
        self.update_method()
        self.update_global_delay()
        self.update_variation()
        self.update_entry_delay()
        self.update_repeat()
        
    def reset_settings(self):
        if messagebox.askyesno("Confirmar", "¿Restablecer toda la configuración a valores predeterminados?"):
            self.apply_settings({})
            self.core.clear_entries()
            self.refresh_entries_list()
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
    root.mainloop()

if __name__ == "__main__":
    main()
