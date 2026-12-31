#!/usr/bin/env bash
# Bootstrap a new Ubuntu/WSL, Fedora or CachyOS workstation from this repo. Safe to re-run.
# On Fedora/CachyOS the root-only setup lives in os/fedora.sh / os/cachyos.sh (run automatically if needed).
#   ./install.sh                 # everything
#   NOPASSWD_SUDO=1 ./install.sh # also enable passwordless sudo for $USER
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/lib.sh"
D="$DOTFILES"
OS="$(os_id)"
LOGIN_SHELL="$(login_shell)"   # fish on CachyOS, bash elsewhere (lib.sh)

if [ "${NOPASSWD_SUDO:-0}" = 1 ]; then
  step "Passwordless sudo"
  echo "$USER ALL=(ALL) NOPASSWD:ALL" | sudo tee "/etc/sudoers.d/$USER" >/dev/null
  sudo chmod 440 "/etc/sudoers.d/$USER" && sudo visudo -c >/dev/null
fi

if [ "$OS" = debian ]; then
  step "apt basics"
  sudo apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq build-essential curl git unzip librsvg2-bin fonts-inter
elif [ "$OS" = fedora ]; then
  step "Fedora system packages (os/fedora.sh)"
  if rpm -q gcc make moby-engine >/dev/null 2>&1 && [ -w /home/linuxbrew/.linuxbrew ]; then
    echo "already set up (re-run with: sudo $D/os/fedora.sh)"
  else
    sudo "$D/os/fedora.sh"
  fi
elif [ "$OS" = cachyos ]; then
  step "CachyOS system packages (os/cachyos.sh)"
  if pacman -Q base-devel docker go-yq >/dev/null 2>&1 && [ -w /home/linuxbrew/.linuxbrew ]; then
    echo "already set up (re-run with: sudo $D/os/cachyos.sh)"
  else
    sudo "$D/os/cachyos.sh"
  fi
  step "AUR packages (paru)"
  "$D/os/cachyos.sh" --aur
fi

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
# On CachyOS pacman/AUR provide the tools; brew only adds the vendor taps
if [ "$OS" = cachyos ]; then brew bundle --file="$D/Brewfile.arch"; else brew bundle --file="$D/Brewfile"; fi

# Brew deps that would shadow Ubuntu's own tools (curl, mount, kill, ...)
brew unlink util-linux curl systemd >/dev/null 2>&1 || true

step "uv tools"
uv tool install 'harlequin[postgres,mysql]' >/dev/null 2>&1 || uv tool upgrade harlequin
uv tool install poetry >/dev/null 2>&1 || uv tool upgrade poetry
# mycli comes from the Brewfile elsewhere; on Arch uv keeps it off the system Python
if [ "$OS" = cachyos ]; then uv tool install mycli >/dev/null 2>&1 || uv tool upgrade mycli; fi

step "Rust (rustup)"
if command -v rustup >/dev/null || [ -x ~/.cargo/bin/rustup ]; then
  echo "already installed (update with: rustup update)"
else
  curl --proto '=https' --tlsv1.2 -fsS https://sh.rustup.rs | sh -s -- -y --no-modify-path
fi

