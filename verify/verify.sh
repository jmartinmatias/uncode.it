#!/usr/bin/env bash
# Check a gate log again with every checker this machine can run. All of them must agree.
#   verify/verify.sh <log.json> <rules.json> [--head <64 hex>]
# --head: the last stamp you expect, kept somewhere the log's keeper cannot reach. Without it,
# a log with its newest records cut off still checks out. See verify/README.md.
cd_root="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -ge 2 ] || { sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
log=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); rules=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); want=""
[ "$3" = "--head" ] && want="$4"
PY=$(command -v python3 || command -v python)
lines=""; ran=0
add() { lines="$lines$1"$'\n'; ran=$((ran+1)); echo "$1"; }
[ -n "$PY" ] && add "$("$PY" "$cd_root/verify/verify.py" "$log" "$rules")"
command -v npx >/dev/null 2>&1 && [ -d "$cd_root/node_modules" ] && add "$(cd "$cd_root" && npx --yes tsx verify/verify.ts "$log" "$rules")"
command -v go >/dev/null 2>&1 && add "$(cd "$cd_root/verify/go" && go run . "$log" "$rules")"
[ -n "$PY" ] || { echo "RESULT cannot summarise without python"; exit 2; }
printf "%s" "$lines" | "$PY" "$cd_root/verify/agree.py" "$want" "$ran"
