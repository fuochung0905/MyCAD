# -*- coding: utf-8 -*-
"""
MyCAD Plugin Manager: APPLOAD & NETLOAD Engine
Enables dynamic loading of external Python plugins and extensions at runtime without restarting CAD.
"""

from __future__ import annotations
import importlib.util
import os
import sys
from dataclasses import dataclass
from typing import Callable, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..ui.main_window import MainWindow
    from core.document import CADDocument
    from ..commands.command_manager import CommandManager


@dataclass
class PluginInfo:
    filepath: str
    name: str
    author: str = "Unknown"
    version: str = "1.0.0"
    description: str = ""
    loaded: bool = False


class CADAppContext:
    """Context object passed to external plugins for registering commands and UI buttons."""

    def __init__(self, main_win: MainWindow):
        self.main_win = main_win
        self.doc: CADDocument = main_win.doc
        self.cmd_mgr: CommandManager = main_win.cmd_mgr

    def register_command(self, cmd_name: str, handler: Callable[..., None], tooltip: str = ""):
        """Registers a new CLI command and toolbar button dynamically."""
        self.main_win.register_custom_command(cmd_name, handler, tooltip)

    def log(self, message: str, error: bool = False):
        self.main_win.console.log(message, error=error)


class PluginManager:
    """Manages discovery, loading, and life cycle of external plugins (APPLOAD / NETLOAD)."""

    def __init__(self, main_win: MainWindow):
        self.main_win = main_win
        self.context = CADAppContext(main_win)
        self.loaded_plugins: dict[str, PluginInfo] = {}

    def load_plugin(self, filepath: str) -> tuple[bool, str]:
        """Loads and executes a plugin dynamically from disk."""
        filepath = os.path.abspath(filepath)
        if not os.path.exists(filepath):
            return False, f"File not found: {filepath}"

        module_name = f"mycad_plugin_{os.path.splitext(os.path.basename(filepath))[0]}"

        try:
            spec = importlib.util.spec_from_file_location(module_name, filepath)
            if not spec or not spec.loader:
                return False, "Failed to create module specification"

            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)

            # Check for initialize function
            if hasattr(module, "initialize"):
                module.initialize(self.context)
            elif hasattr(module, "load"):
                module.load(self.context)
            else:
                return False, "Plugin does not define an 'initialize(cad_context)' function."

            info = PluginInfo(
                filepath=filepath,
                name=getattr(module, "__plugin_name__", os.path.basename(filepath)),
                author=getattr(module, "__author__", "Community"),
                version=getattr(module, "__version__", "1.0"),
                description=getattr(module, "__description__", "External CAD Plugin"),
                loaded=True
            )
            self.loaded_plugins[filepath] = info
            self.main_win.console.log(f"Successfully loaded plugin: {info.name} v{info.version}")
            return True, f"Loaded {info.name} successfully."

        except Exception as e:
            err_msg = f"Error loading plugin '{filepath}': {str(e)}"
            self.main_win.console.log(err_msg, error=True)
            return False, err_msg
