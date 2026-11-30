"""Tests for glassy translucent theme and compositor blur integration."""

import os
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

from touch_flow.gui.blur_effect import enable_window_blur
from touch_flow.gui.macos_theme import MACOS_DARK_QSS
from touch_flow.gui.main_window import TouchFlowMainWindow


@pytest.fixture(scope="session")
def qapp():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_macos_glass_stylesheet_contents():
    """Verify stylesheet contains frosted glass translucent properties."""
    assert "rgba(" in MACOS_DARK_QSS
    assert "centralWidget" in MACOS_DARK_QSS
    assert "macosRow" in MACOS_DARK_QSS
    assert "segmentedBar" in MACOS_DARK_QSS
    assert "tipCard" in MACOS_DARK_QSS


def test_enable_window_blur_safe(qapp):
    """Verify enable_window_blur sets WA_TranslucentBackground and executes without crashing."""
    widget = QWidget()
    result = enable_window_blur(widget)
    assert widget.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground) is True
    assert isinstance(result, bool)


def test_main_window_translucent_attribute(qapp):
    """Verify TouchFlowMainWindow starts with WA_TranslucentBackground enabled."""
    win = TouchFlowMainWindow()
    assert win.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground) is True
    assert win.centralWidget().objectName() == "centralWidget"
    win.close()
