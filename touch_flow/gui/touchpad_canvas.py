"""macOS / Apple Fluid Interface Trackpad Visualizer and Interactive Playground."""

from __future__ import annotations

import math
import time
from typing import Callable, List, Optional, Tuple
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

from touch_flow.gui.audio_feedback import play_actuation_feedback, play_tactile_click


def rubberband(overshoot: float, dimension: float, constant: float = 0.55) -> float:
    """Apple WWDC standard rubber-band resistance formula."""
    if dimension <= 0:
        return 0.0
    return (overshoot * dimension * constant) / (dimension + constant * abs(overshoot))


def project_momentum(velocity: float, deceleration_rate: float = 0.998) -> float:
    """Apple WWDC exponential-decay momentum projection function."""
    return (velocity / 1000.0) * deceleration_rate / (1.0 - deceleration_rate)


class Spring2D:
    """Second-order critically damped or underdamped dynamic spring simulation."""

    def __init__(self, damping: float = 1.0, response: float = 0.35):
        self.damping = damping
        self.response = response
        self.x = 0.0
        self.y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0
        self.vx = 0.0
        self.vy = 0.0

    def set_target(self, tx: float, ty: float):
        self.target_x = tx
        self.target_y = ty

    def set_position(self, x: float, y: float):
        self.x = x
        self.y = y

    def set_velocity(self, vx: float, vy: float):
        self.vx = vx
        self.vy = vy

    def step(self, dt: float = 0.016):
        omega = 2.0 * math.pi / max(0.01, self.response)
        k = omega * omega
        c = 2.0 * self.damping * omega

        ax = -k * (self.x - self.target_x) - c * self.vx
        ay = -k * (self.y - self.target_y) - c * self.vy

        self.vx += ax * dt
        self.vy += ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt


