#!/usr/bin/env bash
# CachyOS (KDE) workstation: the root half of install.sh. Safe to re-run.
#   sudo os/cachyos.sh           set up the system
#   os/cachyos.sh --check        only check every package below exists (repos + AUR; no root, no changes)
#   os/cachyos.sh --aur          install the AUR packages with paru (as your user; install.sh runs it)
# CachyOS already ships what os/fedora.sh has to bolt on (its kernel, ntsync, zram + sysctl
# tuning, ananicy-cpp, pacman.conf tweaks), so this script only adds what is missing.
# Native first: pacman, then the AUR (paru) for what the repos lack. Homebrew only where it is
# the better source: vendor-maintained taps (Brewfile.arch).
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/../lib.sh"

BASE=(base-devel clang lld cmake pkgconf openssl python rustup
  curl file git git-lfs unzip neovim wl-clipboard distrobox librsvg
  inter-font papirus-icon-theme ttf-cascadia-code-nerd pacman-contrib paru fwupd flatpak)
# The Brewfile's tools, native (Brewfile name in brackets where it differs)
CLI=(fish starship aws-cli-v2 bat btop direnv eza fd fzf github-cli git-delta helm httpie jq
  k9s kubectx kubectl lazygit postgresql-libs mariadb-clients nodejs npm pgcli pre-commit
  tealdeer uv valkey go-yq zoxide terraform tflint stern atuin shellcheck shfmt gitleaks azure-cli)
# [libpq -> postgresql-libs] [mysql-client -> mariadb-clients] [tlrc -> tealdeer] [yq -> go-yq]
MEDIA=(intel-media-driver vpl-gpu-rt libva-utils)
DOCKER=(docker docker-compose docker-buildx)
# cachyos-gaming-meta: proton-cachyos, wine-cachyos, umu, protontricks, 32-bit libs
GAMING=(cachyos-gaming-meta steam gamemode lib32-gamemode mangohud lib32-mangohud gamescope protonup-qt
  scx-scheds scx-tools scx-manager power-profiles-daemon)
SNAPSHOTS=(snapper snap-pac btrfs-assistant)
BOOT_LIMINE=(limine-snapper-sync)
BOOT_GRUB=(grub-btrfs inotify-tools)
# Not in the repos. timg: lsi's image viewer, built against the system ffmpeg (the AUR PKGBUILD
# downloads the upstream tag and pins its sha256)
AUR=(timg)

if [ "${1:-}" = --check ]; then
  missing=0
  for p in "${BASE[@]}" "${CLI[@]}" "${MEDIA[@]}" "${DOCKER[@]}" "${GAMING[@]}" \
           "${SNAPSHOTS[@]}" "${BOOT_LIMINE[@]}" "${BOOT_GRUB[@]}"; do
    pacman -Si "$p" >/dev/null 2>&1 || { echo "missing from the repos: $p"; missing=1; }
  done
  for p in "${AUR[@]}"; do
    grep -q '"resultcount":1' <<<"$(curl -fsS "https://aur.archlinux.org/rpc/v5/info?arg[]=$p")" \
      || { echo "missing from the AUR: $p"; missing=1; }
  done
  [ "$missing" = 0 ] && echo "all packages found"
  exit "$missing"
fi

if [ "${1:-}" = --aur ]; then
  [ "$(id -u)" != 0 ] || { echo "run --aur as your user (paru builds packages unprivileged)"; exit 1; }
  # --skipreview: the list above is pinned and reviewed; review new ones with 'paru -S <pkg>'
  paru -S --needed --noconfirm --skipreview "${AUR[@]}"
  exit
fi

[ "$(id -u)" = 0 ] || exec sudo "$0" "$@"
U="${SUDO_USER:?run with sudo from your own account, not a root login}"
pkgs() { pacman -S --needed --noconfirm "$@"; }

if [ -d /run/archiso ] && [ "${LIVE_OK:-0}" != 1 ]; then
  echo "This is the live ISO: everything installed now is lost on reboot."
  echo "Install CachyOS first, or re-run with LIVE_OK=1 to try it anyway."
  exit 1
fi

step "Fastest mirrors (cachyos-rate-mirrors), then system update"
command -v cachyos-rate-mirrors >/dev/null && try cachyos-rate-mirrors
pacman -Syu --noconfirm

step "Build tools and dev basics"
pkgs "${BASE[@]}"
# rustup is packaged; give the user a stable toolchain (install.sh skips its curl installer then)
try sudo -u "$U" -H rustup default stable
# Old package files in the cache: keep the last 3 versions, weekly
systemctl enable --now paccache.timer

step "CLI tools (native builds of the Brewfile)"
pkgs "${CLI[@]}"

step "Intel media: VA-API (intel-media-driver) and oneVPL (QSV) for Arc / Xe"
try pkgs "${MEDIA[@]}"

step "Docker Engine"
pkgs "${DOCKER[@]}"
systemctl enable --now docker
usermod -aG docker "$U"

step "Gaming: Steam, proton-cachyos, GameMode, MangoHud, Gamescope, sched-ext"
try pkgs "${GAMING[@]}"
# game-performance (from cachyos-settings) holds the performance power profile through this
try systemctl enable --now power-profiles-daemon
# GameMode switches scheduler with scxcli (gamemode/gamemode.ini); scx-manager uses scx_loader, over D-Bus
try install -m 644 "$DOTFILES/etc/90-gaming.conf" /etc/sysctl.d/90-gaming.conf
try sysctl -q --system
getent group gamemode >/dev/null && usermod -aG gamemode "$U"

step "Snapshots of / (snapper): hourly timeline + before/after every pacman transaction (snap-pac)"
# Roll back with Btrfs Assistant (GUI) or: snapper -c root undochange <pre>..<post>
if [ "$(findmnt -no FSTYPE /)" = btrfs ]; then
  try pkgs "${SNAPSHOTS[@]}"
  grep -q '^root ' <<<"$(snapper list-configs 2>/dev/null)" || try snapper -c root create-config /
  try snapper -c root set-config TIMELINE_LIMIT_HOURLY=5 TIMELINE_LIMIT_DAILY=7 TIMELINE_LIMIT_WEEKLY=2 \
    TIMELINE_LIMIT_MONTHLY=0 TIMELINE_LIMIT_YEARLY=0 NUMBER_LIMIT=20 NUMBER_LIMIT_IMPORTANT=5
  try systemctl enable --now snapper-timeline.timer snapper-cleanup.timer
  # Snapshots in the boot menu, so a broken update can be booted around
  if [ -f /boot/limine.conf ] || [ -f /boot/limine/limine.conf ] || command -v limine >/dev/null; then
    try pkgs "${BOOT_LIMINE[@]}" && try systemctl enable --now limine-snapper-sync.service
  elif [ -d /boot/grub ]; then
    try pkgs "${BOOT_GRUB[@]}" && try systemctl enable --now grub-btrfsd.service
  fi
else
  echo "/ is not btrfs: no snapshots"
fi

step "Flathub, desktop apps: Slack"
try flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
try flatpak install -y --noninteractive --system flathub com.slack.Slack

step "Homebrew prefix owned by $U (only for the vendor taps in Brewfile.arch)"
install -d -o "$U" -g "$U" /home/linuxbrew /home/linuxbrew/.linuxbrew

step "Firmware updates available (apply with: fwupdmgr update)"
try fwupdmgr refresh --force >/dev/null 2>&1
fwupdmgr get-updates 2>/dev/null || echo "none pending"

step "Done — reboot once (docker/gamemode groups), then run ~/dotfiles/install.sh as $U"
