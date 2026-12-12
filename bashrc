# ~/.bashrc: executed by bash(1) for non-login shells.
# see /usr/share/doc/bash/examples/startup-files (in the package bash-doc)
# for examples

# If not running interactively, don't do anything
case $- in
    *i*) ;;
      *) return;;
esac

# ble.sh: syntax highlighting, autosuggestions, transient/right prompt (attached at end)
[[ -f ~/.local/share/blesh/ble.sh ]] && source -- ~/.local/share/blesh/ble.sh --attach=none

# don't put duplicate lines or lines starting with space in the history.
# See bash(1) for more options
HISTCONTROL=ignoreboth:erasedups

# append to the history file, don't overwrite it
shopt -s histappend

# for setting history length see HISTSIZE and HISTFILESIZE in bash(1)
HISTSIZE=100000
HISTFILESIZE=100000

# check the window size after each command and, if necessary,
# update the values of LINES and COLUMNS.
shopt -s checkwinsize

# If set, the pattern "**" used in a pathname expansion context will
# match all files and zero or more directories and subdirectories.
#shopt -s globstar

# make less more friendly for non-text input files, see lesspipe(1)
[ -x /usr/bin/lesspipe ] && eval "$(SHELL=/bin/sh lesspipe)"

# enable color support of ls and also add handy aliases
if [ -x /usr/bin/dircolors ]; then
    test -r ~/.dircolors && eval "$(dircolors -b ~/.dircolors)" || eval "$(dircolors -b)"
    alias ls='ls --color=auto'
    #alias dir='dir --color=auto'
    #alias vdir='vdir --color=auto'

    alias grep='grep --color=auto'
    alias fgrep='fgrep --color=auto'
    alias egrep='egrep --color=auto'
fi

# colored GCC warnings and errors
#export GCC_COLORS='error=01;31:warning=01;35:note=01;36:caret=01;32:locus=01:quote=01'

# some more ls aliases
alias ll='ls -alF'
alias la='ls -A'
alias l='ls -CF'

# Add an "alert" alias for long running commands.  Use like so:
#   sleep 10; alert
alias alert='notify-send --urgency=low -i "$([ $? = 0 ] && echo terminal || echo error)" "$(history|tail -n1|sed -e '\''s/^\s*[0-9]\+\s*//;s/[;&|]\s*alert$//'\'')"'

# Alias definitions.
# You may want to put all your additions into a separate file like
# ~/.bash_aliases, instead of adding them here directly.
# See /usr/share/doc/bash-doc/examples in the bash-doc package.

if [ -f ~/.bash_aliases ]; then
    . ~/.bash_aliases
fi

# enable programmable completion features (you don't need to enable
# this, if it's already enabled in /etc/bash.bashrc and /etc/profile
# sources /etc/bash.bashrc).
if ! shopt -oq posix; then
  if [ -f /usr/share/bash-completion/bash_completion ]; then
    . /usr/share/bash-completion/bash_completion
  elif [ -f /etc/bash_completion ]; then
    . /etc/bash_completion
  fi
fi

[ -x /home/linuxbrew/.linuxbrew/bin/brew ] && eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv bash)"
export PATH="$HOME/.local/bin:$PATH"
# shellcheck disable=SC1090  # rustup's cargo/rustc
[ -f ~/.cargo/env ] && . ~/.cargo/env
# keg-only DB clients from Homebrew: mysql, psql
for d in /home/linuxbrew/.linuxbrew/opt/{mysql-client,libpq}/bin; do [ -d "$d" ] && PATH="$d:$PATH"; done

# --- CLI tooling (managed in ~/dotfiles) ---
have() { command -v "$1" >/dev/null 2>&1; }

