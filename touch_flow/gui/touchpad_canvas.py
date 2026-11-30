"""macOS-inspired photorealistic Trackpad Visualizer widget."""

from __future__ import annotations

import math
from typing import Optional
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


class TouchpadCanvas(QWidget):
    """Photorealistic Apple-inspired trackpad preview widget with fluid animation."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(240, 170)
        self.setMaximumWidth(320)

        # State
        self.active_gesture_type = "swipe"  # swipe, pinch, hold
        self.active_fingers = 3
        self.active_direction = "up"
        self.active_title = "Mission Control"
        self.animation_step = 0.0
        self.marquee_offset = 0.0

        # Animation timer (smooth 33 FPS)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step_animation)
        self.timer.start(30)

    def set_gesture_preview(
        self,
        gesture_type: str,
        fingers: int,
        direction: Optional[str] = None,
        title: Optional[str] = None,
    ):
        """Update active gesture visualization without resetting phase if unchanged."""
        normalized_dir = direction or ""
        if (
            self.active_gesture_type == gesture_type
            and self.active_fingers == fingers
            and self.active_direction == normalized_dir
        ):
            if title:
                self.active_title = title
                self.update()
            return

        self.active_gesture_type = gesture_type
        self.active_fingers = fingers
        self.active_direction = normalized_dir
        if title:
            self.active_title = title
        self.animation_step = 0.0
        self.marquee_offset = 0.0
        self.update()

    def _step_animation(self):
        self.animation_step = (self.animation_step + 0.035) % 1.0
        self.marquee_offset += 1.2
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        margin = 18.0
        pad_rect = QRectF(
            rect.left() + margin,
            rect.top() + margin,
            rect.width() - (margin * 2.0),
            rect.height() - (margin * 2.0),
        )

        # 1. Subtle Outer Drop Shadow
        shadow_rect = QRectF(pad_rect.x(), pad_rect.y() + 4, pad_rect.width(), pad_rect.height())
        shadow_path = QPainterPath()
        shadow_path.addRoundedRect(shadow_rect, 18, 18)
        painter.fillPath(shadow_path, QColor(0, 0, 0, 80))

        # 2. Aluminum Outer Bezel (Space Gray Glass)
        bezel_path = QPainterPath()
        bezel_path.addRoundedRect(pad_rect, 18, 18)
        bezel_gradient = QLinearGradient(pad_rect.topLeft(), pad_rect.bottomLeft())
        bezel_gradient.setColorAt(0.0, QColor(55, 58, 68, 200))
        bezel_gradient.setColorAt(1.0, QColor(30, 32, 38, 200))
        painter.fillPath(bezel_path, bezel_gradient)
        painter.strokePath(bezel_path, QPen(QColor(255, 255, 255, 30), 1.2))

        # 3. Inner Frosted Glass Touchpad Surface
        inner_margin = 4.0
        surface_rect = QRectF(
            pad_rect.left() + inner_margin,
            pad_rect.top() + inner_margin,
            pad_rect.width() - (inner_margin * 2.0),
            pad_rect.height() - (inner_margin * 2.0),
        )
        surface_path = QPainterPath()
        surface_path.addRoundedRect(surface_rect, 14, 14)

        surface_gradient = QLinearGradient(surface_rect.topLeft(), surface_rect.bottomRight())
        surface_gradient.setColorAt(0.0, QColor(36, 38, 46, 210))
        surface_gradient.setColorAt(1.0, QColor(22, 24, 28, 220))
        painter.fillPath(surface_path, surface_gradient)

        # Glass Specular Sheen
        glass_sheen = QLinearGradient(surface_rect.topLeft(), surface_rect.center())
        glass_sheen.setColorAt(0.0, QColor(255, 255, 255, 22))
        glass_sheen.setColorAt(0.5, QColor(255, 255, 255, 6))
        glass_sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillPath(surface_path, glass_sheen)

        painter.strokePath(surface_path, QPen(QColor(255, 255, 255, 20), 1.0))

        # 4. Subtle Bottom Click Zone Divider Line
        center_x = surface_rect.center().x()
        bottom_y = surface_rect.bottom()
        painter.setPen(QPen(QColor(42, 42, 48), 1.0))
        painter.drawLine(QPointF(center_x, bottom_y - 12), QPointF(center_x, bottom_y - 2))

        # 5. Dynamic Gesture Motion
        cx = surface_rect.center().x()
        cy = surface_rect.center().y() + 6.0

        offset_x = 0.0
        offset_y = 0.0
        scale = 1.0
        pulse = 0.0

        sin_val = math.sin(self.animation_step * math.pi)
        if self.active_gesture_type == "swipe":
            delta = sin_val * 42.0
            if self.active_direction == "up":
                offset_y = -delta
            elif self.active_direction == "down":
                offset_y = delta
            elif self.active_direction == "left":
                offset_x = -delta
            elif self.active_direction == "right":
                offset_x = delta
        elif self.active_gesture_type == "pinch":
            delta = sin_val * 0.45
            if self.active_direction == "out":
                scale = 1.0 + delta
            elif self.active_direction == "in":
                scale = 1.0 - (delta * 0.5)
        elif self.active_gesture_type == "hold":
            pulse = sin_val * 5.0

        # 6. Render Fluid Multi-Touch Contact Points (Apple Turquoise / Cyan Glow)
        num_fingers = max(1, min(self.active_fingers, 5))
        radius = 12.0 if num_fingers < 5 else 10.0
        spacing = (36.0 if num_fingers < 5 else 28.0) * scale

        start_x = cx + offset_x - ((num_fingers - 1) * spacing / 2.0)
        for i in range(num_fingers):
            fx = start_x + (i * spacing)
            fy = cy + offset_y

            # Outer Ripple Aura
            radial_aura = QRadialGradient(QPointF(fx, fy), radius + 12.0 + pulse)
            radial_aura.setColorAt(0.0, QColor(10, 132, 255, 90))
            radial_aura.setColorAt(0.6, QColor(10, 132, 255, 30))
            radial_aura.setColorAt(1.0, QColor(10, 132, 255, 0))
            painter.setBrush(QBrush(radial_aura))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(fx, fy), radius + 12.0 + pulse, radius + 12.0 + pulse)

            # Core Finger Disc
            disc_gradient = QRadialGradient(QPointF(fx, fy), radius)
            disc_gradient.setColorAt(0.0, QColor(255, 255, 255, 250))
            disc_gradient.setColorAt(0.5, QColor(90, 200, 250, 240))
            disc_gradient.setColorAt(1.0, QColor(10, 132, 255, 220))
            painter.setBrush(QBrush(disc_gradient))
            painter.setPen(QPen(QColor(255, 255, 255, 200), 1.5))
            painter.drawEllipse(QPointF(fx, fy), radius, radius)

        # 7. Sleek Apple-Style Electrical Marquee Pill Banner
        header_text = f"{self.active_fingers}-Finger {self.active_gesture_type.capitalize()}"
        if self.active_direction:
            header_text += f" {self.active_direction.capitalize()}"
        if self.active_title:
            header_text = f"{self.active_title} • {header_text}"

        pill_rect = QRectF(surface_rect.left() + 16, surface_rect.top() + 10, surface_rect.width() - 32, 26)
        pill_path = QPainterPath()
        pill_path.addRoundedRect(pill_rect, 13, 13)
        painter.fillPath(pill_path, QColor(14, 15, 18, 220))
        painter.strokePath(pill_path, QPen(QColor(255, 255, 255, 30), 1.0))

        painter.setPen(QColor(235, 235, 240))
        font = QFont("Noto Sans", 9, QFont.Medium)
        painter.setFont(font)
        fm = painter.fontMetrics()
        text_w = fm.horizontalAdvance(header_text)
        avail_w = pill_rect.width() - 16

        if text_w <= avail_w:
            painter.drawText(pill_rect, Qt.AlignCenter, header_text)
        else:
            # Electrical marquee banner scrolling effect
            painter.save()
            painter.setClipPath(pill_path)
            cycle_len = text_w + 50.0
            shift = self.marquee_offset % cycle_len
            x_pos = pill_rect.left() + 12.0 - shift
            y_pos = pill_rect.top() + (pill_rect.height() + fm.ascent() - fm.descent()) / 2.0
            painter.drawText(QPointF(x_pos, y_pos), header_text)
            painter.drawText(QPointF(x_pos + cycle_len, y_pos), header_text)
            painter.restore()
