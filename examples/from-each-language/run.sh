#!/usr/bin/env bash
# Use one brick from each language, from a folder OUTSIDE this checkout, exactly as the README's
# "Using the bricks from your own code" says. Run it after changing those instructions:
#     bash examples/from-each-language/run.sh             every language
#     bash examples/from-each-language/run.sh go rust     only these
# A language whose toolchain is not installed is skipped. Nothing is written into the checkout.
# scripts/test_all.sh runs each language's part (24 Dec 2026): until then nothing did, and from
# 7 Dec, when hash began to import valid-text, the Go part did not build.
set -u
R="$(cd "$(dirname "$0")/../.." && pwd)"
W="$(mktemp -d)"
fail=0
only=" $* "
wanted() { [ "$only" = "  " ] || case "$only" in *" $1 "*) true;; *) false;; esac; }
say() { printf '%-10s %s\n' "$1" "$2"; }
have() { command -v "$1" >/dev/null 2>&1; }
expect() { # name, wanted output, actual output
    if [ "$3" = "$2" ]; then say "$1" "ok"; else say "$1" "FAILED: wanted '$2', got '$3'"; fail=1; fi
}

# ---- Python: the loader, never a level folder on the path
if ! wanted python; then :; elif have python3; then
    mkdir -p "$W/py" && cat > "$W/py/main.py" <<PY
import sys
sys.path.insert(0, "$R/implementations/python")
from bricks import brick
retry = brick(1, "retry")
calls = []
def work():
    calls.append(1)
    if len(calls) < 3:
        raise RuntimeError("not yet")
    return len(calls)
print(retry.retry(work, retry.RetryOptions(max_attempts=5, delay_ms=0)))
PY
    expect python "3" "$(cd "$W/py" && python3 -B main.py 2>&1)"
else say python "skipped: no python3"; fi

# ---- TypeScript: by path, run with tsx (levels 0 and 1 also come as the package @uncode/core)
if ! wanted typescript; then :; elif have npx; then
    mkdir -p "$W/ts" && cat > "$W/ts/main.ts" <<TS
import { queue } from '$R/implementations/typescript/level-3/queue/index';
async function main() {
  const q = queue<number>({ retryDelayMs: 0 });
  const got: number[] = [];
  q.consume((n) => { got.push(n); });
  q.pushBatch([1, 2, 3]);
  await q.drain();
  console.log(got.join());
}
main();
TS
    expect typescript "1,2,3" "$(cd "$W/ts" && npx --yes tsx main.ts 2>&1 | tail -1)"
else say typescript "skipped: no npx"; fi

# ---- Go: require the brick's module and replace it, and every module it needs, with the folder
if ! wanted go; then :; elif have go; then
    # The require and replace lines are the ones of catalog/using.md, "From Go", so that what is written
    # there is what is tried here: until 24 Dec 2026 each held a list of its own, and both had missed valid-text.
    mkdir -p "$W/go" && { printf 'module example.com/outside\n\ngo 1.22\n\n'
        sed -n '/^require github.com.*level-4\/keeper /,/^)/p' "$R/catalog/using.md" | sed "s#<checkout>#$R#"; } > "$W/go/go.mod"
    cat > "$W/go/main.go" <<'GO'
package main

import (
	"fmt"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func main() { fmt.Println(keeper.Now(nil, "2026-11-24T00:00:00Z")) }
GO
    expect go "2026-11-24T00:00:00Z" "$(cd "$W/go" && GOPROXY=off GOFLAGS=-mod=mod go run . 2>&1 | tail -1)"
else say go "skipped: no go"; fi

# ---- Rust: a path dependency on the level's crate
if ! wanted rust; then :; elif have cargo; then
    mkdir -p "$W/rust/src" && cat > "$W/rust/Cargo.toml" <<RS
[package]
name = "outside"
version = "0.1.0"
edition = "2021"

[dependencies]
uncode-level3 = { path = "$R/implementations/rust/level-3" }
RS
    cat > "$W/rust/src/main.rs" <<'RS'
use uncode_level3::worker::{Event, Worker};

fn main() {
    let w = Worker::new().run(2, [Event::Submit("a"), Event::Start, Event::Begin, Event::Finish(true)]);
    println!("{:?} {}", w.status, w.completed);
}
RS
    expect rust "Running 1" "$(cd "$W/rust" && cargo run -q 2>&1 | tail -1)"
else say rust "skipped: no cargo"; fi

# ---- lunna: a file of one's own that uses a brick, and one expression against a brick's file
if ! wanted lunna; then :; elif have python3; then
    mkdir -p "$W/lunna" && cat > "$W/lunna/mine.lunna" <<'LN'
use retry
test "the third try wins" = retry_run(5, always, [failure("a"), failure("b"), success(3)]).attempts == 3
LN
    out="$(cd "$W/lunna" && python3 -B "$R/implementations/lunna/lunna.py" test mine.lunna 2>&1 | head -1 | cut -c1-2)"
    expect "lunna file" "ok" "$out"
    out="$(cd "$W" && python3 -B "$R/implementations/lunna/lunna.py" eval 'retry_run(5, always, [failure("a"), success(2)]).attempts' --use "$R/implementations/lunna/level-1/retry.lunna" 2>&1 | tail -1)"
    expect lunna "2" "$out"
fi

rm -rf "$W"
exit $fail
