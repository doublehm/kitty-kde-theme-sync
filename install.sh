#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
SERVICE_DIR="$HOME/.config/systemd/user"
KITTY_CONF="$HOME/.config/kitty/kitty.conf"
KITTY_DIR="$HOME/.config/kitty"
THEME_FILE="$KITTY_DIR/kde-current-theme.conf"
INCLUDE_LINE="include ./kde-current-theme.conf"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()    { echo -e "${GREEN}[install]${NC} $*"; }
warn()    { echo -e "${YELLOW}[install]${NC} $*"; }
error()   { echo -e "${RED}[install]${NC} $*" >&2; }
die()     { error "$*"; exit 1; }

# ---------------------------------------------------------------------------
# Dependency checks
# ---------------------------------------------------------------------------

check_deps() {
    local missing=()
    command -v python3    >/dev/null 2>&1 || missing+=("python3")
    command -v inotifywait >/dev/null 2>&1 || missing+=("inotifywait (inotify-tools)")
    command -v kitty      >/dev/null 2>&1 || missing+=("kitty")

    if [[ ${#missing[@]} -gt 0 ]]; then
        die "Missing dependencies: ${missing[*]}"
    fi

    if [[ ! -f "$HOME/.config/kdeglobals" ]]; then
        die "~/.config/kdeglobals not found — is KDE/Plasma installed and configured?"
    fi
}

# ---------------------------------------------------------------------------
# Install script
# ---------------------------------------------------------------------------

install_script() {
    mkdir -p "$BIN_DIR"
    install -m 755 "$SCRIPT_DIR/kde-theme-sync.py" "$BIN_DIR/kde-theme-sync"
    info "Installed kde-theme-sync → $BIN_DIR/kde-theme-sync"
}

# ---------------------------------------------------------------------------
# Patch kitty.conf
# ---------------------------------------------------------------------------

patch_kitty_conf() {
    if [[ ! -f "$KITTY_CONF" ]]; then
        warn "kitty.conf not found at $KITTY_CONF — creating a minimal one."
        mkdir -p "$KITTY_DIR"
        echo "$INCLUDE_LINE" > "$KITTY_CONF"
        info "Created $KITTY_CONF"
        return
    fi

    if grep -qF "$INCLUDE_LINE" "$KITTY_CONF"; then
        info "kitty.conf already includes kde-current-theme.conf — skipping."
        return
    fi

    # Check for other theme includes that conflict
    if grep -qE '^include\s+.*\.conf' "$KITTY_CONF"; then
        warn "Found existing theme include(s) in kitty.conf:"
        grep -nE '^include\s+.*\.conf' "$KITTY_CONF"
        warn "You may want to remove or comment them out to avoid conflicts."
    fi

    # Prepend include so it can be overridden by user settings below
    local tmp
    tmp="$(mktemp)"
    {
        echo "$INCLUDE_LINE"
        echo ""
        cat "$KITTY_CONF"
    } > "$tmp"
    mv "$tmp" "$KITTY_CONF"
    info "Prepended '$INCLUDE_LINE' to kitty.conf"
}

# ---------------------------------------------------------------------------
# Install systemd service
# ---------------------------------------------------------------------------

install_service() {
    mkdir -p "$SERVICE_DIR"
    install -m 644 "$SCRIPT_DIR/kitty-kde-theme-sync.service" \
        "$SERVICE_DIR/kitty-kde-theme-sync.service"
    info "Installed systemd user service"

    systemctl --user daemon-reload
    systemctl --user enable --now kitty-kde-theme-sync.service
    info "Service enabled and started"
}

# ---------------------------------------------------------------------------
# Apply once immediately
# ---------------------------------------------------------------------------

apply_now() {
    "$BIN_DIR/kde-theme-sync" --apply-only --verbose
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

main() {
    echo "kitty-kde-theme-sync installer"
    echo "================================"

    check_deps
    install_script
    patch_kitty_conf
    install_service
    apply_now

    echo ""
    info "Done! kitty will now follow your KDE color scheme automatically."
    info "Switch schemes in: System Settings → Appearance → Colors"
    echo ""
    info "Useful commands:"
    echo "    systemctl --user status kitty-kde-theme-sync"
    echo "    journalctl --user -u kitty-kde-theme-sync -f"
    echo "    kde-theme-sync --apply-only  # apply once manually"
    echo "    $SCRIPT_DIR/uninstall.sh    # remove everything"
}

main "$@"
