# kitty-kde-theme-sync

Automatically syncs your [kitty](https://sw.kovidgoyal.net/kitty/) terminal colors with your KDE Plasma color scheme — no manual theme switching, no config edits. Change your desktop theme and kitty updates instantly.

![demo placeholder](https://via.placeholder.com/800x200/161925/d3dae3?text=kitty+follows+KDE+color+scheme+automatically)

## How it works

KDE stores your active color scheme's full palette in `~/.config/kdeglobals` using semantic color roles:

| KDE role | Terminal meaning |
|---|---|
| `ForegroundNegative` | Red (errors) |
| `ForegroundPositive` | Green (success) |
| `ForegroundNeutral` | Yellow (warnings) |
| `ForegroundLink` | Blue (links) |
| `ForegroundVisited` | Magenta (visited) |
| `ForegroundActive` | Cyan (active) |
| `ForegroundInactive` | Bright-black (comments/dim) |
| `Selection.BackgroundNormal` | Accent color |

A small Python daemon watches `kdeglobals` with `inotifywait`. When KDE writes a new color scheme, the daemon regenerates `~/.config/kitty/kde-current-theme.conf` and sends `SIGUSR1` to all running kitty instances, which reloads their config **without restarting**.

## Requirements

- KDE Plasma 5 or 6
- [kitty](https://sw.kovidgoyal.net/kitty/) terminal
- Python 3.6+
- `inotify-tools` (`inotifywait`)

**Fedora/RHEL:**
```bash
sudo dnf install inotify-tools
```

**Debian/Ubuntu:**
```bash
sudo apt install inotify-tools
```

**Arch:**
```bash
sudo pacman -S inotify-tools
```

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/kitty-kde-theme-sync.git
cd kitty-kde-theme-sync
bash install.sh
```

The installer will:
1. Copy `kde-theme-sync` to `~/.local/bin/`
2. Add `include ./kde-current-theme.conf` to your `kitty.conf`
3. Install and enable a systemd user service that starts at login
4. Apply your current KDE theme to kitty immediately

## Usage

After installation, it runs automatically. To use manually:

```bash
# Apply the current KDE theme once (no daemon)
kde-theme-sync --apply-only

# Run as a foreground daemon with status messages
kde-theme-sync --verbose

# Check service status
systemctl --user status kitty-kde-theme-sync

# View live logs
journalctl --user -u kitty-kde-theme-sync -f
```

## Uninstallation

```bash
bash uninstall.sh
```

Removes the script, service, generated theme file, and the `include` line from `kitty.conf`. Your kitty config is otherwise untouched.

## Existing theme includes

If you already have a theme `include` in `kitty.conf`, the installer warns you. The generated `kde-current-theme.conf` is prepended, so it loads first — your manual settings below it take precedence. If you want the KDE theme to win, remove or comment out the old include.

## License

MIT
