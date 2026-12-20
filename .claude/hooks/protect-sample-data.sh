#!/usr/bin/env bash
# PreToolUse: the sample data is used by the lessons and the docs, so Claude must not edit it.
file=$(python3 -c 'import json, sys; print(json.load(sys.stdin)["tool_input"].get("file_path", ""))')
case "$file" in
  */data/sample.csv | data/sample.csv)
    echo "Blocked by .claude/hooks/protect-sample-data.sh: data/sample.csv is read-only. Use a copy in a temp folder." >&2
    exit 2 ;;
esac
exit 0
