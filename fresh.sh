#!/bin/sh

# Go to the folder this script lives in, so ./Brewfile etc. are found
cd "$(dirname "$0")"

echo "Setting up your Mac..."

# Check if Xcode Command Line Tools are installed
if ! xcode-select -p &>/dev/null; then
  echo "Xcode Command Line Tools not found. Installing..."
  xcode-select --install
else
  echo "Xcode Command Line Tools already installed."
fi

# Check for Oh My Zsh and install if we don't have it
# RUNZSH=no keeps it from dropping you into a new shell mid-script;
# KEEP_ZSHRC=yes stops it touching .zshrc (we symlink our own below).
if [ ! -d "$HOME/.oh-my-zsh" ]; then
  RUNZSH=no KEEP_ZSHRC=yes /bin/sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/HEAD/tools/install.sh)"
fi

# Check for Homebrew and install if we don't have it
if test ! $(which brew); then
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

  # Persist brew on PATH for future shells (.zprofile loads before .zshrc on login)
  echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> $HOME/.zprofile
  eval "$(/opt/homebrew/bin/brew shellenv)"
fi

# Back up existing .zshrc (if it exists as a real file) and symlink the dotfiles version
if [ -f "$HOME/.zshrc" ] && [ ! -L "$HOME/.zshrc" ]; then
  mv "$HOME/.zshrc" "$HOME/.zshrc.backup"
fi
ln -sf "$HOME/.dotfiles/.zshrc" "$HOME/.zshrc"

# Same for the Powerlevel10k prompt config
if [ -f "$HOME/.p10k.zsh" ] && [ ! -L "$HOME/.p10k.zsh" ]; then
  mv "$HOME/.p10k.zsh" "$HOME/.p10k.zsh.backup"
fi
ln -sf "$HOME/.dotfiles/.p10k.zsh" "$HOME/.p10k.zsh"

# Same for the SSH config
mkdir -p "$HOME/.ssh"
if [ -f "$HOME/.ssh/config" ] && [ ! -L "$HOME/.ssh/config" ]; then
  mv "$HOME/.ssh/config" "$HOME/.ssh/config.backup"
fi
ln -sf "$HOME/.dotfiles/ssh/config" "$HOME/.ssh/config"

# Same for the git config
if [ -f "$HOME/.gitconfig" ] && [ ! -L "$HOME/.gitconfig" ]; then
  mv "$HOME/.gitconfig" "$HOME/.gitconfig.backup"
fi
ln -sf "$HOME/.dotfiles/git/config" "$HOME/.gitconfig"

# Same for the personal Claude Code profile (claude-personal): settings and status line
mkdir -p "$HOME/.claude-personal/ccline"
for f in settings.json ccline/config.toml ccline/statusline.sh ccline/summaries.sh ccline/badge.sh; do
  if [ -f "$HOME/.claude-personal/$f" ] && [ ! -L "$HOME/.claude-personal/$f" ]; then
    mv "$HOME/.claude-personal/$f" "$HOME/.claude-personal/$f.backup"
  fi
  ln -sf "$HOME/.dotfiles/claude/$f" "$HOME/.claude-personal/$f"
done

# The status line runs ccline (CCometixLine), which isn't in Homebrew: get its latest release
curl -fsSL https://github.com/Haleclipse/CCometixLine/releases/latest/download/ccline-macos-arm64.tar.gz | tar -xz -C "$HOME/.claude-personal/ccline"

# The work profile (`claude`, ~/.claude) shares the same status line but keeps its own
# ccline folder, so its state and quota numbers stay apart from the personal ones.
# Its settings.json isn't tracked: point its statusLine at ~/.claude/ccline/statusline.sh.
mkdir -p "$HOME/.claude/ccline"
for f in config.toml statusline.sh summaries.sh badge.sh; do
  ln -sf "$HOME/.dotfiles/claude/ccline/$f" "$HOME/.claude/ccline/$f"
done
ln -sf "$HOME/.claude-personal/ccline/ccline" "$HOME/.claude/ccline/ccline"

# Update Homebrew recipes
brew update

# Install all our dependencies with bundle (See Brewfile)
brew bundle --file ./Brewfile

# Install Node (LTS) through fnm; the first install becomes the default
fnm install --lts

# Create the projects folders: work repos in ~/dev/work, personal ones in ~/dev/personal
mkdir -p "$HOME/dev/work" "$HOME/dev/personal"

# Show symbols on the projects folders in Finder, the way Finder's Customize Folder
# does: the symbol's name, plus the "custom icon" flag that Finder needs to draw it.
# Any SF Symbol works, even ones its picker doesn't offer, such as </>.
# Undo with Customize Folder > Clear.
xattr -w 'com.apple.icon.folder#S' '{"sym":"chevron.left.forwardslash.chevron.right"}' "$HOME/dev"
xattr -w 'com.apple.icon.folder#S' '{"sym":"briefcase"}' "$HOME/dev/work"
xattr -w 'com.apple.icon.folder#S' '{"sym":"person"}' "$HOME/dev/personal"
SetFile -a C "$HOME/dev" "$HOME/dev/work" "$HOME/dev/personal"

# Set macOS preferences last; Dock and Finder restart when it finishes
source ./.macos
