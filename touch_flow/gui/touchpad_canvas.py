"""Touchpad visualizer widget providing real-time tactile and gesture preview."""

from __future__ import annotations

import math
from typing import Optional
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


class TouchpadCanvas(QWidget):
    """Interactive visual representation of a laptop touchpad."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(320, 220)

        # State
        self.active_gesture_type = "swipe"  # swipe, pinch, hold
        self.active_fingers = 3
        self.active_direction = "up"
        self.animation_step = 0.0

        # Animation timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step_animation)
        self.timer.start(30)

    def set_gesture_preview(self, gesture_type: str, fingers: int, direction: Optional[str] = None):
        """Update active gesture visualization."""
        self.active_gesture_type = gesture_type
        self.active_fingers = fingers
        self.active_direction = direction or ""
        self.animation_step = 0.0
        self.update()

    def _step_animation(self):
        self.animation_step = (self.animation_step + 0.04) % 1.0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        margin = 16
        pad_rect = QRectF(
            rect.left() + margin,
            rect.top() + margin,
            rect.width() - (margin * 2),
            rect.height() - (margin * 2),
        )

        # Touchpad body
        path = QPainterPath()
        path.addRoundedRect(pad_rect, 14, 14)
        pad_brush = QBrush(QColor(36, 40, 48))
        pad_pen = QPen(QColor(60, 68, 80), 1.5)
        painter.fillPath(path, pad_brush)
        painter.strokePath(path, pad_pen)

        # Bottom physical click zone indicator
        click_pen = QPen(QColor(50, 56, 68), 1)
        center_x = pad_rect.center().x()
        bottom_y = pad_rect.bottom()
        painter.setPen(click_pen)
        painter.drawLine(QPointF(center_x, bottom_y - 18), QPointF(center_x, bottom_y))

        # Center area coordinates
        cx = pad_rect.center().x()
        cy = pad_rect.center().y() - 10

        # Calculate animated finger positions based on gesture
        offset_x = 0.0
        offset_y = 0.0
        scale = 1.0

        if self.active_gesture_type == "swipe":
            delta = math.sin(self.animation_step * math.pi) * 35
            if self.active_direction == "up":
                offset_y = -delta
            elif self.active_direction == "down":
                offset_y = delta
            elif self.active_direction == "left":
                offset_x = -delta
            elif self.active_direction == "right":
                offset_x = delta
        elif self.active_gesture_type == "pinch":
            delta = math.sin(self.animation_step * math.pi) * 0.4
            if self.active_direction == "out":
                scale = 1.0 + delta
            elif self.active_direction == "in":
                scale = 1.0 - (delta * 0.5)

        # Draw finger contact points
        finger_color = QColor(0, 190, 255, 220)
        finger_pen = QPen(QColor(255, 255, 255, 200), 1.5)
        painter.setBrush(QBrush(finger_color))
        painter.setPen(finger_pen)

        radius = 12.0
        num_fingers = max(1, min(self.active_fingers, 4))
        spacing = 34.0 * scale

        start_x = cx + offset_x - ((num_fingers - 1) * spacing / 2.0)
        for i in range(num_fingers):
            fx = start_x + (i * spacing)
            fy = cy + offset_y
            painter.drawEllipse(QPointF(fx, fy), radius, radius)

        # Text label indicating active gesture
        painter.setPen(QColor(180, 190, 205))
        font = QFont("Sans-Serif", 10)
        painter.setFont(font)
        label_text = f"{self.active_fingers}-Finger {self.active_gesture_type.capitalize()}"
        if self.active_direction:
            label_text += f" ({self.active_direction.capitalize()})"
        painter.drawText(
            QRectF(pad_rect.left(), pad_rect.top() + 10, pad_rect.width(), 24),
            Qt.AlignCenter,
            label_text,
        )
