# Listing (eza instead of ls)
alias ls='eza'
alias ll='eza -la --git --icons --group-directories-first'
alias lt='eza --tree --level=2 --icons'

# Shell
alias reload='exec zsh'
alias path='echo $PATH | tr ":" "\n"'
alias flushdns='sudo dscacheutil -flushcache && sudo killall -HUP mDNSResponder'
alias brewup='brew update && brew upgrade && brew cleanup'

# Folders
alias dotfiles='cd $DOTFILES'
alias dev='cd $HOME/dev'

# Claude Code: `claude` = work, `claude-personal` = personal
alias claude-personal='CLAUDE_CONFIG_DIR=$HOME/.claude-personal claude'
