"""Tests for Apple Fluid Interface spring physics, direct manipulation playground, and dynamic pill."""

import os
import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from touch_flow.gui.touchpad_canvas import (
    DynamicPillWidget,
    Spring2D,
    TouchpadCanvas,
    project_momentum,
    rubberband,
)


@pytest.fixture(scope="session")
def qapp():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_rubberband_physics():
    """Verify rubber-band resistance slows down displacement as overshoot increases."""
    dimension = 100.0
    r1 = rubberband(10.0, dimension)
    r2 = rubberband(50.0, dimension)
    r3 = rubberband(100.0, dimension)
    
    assert 0 < r1 < 10.0
    assert r1 < r2 < r3
    assert r3 < 55.0  # Max asymptote ~ dimension * constant


def test_momentum_projection():
    """Verify Apple momentum projection function computes expected endpoint."""
    proj = project_momentum(500.0, 0.998)
    assert proj > 0
    # Deceleration rate 0.998 gives high momentum projection
    assert proj > 200.0


def test_spring_2d_convergence():
    """Verify critically damped Spring2D converges smoothly to target without exploding."""
    spring = Spring2D(damping=1.0, response=0.35)
    spring.set_position(0.0, 0.0)
    spring.set_target(100.0, 50.0)
    spring.set_velocity(0.0, 0.0)

    # Step simulation through 1 second
    for _ in range(60):
        spring.step(1.0 / 60.0)

    # Critically damped spring should settle extremely close to target
    assert abs(spring.x - 100.0) < 1.0
    assert abs(spring.y - 50.0) < 1.0
    assert abs(spring.vx) < 5.0
    assert abs(spring.vy) < 5.0


def test_dynamic_pill_widget(qapp):
    """Verify DynamicPillWidget state changes and text formatting."""
    pill = DynamicPillWidget()
    pill.set_text("Mission Control • 3 Fingers")
    assert pill.title == "Mission Control"
    assert pill.subtitle == "3 Fingers"
    assert pill.is_actuated is False

    pill.set_feedback("Triggered: Swipe Up", "Mission Control", actuated=True)
    assert pill.title == "Triggered: Swipe Up"
    assert pill.is_actuated is True


def test_touchpad_canvas_direct_manipulation(qapp):
    """Verify interactive direct manipulation and gesture triggering in TouchpadCanvas."""
    canvas = TouchpadCanvas()
    canvas.resize(300, 200)

    feedback_log = []
    canvas.set_feedback_listener(lambda t, s, act: feedback_log.append((t, s, act)))

    # Simulate pointer down
    pos = QPointF(150, 100)
    press_event = QMouseEvent(
        QMouseEvent.Type.MouseButtonPress,
        pos,
        pos,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    canvas.mousePressEvent(press_event)
    assert canvas.is_dragging is True

    # Simulate dragging upwards (Swipe Up)
    move_pos = QPointF(150, 40)
    move_event = QMouseEvent(
        QMouseEvent.Type.MouseMove,
        move_pos,
        move_pos,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    canvas.mouseMoveEvent(move_event)
    assert canvas.drag_offset_y < 0

    # Simulate release
    release_event = QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease,
        move_pos,
        move_pos,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    canvas.mouseReleaseEvent(release_event)
    assert canvas.is_dragging is False
    assert len(feedback_log) >= 2