# Homebrew-installed bash completions (gh, etc.)
for f in /home/linuxbrew/.linuxbrew/etc/bash_completion.d/*; do [ -r "$f" ] && . "$f"; done
unset f

# Completions
have aws_completer && complete -C "$(command -v aws_completer)" aws
have kubectl   && { source <(kubectl completion bash); alias k=kubectl; complete -o default -F __start_kubectl k; }
have helm      && source <(helm completion bash)
have terraform && complete -C "$(command -v terraform)" terraform
have uv        && eval "$(uv generate-shell-completion bash)"
# StrongDM (urfave/cli completion protocol)
_sdm_complete() {
  local cur="${COMP_WORDS[COMP_CWORD]}" words
  if [[ $cur == -* ]]; then words=$("${COMP_WORDS[@]:0:COMP_CWORD}" "$cur" --generate-bash-completion 2>/dev/null)
  else words=$("${COMP_WORDS[@]:0:COMP_CWORD}" --generate-bash-completion 2>/dev/null); fi
  COMPREPLY=($(compgen -W "$words" -- "$cur"))
}
have sdm && complete -o bashdefault -o default -F _sdm_complete sdm

# dbc [datasource] [database] — connect via StrongDM and open the right client.
# No args: fzf-pick a datasource. Postgres defaults to db "postgres".
dbc() {
  local r="$1" db="$2" info port type
  if [ -z "$r" ]; then
    r=$(sdm status --json | jq -r '.[] | select(.type|test("mysql|postgres|redis|memcache")) | "\(.name)\t\(.type)"' \
        | fzf --prompt='datasource> ' --with-nth=1,2 --delimiter='\t' | cut -f1) || return
    [ -z "$r" ] && return 1
  fi
  sdm connect "$r" >/dev/null || return
  info=$(sdm status --json | jq -r --arg r "$r" '.[] | select(.name==$r) | "\(.address) \(.type)"')
  port=${info%% *}; port=${port##*:}; type=${info#* }
  case "$type" in
    *postgres*|*redshift*) pgcli "host=127.0.0.1 port=$port user=sdm dbname=${db:-postgres} sslmode=disable" ;;
    *mysql*)               mycli -h 127.0.0.1 -P "$port" -u sdm ${db:+-D "$db"} ;;
    *redis*)               valkey-cli -h 127.0.0.1 -p "$port" ;;
    *) echo "connected: $r ($type) on 127.0.0.1:$port" ;;
  esac
}
_dbc_complete() { [ "$COMP_CWORD" = 1 ] && COMPREPLY=($(compgen -W "$(sdm status --json 2>/dev/null | jq -r '.[] | select(.type|test("mysql|postgres|redis")) | .name')" -- "${COMP_WORDS[1]}")); }
have sdm && complete -F _dbc_complete dbc

# fzf (Ctrl-R history, Ctrl-T files, Alt-C cd), zoxide (z <dir>), direnv (.envrc)
if have fd; then
  export FZF_DEFAULT_COMMAND='fd --type f --hidden --follow --exclude .git --strip-cwd-prefix'
  export FZF_CTRL_T_COMMAND='fd --hidden --follow --exclude .git --strip-cwd-prefix'
  export FZF_ALT_C_COMMAND='fd --type d --hidden --follow --exclude .git --strip-cwd-prefix'
fi
# Rosé Pine colours; previews: file contents (bat) or directory tree (eza)
export FZF_DEFAULT_OPTS="--height=60% --layout=reverse --border=rounded --info=inline-right \
--color=fg:#908caa,bg:-1,hl:#ebbcba,fg+:#e0def4,bg+:#26233a,hl+:#ebbcba \
--color=border:#524f67,header:#31748f,gutter:-1,spinner:#f6c177,info:#9ccfd8 \
--color=pointer:#c4a7e7,marker:#eb6f92,prompt:#908caa"
export FZF_CTRL_T_OPTS="--preview 'bat --color=always --style=numbers --line-range=:300 {} 2>/dev/null || eza --tree --level=2 --icons --color=always {}'"
export FZF_ALT_C_OPTS="--preview 'eza --tree --level=2 --icons --color=always {} | head -100'"
export BAT_THEME=rose-pine
have fzf    && eval "$(fzf --bash)"
# atuin: searchable shell history on Ctrl-R (after fzf so it wins the key; Up stays plain)
have atuin  && eval "$(atuin init bash --disable-up-arrow)"
have stern  && source <(stern --completion bash)
have zoxide && eval "$(zoxide init bash)"
have direnv && eval "$(direnv hook bash)"

# Open links (gh/aws sso login) in the Windows browser
have wslview && export BROWSER=wslview
# Windows Terminal already opens Ctrl+clicked links; stop Claude Code opening them a second time.
# Side effect: clicks, drags and hover do nothing inside Claude Code (wheel scrolling still works).
have wslview && export CLAUDE_CODE_DISABLE_MOUSE_CLICKS=1

# Aliases
if have eza; then
  alias ls='eza --icons --group-directories-first'
  alias ll='eza -l --icons --git --group-directories-first'
  alias la='eza -la --icons --git --group-directories-first'
  alias tree='eza --tree --icons'
fi
have eza && alias l='eza -1 --icons --group-directories-first' || alias l='ls -1F'
have bat     && alias cat='bat --paging=never'
have lazygit && alias lg=lazygit
# lsi [files or dirs]: ls for pictures — a grid of thumbnails with file names, right in the terminal
lsi() {
  have timg || { echo "lsi needs timg (dnf install timg / paru -S timg)"; return 1; }
  local args=() a
  for a in "${@:-.}"; do
    if [ -d "$a" ]; then
      while IFS= read -r -d '' f; do args+=("$f"); done < <(find "$a" -maxdepth 1 -type f \
        \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' -o -iname '*.gif' \) -print0 | sort -z)
    else args+=("$a"); fi
  done
  [ ${#args[@]} -gt 0 ] || { echo "no pictures here"; return 0; }
  timg --grid=4 --title --center -- "${args[@]}"
}

# Navigation
alias ..='cd ..' ...='cd ../..' ....='cd ../../..'
alias -- -='cd -'
mkcd() { mkdir -p -- "$1" && cd -- "$1" || return; }

# Shell
alias c=clear h=history
alias reload='exec bash'
alias path='printf "%s\n" "${PATH//:/$'"'\\n'"'}"'
alias mkdir='mkdir -pv'
alias df='df -h' du='du -h' free='free -h'
alias ports='ss -tulpn'
alias myip='curl -fsS https://ifconfig.me; echo'
have nvim && alias v=nvim vim=nvim
have xdg-open && alias open=xdg-open

# Git (gs/gc are real binaries — ghostscript, graphviz — hence gst/gcm)
alias g=git
alias gst='git status -sb'
alias ga='git add' gaa='git add -A'
alias gcm='git commit -m' gca='git commit --amend'
alias gd='git diff' gds='git diff --staged'
alias gco='git checkout' gsw='git switch' gb='git branch'
alias gp='git push' gpf='git push --force-with-lease' gpl='git pull --rebase'
alias gf='git fetch --all --prune'
alias gl='git log --oneline --graph --decorate -20' gla='git log --oneline --graph --decorate --all'
if [ -r /usr/share/bash-completion/completions/git ]; then
  . /usr/share/bash-completion/completions/git
  have __git_complete && __git_complete g __git_main
fi

# gh profiles: in a repo whose git config sets github.user (see ~/.gitconfig.personal),
# run gh as that account; everywhere else gh uses its active account (work).
gh() {
  local u t
  if [ "$1" != auth ] && u=$(git config --get github.user 2>/dev/null) && [ -n "$u" ] \
     && t=$(command gh auth token --user "$u" 2>/dev/null) && [ -n "$t" ]; then
    GH_TOKEN="$t" command gh "$@"
  else
    command gh "$@"
  fi
}

# Containers / infra
have docker && alias d=docker dps='docker ps' dco='docker compose'
have terraform && { alias tf=terraform; complete -C "$(command -v terraform)" tf; }
if have kubectl; then
  alias kg='kubectl get' kgp='kubectl get pods' kd='kubectl describe' kl='kubectl logs -f'
  alias kaf='kubectl apply -f' kx='kubectl exec -it'
fi
have assume && alias assume="source assume"   # granted: assume <profile>
# Work-specific aliases (SSO session names, internal hosts) live in ~/.bashrc.local
# AWS CLI auto-prompt: incomplete commands (e.g. `aws ec2`) open the interactive prompt.
# Set here, not in ~/.aws/config, so scripts and non-interactive shells are unaffected.
export AWS_CLI_AUTO_PROMPT=on-partial
alias awsp='aws --cli-auto-prompt'   # force the interactive prompt
alias kctx=kubectx kns=kubens

# lastshot [n]: WSL path of the newest Windows screenshot(s) — for handing images to Claude Code,
# since image paste doesn't cross the Windows→WSL clipboard
lastshot() {
  command ls -t /mnt/c/Users/*/OneDrive*/Pictures/Screenshots*/*.png /mnt/c/Users/*/Pictures/Screenshots*/*.png 2>/dev/null | head -n "${1:-1}"
}

# Machine-specific / secret settings (not tracked in git)
[ -f ~/.bashrc.local ] && . ~/.bashrc.local

# Terminal tab title: "dir" (starship calls this before each prompt)
set_win_title() { printf '\033]0;%s\007' "${PWD/#$HOME/\~}"; }
# shellcheck disable=SC2034  # read by starship's init script
starship_precmd_user_func=set_win_title

# Starship prompt (keep near last)
have starship && eval "$(starship init bash)"

# Attach ble.sh last
[[ ! ${BLE_VERSION-} ]] || ble-attach
