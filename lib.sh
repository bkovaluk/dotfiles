# Helpers shared by install.sh and os/*.sh (sourced, not run).
# shellcheck shell=bash
# shellcheck disable=SC2034  # used by the scripts that source this
DOTFILES="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
step() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
# Optional steps warn instead of aborting the whole run
try() { "$@" || printf '\033[1;33m!! skipped (failed): %s\033[0m\n' "$*"; }
is_wsl() { grep -qi microsoft /proc/version 2>/dev/null; }
# Which os/*.sh applies here: fedora, cachyos (any pacman system) or debian (apt, incl. WSL)
os_id() {
  if command -v dnf >/dev/null; then echo fedora
  elif command -v pacman >/dev/null; then echo cachyos
  elif command -v apt-get >/dev/null; then echo debian
  else echo unknown; fi
}
# The shell each OS is set up for: fish on CachyOS (its default), bash everywhere else
login_shell() { if [ "$(os_id)" = cachyos ]; then echo fish; else echo bash; fi; }
# Symlink $1 to $2, moving a real file already at $2 aside as $2.bak
link() { mkdir -p "$(dirname "$2")"; [ -e "$2" ] && [ ! -L "$2" ] && mv "$2" "$2.bak"; ln -sfn "$1" "$2"; echo "  $2 -> $1"; }
