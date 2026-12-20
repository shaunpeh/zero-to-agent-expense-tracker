#!/usr/bin/env bash
# Ask Claude Code (headless) for a short plain-English summary of one month's
# spending in data/sample.csv, then print the estimated cost of the run.
#
# Usage: scripts/month-summary.sh YYYY-MM
set -euo pipefail

if [[ $# -ne 1 || ! $1 =~ ^[0-9]{4}-(0[1-9]|1[0-2])$ ]]; then
    echo "usage: $0 YYYY-MM" >&2
    exit 2
fi
month=$1

# Run from the repo root so data/sample.csv and the project settings are found.
cd "$(dirname "$0")/.."

# The only thing Claude may do is run this one report command. The report already
# has the per-category totals and budgets, so Claude doesn't have to add anything up.
report_cmd="python3 -m expenses --file data/sample.csv report --month $month"

prompt="Run \`$report_cmd\` and, using only its output, write a short plain-English \
summary (3-5 sentences) of spending in $month: the total, the biggest categories, \
and any category over budget. Reply with the summary only."

# --tools Bash: no other built-in tools exist in this run.
# --allowedTools: and Bash may run only the exact report command.
# --setting-sources project,local + --strict-mcp-config: keep user settings and
# all MCP servers out.
status=0
json=$(claude -p "$prompt" \
    --output-format json \
    --tools Bash \
    --allowedTools "Bash($report_cmd)" \
    --max-turns 5 \
    --max-budget-usd 0.25 \
    --setting-sources project,local \
    --strict-mcp-config < /dev/null) || status=$?

# Print the summary and cost; fail if claude failed or reported an error.
printf '%s' "$json" | python3 -c '
import json, sys

try:
    data = json.load(sys.stdin)
except json.JSONDecodeError:
    print("error: claude did not return JSON", file=sys.stderr)
    sys.exit(1)

cost = data.get("total_cost_usd")
if data.get("is_error") or data.get("subtype") != "success":
    print("error: run failed (" + str(data.get("subtype", "unknown")) + ")", file=sys.stderr)
    if data.get("result"):
        print(data["result"], file=sys.stderr)
    if cost is not None:
        print(f"Estimated cost: ${cost:.4f}", file=sys.stderr)
    sys.exit(1)

# A refused tool call still ends with subtype "success": the answer is then not a summary.
denied = data.get("permission_denials") or []
if denied:
    names = ", ".join(d.get("tool_name", "?") for d in denied)
    print(f"error: Claude was refused {len(denied)} tool call(s): {names}", file=sys.stderr)
    sys.exit(1)

print(data.get("result", "").strip())
print(f"Estimated cost: ${cost:.4f}" if cost is not None else "Estimated cost: unknown")
' || exit 1

if [[ $status -ne 0 ]]; then
    echo "error: claude exited with status $status" >&2
    exit "$status"
fi
