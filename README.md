# Auto Typer by Cirwilius

🆓 **100% GRATUITO E ILIMITADO** - Sin restricciones, sin límites, sin pagos.

Una herramienta de auto-escritura (auto typer) completa escrita en Python con interfaz gráfica moderna, completamente libre y de código abierto.

## ✨ Características Principales

### 🎯 Funcionalidad Core
- **Múltiples métodos de escritura:**
  - **SendKeys** - Simula pulsaciones reales de teclas (más natural, detectable como entrada humana)
  - **Ctrl+V** - Copia al portapapeles y pega (más rápido para textos largos)
- **Configuración por entrada:** Cada texto puede tener su propio delay, variación aleatoria y repeticiones
- **Repeticiones globales:** Ejecuta el ciclo completo N veces (0 = infinito)
- **Variación aleatoria:** Añade humanidad al typing con delays aleatorios

### 🔍 OCR y Lectura de Pantalla
- **OCR Integrado** - Extrae texto de imágenes y pantalla (Tesseract/Windows OCR)
- **Lector de pantalla** - Captura y lee texto de cualquier ventana
- **Detección de texto en imágenes** - Convierte capturas a texto editable

### 🖱️ Contador de Clics del Mouse
- **Registro de clics** - Cuenta clics izquierdos, derechos y centrales
- **Estadísticas en tiempo real** - Clics por minuto, totales, por sesión
- **Exportar datos** - Guarda estadísticas en CSV/JSON
- **Hotkeys para control** - Iniciar/pausar/reiniciar contador

### ⌨️ Atajos de Texto (Text Shortcuts)
- **Expansión de abreviaturas** - Escribe "addr" → se expande a tu dirección completa
- **Plantillas dinámicas** - Variables de fecha, hora, portapapeles, contadores
- **Activación por hotkey o delimitador** - Espacio, Tab, Enter, o combinación personalizada
- **Importar/Exportar** - Comparte tus shortcuts en JSON

### ⌨️ Teclas de Acceso Rápido (Hotkeys)
- **F9** - Iniciar / Detener auto-typing
- **F10** - Pausar / Reanudar auto-typing
- **F11** - Iniciar / Detener contador de clics
- **F12** - Activar / Desactivar text shortcuts
- Totalmente personalizables desde la configuración

### 💾 Gestión de Perfiles
- **Guardar/Cargar configuración** (JSON)
- **Importar/Exportar entradas** (JSON o TXT)
- **Entradas desde archivo de texto** (una línea = una entrada)
- **Perfiles completos** - Auto-typing + OCR + Clics + Shortcuts en un archivo

### 🖥️ Interfaz y Usabilidad
- Interfaz moderna con pestañas (Auto Typer, OCR, Mouse Counter, Shortcuts, Configuración, Acerca de)
- Lista de entradas con vista previa, edición, reordenamiento
- Menú contextual (click derecho)
- Barra de progreso y estado en tiempo real
- **Minimizar a bandeja del sistema** (system tray)
- Inicio minimizado opcional

### ⚙️ Configuración Avanzada
- Delay antes de iniciar (para cambiar de ventana)
- Idioma del teclado
- Opciones de inicio automático
- Guardado automático de última sesión

## 📋 Requisitos

- **Python 3.8+**
- Windows 10/11 (para hotkeys globales y bandeja del sistema)

## 🚀 Instalación Rápida

```bash
# 1. Clona o descarga los archivos
# 2. Instala dependencias
pip install -r requirements.txt

# 3. Ejecuta
python auto_typer.py
```

O simplemente ejecuta `run_auto_typer.bat` o `Run-AutoTyper.ps1` (instalan dependencias automáticamente).

## 📦 Dependencias

| Librería | Uso |
|----------|-----|
| `pynput` | Control de teclado/mouse a bajo nivel |
| `keyboard` | Hotkeys globales del sistema |
| `pyperclip` | Acceso al portapapeles |
| `pystray` | Icono en bandeja del sistema |
| `pillow` | Generación de icono para bandeja / Procesamiento de imágenes |
| `pytesseract` | OCR (Tesseract wrapper) |
| `opencv-python` | Procesamiento de imágenes para OCR |
| `mss` | Captura de pantalla rápida |

## ⌨️ Uso Básico

1. **Añade textos** → Click en "[+] Añadir" o "[I] Importar"
2. **Configura delays** → Ajusta delay global o por entrada
3. **Elige método** → SendKeys (natural) o Ctrl+V (rápido)
4. **Presiona F9** → Cambia a la ventana objetivo (tienes 3s por defecto)
5. **F10 para pausar** → F9 para detener completamente

## 📁 Estructura de Archivos

```
auto_typer.py          # Aplicación principal
requirements.txt       # Dependencias Python
run_auto_typer.bat     # Launcher para Windows (batch)
Run-AutoTyper.ps1      # Launcher para Windows (PowerShell)
README.md              # Este archivo
icon.ico               # Icono de la aplicación
autotyper_settings.json # Configuración guardada (auto-generado)
```

## 💾 Formato de Perfiles (JSON)

```json
[
  {
    "text": "Hola mundo
Segunda línea",
    "delay": 0.05,
    "variation": 0.02,
    "repeat": 3
  },
  {
    "text": "Otra entrada",
    "delay": 0.1,
    "variation": 0.05,
    "repeat": 1
  }
]
```

## 📝 Formato de Texto Plano (TXT)

```
Primera línea de texto
Segunda entrada
Tercera entrada con múltiples
líneas si usas el diálogo de añadir
```

## 🔨 Compilar a Ejecutable (Opcional)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --icon=icon.ico --name "AutoTyperByCirwilius" auto_typer.py
```

El ejecutable estará en `dist/AutoTyperByCirwilius.exe`

## 📄 Licencia

**MIT License** - Uso libre para fines educativos, personales y comerciales.

## ⚠️ Notas

- **Requiere permisos de administrador** para hotkeys globales en algunas configuraciones de Windows
- **Antivirus** puede detectar `keyboard` y `pynput` como falsos positivos (son librerías legítimas de automatización)
- Para mejor compatibilidad, ejecuta como administrador si las hotkeys no funcionan

## 🗺️ Próximas Mejoras (Roadmap)

- [ ] Grabación de macros
- [ ] Soporte para Linux/macOS
- [ ] Temas oscuros/claros
- [ ] Portable mode (sin instalación)
- [ ] Nube de sincronización de perfiles
- [ ] Plugin system para extensiones

---

**Auto Typer by Cirwilius** - *Tu herramienta de auto-typing libre, gratuita e ilimitada*  
Desarrollado con ❤️ por Cirwilius
