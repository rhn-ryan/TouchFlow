# TuxGestures Implementation Roadmap

## Phase 1: Hardware & Desktop Environment Core
- [x] Workspace & Python environment initialization.
- [ ] Hardware touchpad detector (vendor, model, multi-touch capabilities).
- [ ] Desktop environment identifier (KDE Plasma 6 Wayland, GNOME, wlroots, X11).
- [ ] InputActions YAML configuration reader and writer.

## Phase 2: Conflict Diagnostics & Profile Engine
- [ ] Conflicting gesture daemon scanner (Touchegg, libinput-gestures).
- [ ] Profile manager with JSON/YAML serialization and atomic backups.
- [ ] Built-in gesture presets (macOS style, Windows 11 style, Tiling style).

## Phase 3: Ergonomic User Interface
- [ ] PySide6 modern card layout with dark/light theme integration.
- [ ] Real-time touchpad canvas with animated touch gestures.
- [ ] Action editor dialog with key recording and D-Bus action picker.

## Phase 4: App Awareness & Multi-Distro Hardening
- [ ] Active window tracker for per-app gesture profiles.
- [ ] Multi-distro compatibility testing (Arch, Fedora, Debian/Ubuntu).
- [ ] Automated pytest test suite covering parsers, detectors, and backend drivers.
