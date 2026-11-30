# TuxGestures Architecture Specification

## 1. System Architecture Overview

TuxGestures decouples gesture management into three distinct layers:
1. **Sensors & Platform Layer**: Hardware touchpad detection (`/proc/bus/input/devices`, `libinput`), environment detection (`XDG_CURRENT_DESKTOP`, `XDG_SESSION_TYPE`), and permission checks.
2. **Backend Engine Layer**: Interchangeable drivers for desktop environments (KDE KWin Wayland via `inputactions`, generic libinput user daemons, and legacy X11).
3. **Ergonomic Presentation Layer**: PySide6 user interface featuring real-time touchpad visualization, preset managers, conflict inspectors, and shortcut binders.

---

## 2. Key Intelligent Differentiators

- **Zero-Friction Conflict Resolution**: Automatically detects rogue or overlapping services (Touchegg, libinput-gestures) and provides seamless 1-click mitigation.
- **Context & App Awareness**: Enables distinct gesture behaviors when specific applications are focused (e.g., web browser tab switching vs IDE workspace switching).
- **Interactive Live Playground**: Visualizes multi-touch tracking, swipe trajectories, and pinch dynamics on a simulated touchpad canvas.
- **Rootless & Secure**: Operates without granting unnecessary root permissions to the GUI; backend configs write to user-space standards with validated schemas.
- **Resilient Fallback Pipeline**: If a desktop-native backend is unavailable, it gracefully cascades to generic input simulation mechanisms.
