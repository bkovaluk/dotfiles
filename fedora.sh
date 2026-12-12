#!/usr/bin/env bash
# Fedora (KDE) workstation: the root half of install.sh. Safe to re-run.
#   sudo ./fedora.sh
# Repos, build tools, codecs, Docker, gaming, and a user-owned Homebrew prefix.
set -euo pipefail
[ "$(id -u)" = 0 ] || exec sudo "$0" "$@"
U="${SUDO_USER:?run with sudo from your own account, not a root login}"
F="$(rpm -E %fedora)"
step() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
# Optional steps warn instead of aborting the whole run
try() { "$@" || printf '\033[1;33m!! skipped (failed): %s\033[0m\n' "$*"; }
pkgs() { dnf install -y --skip-unavailable "$@"; }

step "RPM Fusion (free + nonfree)"
rpm -q rpmfusion-free-release rpmfusion-nonfree-release >/dev/null 2>&1 || dnf install -y \
  "https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$F.noarch.rpm" \
  "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-$F.noarch.rpm"

step "System update"
dnf upgrade -y --refresh

step "Build tools and dev basics"
pkgs @development-tools gcc-c++ clang lld cmake pkgconf-pkg-config openssl-devel python3-devel \
  procps-ng curl file git git-lfs unzip neovim wl-clipboard distrobox timg librsvg2-tools rsms-inter-fonts papirus-icon-theme

step "Codecs and Intel hardware video decode"
try dnf swap -y ffmpeg-free ffmpeg --allowerasing
try pkgs intel-media-driver libva-utils

step "Docker Engine (Fedora's moby packages)"
pkgs moby-engine docker-cli docker-compose docker-buildx
systemctl enable --now docker
usermod -aG docker "$U"

step "Gaming: Steam, GameMode, MangoHud, Gamescope"
try pkgs steam steam-devices gamemode mangohud gamescope

step "Snapshots of / (snapper): hourly timeline + before/after every dnf transaction"
# Roll back with Btrfs Assistant (GUI) or: snapper -c root undochange <pre>..<post>
if [ "$(findmnt -no FSTYPE /)" = btrfs ]; then
  try pkgs snapper btrfs-assistant libdnf5-plugin-actions
  snapper list-configs | grep -q '^root ' || try snapper -c root create-config /
  try snapper -c root set-config TIMELINE_LIMIT_HOURLY=5 TIMELINE_LIMIT_DAILY=7 TIMELINE_LIMIT_WEEKLY=2 \
    TIMELINE_LIMIT_MONTHLY=0 TIMELINE_LIMIT_YEARLY=0 NUMBER_LIMIT=20 NUMBER_LIMIT_IMPORTANT=5
  try install -m 644 "$(dirname "$(readlink -f "$0")")/snapper.actions" /etc/dnf/libdnf5-plugins/actions.d/snapper.actions
  try systemctl enable --now snapper-timeline.timer snapper-cleanup.timer
fi

step "Gaming tuning: sched-ext scheduler for games, ntsync, sysctls"
# The CachyOS extras that work on Fedora's own signed kernel (no kernel swap, Secure Boot stays on).
# scx-scheds comes from the CachyOS addons COPR; GameMode starts scx_lavd per game (gamemode/gamemode.ini).
HERE="$(dirname "$(readlink -f "$0")")"
try dnf -y copr enable bieszczaders/kernel-cachyos-addons
try pkgs scx-scheds scx-tools-git
try install -m 644 "$HERE/etc/90-gaming.conf" /etc/sysctl.d/90-gaming.conf
try sysctl -q --system
# ntsync: kernel-side Windows synchronisation primitives, used by recent Proton builds
echo ntsync > /etc/modules-load.d/ntsync.conf
try modprobe ntsync
getent group gamemode >/dev/null && usermod -aG gamemode "$U"

step "Flathub: full catalogue instead of Fedora's filtered subset"
try flatpak remote-modify --system --no-filter --enable flathub

step "ProtonUp-Qt (Flatpak): installs GE-Proton for Steam"
try flatpak install -y --noninteractive --system flathub net.davidotek.pupgui2

step "Desktop apps (Flatpak): Slack"
try flatpak install -y --noninteractive --system flathub com.slack.Slack

step "Homebrew prefix owned by $U (so brew installs without sudo)"
install -d -o "$U" -g "$U" /home/linuxbrew /home/linuxbrew/.linuxbrew

step "Firmware updates available (apply with: fwupdmgr update)"
try fwupdmgr refresh --force >/dev/null 2>&1
fwupdmgr get-updates 2>/dev/null || echo "none pending"

step "Done — reboot once (new kernel, docker group), then run ./install.sh as $U"
