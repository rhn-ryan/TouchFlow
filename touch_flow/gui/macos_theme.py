"""macOS Sonoma / Sequoia Frosted Glass Dark Mode stylesheet and visual theme definitions."""

MACOS_DARK_QSS = """
QMainWindow {
    background-color: rgba(20, 22, 28, 0.78);
    color: #f5f5f7;
    font-family: "Noto Sans", "Cantarell", "DejaVu Sans", "Segoe UI", sans-serif;
}

QWidget {
    color: #f5f5f7;
    font-family: "Noto Sans", "Cantarell", "DejaVu Sans", "Segoe UI", sans-serif;
}

QWidget#centralWidget {
    background-color: transparent;
}

/* Glass Header Bar */
QFrame#headerBar {
    background-color: rgba(28, 30, 38, 0.65);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    padding: 12px 20px;
}

/* Glass Segmented Pill Control */
QFrame#segmentedBar {
    background-color: rgba(0, 0, 0, 0.35);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 9px;
    padding: 3px;
}

QPushButton.segmentBtn {
    background-color: transparent;
    color: #a1a1a6;
    border: none;
    border-radius: 7px;
    padding: 6px 14px;
    font-weight: 500;
    font-size: 12px;
}

QPushButton.segmentBtn:hover {
    color: #ffffff;
    background-color: rgba(255, 255, 255, 0.08);
}

QPushButton.segmentBtn:checked, QPushButton.segmentBtn[active="true"] {
    background-color: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.20);
    color: #ffffff;
    font-weight: 600;
}

/* Gestures List & Frosted Glass Card Items */
QScrollArea {
    background-color: transparent;
    border: none;
}

QFrame.macosRow {
    background-color: rgba(255, 255, 255, 0.045);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 12px;
    padding: 10px 14px;
}

QFrame.macosRow:hover {
    background-color: rgba(255, 255, 255, 0.085);
    border: 1px solid rgba(255, 255, 255, 0.22);
}

QFrame.macosRow[selected="true"] {
    background-color: rgba(10, 132, 255, 0.16);
    border: 1px solid rgba(10, 132, 255, 0.70);
}

/* Glass Badges */
QLabel.badge {
    background-color: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #d1d1d6;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

/* Glass Dropdown Combos */
QComboBox {
    background-color: rgba(255, 255, 255, 0.06);
    color: #f5f5f7;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 8px;
    padding: 5px 20px 5px 8px;
    font-size: 11.5px;
}

QComboBox:hover {
    background-color: rgba(255, 255, 255, 0.10);
    border-color: rgba(10, 132, 255, 0.7);
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox QAbstractItemView {
    background-color: rgba(28, 30, 36, 0.95);
    color: #f5f5f7;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 8px;
    selection-background-color: #0a84ff;
    selection-color: #ffffff;
    padding: 6px;
}

/* Glass Push Buttons */
QPushButton {
    background-color: rgba(255, 255, 255, 0.06);
    color: #f5f5f7;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton.iconBtn {
    padding: 0px;
    margin: 0px;
    min-width: 28px;
    max-width: 28px;
    min-height: 28px;
    max-height: 28px;
    border-radius: 6px;
    font-size: 13px;
    font-weight: bold;
    text-align: center;
}

QPushButton.rowEditBtn {
    background-color: rgba(10, 132, 255, 0.14);
    color: #38bdf8;
    border: 1px solid rgba(10, 132, 255, 0.40);
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton.rowEditBtn:hover {
    background-color: rgba(10, 132, 255, 0.28);
    color: #ffffff;
    border-color: #0a84ff;
}

QPushButton.rowDupBtn {
    background-color: rgba(255, 255, 255, 0.08);
    color: #e4e4e7;
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 500;
}

QPushButton.rowDupBtn:hover {
    background-color: rgba(255, 255, 255, 0.16);
    color: #ffffff;
    border-color: rgba(255, 255, 255, 0.30);
}

QPushButton.rowDelBtn {
    background-color: rgba(239, 68, 68, 0.14);
    color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.40);
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton.rowDelBtn:hover {
    background-color: rgba(239, 68, 68, 0.28);
    color: #ffffff;
    border-color: #ef4444;
}

QPushButton:hover {
    background-color: rgba(255, 255, 255, 0.12);
    border-color: rgba(255, 255, 255, 0.25);
}

QPushButton:pressed {
    background-color: rgba(0, 0, 0, 0.25);
    border-color: rgba(255, 255, 255, 0.08);
}

QPushButton.segmentBtn:pressed {
    background-color: rgba(255, 255, 255, 0.24);
}

QPushButton.rowEditBtn:pressed {
    background-color: rgba(10, 132, 255, 0.45);
}

QPushButton.rowDupBtn:pressed {
    background-color: rgba(255, 255, 255, 0.25);
}

QPushButton.rowDelBtn:pressed {
    background-color: rgba(239, 68, 68, 0.45);
}

QPushButton.primaryBtn {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(10, 132, 255, 0.95), stop:1 rgba(0, 105, 230, 0.95));
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.30);
    font-weight: 600;
}

QPushButton.primaryBtn:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(30, 150, 255, 1.0), stop:1 rgba(10, 120, 245, 1.0));
    border-color: rgba(255, 255, 255, 0.45);
}

QPushButton.primaryBtn:pressed {
    background-color: #0056b3;
}

/* Bottom Glass Action Bar */
QFrame#bottomBar {
    background-color: rgba(24, 26, 32, 0.65);
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding: 10px 20px;
}

/* Tip & Info Card */
QFrame#tipCard {
    background-color: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 12px;
    padding: 12px;
}

/* Glass Scrollbars */
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 4px 0 4px 0;
}

QScrollBar::handle:vertical {
    background: rgba(255, 255, 255, 0.18);
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: rgba(255, 255, 255, 0.32);
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* Line Edit & Key Sequence */
QLineEdit, QKeySequenceEdit {
    background-color: rgba(0, 0, 0, 0.25);
    color: #f5f5f7;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 7px;
    padding: 6px 12px;
}

QLineEdit:focus, QKeySequenceEdit:focus {
    border-color: #0a84ff;
    background-color: rgba(0, 0, 0, 0.35);
}
"""
