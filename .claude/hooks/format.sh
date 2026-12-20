#!/usr/bin/env bash
# PostToolUse: after Claude edits or writes a Python file, format it with ruff.
file=$(python3 -c 'import json, sys; print(json.load(sys.stdin)["tool_input"].get("file_path", ""))')
case "$file" in
  *.py) uvx ruff format "$file" ;;
esac
exit 0
