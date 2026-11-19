#!/usr/bin/env bash
# Bootstrap a new Ubuntu/WSL workstation from this repo. Safe to re-run.
#   ./install.sh                 # everything
#   NOPASSWD_SUDO=1 ./install.sh # also enable passwordless sudo for $USER
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
step() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
is_wsl() { grep -qi microsoft /proc/version 2>/dev/null; }

if [ "${NOPASSWD_SUDO:-0}" = 1 ]; then
  step "Passwordless sudo"
  echo "$USER ALL=(ALL) NOPASSWD:ALL" | sudo tee "/etc/sudoers.d/$USER" >/dev/null
  sudo chmod 440 "/etc/sudoers.d/$USER" && sudo visudo -c >/dev/null
fi

step "apt basics"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq build-essential curl git unzip librsvg2-bin fonts-inter

if is_wsl && ! grep -q '^systemd=true' /etc/wsl.conf 2>/dev/null; then
  step "Enable systemd in /etc/wsl.conf (run 'wsl --shutdown' from Windows afterwards)"
  printf '[boot]\nsystemd=true\n\n[user]\ndefault=%s\n' "$USER" | sudo tee /etc/wsl.conf >/dev/null
fi
if is_wsl && ! grep -q '^appendWindowsPath=false' /etc/wsl.conf 2>/dev/null; then
  step "Keep the Windows PATH out of the shell (faster lookup/completion; needs 'wsl --shutdown')"
  printf '\n[interop]\nappendWindowsPath=false\n' | sudo tee -a /etc/wsl.conf >/dev/null
fi

step "Homebrew + Brewfile"
if [ ! -x /home/linuxbrew/.linuxbrew/bin/brew ]; then
  NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi
eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv bash)"
brew bundle --file="$D/Brewfile"

# Brew deps that would shadow Ubuntu's own tools (curl, mount, kill, ...)
brew unlink util-linux curl systemd >/dev/null 2>&1 || true

step "uv tools"
uv tool install 'harlequin[postgres,mysql]' >/dev/null 2>&1 || uv tool upgrade harlequin

step "Starship"
command -v starship >/dev/null || curl -sS https://starship.rs/install.sh | sh -s -- -y

step "ble.sh (bash line editor: autosuggestions, highlighting, transient prompt)"
if [ -f ~/.local/share/blesh/ble.sh ]; then
  echo "already installed (update with: ble-update)"
else
  tmp="$(mktemp -d)"
  curl -fsSL https://github.com/akinomyoga/ble.sh/releases/download/nightly/ble-nightly.tar.xz | tar -xJf - -C "$tmp"
  bash "$tmp/ble-nightly/ble.sh" --install ~/.local/share
  rm -rf "$tmp"
fi

step "StrongDM CLI (sdm) — WSL is unofficial but works with systemd"
if command -v sdm >/dev/null; then
  echo "already installed"
else
  tmp="$(mktemp -d)"
  (cd "$tmp" && curl -sS -J -O -L https://app.strongdm.com/releases/cli/linux && unzip -q sdmcli_*.zip \
    && sudo ./sdm install --app-domain app.strongdm.com </dev/null || true)   # login step fails non-interactively; run 'sdm login' after
  rm -rf "$tmp"
fi

step "Docker Engine"
if command -v docker >/dev/null; then
  echo "already installed"
else
  . /etc/os-release
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $VERSION_CODENAME stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  sudo usermod -aG docker "$USER"
  sudo systemctl enable --now docker 2>/dev/null || true
fi

step "Symlink dotfiles (existing files backed up as *.bak)"
link() { mkdir -p "$(dirname "$2")"; [ -e "$2" ] && [ ! -L "$2" ] && mv "$2" "$2.bak"; ln -sfn "$1" "$2"; echo "  $2 -> $1"; }
link "$D/bashrc"           ~/.bashrc
link "$D/gitconfig"        ~/.gitconfig
link "$D/gitignore_global" ~/.gitignore_global
link "$D/starship.toml"    ~/.config/starship.toml
link "$D/bin/wslview"      ~/.local/bin/wslview
link "$D/blerc"            ~/.blerc
link "$D/tmux.conf"        ~/.tmux.conf
link "$D/lazygit/config.yml" ~/.config/lazygit/config.yml
link "$D/bat/themes"       ~/.config/bat/themes
link "$D/k9s/skins"        ~/.config/k9s/skins
bat cache --build >/dev/null
# k9s and btop rewrite their own config files, so seed them instead of linking
[ -f ~/.config/k9s/config.yaml ] || printf 'k9s:\n  ui:\n    skin: rose-pine\n' > ~/.config/k9s/config.yaml
mkdir -p ~/.config/btop
[ -f ~/.config/btop/btop.conf ] || printf 'color_theme = "TTY"\ntheme_background = False\ntruecolor = True\n' > ~/.config/btop/btop.conf
if is_wsl; then
  # The Windows PATH is off (see wsl.conf), so link the few Windows programs we call
  for e in System32/cmd.exe System32/clip.exe System32/wsl.exe System32/WindowsPowerShell/v1.0/powershell.exe explorer.exe; do
    link "/mnt/c/Windows/$e" ~/.local/bin/"$(basename "$e")"
  done
