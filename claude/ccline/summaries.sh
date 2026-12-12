#!/bin/bash
# Counts how many times this Claude Code chat was summarized (auto or /compact).
# Reads the status line JSON on stdin and counts compaction markers in the transcript.
f=$(jq -r '.transcript_path // empty')
n=$(grep -c '"subtype":"compact_boundary"' "$f" 2>/dev/null)
n=${n:-0}
if [ "$n" = 1 ]; then echo "1 summary"; else echo "$n summaries"; fi
