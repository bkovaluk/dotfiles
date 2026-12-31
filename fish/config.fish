# ~/.config/fish/config.fish: the fish counterpart of bashrc, used on CachyOS (see login_shell in lib.sh).
# Keep the two in step: an alias or function added to one belongs in the other.

# CachyOS defaults first (greeting, !! and !$, notifications, pacman helpers), so ours win
test -f /usr/share/cachyos-fish-config/cachyos-config.fish
and source /usr/share/cachyos-fish-config/cachyos-config.fish

# PATH (for scripts too, so before the interactive check)
test -x /home/linuxbrew/.linuxbrew/bin/brew
and /home/linuxbrew/.linuxbrew/bin/brew shellenv fish | source
# keg-only DB clients from Homebrew: mysql, psql
for d in /home/linuxbrew/.linuxbrew/opt/{mysql-client,libpq}/bin ~/.cargo/bin ~/.local/bin
    test -d $d; and fish_add_path --global --move --path $d
end

status is-interactive; or return

function have
    type -q $argv[1]
end

# --- Completions (kubectl, helm, uv, gh, docker... ship their own for fish) ---
if have aws_completer
    function __aws_complete
        set -lx COMP_SHELL fish
        set -lx COMP_LINE (commandline -cp)
        aws_completer | string trim --right
    end
    complete -c aws -f -a '(__aws_complete)'
end
if have terraform
    function __terraform_complete
        set -lx COMP_LINE (commandline -cp)
        command terraform
    end
    complete -c terraform -f -a '(__terraform_complete)'
end
# StrongDM (urfave/cli completion protocol)
if have sdm
    function __sdm_complete
        set -l words (commandline -opc)
        set -l cur (commandline -ct)
        string match -q -- '-*' $cur; and set -a words $cur
        command $words --generate-bash-completion 2>/dev/null
    end
    complete -c sdm -a '(__sdm_complete)'
end

# dbc [datasource] [database]: connect via StrongDM and open the right client.
# No args: fzf-pick a datasource. Postgres defaults to db "postgres".
function dbc --description 'Open a StrongDM datasource in the right database client'
    set -l r $argv[1]
    set -l db $argv[2]
    if test -z "$r"
        set r (sdm status --json | jq -r '.[] | select(.type|test("mysql|postgres|redis|memcache")) | "\(.name)\t\(.type)"' \
            | fzf --prompt='datasource> ' --with-nth=1,2 --delimiter='\t' | cut -f1)
        test -n "$r"; or return 1
    end
    sdm connect "$r" >/dev/null; or return
    set -l info (sdm status --json | jq -r --arg r "$r" '.[] | select(.name==$r) | "\(.address) \(.type)"' | string split -m1 ' ')
    set -l port (string split -r -m1 : -- $info[1])[-1]
    set -l type $info[2]
    switch "$type"
        case '*postgres*' '*redshift*'
            test -n "$db"; or set db postgres
            pgcli "host=127.0.0.1 port=$port user=sdm dbname=$db sslmode=disable"
        case '*mysql*'
            set -l opts
            test -n "$db"; and set opts -D $db
            mycli -h 127.0.0.1 -P $port -u sdm $opts
        case '*redis*'
            valkey-cli -h 127.0.0.1 -p $port
        case '*'
            echo "connected: $r ($type) on 127.0.0.1:$port"
    end
end
have sdm
and complete -c dbc -f -n __fish_is_first_arg -a '(sdm status --json 2>/dev/null | jq -r \'.[] | select(.type|test("mysql|postgres|redis")) | .name\')'

# --- fzf (Ctrl-T files, Alt-C cd), atuin (Ctrl-R history), zoxide (z <dir>), direnv (.envrc) ---
if have fd
    set -gx FZF_DEFAULT_COMMAND 'fd --type f --hidden --follow --exclude .git --strip-cwd-prefix'
    set -gx FZF_CTRL_T_COMMAND 'fd --hidden --follow --exclude .git --strip-cwd-prefix'
    set -gx FZF_ALT_C_COMMAND 'fd --type d --hidden --follow --exclude .git --strip-cwd-prefix'
end
# Rosé Pine colours; previews: file contents (bat) or directory tree (eza)
set -gx FZF_DEFAULT_OPTS "--height=60% --layout=reverse --border=rounded --info=inline-right \
--color=fg:#908caa,bg:-1,hl:#ebbcba,fg+:#e0def4,bg+:#26233a,hl+:#ebbcba \
--color=border:#524f67,header:#31748f,gutter:-1,spinner:#f6c177,info:#9ccfd8 \
--color=pointer:#c4a7e7,marker:#eb6f92,prompt:#908caa"
set -gx FZF_CTRL_T_OPTS "--preview 'bat --color=always --style=numbers --line-range=:300 {} 2>/dev/null || eza --tree --level=2 --icons --color=always {}'"
set -gx FZF_ALT_C_OPTS "--preview 'eza --tree --level=2 --icons --color=always {} | head -100'"
set -gx BAT_THEME rose-pine
have fzf; and fzf --fish | source
have atuin; and atuin init fish --disable-up-arrow | source # after fzf so it wins Ctrl-R
have zoxide; and zoxide init fish | source
have direnv; and direnv hook fish | source

