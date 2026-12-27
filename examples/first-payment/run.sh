#!/usr/bin/env bash
# One job from the first question to the check by someone else, in Python, TypeScript and Go:
#     bash examples/first-payment/run.sh              every language that is installed
#     bash examples/first-payment/run.sh python       only this one
# It prints each command before it runs it and stops at the first answer that is not the expected one.
# A language that is not installed is skipped. Everything is written into a new temporary folder.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
KEEPER=(python3 -B "$ROOT/implementations/python/level-4/keeper/__init__.py")
# verify/verify.sh wants two checkers that agree: Python's and, beside it, Go's or TypeScript's (after npm ci).
second_checker() { command -v go >/dev/null 2>&1 || { command -v npx >/dev/null 2>&1 && [ -d "$ROOT/node_modules" ]; }; }

step() { printf '\n# %s\n' "$1"; }
# expect <text the answer must hold> <command...>: prints the command and the start of its answer, and compares.
expect() {
    local want="$1" said; shift
    printf '$ %s\n' "$*" | sed "s#$ROOT/##g; s#$WORK/##g"
    said="$("$@" 2>&1)"; said_last="$said"
    case "$said" in *"$want"*) printf '%s\n' "$said" | grep -F -- "$want" | head -1 | cut -c1-150;;
        *) printf '%s\n' "$said"; echo "FAILED: the answer should hold '$want'"; exit 1;; esac
}

job() {
    local lang="$1" d="$WORK/$1" id head agent=()
    case "$lang" in
        python) agent=(python3 -B "$HERE/agent.py");;
        typescript) agent=(npx --yes tsx "$HERE/agent.ts");;
        go) agent=(go run -C "$HERE/go" .);;
    esac
    mkdir -p "$d"
    printf '\n==== %s\n' "$lang"
    step "Ana makes her key. The public half goes into the rules; the agent never sees the other half."
    expect "public key: " "${KEEPER[@]}" keygen "$d/ana.key"
    printf '{"money": {"approval": true, "approvers": ["person:ana"], "keys": {"person:ana": "%s"}}}\n' \
        "$(printf '%s\n' "$said_last" | sed -n 's/^public key: //p')" > "$d/rules.json"
    step "The agent asks to pay. Nothing is paid."
    expect "waiting" "${agent[@]}" "$d"
    [ ! -e "$d/bank.txt" ] || { echo "FAILED: paid without an approval"; exit 1; }
    step "Ana looks at what waits and approves it with her key. Without the key her name is not enough."
    expect "money: send_money" "${KEEPER[@]}" "$d/log.json" "$d/rules.json" pending
    id="$(printf '%s' "$said_last" | cut -c1-12 | sed -n 1p)"
    expect "bad signature" "${KEEPER[@]}" "$d/log.json" "$d/rules.json" approve "$id" --as person:ana
    expect "allowed" "${KEEPER[@]}" "$d/log.json" "$d/rules.json" approve "$id" --as person:ana --key "$d/ana.key"
    step "The agent runs again, and pays. Then the machine restarts and it runs once more: nothing is paid twice."
    expect "done" "${agent[@]}" "$d"
    expect "done" "${agent[@]}" "$d"
    [ "$(wc -l < "$d/bank.txt" | tr -d ' ')" = 1 ] || { echo "FAILED: the bank holds $(wc -l < "$d/bank.txt") payments"; exit 1; }
    if ! second_checker; then
        step "The check by someone else is left out: it wants two checkers, and only Python's can run here."
        echo "Install Go, or Node and then 'npm ci' in the checkout, and run this again."
        without=", without the check by someone else"
        return
    fi
    step "Someone else checks the log. The last stamp went to them on another route, when it was written."
    head="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["head"])' "$d/log.json")"
    expect "RESULT verified" "$ROOT/verify/verify.sh" "$d/log.json" "$d/rules.json" --head "$head"
    step "And if the amount is changed afterwards, they see it."
    sed 's/"amount": *10/"amount": 99/' "$d/log.json" > "$d/changed.json"
    expect "RESULT refused" "$ROOT/verify/verify.sh" "$d/changed.json" "$d/rules.json" --head "$head"
}

said_last=""; without=""
command -v python3 >/dev/null 2>&1 || { echo "this needs python3: the keeper's command and the check are written in it"; exit 2; }
ran=""
for lang in ${*:-python typescript go}; do
    case "$lang" in
        python) tool=python3;; typescript) tool=npx;; go) tool=go;;
        *) echo "unknown language: $lang (one of: python typescript go)"; exit 2;;
    esac
    command -v "$tool" >/dev/null 2>&1 || { echo "$lang skipped: no $tool"; continue; }
    [ "$lang" != typescript ] || [ -d "$ROOT/node_modules" ] || { echo "typescript skipped: type 'npm ci' in the checkout first"; continue; }
    job "$lang"; ran="$ran $lang"
done
[ -n "$ran" ] || { echo "nothing ran"; exit 2; }
printf '\nALL PASSED:%s%s\n' "$ran" "$without"
