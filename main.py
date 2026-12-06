# -*- coding: utf-8 -*-
"""
MyCAD Studio Entry Point
Launches the CAD application.
"""

import sys
import os

# Fix WSL2 / Linux Mesa Zink & EGL hardware driver incompatibility
if sys.platform.startswith("linux"):
    os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
    os.environ.setdefault("MESA_LOADER_DRIVER_OVERRIDE", "llvmpipe")

# Ensure package import resolution
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from PySide6 import QtCore, QtGui, QtWidgets
from ui.main_window import MainWindow


def main():
    os.environ["QT_LOGGING_RULES"] = "qt.gui.fonts.warning=false;qt.text.font.warning=false;qt.core.font.warning=false;*.warning=false"
    QtCore.QLoggingCategory.setFilterRules("qt.gui.fonts.warning=false\nqt.text.font.warning=false\nqt.core.font.warning=false\n*.warning=false")

    if hasattr(QtCore, "qVersion") and QtCore.qVersion().startswith("5"):
        if hasattr(QtCore.Qt.ApplicationAttribute, "AA_EnableHighDpiScaling"):
            QtCore.QCoreApplication.setAttribute(QtCore.Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
        if hasattr(QtCore.Qt.ApplicationAttribute, "AA_UseHighDpiPixmaps"):
            QtCore.QCoreApplication.setAttribute(QtCore.Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    # Configure default OpenGL surface format
    fmt = QtGui.QSurfaceFormat()
    fmt.setDepthBufferSize(24)
    fmt.setStencilBufferSize(8)
    fmt.setSamples(4)
    QtGui.QSurfaceFormat.setDefaultFormat(fmt)

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("MyCAD Studio")
    app.setOrganizationName("CAD Team")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
