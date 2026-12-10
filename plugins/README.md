# Auto Typer Plugins

This folder contains plugins for **Auto Typer by Cirwilius**.

## Plugin Structure

Each plugin is a folder inside `plugins/`:

```
plugins/
  my_plugin/
    plugin.json       # Metadata (name, version, author, description)
    plugin.py         # Plugin code (must define a Plugin subclass)
```

## plugin.json

```json
{
  "name": "My Plugin",
  "version": "1.0.0",
  "author": "Your Name",
  "description": "What your plugin does"
}
```

## plugin.py

Your plugin must subclass `Plugin` from `__main__`:

```python
try:
    from __main__ import Plugin
except ImportError:
    class Plugin:
        name = "Base"
        version = "1.0.0"
        description = ""
        author = ""
        enabled = True
        def __init__(self, app=None):
            self.app = app
            self.is_active = False
        def initialize(self):
            self.is_active = True
        def shutdown(self):
            self.is_active = False


class MyPlugin(Plugin):
    def __init__(self, app=None):
        super().__init__(app)
        self.name = "My Plugin"
        self.version = "1.0.0"
        self.description = "My custom plugin"
        self.author = "Your Name"

    def initialize(self):
        super().initialize()
        # Called when the plugin is loaded

    def shutdown(self):
        super().shutdown()
        # Called when the plugin is unloaded

    def on_typing_start(self, entry):
        # Called before auto-typing starts
        # entry: dict with 'text', 'delay', 'variation', 'repeat'
        pass

    def on_typing_finish(self):
        # Called after auto-typing finishes
        pass

    def on_macro_record(self, action):
        # Called when a macro action is recorded
        # action: dict with 'action_type', 'timestamp', 'data'
        pass

    def on_macro_play(self, action):
        # Called when a macro action is played
        pass

    def on_hotkey(self, hotkey_name):
        # Called when a hotkey is pressed
        # hotkey_name: 'typer_start_stop', 'typer_pause_resume', etc.
        pass

    def get_settings_widget(self, parent):
        # Return a ttk Frame with your plugin's settings UI
        # parent: the parent tkinter widget
        frame = ttk.LabelFrame(parent, text="My Plugin", padding=10)
        ttk.Label(frame, text="Hello from my plugin!").pack()
        return frame
```

## Lifecycle

1. **Discovery** - Plugins are found by scanning this folder for `plugin.json`
2. **Loading** - Select a plugin in the Plugins tab and click `[Activar]`
3. **Execution** - Event hooks are called automatically during app operation
4. **Unloading** - Click `[Desactivar]` or close the app

## Example Plugin

Click `[Crear Ejemplo]` in the Plugins tab to generate a working example plugin.