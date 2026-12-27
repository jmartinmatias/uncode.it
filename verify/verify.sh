#!/usr/bin/env bash
# Check a gate log again with every checker this machine can run. All of them must agree.
#   verify/verify.sh <log.json> <rules.json> [--head <64 hex>] [--kept <stamps.txt>]
# --head: the last stamp you expect, kept somewhere the log's keeper cannot reach. --kept: a file of
# stamps kept there earlier, one a line; the log must go on from every one of them. Without either,
# a log cut short or written anew still checks out. See verify/README.md and verify/keep.py. The last
# line also says which log the rules name: it must be the log you were promised.
cd_root="$(cd "$(dirname "$0")/.." && pwd)"
usage() { sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
# (25 Dec 2026) Everything given is read or refused. A stamp that was asked for and could not be read
# was passed over: with --head "$(cat file)" and no such file, with --head=<stamp>, or with the option
# misspelled, a log with its newest records cut off came out as "verified" with exit code 0.
no() { echo "RESULT not verified: $1"; exit 2; }
files=(); want=""; kept=()
while [ $# -gt 0 ]; do
    case "$1" in
        --head|--kept) [ $# -ge 2 ] || no "$1 needs a value"; name=$1; value=$2; shift 2;;
        --head=*|--kept=*) name=${1%%=*}; value=${1#*=}; shift;;
        -*) no "unknown option $1";;
        *) files+=("$1"); shift; continue;;
    esac
    if [ "$name" = --head ]; then
        [ -z "$want" ] || no "--head is given twice"
        [[ $value =~ ^[0-9a-f]{64}$ ]] || no "--head needs a stamp of 64 characters (0-9, a-f)"
        want=$value
    else
        [ ${#kept[@]} -eq 0 ] || no "--kept is given twice"
        [[ -f $value && -r $value ]] || no "--kept needs a file of stamps that can be read"
        kept=("$(cd "$(dirname "$value")" && pwd)/$(basename "$value")")
    fi
done
[ ${#files[@]} -ge 2 ] || usage
[ ${#files[@]} -eq 2 ] || no "one log and one rules file, and then ${files[2]}"
for f in "${files[@]}"; do [ -f "$f" ] || no "there is no file $f"; done
log=$(cd "$(dirname "${files[0]}")" && pwd)/$(basename "${files[0]}"); rules=$(cd "$(dirname "${files[1]}")" && pwd)/$(basename "${files[1]}")
PY=$(command -v python3 || command -v python)
lines=""; ran=0
add() { lines="$lines$1"$'\n'; ran=$((ran+1)); echo "$1"; }
without() { echo "the $1 checker did not run: $2" >&2; }  # said, so that nobody reads two verdicts as three
[ -n "$PY" ] && add "$("$PY" "$cd_root/verify/verify.py" "$log" "$rules" "${kept[@]}")"
if [ ! -f "$cd_root/verify/verify.ts" ]; then :  # the copy that the broker installs brings two of the three
elif ! command -v npx >/dev/null 2>&1; then without TypeScript "there is no npx here (install Node.js)"
elif [ ! -d "$cd_root/node_modules" ]; then without TypeScript "run 'npm ci' in $cd_root first"
else add "$(cd "$cd_root" && npx --yes tsx verify/verify.ts "$log" "$rules" "${kept[@]}")"; fi
if ! command -v go >/dev/null 2>&1; then without Go "there is no go here (install Go)"
else add "$(cd "$cd_root/verify/go" && go run . "$log" "$rules" "${kept[@]}")"; fi
[ -n "$PY" ] || { echo "RESULT cannot summarise without python"; exit 2; }
printf "%s" "$lines" | "$PY" "$cd_root/verify/agree.py" "$want" "$ran" "${#kept[@]}" "$rules"; end=$?
[ "$ran" -ge 2 ] || command -v go >/dev/null 2>&1 || echo "Install Go, then run this again." >&2
exit $end
