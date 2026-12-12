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
  procps-ng curl file git git-lfs unzip neovim wl-clipboard distrobox librsvg2-tools rsms-inter-fonts papirus-icon-theme

step "Codecs and Intel hardware video decode"
try dnf swap -y ffmpeg-free ffmpeg --allowerasing
try pkgs intel-media-driver libva-utils

step "Docker Engine (Fedora's moby packages)"
pkgs moby-engine docker-cli docker-compose docker-buildx
systemctl enable --now docker
usermod -aG docker "$U"

step "Gaming: Steam, GameMode, MangoHud, Gamescope"
try pkgs steam steam-devices gamemode mangohud gamescope

step "Flathub: full catalogue instead of Fedora's filtered subset"
try flatpak remote-modify --system --no-filter --enable flathub

step "Desktop apps (Flatpak): Slack"
try flatpak install -y --noninteractive --system flathub com.slack.Slack

step "Homebrew prefix owned by $U (so brew installs without sudo)"
install -d -o "$U" -g "$U" /home/linuxbrew /home/linuxbrew/.linuxbrew

step "Firmware updates available (apply with: fwupdmgr update)"
try fwupdmgr refresh --force >/dev/null 2>&1
fwupdmgr get-updates 2>/dev/null || echo "none pending"

step "Done — reboot once (new kernel, docker group), then run ./install.sh as $U"
