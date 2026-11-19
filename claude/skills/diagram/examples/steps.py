"""A long script, step by step, over several rows: what dotfiles' install.sh does and what
it leaves in the home directory (flowchart kit with notes, wrap, fan, listing, snippet).

    python3 ~/.claude/skills/diagram/render.py steps.py --out . --png

Copy this when a flow has more steps than one row holds, or when a step's result is a
list of files or settings. Each card is one `step` in the script; notes say what it
installs; wrap() carries the flow to the next row; fan() branches to the lists.
"""

from diagram import WIDE, boundary, card, card_foot, chain, exit_pill, fan, footer, head, listing, place, snippet, wrap

HALF_W = WIDE / 2
PITCH = 200  # row to row: clears three note lines and the wrap line under them
TOP = 170  # centre y of the first row

# (title, sub, notes, wsl only, optional)
ROWS = [
    [
        ("Passwordless sudo", "if NOPASSWD_SUDO=1", ["/etc/sudoers.d/$USER"], False, True),
        ("apt basics", "build tools and fonts", ["build-essential curl", "git unzip librsvg2-bin", "fonts-inter"], False, False),
        ("/etc/wsl.conf", "systemd and PATH", ["systemd=true", "appendWindowsPath=false", "then wsl --shutdown"], True, False),
        ("Homebrew", "brew bundle Brewfile", ["awscli gh kubectl helm", "terraform jq uv, more", "brew's curl unlinked"], False, False),
        ("uv tools", "uv tool install", ["harlequin", "postgres, mysql extras"], False, False),
    ],
    [
        ("Starship", "prompt, if missing", ["starship.rs installer"], False, False),
        ("ble.sh", "bash line editor", ["autosuggest, highlight", "~/.local/share/blesh"], False, False),
        ("StrongDM CLI", "sdm, if missing", ["run sdm login after"], False, False),
        ("Docker Engine", "if docker is missing", ["docker-ce from apt repo", "buildx, compose plugins", "$USER in docker group"], False, False),
    ],
    [
        ("Symlink dotfiles", "backs up to *.bak", [], False, False),
        ("Font and Terminal", "Windows side", ["CaskaydiaCove Nerd Font", ".wslconfig, if missing", "Windows Terminal font"], True, False),
        ("granted", "when installed", ["AWS console links open", "in the Windows browser"], True, False),
        ("Done", "prints next steps", ["git identity, gh auth", "sdm login, AWS SSO", "open a new terminal"], False, False),
    ],
]

LINKS = [
    ("~/.bashrc", "bashrc"),
    ("~/.gitconfig", "gitconfig"),
    ("~/.gitignore_global", "gitignore_global"),
    ("~/.blerc", "blerc"),
    ("~/.tmux.conf", "tmux.conf"),
    ("~/.config/starship.toml", "starship.toml"),
    ("~/.config/lazygit/config.yml", "lazygit/config.yml"),
    ("~/.config/bat/themes", "bat/themes"),
    ("~/.config/k9s/skins", "k9s/skins"),
    ("~/.local/bin/wslview", "bin/wslview"),
    ("~/.claude/skills/<name>", "claude/skills/*/"),
]

WRITTEN = [
    ("~/.config/k9s/config.yaml", "rose-pine skin, if missing"),
    ("~/.config/btop/btop.conf", "TTY theme, if missing"),
    ("~/.claude/settings.json", "status line set to starship"),
    ("~/.gitconfig.local", "blank name and email, if missing"),
    ("~/.bashrc.local", "created if missing"),
    ("bat cache", "rebuilt for the linked themes"),
]

WINDOWS = [f"~/.local/bin/{exe}" for exe in ("cmd.exe", "clip.exe", "wsl.exe", "powershell.exe", "explorer.exe")]

# The body of link() in install.sh, as written
LINK_FN = ['mkdir -p "$(dirname "$2")"', '[ -e "$2" ] && [ ! -L "$2" ] \\', '  && mv "$2" "$2.bak"', 'ln -sfn "$1" "$2"']


def draw(t):
    xs = place(["wide"] * 5)
    width, height = 1118, 1040
    p = head(
        width,
        height,
        t,
        "dotfiles  ·  install.sh",
        "Bootstraps a new Ubuntu or WSL workstation: installs the tools, then links this repo's config into the home directory.",
        alt=(
            "install.sh runs, in order: optional passwordless sudo, apt basics, wsl.conf on WSL, Homebrew and the "
            "Brewfile, uv tools, Starship, ble.sh, the StrongDM CLI, Docker Engine, symlinking the dotfiles into the "
            "home directory, the Nerd Font and Windows Terminal setup on WSL, granted on WSL, then a list of next steps."
        ),
    )

    for r, row in enumerate(ROWS):
        cy = TOP + r * PITCH
        rx = xs[: len(row)]
        wsl = [i for i, step in enumerate(row) if step[3]]
        if wsl:
            left, right = rx[wsl[0]] - HALF_W - 30, rx[wsl[-1]] + HALF_W + 30
            p.append(boundary(left, cy - 55, right - left, 150, "WSL ONLY", "region", t, dashed=True))
        for x, (title, sub, notes, _, optional) in zip(rx, row, strict=True):
            p.append(card(x, cy, title, sub, t, dashed=optional, w=WIDE, notes=notes))
        p.append(chain(rx, ["wide"] * len(row), cy, t))
        if r + 1 < len(ROWS):
            p.append(wrap(rx[-1] + HALF_W, cy, xs[0], cy + PITCH - 29, t))

    # The real code behind the symlink step, in the row's free slot
    link_cy = TOP + 2 * PITCH
    p.append(snippet(xs[4], link_cy, LINK_FN, t, label="link(), run once per file"))

    # What the symlink step leaves behind: one trunk, three lists
    top, bottom = 715, 992
    pill_y = top + 34
    pills = [(237, "symlinks into the repo"), (601, "written, not linked"), (xs[4], "Windows programs")]
    p.append(boundary(44, top, 770, bottom - top, "HOME DIRECTORY", "dim", t))
    p.append(boundary(844, top, 230, bottom - top, "WSL ONLY", "region", t, dashed=True))
    p.extend(exit_pill(cx, pill_y, label, t) for cx, label in pills)
    p.append(fan((xs[0], card_foot(link_cy)), [(cx, pill_y - 13) for cx, _ in pills], link_cy + 115, t))

    y = top + 72
    p.append(listing(64, y, LINKS, t, heading=("in the home directory", "points to, in the repo"), col=198))
    p.append(listing(420, y, WRITTEN, t, heading="k9s and btop rewrite their own config, so it is seeded instead"))
    p.append(listing(864, y, WINDOWS, t, heading="each links into /mnt/c/Windows"))

    p.append(
        footer(
            height,
            "Safe to re-run: Starship, ble.sh, sdm and Docker are skipped when already installed, "
            "and a real file in the way of a link is moved to *.bak first.",
            t,
        )
    )
    p.append("</svg>")
    return "".join(p)