class DynamicPillWidget(QWidget):
    """Apple Dynamic Island style floating status pill for active gesture & playground feedback."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedHeight(34)
        self.setMinimumWidth(260)
        self.title = "Ready"
        self.subtitle = "Trackpad Active"
        self.is_actuated = False
        self.pulse_phase = 0.0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)
        self.timer.start(30)

    def set_text(self, text: str):
        parts = text.split(" • ")
        if len(parts) >= 2:
            self.title = parts[0].strip()
            self.subtitle = parts[1].strip()
        else:
            self.title = text
            self.subtitle = ""
        self.update()

    def set_feedback(self, title: str, subtitle: str, actuated: bool = False):
        self.title = title
        self.subtitle = subtitle
        self.is_actuated = actuated
        self.update()

    def _step(self):
        self.pulse_phase = (self.pulse_phase + 0.08) % (2.0 * math.pi)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        radius = rect.height() / 2.0
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        # Translucent dark obsidian glass body
        fill_color = QColor(16, 18, 24, 235) if not self.is_actuated else QColor(10, 36, 24, 240)
        painter.fillPath(path, fill_color)

        # Top-edge specular catch
        border_pen = QPen(
            QColor(56, 189, 248, 70) if not self.is_actuated else QColor(52, 199, 89, 160),
            1.2,
        )
        painter.strokePath(path, border_pen)

        # Glowing status dot
        glow_alpha = int(180 + 70 * math.sin(self.pulse_phase))
        dot_color = (
            QColor(56, 189, 248, glow_alpha)
            if not self.is_actuated
            else QColor(52, 199, 89, 255)
        )
        dot_center = QPointF(rect.left() + 16, rect.center().y())

        # Halo
        painter.setBrush(QBrush(QColor(dot_color.red(), dot_color.green(), dot_color.blue(), 40)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(dot_center, 7, 7)

        # Core dot
        painter.setBrush(QBrush(dot_color))
        painter.drawEllipse(dot_center, 3.5, 3.5)

        # Content text
        painter.setFont(QFont("Noto Sans", 9, QFont.Bold))
        painter.setPen(QColor(245, 245, 247) if not self.is_actuated else QColor(52, 199, 89))
        title_rect = QRectF(rect.left() + 28, rect.top(), rect.width() - 36, rect.height())

        display_text = self.title
        if self.subtitle:
            display_text += f"   •   {self.subtitle}"

        painter.drawText(title_rect, Qt.AlignVCenter | Qt.AlignLeft, display_text)


# Backwards compatibility alias
MarqueeBannerWidget = DynamicPillWidget


class TouchpadCanvas(QWidget):
    """Photorealistic Apple Trackpad with 2nd-order spring physics and 1:1 direct manipulation playground."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(250, 180)
        self.setMaximumWidth(340)
        self.setMouseTracking(True)

        # State
        self.active_gesture_type = "swipe"  # swipe, pinch, hold
        self.active_fingers = 3
        self.active_direction = "up"
        self.active_title = "Mission Control"

        # Spring dynamics
        self.spring = Spring2D(damping=1.0, response=0.35)
        self.scale_spring = Spring2D(damping=1.0, response=0.30)
        self.scale_spring.set_position(1.0, 1.0)
        self.scale_spring.set_target(1.0, 1.0)

        # Direct manipulation / interactive state
        self.is_dragging = False
        self.press_pos: Optional[QPointF] = None
        self.drag_offset_x = 0.0
        self.drag_offset_y = 0.0
        self.motion_history: List[Tuple[float, float, float]] = []  # (t, x, y)
        self.feedback_callback: Optional[Callable[[str, str, bool], None]] = None
        self.last_actuation_time = 0.0

        # Animation cycle for idle demonstration
        self.anim_t = 0.0
        self.last_tick = time.monotonic()

        # Smooth 60 FPS update loop
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step_frame)
        self.timer.start(16)

    def set_feedback_listener(self, callback: Callable[[str, str, bool], None]):
        self.feedback_callback = callback

    def set_gesture_preview(
        self,
        gesture_type: str,
        fingers: int,
        direction: Optional[str] = None,
        title: Optional[str] = None,
    ):
        """Update active gesture preview smoothly without snapping."""
        normalized_dir = direction or ""
        self.active_gesture_type = gesture_type
        self.active_fingers = max(1, min(fingers, 5))
        self.active_direction = normalized_dir
        if title:
            self.active_title = title

        if not self.is_dragging:
            self._update_status_pill(f"{self.active_title}", f"{self.active_fingers} Fingers")

        self.update()

    def _update_status_pill(self, title: str, subtitle: str, actuated: bool = False):
        if self.feedback_callback:
            self.feedback_callback(title, subtitle, actuated)

    def _step_frame(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last_tick)
        self.last_tick = now

        if not self.is_dragging:
            # Idle demonstration: drive target smoothly using spring physics
            self.anim_t += dt * 1.5
            sin_val = math.sin(self.anim_t)
            cos_val = math.cos(self.anim_t)

            target_x = 0.0
            target_y = 0.0
            target_scale = 1.0

            if self.active_gesture_type == "swipe":
                delta = sin_val * 38.0
                if self.active_direction == "up":
                    target_y = -abs(delta)
                elif self.active_direction == "down":
                    target_y = abs(delta)
                elif self.active_direction == "left":
                    target_x = -abs(delta)
                elif self.active_direction == "right":
                    target_x = abs(delta)
            elif self.active_gesture_type == "pinch":
                delta = sin_val * 0.40
                if self.active_direction == "out":
                    target_scale = 1.0 + abs(delta)
                else:
                    target_scale = max(0.55, 1.0 - abs(delta))
            elif self.active_gesture_type == "hold":
                target_scale = 1.0 + (0.12 * abs(cos_val))

            self.spring.set_target(target_x, target_y)
            self.scale_spring.set_target(target_scale, target_scale)

            # Check if temporary actuated state timed out (after 1.2s)
            if self.last_actuation_time > 0 and (now - self.last_actuation_time) > 1.2:
                self.last_actuation_time = 0.0
                self._update_status_pill(f"{self.active_title}", f"{self.active_fingers} Fingers")

        self.spring.step(dt)
        self.scale_spring.step(dt)
        self.update()

    # --- Direct Manipulation (Touch & Pointer Events) ---

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.press_pos = event.position()
            self.drag_offset_x = 0.0
            self.drag_offset_y = 0.0
            self.motion_history = [(time.monotonic(), event.position().x(), event.position().y())]

            play_tactile_click()
            self._update_status_pill("Interactive Sandbox", "Drag to test gesture", actuated=False)
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_dragging and self.press_pos:
            pos = event.position()
            raw_dx = pos.x() - self.press_pos.x()
            raw_dy = pos.y() - self.press_pos.y()

            # Apply Apple rubber-banding at boundaries
            pad_w = self.width() - 40.0
            pad_h = self.height() - 40.0
            bound_x = pad_w * 0.35
            bound_y = pad_h * 0.35

            if abs(raw_dx) > bound_x:
                overshoot = raw_dx - (bound_x if raw_dx > 0 else -bound_x)
                eff_dx = (bound_x if raw_dx > 0 else -bound_x) + rubberband(overshoot, bound_x)
            else:
                eff_dx = raw_dx

            if abs(raw_dy) > bound_y:
                overshoot = raw_dy - (bound_y if raw_dy > 0 else -bound_y)
                eff_dy = (bound_y if raw_dy > 0 else -bound_y) + rubberband(overshoot, bound_y)
            else:
                eff_dy = raw_dy

            self.drag_offset_x = eff_dx
            self.drag_offset_y = eff_dy

            # Set live position 1:1 on the spring
            self.spring.set_position(eff_dx, eff_dy)
            self.spring.set_target(eff_dx, eff_dy)

            # Record timestamped point for release velocity calculation
            now = time.monotonic()
            self.motion_history.append((now, pos.x(), pos.y()))
            if len(self.motion_history) > 8:
                self.motion_history.pop(0)

            # Dynamic real-time readout
            act_dir = ""
            if abs(eff_dy) > abs(eff_dx) and abs(eff_dy) > 20:
                act_dir = "Swipe Up" if eff_dy < 0 else "Swipe Down"
            elif abs(eff_dx) > abs(eff_dy) and abs(eff_dx) > 20:
                act_dir = "Swipe Left" if eff_dx < 0 else "Swipe Right"

            desc = f"{act_dir} ({int(eff_dx):+d}, {int(eff_dy):+d})" if act_dir else "Tracking Touch"
            self._update_status_pill("Sandbox Active", desc, actuated=False)
            event.accept()

    def mouseReleaseEvent(self, event):
        if self.is_dragging:
            self.is_dragging = False

            # Compute release velocity (px/s)
            vx = 0.0
            vy = 0.0
            if len(self.motion_history) >= 2:
                t0, x0, y0 = self.motion_history[0]
                t1, x1, y1 = self.motion_history[-1]
                dt = max(0.005, t1 - t0)
                vx = (x1 - x0) / dt
                vy = (y1 - y0) / dt

            # Velocity handoff into spring
            self.spring.set_velocity(vx * 0.4, vy * 0.4)
            self.spring.set_target(0.0, 0.0)

            # Momentum projection to classify gesture actuation
            projected_x = self.drag_offset_x + project_momentum(vx, 0.99)
            projected_y = self.drag_offset_y + project_momentum(vy, 0.99)

            actuated = False
            triggered_gesture = ""

            if abs(projected_y) > abs(projected_x) and abs(projected_y) > 40:
                triggered_gesture = "Swipe Up" if projected_y < 0 else "Swipe Down"
                actuated = True
            elif abs(projected_x) > abs(projected_y) and abs(projected_x) > 40:
                triggered_gesture = "Swipe Left" if projected_x < 0 else "Swipe Right"
                actuated = True

            if actuated:
                self.last_actuation_time = time.monotonic()
                play_actuation_feedback()
                self._update_status_pill(f"Triggered: {triggered_gesture}", f"{self.active_title}", actuated=True)
            else:
                play_tactile_click()
                self._update_status_pill(f"{self.active_title}", f"{self.active_fingers} Fingers", actuated=False)

            self.press_pos = None
            event.accept()

    # --- Drawing & Photorealistic Trackpad Surface ---

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        margin = 14.0
        pad_rect = QRectF(
            rect.left() + margin,
            rect.top() + margin,
            rect.width() - (margin * 2.0),
            rect.height() - (margin * 2.0),
        )

        # 1. Subtle Outer Ambient Drop Shadow
        shadow_rect = QRectF(pad_rect.x(), pad_rect.y() + 4, pad_rect.width(), pad_rect.height())
        shadow_path = QPainterPath()
        shadow_path.addRoundedRect(shadow_rect, 18, 18)
        painter.fillPath(shadow_path, QColor(0, 0, 0, 90))

        # 2. Aluminum Outer Bezel (Space Gray Glass)
        bezel_path = QPainterPath()
        bezel_path.addRoundedRect(pad_rect, 18, 18)
        bezel_gradient = QLinearGradient(pad_rect.topLeft(), pad_rect.bottomLeft())
        bezel_gradient.setColorAt(0.0, QColor(56, 60, 72, 220))
        bezel_gradient.setColorAt(1.0, QColor(28, 30, 36, 220))
        painter.fillPath(bezel_path, bezel_gradient)

        # Specular bright edge light (light catching the top rim)
        painter.strokePath(bezel_path, QPen(QColor(255, 255, 255, 36), 1.2))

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
        surface_gradient.setColorAt(0.0, QColor(36, 38, 48, 230))
        surface_gradient.setColorAt(1.0, QColor(20, 22, 26, 240))
        painter.fillPath(surface_path, surface_gradient)

        # Subtle Glass Sheen
        glass_sheen = QLinearGradient(surface_rect.topLeft(), surface_rect.center())
        glass_sheen.setColorAt(0.0, QColor(255, 255, 255, 24))
        glass_sheen.setColorAt(0.5, QColor(255, 255, 255, 6))
        glass_sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillPath(surface_path, glass_sheen)
        painter.strokePath(surface_path, QPen(QColor(255, 255, 255, 20), 1.0))

        # Bottom Click Zone Divider Line
        center_x = surface_rect.center().x()
        bottom_y = surface_rect.bottom()
        painter.setPen(QPen(QColor(60, 62, 72), 1.0))
        painter.drawLine(QPointF(center_x, bottom_y - 10), QPointF(center_x, bottom_y - 2))

        # Subtle Watermark / Playground Cue
        painter.setFont(QFont("Noto Sans", 8))
        painter.setPen(QColor(160, 160, 175, 75))
        painter.drawText(
            QRectF(surface_rect.left(), surface_rect.bottom() - 24, surface_rect.width(), 20),
            Qt.AlignCenter,
            "Interactive Touchpad Sandbox",
        )

        # 4. Dynamic Gesture Motion from Spring Simulation
        cx = surface_rect.center().x()
        cy = surface_rect.center().y() - 4.0

        offset_x = self.spring.x
        offset_y = self.spring.y
        scale = max(0.5, self.scale_spring.x)

        # 5. Render Fluid Multi-Touch Contact Points
        num_fingers = max(1, min(self.active_fingers, 5))
        radius = (12.0 if num_fingers < 5 else 10.0)
        spacing = (36.0 if num_fingers < 5 else 28.0) * scale

        start_x = cx + offset_x - ((num_fingers - 1) * spacing / 2.0)
        is_highlighted = self.is_dragging or (self.last_actuation_time > 0)

        for i in range(num_fingers):
            fx = start_x + (i * spacing)
            fy = cy + offset_y

            # Outer Ripple Aura
            aura_radius = radius + (14.0 if not is_highlighted else 18.0)
            radial_aura = QRadialGradient(QPointF(fx, fy), aura_radius)
            if self.last_actuation_time > 0:
                radial_aura.setColorAt(0.0, QColor(52, 199, 89, 130))
                radial_aura.setColorAt(0.6, QColor(52, 199, 89, 45))
                radial_aura.setColorAt(1.0, QColor(52, 199, 89, 0))
            else:
                radial_aura.setColorAt(0.0, QColor(10, 132, 255, 110 if self.is_dragging else 75))
                radial_aura.setColorAt(0.6, QColor(10, 132, 255, 35))
                radial_aura.setColorAt(1.0, QColor(10, 132, 255, 0))

            painter.setBrush(QBrush(radial_aura))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(fx, fy), aura_radius, aura_radius)

            # Core Finger Disc
            disc_gradient = QRadialGradient(QPointF(fx, fy), radius)
            disc_gradient.setColorAt(0.0, QColor(255, 255, 255, 255))
            if self.last_actuation_time > 0:
                disc_gradient.setColorAt(0.5, QColor(140, 240, 170, 245))
                disc_gradient.setColorAt(1.0, QColor(52, 199, 89, 235))
            else:
                disc_gradient.setColorAt(0.5, QColor(90, 200, 250, 240))
                disc_gradient.setColorAt(1.0, QColor(10, 132, 255, 225))

            painter.setBrush(QBrush(disc_gradient))
            painter.setPen(QPen(QColor(255, 255, 255, 210), 1.5))
            painter.drawEllipse(QPointF(fx, fy), radius, radius)
