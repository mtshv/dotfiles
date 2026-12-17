#!/bin/bash
# Claude Code status line: runs ccline, first telling it the auto-compact window
# Claude Code is really using, so "to compact" stays right after /autocompact changes.
# Since Claude Code v2.1.336, used_percentage counts against that window, so
# window = total_input_tokens / used_percentage. ccline v2.0.1 predates this.
input=$(cat)
win=$(jq -r '
  .context_window as $c
  | if ($c.used_percentage // 0) >= 1 and ($c.total_input_tokens // 0) > 0 then
      ($c.total_input_tokens * 100 / $c.used_percentage) as $w
      | ([400000, 1000000] | map(select(((. - $w) | if . < 0 then -. else . end) <= . * 0.12)) | first)
        // (($w / 10000 | round) * 10000)
      | [., ($c.context_window_size // .)] | min | floor
    else empty end' <<<"$input" 2>/dev/null)
# Each account keeps its own ccline folder (binary links, state, quota ledger),
# so the work (`claude`, ~/.claude) and personal (`claudia`, ~/.claude-personal)
# numbers never mix; only the scripts and config.toml are shared.
export CCLINE_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/ccline"
[ -n "$win" ] && export CLAUDE_CODE_AUTO_COMPACT_WINDOW="$win"
# Account emoji (💼 work, 🏠 personal) right before the model name. ccline shows
# display_name as given and keys its model state by id, so this changes only the text.
mark=$("$CCLINE_HOME/badge.sh" icon)
marked=$(jq -c --arg m "$mark" '
  if (.model.display_name | type) == "string" then .model.display_name = "\($m) \(.model.display_name)" else . end' <<<"$input" 2>/dev/null)
[ -n "$mark" ] && [ -n "$marked" ] && input=$marked
printf '%s' "$input" | exec "$CCLINE_HOME/ccline"
