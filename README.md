# dotfiles

Ubuntu-on-WSL, Fedora KDE or CachyOS KDE workstation: bash (fish on CachyOS) + starship (pastel-powerline), git + delta, AWS/K8s/Terraform tooling.

## New machine

```bash
git clone <this repo> ~/dotfiles && ~/dotfiles/install.sh
# optional: NOPASSWD_SUDO=1 ~/dotfiles/install.sh
```

`install.sh` is idempotent. It installs apt basics, Homebrew + `Brewfile`, starship,
Docker Engine, symlinks the dotfiles, and on WSL installs CaskaydiaCove Nerd Font
and sets it as the Windows Terminal default.

On Fedora, `install.sh` first runs `os/fedora.sh` (the root half: RPM Fusion, build tools,
codecs, Docker, Steam and gaming tools, Slack, a user-owned Homebrew prefix), then installs
the Nerd Font locally and creates a Rosé Pine Konsole profile. Inside a Plasma session it
also runs `plasma/apply.sh` once: Rosé Pine colours, Papirus-Dark icons, Night Light, a floating
dock plus a slim top bar (`plasma/layout.js`), and the Depth wallpaper. `plasma/apply.sh --force`
re-applies it, replacing the current panels.

The shell follows the OS: CachyOS gets fish (its default), the others bash. `login_shell` in `lib.sh`
decides. `fish/config.fish` and `bashrc` hold the same aliases and functions, so change both together.

On CachyOS, it runs `os/cachyos.sh` instead. That script does the same jobs with pacman and skips
what CachyOS already ships (its kernel, ntsync, zram and sysctl tuning, pacman.conf tweaks):

- Native first: the Brewfile's CLI tools come from pacman (CachyOS builds them for your CPU), paru
  adds `timg` from the AUR (`AUR=` in `os/cachyos.sh`), uv adds mycli. Homebrew stays only for
  `Brewfile.arch`: granted and acli, whose vendors maintain the taps.
- Snapshots use `snap-pac` and appear in the boot menu (`limine-snapper-sync`, or `grub-btrfs` on GRUB).
- Gaming: `cachyos-gaming-meta` (proton-cachyos, wine-cachyos, umu), Steam, GameMode, MangoHud,
  Gamescope, ProtonUp-Qt, `scx-manager`. The Steam launch option is
  `game-performance gamemoderun mangohud %command%`.
- Also: fastest mirrors (`cachyos-rate-mirrors`), weekly cache cleanup (`paccache.timer`), and
  `paru/paru.conf` linked to `~/.config/paru/paru.conf`.

It refuses to run from the live ISO. `os/cachyos.sh --check` (no root, no changes) checks that every
package it installs still exists in the repos or the AUR. CI runs that check weekly, plus shellcheck on every script.

## What's here

| File               | Linked to                  |
|--------------------|----------------------------|
| `bashrc`           | `~/.bashrc`                |
| `fish/config.fish` | `~/.config/fish/config.fish` (CachyOS) |
| `gitconfig`        | `~/.gitconfig`             |
| `gitignore_global` | `~/.gitignore_global`      |
| `starship.toml`    | `~/.config/starship.toml`  |
| `bin/wslview`      | `~/.local/bin/wslview`     |
| `blerc`            | `~/.blerc` (ble.sh, bash only) |
| `claude/skills/*` | `~/.claude/skills/*` (diagram, slides) |
| `paru/paru.conf`   | `~/.config/paru/paru.conf` (CachyOS) |
| `Brewfile`         | `brew bundle` package list (WSL, Fedora) |
| `Brewfile.arch`    | `brew bundle` package list (CachyOS: vendor taps only) |
| `install.sh`       | entry point; `lib.sh` holds helpers shared with `os/*.sh` |
| `os/fedora.sh`, `os/cachyos.sh` | the root half of the setup for each distro |

Gaming and system extras: `gamemode/gamemode.ini` (→ `~/.config/gamemode.ini`) switches games
launched with `gamemoderun` onto the `scx_lavd` scheduler. The `os/*.sh` scripts install some files
system-wide: `etc/90-gaming.conf` (both), `etc/91-zram-swap.conf` and `etc/snapper.actions` (Fedora
only). `lsi` shows a folder's pictures as thumbnails in the terminal.

Untracked, per machine: `~/.gitconfig.local` (name/email), `~/.bashrc.local` or
`~/.config/fish/local.fish` (secrets, overrides).

## Handy

- `Ctrl-R` / `Ctrl-T` / `Alt-C` — fzf history / files / cd
- `z <dir>` — zoxide jump; `.envrc` auto-loads via direnv
- `assume <profile>` — switch AWS account/role (granted); `assume -c <profile>` — open console; `sso` to log in to AWS SSO (when expired); `awsp` — interactive AWS command builder
- `dbc [datasource] [db]` — StrongDM connect + open pgcli/mycli/valkey-cli (no args = fzf picker); `harlequin` — TUI SQL IDE
- `sdm login`, `sdm status`, `sdm connect <resource>` — StrongDM; `sdm k8s update-config` refreshes ~/.kube/config (then `kctx` to pick)
- `k`, `kctx`, `kns`, `k9s` — Kubernetes; `lg` — lazygit
- `wslview <url|file>` — open in Windows
- `→` accepts an autosuggestion; old prompts collapse to `❯`; right side shows duration, exit code, AWS, k8s, time

## Updating

```bash
brew bundle dump --file=~/dotfiles/Brewfile --force --tap --formula   # after brew install (WSL/Fedora)
# CachyOS: add new CLI tools to CLI= (or AUR=) in os/cachyos.sh, and to the Brewfile to keep both in step
cd ~/dotfiles && git add -A && git commit -m "..."
```
