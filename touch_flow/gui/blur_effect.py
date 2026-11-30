"""Native hardware background blur and translucency helper for Linux compositors."""

from __future__ import annotations

import ctypes
import os
import sys
from typing import Optional
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtGui import QRegion
from PySide6.QtWidgets import QWidget


def enable_window_blur(widget: QWidget) -> bool:
    """Enable native hardware background blur behind a translucent Qt window.
    
    Supports KDE Plasma KWin (Wayland & X11) via libKF6WindowSystem / libKF5WindowSystem.
    Gracefully falls back to Qt translucent compositing if native blur library is unavailable.
    """
    # 1. Enable Qt translucent background attribute
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    # Ensure window handle is created
    widget.winId()
    qwin = widget.windowHandle()
    if not qwin:
        return False

    # 2. KDE Plasma / KWin hardware blur integration
    try:
        # Register system Qt plugin paths for KWayland/KX11 window system plugins
        for p in ["/usr/lib/qt6/plugins", "/usr/lib/plugins"]:
            if os.path.exists(p) and p not in QCoreApplication.libraryPaths():
                QCoreApplication.addLibraryPath(p)

        import shiboken6

        win_ptr = shiboken6.getCppPointer(qwin)[0]

        candidates = [
            "/usr/lib/libKF6WindowSystem.so",
            "/usr/lib/libKF6WindowSystem.so.6",
            "/usr/lib/libKF5WindowSystem.so",
        ]

        for lib_path in candidates:
            if os.path.exists(lib_path):
                try:
                    lib = ctypes.CDLL(lib_path)
                    # Mangled symbol: KWindowEffects::enableBlurBehind(QWindow*, bool, const QRegion&)
                    sym = "_ZN14KWindowEffects16enableBlurBehindEP7QWindowbRK7QRegion"
                    if hasattr(lib, sym):
                        fn = getattr(lib, sym)
                        fn.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_void_p]
                        fn.restype = None
                        region = QRegion()
                        reg_ptr = shiboken6.getCppPointer(region)[0]
                        fn(win_ptr, True, reg_ptr)
                        return True
                except Exception:
                    continue
    except Exception:
        pass

    return False
