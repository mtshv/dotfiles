# ==============================================================================
# INSTANT PROMPT (must stay at the very top)
# ==============================================================================
# Enable Powerlevel10k instant prompt. Should stay close to the top of ~/.zshrc.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# ==============================================================================
# ENVIRONMENT VARIABLES
# ==============================================================================

# React Native Android: Azul Zulu JDK 17
export JAVA_HOME="/Library/Java/JavaVirtualMachines/zulu-17.jdk/Contents/Home"

# Android SDK
export ANDROID_HOME="$HOME/Library/Android/sdk"
export PATH="$PATH:$ANDROID_HOME/emulator"
export PATH="$PATH:$ANDROID_HOME/platform-tools"

# Path to your dotfiles
export DOTFILES="$HOME/.dotfiles"

# Locale (LANG sets every LC_* category)
export LANG="en_US.UTF-8"

# ==============================================================================
# HISTORY & ZSH OPTIONS
# ==============================================================================

# History file and size
HISTFILE="$HOME/.zsh_history"
HISTSIZE=50000
SAVEHIST=20000
HIST_STAMPS="dd.mm.yyyy"

# History behavior
setopt HIST_IGNORE_ALL_DUPS       # Remove older duplicate entries
setopt HIST_FIND_NO_DUPS          # Do not show dupes during history search
setopt SHARE_HISTORY              # Share history between sessions

# Usability options
setopt AUTO_CD                    # `cd` by just typing directory
setopt INTERACTIVE_COMMENTS       # Allow comments in interactive commands
setopt NO_BEEP                    # No bell

# ==============================================================================
# OH MY ZSH CONFIGURATION
# ==============================================================================

# Path to your Oh My Zsh installation
export ZSH="$HOME/.oh-my-zsh"

# Theme: Leave empty because Powerlevel10k is loaded manually below
# This prevents OMZ from loading a theme that gets immediately overwritten
ZSH_THEME=""

# Oh My Zsh's custom folder. From here it loads every *.zsh file
# (aliases.zsh) and any plugin with its own folder in plugins/.
ZSH_CUSTOM="$DOTFILES"

# Plugins (order matters: syntax-highlighting should be last)
plugins=(
  git
  fzf                     # trying out (Dec 2026); remove if I don't use Ctrl+R / Ctrl+T
  zoxide                  # trying out (Dec 2026); remove if I don't use `z`
  zsh-autosuggestions
  zsh-syntax-highlighting
)

# Update Oh My Zsh in the background instead of asking every 2 weeks
zstyle ':omz:update' mode auto

# More Oh My Zsh options (set them above this line):
# ~/.oh-my-zsh/templates/zshrc.zsh-template

# Load Oh My Zsh
source "$ZSH/oh-my-zsh.sh"

# ==============================================================================
# NODE.JS VIA FNM (Fast Node Manager)
# ==============================================================================

# Auto-switch Node versions based on .node-version or .nvmrc
# Guarded with 'command -v' so the shell doesn't crash if fnm is missing
if command -v fnm >/dev/null 2>&1; then
  eval "$(fnm env --use-on-cd --shell zsh)"
fi

# ==============================================================================
# POWERLEVEL10K THEME
# ==============================================================================

# Load Powerlevel10k from Homebrew if installed
if command -v brew >/dev/null 2>&1; then
  if [[ -r "$(brew --prefix)/share/powerlevel10k/powerlevel10k.zsh-theme" ]]; then
    source "$(brew --prefix)/share/powerlevel10k/powerlevel10k.zsh-theme"
  fi
fi

# Load your personal P10k config
[[ ! -f ~/.p10k.zsh ]] || source ~/.p10k.zsh

# ==============================================================================
# PNPM
# ==============================================================================

# Added by the pnpm installer; it looks for the "# pnpm" markers to update it
# pnpm
export PNPM_HOME="$HOME/Library/pnpm"
case ":$PATH:" in
  *":$PNPM_HOME:"*) ;;
  *) export PATH="$PNPM_HOME:$PATH" ;;
esac
# pnpm end

# ==============================================================================
# OBSIDIAN LIBRARY
# ==============================================================================
# Weekly update of the docs in the Obsidian "library" vault (obsidian/library-sync.py).
# It starts from the terminal because macOS lets background jobs create files in
# iCloud Drive but not change them; the terminal app has that permission.
# Skips at once (no Python started) if the last update was under 6.5 days ago.
() {
  local -a recent=( ~/.local/state/library-sync/last-success(N.mh-156) )
  (( $#recent )) && return
  nohup /usr/bin/python3 -I ~/.dotfiles/obsidian/library-sync.py \
    </dev/null >>~/Library/Logs/library-sync.log 2>&1 &!
}

# ==============================================================================
# LOCAL/PRIVATE OVERRIDES
# ==============================================================================
# Load machine-specific or sensitive overrides (API keys, work paths, etc.)
# This file is gitignored.
[[ -f ~/.zshrc.local ]] && source ~/.zshrc.local
