# dotfiles

Ubuntu-on-WSL or Fedora KDE workstation: bash + starship (pastel-powerline), git + delta, AWS/K8s/Terraform tooling.

## New machine

```bash
git clone <this repo> ~/dotfiles && ~/dotfiles/install.sh
# optional: NOPASSWD_SUDO=1 ~/dotfiles/install.sh
```

`install.sh` is idempotent. It installs apt basics, Homebrew + `Brewfile`, starship,
Docker Engine, symlinks the dotfiles, and on WSL installs CaskaydiaCove Nerd Font
and sets it as the Windows Terminal default.

On Fedora, `install.sh` first runs `fedora.sh` (the root half: RPM Fusion, build tools,
codecs, Docker, Steam and gaming tools, Slack, a user-owned Homebrew prefix), then installs
the Nerd Font locally and creates a Rosé Pine Konsole profile. Inside a Plasma session it
also runs `plasma/apply.sh` once: Rosé Pine colours, Papirus-Dark icons, Night Light, a floating
dock plus a slim top bar (`plasma/layout.js`), and the Depth wallpaper. `plasma/apply.sh --force`
re-applies it, replacing the current panels.

## What's here

| File               | Linked to                  |
|--------------------|----------------------------|
| `bashrc`           | `~/.bashrc`                |
| `gitconfig`        | `~/.gitconfig`             |
| `gitignore_global` | `~/.gitignore_global`      |
| `starship.toml`    | `~/.config/starship.toml`  |
| `bin/wslview`      | `~/.local/bin/wslview`     |
| `blerc`            | `~/.blerc` (ble.sh)          |
| `claude/skills/*` | `~/.claude/skills/*` (diagram, slides) |
| `Brewfile`         | `brew bundle` package list |

Fedora extras: `gamemode/gamemode.ini` (→ `~/.config/gamemode.ini`) switches games launched with
`gamemoderun` onto the `scx_lavd` scheduler; `etc/90-gaming.conf` and `snapper.actions` are
installed system-wide by `fedora.sh`. `lsi` shows a folder's pictures as thumbnails in the terminal.

Untracked, per machine: `~/.gitconfig.local` (name/email), `~/.bashrc.local` (secrets, overrides).

## Handy

- `Ctrl-R` / `Ctrl-T` / `Alt-C` — fzf history / files / cd
- `z <dir>` — zoxide jump; `.envrc` auto-loads via direnv
- `assume <profile>` — switch AWS account/role (granted); `assume -c <profile>` — open console; `sso` to log in to AWS SSO (when expired); `awsp` — interactive AWS command builder
- `dbc [datasource] [db]` — StrongDM connect + open pgcli/mycli/valkey-cli (no args = fzf picker); `harlequin` — TUI SQL IDE
- `sdm login`, `sdm status`, `sdm connect <resource>` — StrongDM; `sdm k8s update-config` refreshes ~/.kube/config (then `kctx` to pick)
- `k`, `kctx`, `kns`, `k9s` — Kubernetes; `lg` — lazygit
- `wslview <url|file>` — open in Windows
- `→` accepts a ble.sh autosuggestion; old prompts collapse to `❯`; right side shows duration, exit code, AWS, k8s, time

## Updating

```bash
brew bundle dump --file=~/dotfiles/Brewfile --force --tap --formula   # after brew install
cd ~/dotfiles && git add -A && git commit -m "..."
```