fi
for skill in "$D"/claude/skills/*/; do link "${skill%/}" ~/.claude/skills/"$(basename "$skill")"; done

# Claude Code status line via starship (merged into existing settings)
CS=~/.claude/settings.json; mkdir -p ~/.claude; [ -f "$CS" ] || echo '{}' > "$CS"
jq '.statusLine = {"type":"command","command":"starship statusline claude-code","padding":2}' "$CS" > "$CS.tmp" && mv "$CS.tmp" "$CS"
[ -f ~/.gitconfig.local ] || printf '[user]\n\tname = \n\temail = \n' > ~/.gitconfig.local
[ -f ~/.gitconfig.personal ] || printf '[user]\n\tname = \n\temail = \n' > ~/.gitconfig.personal
# Commit checks for this repo: private-name guard, secret scan, shellcheck
(cd "$D" && pre-commit install -t pre-commit -t commit-msg >/dev/null) && echo "  pre-commit hooks installed in $D"
touch ~/.bashrc.local

if is_wsl; then
  step "Nerd Font + Windows Terminal (Windows side)"
  WINHOME="$(wslpath "$(cd /mnt/c && cmd.exe /c 'echo %USERPROFILE%' 2>/dev/null | tr -d '\r')")"
  FONTDIR="$WINHOME/AppData/Local/Microsoft/Windows/Fonts"
  if ls "$FONTDIR"/CaskaydiaCoveNerdFont-Regular.ttf >/dev/null 2>&1; then
    echo "font already installed"
  else
    tmp="$(mktemp -d)"
    curl -fsSL -o "$tmp/f.zip" https://github.com/ryanoasis/nerd-fonts/releases/download/v3.4.0/CascadiaCode.zip
    unzip -q "$tmp/f.zip" -d "$tmp/f"; mkdir -p "$FONTDIR"
    for s in Regular Bold Italic BoldItalic; do cp "$tmp/f/CaskaydiaCoveNerdFont-$s.ttf" "$FONTDIR/"; done
    (cd /mnt/c && powershell.exe -NoProfile -Command '$d="$env:LOCALAPPDATA\Microsoft\Windows\Fonts"; foreach($s in "Regular","Bold","Italic","BoldItalic"){ New-ItemProperty -Path "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts" -Name "CaskaydiaCove Nerd Font $s (TrueType)" -Value "$d\CaskaydiaCoveNerdFont-$s.ttf" -PropertyType String -Force | Out-Null }') 
    rm -rf "$tmp"
  fi
  [ -f "$WINHOME/.wslconfig" ] || { cp "$D/wslconfig" "$WINHOME/.wslconfig"; echo "wrote .wslconfig (apply with 'wsl --shutdown')"; }
  WT="$(ls -d "$WINHOME"/AppData/Local/Packages/Microsoft.WindowsTerminal_*/LocalState/settings.json 2>/dev/null | head -1 || true)"
  if [ -n "$WT" ] && grep -q '"defaults": {},' "$WT"; then
    cp "$WT" "$WT.bak-$(date +%Y%m%d%H%M%S)"
    sed -i 's|"defaults": {},|"defaults": { "font": { "face": "CaskaydiaCove Nerd Font" } },|' "$WT"
    echo "Windows Terminal font set (restart Terminal)"
  elif [ -n "$WT" ] && ! grep -q 'CaskaydiaCove Nerd Font' "$WT"; then
    echo "!! Set Windows Terminal font to 'CaskaydiaCove Nerd Font' manually (Settings > Defaults > Appearance)"
  fi
fi

if is_wsl && command -v granted >/dev/null; then
  step "granted: open AWS console links in the Windows browser"
  granted browser set -b custom -p "$HOME/.local/bin/wslview" >/dev/null
fi

step "Done"
cat <<'MSG'
Next:
  - fill in ~/.gitconfig.local (name/email)
  - fill in ~/.gitconfig.personal (identity used for commits in this repo)
  - list words that must never be committed in ~/.config/dotfiles/banned-words
  - gh auth login && gh auth setup-git
  - sdm login   (set SDM_EMAIL in ~/.bashrc.local to skip the prompt)
  - AWS: create ~/.aws/config with your sso-session, then 'aws sso login --sso-session <name>'
  - open a new terminal (docker group + shell config)
MSG
