#!/usr/bin/env bash
# Apply the KDE Plasma look from this repo: Rosé Pine colours, Papirus-Dark icons, Night Light,
# the dock + top bar layout and the Depth wallpaper. Needs a running Plasma 6 session.
#   plasma/apply.sh          apply once (skipped if already applied on this machine)
#   plasma/apply.sh --force  apply again, replacing the current panels
set -euo pipefail
D="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
MARK=~/.config/dotfiles-plasma-applied
QDBUS="$(command -v qdbus-qt6 || command -v qdbus6 || command -v qdbus || true)"
if [ -e "$MARK" ] && [ "${1:-}" != --force ]; then
  echo "Plasma layout already applied (re-run with --force to replace the panels)"; exit 0
fi
if [ -z "$QDBUS" ] || ! "$QDBUS" org.kde.plasmashell /PlasmaShell >/dev/null 2>&1; then
  echo "Plasma is not running here: log in to Plasma, then run $D/apply.sh"; exit 0
fi
# keep a copy of the layout being replaced
cp -f ~/.config/plasma-org.kde.plasma.desktop-appletsrc ~/.config/plasma-org.kde.plasma.desktop-appletsrc.before-dotfiles 2>/dev/null || true
plasma-apply-colorscheme RosePine >/dev/null 2>&1 || echo "  colour scheme RosePine not found (install.sh links it)"
if [ -d /usr/share/icons/Papirus-Dark ]; then
  { /usr/libexec/plasma-changeicons Papirus-Dark || /usr/lib/plasma-changeicons Papirus-Dark; } >/dev/null 2>&1 \
    || kwriteconfig6 --file kdeglobals --group Icons --key Theme Papirus-Dark
fi
kwriteconfig6 --file kwinrc --group NightColor --key Active true
"$QDBUS" org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
"$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$(cat "$D/layout.js")"
touch "$MARK"
echo "Plasma: colours, icons, Night Light, panels and wallpaper applied"
