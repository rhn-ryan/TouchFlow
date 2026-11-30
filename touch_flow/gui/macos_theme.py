"""macOS Sonoma / Sequoia Dark Mode stylesheet and visual theme definitions."""

MACOS_DARK_QSS = """
QMainWindow {
    background-color: #1e1e1e;
    color: #f5f5f7;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
}

QWidget {
    color: #f5f5f7;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
}

/* Header & Segmented Pill Control */
QFrame#headerBar {
    background-color: #252528;
    border-bottom: 1px solid #333336;
    padding: 10px 16px;
}

QFrame#segmentedBar {
    background-color: #18181a;
    border-radius: 8px;
    padding: 2px;
}

QPushButton.segmentBtn {
    background-color: transparent;
    color: #a1a1a6;
    border: none;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 500;
    font-size: 12px;
}

QPushButton.segmentBtn:hover {
    color: #ffffff;
    background-color: rgba(255, 255, 255, 0.05);
}

QPushButton.segmentBtn:checked, QPushButton.segmentBtn[active="true"] {
    background-color: #3a3a3c;
    color: #ffffff;
    font-weight: 600;
}

/* Gestures List & Card Items */
QScrollArea {
    background-color: transparent;
    border: none;
}

QFrame.macosRow {
    background-color: #252528;
    border: 1px solid #333336;
    border-radius: 10px;
    padding: 8px 12px;
}

QFrame.macosRow:hover {
    background-color: #2c2c30;
    border-color: #444448;
}

QFrame.macosRow[selected="true"] {
    background-color: #2a3342;
    border-color: #0a84ff;
}

/* Badges */
QLabel.badge {
    background-color: rgba(255, 255, 255, 0.08);
    color: #98989d;
    border-radius: 4px;
    padding: 2px 6px;
    font-size: 11px;
    font-weight: 600;
}

/* Dropdown Combos */
QComboBox {
    background-color: #2c2c2e;
    color: #f5f5f7;
    border: 1px solid #3a3a3c;
    border-radius: 6px;
    padding: 5px 12px;
    font-size: 12px;
}

QComboBox:hover {
    border-color: #0a84ff;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox QAbstractItemView {
    background-color: #252528;
    color: #f5f5f7;
    border: 1px solid #3a3a3c;
    border-radius: 6px;
    selection-background-color: #0a84ff;
    selection-color: #ffffff;
    padding: 4px;
}

/* Push Buttons */
QPushButton {
    background-color: #2c2c2e;
    color: #f5f5f7;
    border: 1px solid #3a3a3c;
    border-radius: 7px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #3a3a3c;
    border-color: #48484a;
}

QPushButton:pressed {
    background-color: #242426;
}

QPushButton.primaryBtn {
    background-color: #0071e3;
    color: #ffffff;
    border: 1px solid #0077ed;
    font-weight: 600;
}

QPushButton.primaryBtn:hover {
    background-color: #0077ed;
}

QPushButton.primaryBtn:pressed {
    background-color: #0062c4;
}

/* Bottom Action Bar */
QFrame#bottomBar {
    background-color: #252528;
    border-top: 1px solid #333336;
    padding: 10px 18px;
}

/* Line Edit & Key Sequence */
QLineEdit, QKeySequenceEdit {
    background-color: #2c2c2e;
    color: #f5f5f7;
    border: 1px solid #3a3a3c;
    border-radius: 6px;
    padding: 6px 10px;
}

QLineEdit:focus, QKeySequenceEdit:focus {
    border-color: #0a84ff;
}
"""
