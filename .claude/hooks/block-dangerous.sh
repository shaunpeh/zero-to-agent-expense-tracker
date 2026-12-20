#!/usr/bin/env bash
# PreToolUse: stop Bash commands we never want Claude to run. Exit 2 blocks the call.
cmd=$(python3 -c 'import json, sys; print(json.load(sys.stdin)["tool_input"].get("command", ""))')
if echo "$cmd" | grep -Eq 'rm -rf|git push'; then
  echo "Blocked by .claude/hooks/block-dangerous.sh: no rm -rf or git push here." >&2
  exit 2
fi
exit 0
