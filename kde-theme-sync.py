#!/usr/bin/env python3
"""
kitty-kde-theme-sync — Sync kitty terminal colors with your KDE color scheme.

Reads ~/.config/kdeglobals whenever KDE updates it and maps KDE's semantic
color roles (ForegroundNegative, ForegroundPositive, etc.) to kitty's 16
ANSI terminal colors, then reloads all running kitty instances via SIGUSR1.
"""

import argparse
import configparser
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

KDEGLOBALS  = Path.home() / ".config" / "kdeglobals"
KDEDEFAULTS = Path.home() / ".config" / "kdedefaults" / "kdeglobals"
KITTY_DIR   = Path.home() / ".config" / "kitty"
THEME_FILE  = KITTY_DIR / "kde-current-theme.conf"

# ---------------------------------------------------------------------------
# Color mapping
#
# Each entry: kitty_key → (kdeglobals_group, kdeglobals_key)
#
# KDE semantic roles:
#   ForegroundNegative → red   (errors, removals)
#   ForegroundPositive → green (success, additions)
#   ForegroundNeutral  → yellow/orange (warnings)
#   ForegroundLink     → blue  (hyperlinks)
#   ForegroundVisited  → purple (visited links)
#   ForegroundActive   → cyan  (active/highlighted items)
#   ForegroundNormal   → default text color
#   ForegroundInactive → dimmed/comment text
#   BackgroundNormal   → surface background
#   Selection BG       → accent/highlight color
# ---------------------------------------------------------------------------

COLOR_MAP = {
    # Terminal background / foreground
    "background":           ("Colors:View",      "BackgroundNormal"),
    "foreground":           ("Colors:View",      "ForegroundNormal"),
    "cursor":               ("Colors:View",      "ForegroundNormal"),
    "cursor_text_color":    ("Colors:View",      "BackgroundNormal"),
    "selection_background": ("Colors:Selection", "BackgroundNormal"),
    "selection_foreground": ("Colors:Selection", "ForegroundNormal"),

    # Normal ANSI colors 0-7
    "color0":  ("Colors:Window",    "BackgroundNormal"),   # black   (panel/window bg)
    "color1":  ("Colors:View",      "ForegroundNegative"), # red
    "color2":  ("Colors:View",      "ForegroundPositive"), # green
    "color3":  ("Colors:View",      "ForegroundNeutral"),  # yellow
    "color4":  ("Colors:View",      "ForegroundLink"),     # blue
    "color5":  ("Colors:View",      "ForegroundVisited"),  # magenta
    "color6":  ("Colors:View",      "ForegroundActive"),   # cyan
    "color7":  ("Colors:View",      "ForegroundNormal"),   # white   (view fg)

    # Bright ANSI colors 8-15
    "color8":  ("Colors:View",      "ForegroundInactive"), # bright black (comments/dim)
    "color9":  ("Colors:Window",    "ForegroundNegative"), # bright red
    "color10": ("Colors:Window",    "ForegroundPositive"), # bright green
    "color11": ("Colors:Window",    "ForegroundNeutral"),  # bright yellow
    "color12": ("Colors:Button",    "ForegroundLink"),     # bright blue
    "color13": ("Colors:Selection", "BackgroundNormal"),   # bright magenta (accent)
    "color14": ("Colors:Button",    "ForegroundActive"),   # bright cyan
    "color15": ("Colors:Window",    "ForegroundNormal"),   # bright white
}


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def rgb_to_hex(csv: str) -> str:
    r, g, b = (int(x.strip()) for x in csv.split(","))
    return f"#{r:02x}{g:02x}{b:02x}"


def read_config(path: Path) -> configparser.RawConfigParser:
    cfg = configparser.RawConfigParser()
    cfg.optionxform = str  # preserve CamelCase keys
    cfg.read(path)
    return cfg


def get_scheme_name() -> str:
    for path in (KDEDEFAULTS, KDEGLOBALS):
        cfg = read_config(path)
        try:
            return cfg.get("General", "ColorScheme")
        except (configparser.NoSectionError, configparser.NoOptionError):
            pass
    return "unknown"


def generate_theme() -> str:
    cfg = read_config(KDEGLOBALS)
    scheme = get_scheme_name()
    lines = [f"# kitty-kde-theme-sync — KDE color scheme: {scheme}"]

    missing = []
    for kitty_key, (group, kde_key) in COLOR_MAP.items():
        try:
            raw = cfg.get(group, kde_key)
            lines.append(f"{kitty_key:<24} {rgb_to_hex(raw)}")
        except (configparser.NoSectionError, configparser.NoOptionError):
            missing.append(f"{group}/{kde_key}")
        except ValueError as e:
            print(f"[kde-theme-sync] Warning: could not parse {group}/{kde_key}: {e}",
                  file=sys.stderr)

    if missing:
        print(f"[kde-theme-sync] Missing keys (theme may be incomplete): {', '.join(missing)}",
              file=sys.stderr)

    return "\n".join(lines) + "\n"


def apply_theme(verbose: bool = False) -> None:
    if not KDEGLOBALS.exists():
        print(f"[kde-theme-sync] {KDEGLOBALS} not found — is KDE installed?",
              file=sys.stderr)
        sys.exit(1)

    theme = generate_theme()
    THEME_FILE.write_text(theme)

    result = subprocess.run(["pkill", "-SIGUSR1", "kitty"], capture_output=True)
    reloaded = result.returncode == 0

    if verbose:
        scheme = get_scheme_name()
        status = "reloaded" if reloaded else "no kitty instances running"
        print(f"[kde-theme-sync] Applied scheme '{scheme}' → {THEME_FILE} ({status})")


def watch(verbose: bool = False) -> None:
    watched_dirs = list({str(KDEGLOBALS.parent), str(KDEDEFAULTS.parent)})
    watched_files = {KDEGLOBALS.name, KDEDEFAULTS.name}

    proc = subprocess.Popen(
        [
            "inotifywait", "-q", "-m",
            "-e", "close_write,moved_to",
            "--format", "%w%f",
            *watched_dirs,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )

    if verbose:
        print("[kde-theme-sync] Watching for KDE color scheme changes…")

    try:
        for line in proc.stdout:
            changed = Path(line.strip()).name
            if changed in watched_files:
                apply_theme(verbose=verbose)
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Sync kitty terminal colors with the active KDE color scheme.",
    )
    parser.add_argument(
        "--apply-only", action="store_true",
        help="Apply the current theme once and exit (no daemon).",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Print status messages.",
    )
    args = parser.parse_args()

    apply_theme(verbose=args.verbose)

    if not args.apply_only:
        watch(verbose=args.verbose)


if __name__ == "__main__":
    main()
