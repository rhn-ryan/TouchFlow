#!/usr/bin/env bash
set -euo pipefail

# TouchFlow Cross-Distro Installer & Dependency Resolver
# Supports Arch/EndeavourOS (pacman), Debian/Ubuntu (apt), and Fedora (dnf).

DRY_RUN=0
for arg in "$@"; do
    case "$arg" in
        --dry-run|--check)
            DRY_RUN=1
            ;;
        -h|--help)
            echo "Usage: ./install.sh [--dry-run|--check]"
            exit 0
            ;;
    esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${SCRIPT_DIR}/.venv"
LOCAL_BIN="${HOME}/.local/bin"

log() {
    printf "[TouchFlow Setup] %s\n" "$1"
}

run_cmd() {
    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf "[DRY-RUN] %s\n" "$*"
    else
        "$@"
    fi
}

detect_pkg_manager() {
    if command -v pacman >/dev/null 2>&1; then
        echo "pacman"
    elif command -v apt-get >/dev/null 2>&1; then
        echo "apt"
    elif command -v dnf >/dev/null 2>&1; then
        echo "dnf"
    else
        echo "unknown"
    fi
}

PKG_MGR="$(detect_pkg_manager)"
log "Detected package manager: ${PKG_MGR}"

install_system_deps() {
    case "$PKG_MGR" in
        pacman)
            log "Resolving Arch/EndeavourOS dependencies (python, PySide6, PyYAML, qt6-tools)..."
            run_cmd sudo pacman -S --needed --noconfirm python python-pyside6 python-yaml qt6-tools
            if ! pacman -Qi inputactions-kwin >/dev/null 2>&1; then
                log "Note: For KDE Plasma 6 Wayland gestures, ensure 'inputactions-kwin' is installed (e.g., yay -S inputactions-kwin)."
            fi
            ;;
        apt)
            log "Resolving Debian/Ubuntu dependencies..."
            run_cmd sudo apt-get update
            run_cmd sudo apt-get install -y python3 python3-venv python3-pyside6 python3-yaml qt6-tools-dev-tools
            ;;
        dnf)
            log "Resolving Fedora dependencies..."
            run_cmd sudo dnf install -y python3 python3-pyside6 python3-pyyaml qt6-qttools
            ;;
        *)
            log "Unknown package manager; skipping distro packages and relying on Python venv."
            ;;
    esac
}

install_python_env() {
    if [[ ! -d "$VENV_DIR" ]]; then
        log "Creating Python virtual environment at ${VENV_DIR}..."
        run_cmd python3 -m venv --system-site-packages "$VENV_DIR"
    fi

    log "Installing TouchFlow into virtual environment..."
    run_cmd "${VENV_DIR}/bin/pip" install --upgrade pip
    run_cmd "${VENV_DIR}/bin/pip" install -e "$SCRIPT_DIR"

    run_cmd mkdir -p "$LOCAL_BIN"
    run_cmd ln -sf "${VENV_DIR}/bin/touch-flow" "${LOCAL_BIN}/touch-flow"
    log "Linked executable to ${LOCAL_BIN}/touch-flow"
}

setup_desktop_integration() {
    log "Installing XDG desktop entry, icon, and systemd user service..."
    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf "[DRY-RUN] %s/bin/touch-flow --setup\n" "$VENV_DIR"
        printf "[DRY-RUN] %s/bin/touch-flow --doctor\n" "$VENV_DIR"
    else
        "${VENV_DIR}/bin/touch-flow" --setup
        "${VENV_DIR}/bin/touch-flow" --doctor || true
    fi
}

install_system_deps
install_python_env
setup_desktop_integration

log "Installation complete! Launch TouchFlow from your application menu or run 'touch-flow'."
