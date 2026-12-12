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
alias work='cd $HOME/dev/work'
alias personal='cd $HOME/dev/personal'

# Named folders: ~work and ~personal work inside any path (cd ~work/<repo>),
# and zsh shows ~/dev/work/<repo> as ~work/<repo>
hash -d work=$HOME/dev/work personal=$HOME/dev/personal

# Claude Code: `claude` = work (~/.claude), `claude-personal` = personal.
# Started in ~, Claude Code reads ~/.claude/settings.json as project settings,
# so the work model, hooks and plugins override the personal ones.
# --setting-sources user makes it read only the personal settings there.
# In any other folder, repo settings still apply as usual.
function claude-personal {
  if [[ $PWD == $HOME ]]; then
    CLAUDE_CONFIG_DIR=$HOME/.claude-personal command claude --setting-sources user "$@"
  else
    CLAUDE_CONFIG_DIR=$HOME/.claude-personal command claude "$@"
  fi
}
alias claudia='claude-personal'
