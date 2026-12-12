# mtshv's dotfiles

My Mac setup: apps, shell and macOS settings, ready to rebuild a new Mac with one script.

Based on [Dries Vints's dotfiles](https://github.com/driesvints/dotfiles).

## What's inside

| File | What it does |
|---|---|
| `fresh.sh` | Sets up a new Mac: Homebrew, Oh My Zsh, apps, Node, links, macOS settings |
| `Brewfile` | Apps and command-line tools, installed with `brew bundle` |
| `.zshrc`, `aliases.zsh` | Zsh with Oh My Zsh |
| `.p10k.zsh` | Powerlevel10k prompt |
| `.macos` | macOS settings (Dock, Finder, keyboard, languages) |
| `ssh/config` | SSH through the 1Password agent |
| `git/config`, `git/ignore` | Git settings, and files git ignores in every repo |
| `claude/` | Claude Code settings for my personal profile (`claude-personal`), and its status line: [CCometixLine](https://github.com/Haleclipse/CCometixLine) with my layout and two small scripts |
| `bin/` | My scripts, on the PATH. `consensus`: several AIs weigh in on a decision, then I decide |

## Set up a new Mac

### Before you start

- Update macOS.
- Sign in to the App Store, so `brew bundle` can install App Store apps.

### Install

1. Clone this repo over HTTPS (no SSH keys yet). If macOS asks to install the Command Line Tools, accept and run the command again.

   ```sh
   git clone https://github.com/mtshv/dotfiles.git ~/.dotfiles
   ```

2. Run the setup script. It asks for your password once.

   ```sh
   ~/.dotfiles/fresh.sh
   ```

3. Restart the Mac.

### After running fresh.sh

These can't be scripted:

- [ ] **1Password**: sign in, then turn on Settings → Developer → Use the SSH agent. Switch this repo to SSH:
  ```sh
  git -C ~/.dotfiles remote set-url origin git@github.com:mtshv/dotfiles.git
  ```
- [ ] **Xcode**: open it once and accept the prompts, then choose it under Settings → Locations → Command Line Tools.
- [ ] **Safari**: Settings → Advanced → turn on "Show features for web developers" (Develop menu).
- [ ] **Alfred**: Settings → General → set the hotkey to Option+Space.

## Day to day

- **Add an app:** add it to `Brewfile`, then run `brew bundle --file ~/.dotfiles/Brewfile`.
- **Change a macOS setting:** add it to `.macos` and run `bash ~/.dotfiles/.macos`. Re-running is safe, but it clears the Dock.
- **Secrets and machine-only settings:** put them in `~/.zshrc.local`. It's loaded last and never committed.
- **Claude Code settings:** `~/.claude-personal/settings.json` is a link to `claude/settings.json`, so changes made in Claude Code land here; commit them when they're worth keeping.
- **Update ccline:** it shows `update` in the status line when a new version is out. Get it by running the `curl` line from `fresh.sh` again. Saving in ccline's own setup screen (`ccline -c`) replaces the `config.toml` link with a plain file: copy it over `claude/ccline/config.toml` and link it again.
