#!/bin/bash
# Which Claude account this session runs on, for the status line. Chosen from
# CLAUDE_CONFIG_DIR, which is also where each account's login lives:
# `claude` (work) uses ~/.claude, `claudia` sets ~/.claude-personal.
#
#   badge.sh icon             💼 or 🏠: statusline.sh puts it before the model name
#   badge.sh work|personal    🔴 WORK or 🟢 personal, printed only on that account.
#                             config.toml has one segment per account, each in its
#                             own color; the other one prints nothing and is hidden.
case "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" in
  *claude-personal*) account=personal ;;
  *)                 account=work ;;
esac
case "$1" in
  icon)       if [ "$account" = work ]; then echo "💼"; else echo "🏠"; fi ;;
  "$account") if [ "$account" = work ]; then echo "🔴 WORK"; else echo "🟢 personal"; fi ;;
esac