# --- Aliases ---
if have eza
    alias ls='eza --icons --group-directories-first'
    alias ll='eza -l --icons --git --group-directories-first'
    alias la='eza -la --icons --git --group-directories-first'
    alias l='eza -1 --icons --group-directories-first'
    alias tree='eza --tree --icons'
end
have bat; and alias cat='bat --paging=never'
have lazygit; and alias lg=lazygit

# lsi [files or dirs]: ls for pictures, a grid of thumbnails with file names
function lsi --description 'Show pictures as thumbnails in the terminal'
    have timg; or begin
        echo "lsi needs timg (paru -S timg)"
        return 1
    end
    set -q argv[1]; or set argv .
    set -l files
    for a in $argv
        if test -d "$a"
            set -a files (find "$a" -maxdepth 1 -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' \
                -o -iname '*.webp' -o -iname '*.gif' \) -print0 | sort -z | string split0)
        else
            set -a files $a
        end
    end
    if not set -q files[1]
        echo "no pictures here"
        return 0
    end
    timg --grid=4 --title --center -- $files
end

# Navigation (fish already has `cd -`)
alias ..='cd ..'
alias ...='cd ../..'
alias ....='cd ../../..'
function mkcd --description 'Make a directory and go into it'
    command mkdir -p -- $argv[1]; and cd -- $argv[1]
end

# Shell
alias c=clear
alias h=history
alias reload='exec fish'
alias paths='printf "%s\n" $PATH' # `path` in bash; that name is a fish builtin
alias mkdir='mkdir -pv'
alias df='df -h'
alias du='du -h'
alias free='free -h'
alias ports='ss -tulpn'
alias myip='curl -fsS https://ifconfig.me; echo'
if have nvim
    alias v=nvim
    alias vim=nvim
end

# Git (gs/gc are real binaries, hence gst/gcm)
alias g=git
alias gst='git status -sb'
alias ga='git add'
alias gaa='git add -A'
alias gcm='git commit -m'
alias gca='git commit --amend'
alias gd='git diff'
alias gds='git diff --staged'
alias gco='git checkout'
alias gsw='git switch'
alias gb='git branch'
alias gp='git push'
alias gpf='git push --force-with-lease'
alias gpl='git pull --rebase'
alias gf='git fetch --all --prune'
alias gl='git log --oneline --graph --decorate -20'
alias gla='git log --oneline --graph --decorate --all'

# gh profiles: in a repo whose git config sets github.user (see ~/.gitconfig.personal),
# run gh as that account; everywhere else gh uses its active account (work).
function gh --wraps gh --description 'gh, using the account for the current repo'
    if test "$argv[1]" != auth
        set -l u (command git config --get github.user 2>/dev/null)
        if test -n "$u"
            set -l t (command gh auth token --user $u 2>/dev/null)
            if test -n "$t"
                GH_TOKEN=$t command gh $argv
                return
            end
        end
    end
    command gh $argv
end

# Containers / infra
if have docker
    alias d=docker
    alias dps='docker ps'
    alias dco='docker compose'
end
have terraform; and alias tf=terraform
if have kubectl
    alias k=kubectl
    alias kg='kubectl get'
    alias kgp='kubectl get pods'
    alias kd='kubectl describe'
    alias kl='kubectl logs -f'
    alias kaf='kubectl apply -f'
    alias kx='kubectl exec -it'
end
alias kctx=kubectx
alias kns=kubens
# granted: assume <profile>
have assume.fish; and alias assume='source (type -p assume.fish)'
# AWS CLI auto-prompt: incomplete commands (e.g. `aws ec2`) open the interactive prompt.
# Set here, not in ~/.aws/config, so scripts and non-interactive shells are unaffected.
set -gx AWS_CLI_AUTO_PROMPT on-partial
alias awsp='aws --cli-auto-prompt' # force the interactive prompt

# Machine-specific / secret settings (not tracked in git); the fish ~/.bashrc.local
test -f ~/.config/fish/local.fish; and source ~/.config/fish/local.fish

# Terminal tab title: "dir"
function fish_title
    string replace -r "^$HOME" '~' -- $PWD
end

# Starship prompt (keep last); old prompts collapse to ❯
if have starship
    function starship_transient_prompt_func
        starship module character
    end
    starship init fish | source
    enable_transience
end