step "Starship"
export PATH="$HOME/.local/bin:$PATH"
command -v starship >/dev/null || { mkdir -p ~/.local/bin; curl -sS https://starship.rs/install.sh | sh -s -- -y -b ~/.local/bin; }

if [ "$LOGIN_SHELL" = bash ]; then
  step "ble.sh (bash line editor: autosuggestions, highlighting, transient prompt)"
  if [ -f ~/.local/share/blesh/ble.sh ]; then
    echo "already installed (update with: ble-update)"
  else
    tmp="$(mktemp -d)"
    curl -fsSL https://github.com/akinomyoga/ble.sh/releases/download/nightly/ble-nightly.tar.xz | tar -xJf - -C "$tmp"
    bash "$tmp/ble-nightly/ble.sh" --install ~/.local/share
    rm -rf "$tmp"
  fi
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
elif [ "$OS" != debian ]; then
  echo "not on apt: installed by os/$OS.sh"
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
link "$D/bashrc"           ~/.bashrc   # everywhere, so bash still works when it isn't the login shell
[ "$LOGIN_SHELL" = fish ] && link "$D/fish/config.fish" ~/.config/fish/config.fish
link "$D/gitconfig"        ~/.gitconfig
link "$D/gitignore_global" ~/.gitignore_global
link "$D/starship.toml"    ~/.config/starship.toml
is_wsl && link "$D/bin/wslview" ~/.local/bin/wslview
[ "$LOGIN_SHELL" = bash ] && link "$D/blerc" ~/.blerc
link "$D/tmux.conf"        ~/.tmux.conf
link "$D/lazygit/config.yml" ~/.config/lazygit/config.yml
link "$D/bat/themes"       ~/.config/bat/themes
link "$D/k9s/skins"        ~/.config/k9s/skins
[ "$OS" = cachyos ] && link "$D/paru/paru.conf" ~/.config/paru/paru.conf
bat cache --build >/dev/null
[ "$OS" = cachyos ] && { tldr --update >/dev/null 2>&1 || true; }   # tealdeer starts with an empty cache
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
[ "$LOGIN_SHELL" = fish ] && touch ~/.config/fish/local.fish

if [ "$LOGIN_SHELL" = fish ] && [ "$(basename "$(getent passwd "$USER" | cut -d: -f7)")" != fish ]; then
  step "Make fish the login shell"
  sudo usermod -s "$(command -v fish)" "$USER"
fi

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

if ! is_wsl; then
  step "Nerd Font + Konsole profile (native Linux)"
  FONTDIR=~/.local/share/fonts/CaskaydiaCove
  if ls "$FONTDIR"/CaskaydiaCoveNerdFont-Regular.ttf >/dev/null 2>&1 || grep -q 'CaskaydiaCove Nerd Font' <<<"$(fc-list)"; then
    echo "font already installed"
  else
    tmp="$(mktemp -d)"
    curl -fsSL -o "$tmp/f.zip" https://github.com/ryanoasis/nerd-fonts/releases/download/v3.4.0/CascadiaCode.zip
    mkdir -p "$FONTDIR"; unzip -q -o "$tmp/f.zip" 'CaskaydiaCoveNerdFont-*.ttf' -d "$FONTDIR"
    rm -rf "$tmp"; fc-cache -f
  fi
  link "$D/gamemode/gamemode.ini" ~/.config/gamemode.ini
  # Depth wallpaper for Plasma (its pictures live in a separate private repo)
  if command -v plasmashell >/dev/null; then
    [ -d ~/Projects/depthclock ] || git clone -q https://github.com/bkovaluk/plasma-depth-wallpaper ~/Projects/depthclock
    ~/Projects/depthclock/install.sh
  fi
  # Plasma look: colours, icons, Night Light, dock + top bar, wallpaper (once; --force to redo)
  command -v plasmashell >/dev/null && "$D/plasma/apply.sh"
  # Plasma colour scheme (applied by plasma/apply.sh below)
  link "$D/plasma/RosePine.colors" ~/.local/share/color-schemes/RosePine.colors
  if command -v konsole >/dev/null && [ ! -f ~/.local/share/konsole/Dotfiles.profile ]; then
    mkdir -p ~/.local/share/konsole
    ln -sfn "$D/konsole/RosePine.colorscheme" ~/.local/share/konsole/RosePine.colorscheme
    printf '[Appearance]\nColorScheme=RosePine\nFont=CaskaydiaCove Nerd Font,11,-1,5,400,0,0,0,0,0,0,0,0,0,0,1\n\n[General]\nName=Dotfiles\nParent=FALLBACK/\n\n[Scrolling]\nHistoryMode=2\n' \
      > ~/.local/share/konsole/Dotfiles.profile
    kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile Dotfiles.profile
    echo "Konsole default profile set to 'Dotfiles' (new windows)"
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
  - sdm login   (set SDM_EMAIL in ~/.bashrc.local, or ~/.config/fish/local.fish on CachyOS, to skip the prompt)
  - AWS: create ~/.aws/config with your sso-session, then 'aws sso login --sso-session <name>'
  - open a new terminal (docker group + shell config)
MSG
