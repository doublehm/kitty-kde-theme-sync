#!/usr/bin/env bash
set -euo pipefail

BIN_DIR="$HOME/.local/bin"
SERVICE_DIR="$HOME/.config/systemd/user"
KITTY_CONF="$HOME/.config/kitty/kitty.conf"
THEME_FILE="$HOME/.config/kitty/kde-current-theme.conf"
INCLUDE_LINE="include ./kde-current-theme.conf"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info() { echo -e "${GREEN}[uninstall]${NC} $*"; }
warn() { echo -e "${YELLOW}[uninstall]${NC} $*"; }

# Stop and disable service
if systemctl --user is-active --quiet kitty-kde-theme-sync.service 2>/dev/null; then
    systemctl --user stop kitty-kde-theme-sync.service
    info "Stopped service"
fi
if systemctl --user is-enabled --quiet kitty-kde-theme-sync.service 2>/dev/null; then
    systemctl --user disable kitty-kde-theme-sync.service
    info "Disabled service"
fi

# Remove service file
SERVICE_FILE="$SERVICE_DIR/kitty-kde-theme-sync.service"
if [[ -f "$SERVICE_FILE" ]]; then
    rm "$SERVICE_FILE"
    systemctl --user daemon-reload
    info "Removed $SERVICE_FILE"
fi

# Remove script
SCRIPT="$BIN_DIR/kde-theme-sync"
if [[ -f "$SCRIPT" ]]; then
    rm "$SCRIPT"
    info "Removed $SCRIPT"
fi

# Remove generated theme file
if [[ -f "$THEME_FILE" ]]; then
    rm "$THEME_FILE"
    info "Removed $THEME_FILE"
fi

# Remove include line from kitty.conf
if [[ -f "$KITTY_CONF" ]] && grep -qF "$INCLUDE_LINE" "$KITTY_CONF"; then
    # Remove the include line and any blank line immediately after it
    grep -vF "$INCLUDE_LINE" "$KITTY_CONF" > "$KITTY_CONF.tmp"
    mv "$KITTY_CONF.tmp" "$KITTY_CONF"
    info "Removed include from kitty.conf"
else
    warn "Include line not found in kitty.conf — nothing to remove there"
fi

echo ""
info "Uninstalled. kitty.conf is unchanged otherwise; your themes are untouched."
