#!/usr/bin/env bash
# Use one brick from each language, from a folder OUTSIDE this checkout, exactly as the README's
# "Using the bricks from your own code" says. Run it after changing those instructions:
#     bash examples/from-each-language/run.sh
# A language whose toolchain is not installed is skipped. Nothing is written into the checkout.
set -u
R="$(cd "$(dirname "$0")/../.." && pwd)"
W="$(mktemp -d)"
fail=0
say() { printf '%-10s %s\n' "$1" "$2"; }
have() { command -v "$1" >/dev/null 2>&1; }
expect() { # name, wanted output, actual output
    if [ "$3" = "$2" ]; then say "$1" "ok"; else say "$1" "FAILED: wanted '$2', got '$3'"; fail=1; fi
}

# ---- Python: the loader, never a level folder on the path
if have python3; then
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
if have npx; then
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
if have go; then
    mkdir -p "$W/go" && cat > "$W/go/go.mod" <<GO
module example.com/outside

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper v0.0.0

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper => $R/implementations/go/level-4/keeper
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate => $R/implementations/go/level-3/gate
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record => $R/implementations/go/level-2/record
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => $R/implementations/go/level-1/chain
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => $R/implementations/go/level-1/signature
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => $R/implementations/go/level-0/hash
)
GO
    cat > "$W/go/main.go" <<'GO'
package main

import (
	"fmt"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func main() { fmt.Println(keeper.Now(nil, "2026-11-24T00:00:00Z")) }
GO
    expect go "2026-11-24T00:00:00Z" "$(cd "$W/go" && GOFLAGS=-mod=mod go run . 2>&1 | tail -1)"
else say go "skipped: no go"; fi

# ---- Rust: a path dependency on the level's crate
if have cargo; then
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
if have python3; then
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
