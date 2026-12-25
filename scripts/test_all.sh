#!/usr/bin/env bash
# One runner for every language's tests. CI calls it once per language; `npm test` calls it for all.
#   scripts/test_all.sh                 every language whose toolchain is installed
#   scripts/test_all.sh python go       only these
# Groups: typescript python go rust lunna nolo readme package verify lean
# A language whose toolchain is missing is SKIPPED when you ask for all, and FAILS when you name it.
cd "$(dirname "$0")/.." || exit 1
PY=$(command -v python3 || command -v python)

# Each group also runs the language's own static check (29 Nov 2026): tsx runs TypeScript without
# looking at its types, and nothing ran go vet, gofmt or clippy, so 35 type errors (a pipe that took
# no typed function, a test whose option was dropped) and a dozen lint faults had gone unseen; and
# for Python, ruff runs pyflakes' checks.
t_typescript() { npx tsc --noEmit -p . || { echo "typescript: the type check failed"; return 1; }
    for dir in implementations/typescript/level-*/*/; do
    if ls "$dir"*.test.ts >/dev/null 2>&1; then npx tsx "$dir"*.test.ts || return 1; fi; done; }
t_python() { "$PY" -c "import pytest, pytest_asyncio" 2>/dev/null || { echo "python tests need: pip install pytest pytest-asyncio ruff"; return 1; }
    # pyflakes' checks (undefined names, unused imports and variables), added 29 Nov 2026
    command -v ruff >/dev/null || { echo "python checks need: pip install ruff"; return 1; }
    ruff check --select F -q implementations/python examples scripts verify || { echo "python: ruff found faults"; return 1; }
    # A coroutine never awaited, a file or socket left open, an error in a finaliser: each fails
    # the run (29 Nov 2026; before, a warning at the end of the output said so and nobody looked).
    local W="-W error::ResourceWarning -W error::RuntimeWarning -W error::pytest.PytestUnraisableExceptionWarning"
    "$PY" -m pytest implementations/python/ -q $W --ignore=implementations/python/level-1/tap \
    --ignore=implementations/python/level-3/queue --ignore=implementations/python/level-1/select || return 1
    # tap, select and queue share their names with other modules (select and queue with Python's own),
    # so the run above cannot import their tests. Until 23 Nov 2026 they were left out and never ran.
    for d in level-1/tap level-1/select level-3/queue; do
        (cd implementations/python/$d && "$PY" -m pytest -q $W --import-mode=importlib) || return 1
    done
    # The first program written with the bricks from outside: it must keep working.
    "$PY" -B examples/errand-runner/test_errands.py > /dev/null || { echo "examples/errand-runner failed"; return 1; }; }
t_go() { local bad; bad=$(gofmt -l implementations/go scripts) && [ -z "$bad" ] || { echo "go: not gofmt-formatted:"; echo "$bad"; return 1; }
    find implementations/go scripts -name go.mod -exec dirname {} \; | sort -u | while read -r d; do
    (cd "$d" && go vet ./...) || { echo "go: vet failed in $d"; exit 1; }; done || return 1
    find implementations/go -name '*_test.go' -exec dirname {} \; | sort -u | while read -r d; do
    (cd "$d" && go test -race ./...) || exit 1; done; }
t_rust() { cargo clippy -q --manifest-path implementations/rust/Cargo.toml --workspace --all-targets -- -D warnings || { echo "rust: clippy found faults"; return 1; }
    cargo test --manifest-path implementations/rust/Cargo.toml; }
t_lunna() { "$PY" implementations/lunna/lunna.py test implementations/lunna && "$PY" implementations/lunna/names_selftest.py && "$PY" implementations/lunna/parse_selftest.py && "$PY" implementations/lunna/host_selftest.py; }
t_readme() { "$PY" scripts/check_readme_counts.py && "$PY" scripts/build_changelog.py --check && "$PY" scripts/build_catalog.py --check; }
t_package() { "$PY" scripts/build_packages.py --verify && "$PY" scripts/build_python_package.py --verify; }
t_verify() { "$PY" verify/selftest.py &&
    # Writers in Python, TypeScript and Go on one log at once, some killed (29 Nov 2026).
    { ! command -v npx >/dev/null || "$PY" scripts/mixed_writers.py 2 20 6; }; }
t_lean() { "$PY" scripts/check_proofs.py &&
    # The gate's code in each language, against the very Lean definition its theorems are about (28 Nov 2026).
    "$PY" scripts/gate_diff.py 3000 && "$PY" scripts/gate_diff.py 600 --keys && "$PY" scripts/keeper_diff.py 600 && "$PY" scripts/machine_diff.py 400 && "$PY" scripts/toolbox_diff.py 300 && "$PY" scripts/slips_diff.py 300 && "$PY" scripts/record_diff.py 400 && "$PY" scripts/hash_diff.py 3000 && "$PY" scripts/hash_diff.py 3000 7 --surrogates && "$PY" scripts/valid_text_diff.py 3000 && "$PY" scripts/signature_diff.py 600 && "$PY" scripts/lock_diff.py 500 && "$PY" scripts/clock_diff.py 300 && "$PY" scripts/queue_diff.py 400 && "$PY" scripts/worker_diff.py 400 && "$PY" scripts/cache_diff.py 600 && "$PY" scripts/store_diff.py 600 && "$PY" scripts/middleware_diff.py 800 && "$PY" scripts/pipeline_diff.py 800 && "$PY" scripts/router_diff.py 1000 && "$PY" scripts/monitor_diff.py 800 && "$PY" scripts/api_client_diff.py 600 && "$PY" scripts/task_engine_diff.py 600 && "$PY" scripts/event_bus_diff.py 800 && "$PY" scripts/auth_diff.py 800 && "$PY" scripts/gateway_diff.py 800 && "$PY" scripts/notification_diff.py 800 && "$PY" scripts/data_pipeline_diff.py 800 && "$PY" scripts/bug_detector_diff.py 800 && "$PY" scripts/agent_diff.py 800 && "$PY" scripts/cli_diff.py 800 && "$PY" scripts/web_service_diff.py 800 && "$PY" scripts/council_diff.py 800 && "$PY" scripts/factory_diff.py 800 && "$PY" scripts/evolver_diff.py 800 && "$PY" scripts/registry_diff.py 800 && "$PY" scripts/federation_diff.py 800 && "$PY" scripts/genesis_diff.py 800 && "$PY" scripts/observer_diff.py 800 && "$PY" scripts/discoverer_diff.py 800 && "$PY" scripts/governor_diff.py 800 && "$PY" scripts/philosopher_diff.py 800 && "$PY" scripts/synthesizer_diff.py 800 && "$PY" scripts/transcender_diff.py 800 && "$PY" scripts/mirror_diff.py 800 && "$PY" scripts/empathy_diff.py 800 && "$PY" scripts/narrative_diff.py 800 &&
    # The bricks that wait, retry or keep state between calls, on a clock the test moves (25 Dec 2026).
    "$PY" scripts/debounce_diff.py 300 && "$PY" scripts/throttle_diff.py 300 && "$PY" scripts/defer_diff.py 300 && "$PY" scripts/retry_diff.py 300 && "$PY" scripts/timeout_diff.py 300 && "$PY" scripts/race_diff.py 300 && "$PY" scripts/chain_diff.py 300 && "$PY" scripts/emitter_diff.py 300 && "$PY" scripts/stream_diff.py 300 && "$PY" scripts/circuit_breaker_diff.py 300 && "$PY" scripts/scheduler_diff.py 300 && "$PY" scripts/pool_diff.py 300 && "$PY" scripts/fetcher_diff.py 300 &&
    # The plain functions of levels 0 to 2, one driver for 42 bricks (7 Dec 2026).
    "$PY" scripts/pure_diff.py 300; }
t_nolo() { local n=implementations/nolo e=implementations/nolo/examples l=implementations/lunna
    "$PY" $n/nolo.py test $e/median.nolo $e/triage.nolo $e/support.nolo $e/refunds.nolo $e/wires.nolo $e/notify.nolo &&
    "$PY" $n/nolo.py audit $e/refunds.nolo $e/wires.nolo $e/notify.nolo &&
    "$PY" $n/gate_selftest.py && "$PY" $n/effects_selftest.py && "$PY" $n/parse_selftest.py && "$PY" $n/lock_selftest.py && "$PY" $n/model_selftest.py &&
    "$PY" $n/nolo.py test $l/level-0/*.lunna $l/level-1/*.lunna $l/level-2/*.lunna $l/level-3/*.lunna $l/level-4/*.lunna $l/level-5/*.lunna $l/level-6/*.lunna $l/level-7/*.lunna $l/level-8/*.lunna $l/level-9/*.lunna $l/level-10/*.lunna $l/level-neg1/substrate.lunna $l/level-neg2/storage.lunna &&
    "$PY" $n/nolo.py format --check $e $l; }

needs() { case $1 in typescript|package) echo npx;; lean) echo lake;; verify) echo go;; go) echo go;; rust) echo cargo;; *) echo "$PY";; esac; }

ALL="typescript python go rust lunna nolo readme package verify lean"
named=1; [ $# -eq 0 ] && { named=0; set -- $ALL; }
# Run everything: groups side by side, at most JOBS at a time (the number of processors, up to 4;
# JOBS=1 runs them one after another). The longest group sets the time: about 3 minutes instead of
# 9 on four processors (29 Nov 2026). Named groups, as CI runs them, run one after another as before.
JOBS=${JOBS:-$( (nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 1) | head -1)}
[ "$JOBS" -gt 4 ] 2>/dev/null && JOBS=4
[ $named -eq 1 ] && JOBS=1
fail=0; summary=""; logs=$(mktemp -d)
run_one() {  # group -> its log file and its result file
  if "t_$1" > "$logs/$1.log" 2>&1; then echo PASS > "$logs/$1.result"; else echo FAIL > "$logs/$1.result"; fi
}
todo=""
for lang in "$@"; do
  case " $ALL " in *" $lang "*) ;; *) echo "unknown language: $lang (one of: $ALL)"; exit 2;; esac
  tool=$(needs "$lang")
  if [ -z "$tool" ] || ! command -v "$tool" >/dev/null 2>&1; then
    if [ $named -eq 1 ]; then echo "FAIL  $lang (no ${tool:-python} on this machine)" > "$logs/$lang.skip"
    else echo "SKIP  $lang (no ${tool:-python} on this machine)" > "$logs/$lang.skip"; fi
    continue
  fi
  todo="$todo $lang"
done
if [ "$JOBS" -le 1 ] 2>/dev/null; then
  for lang in $todo; do echo "== $lang"; "t_$lang" && echo PASS > "$logs/$lang.result" || echo FAIL > "$logs/$lang.result"; done
else
  # the longest groups first, so that they do not start last
  ordered=""; for g in package typescript lean nolo lunna python verify go rust readme; do case " $todo " in *" $g "*) ordered="$ordered $g";; esac; done
  running=0
  for lang in $ordered; do
    run_one "$lang" &
    running=$((running + 1))
    if [ $running -ge "$JOBS" ]; then wait -n 2>/dev/null || wait; running=$((running - 1)); fi
  done
  wait
  for lang in $todo; do echo "== $lang"; cat "$logs/$lang.log"; done
  # A group that failed side by side is run again alone, to tell a test that depends on load from one
  # that fails outright. Passing alone is still a failure (see the summary below), unless allowed.
  for lang in $todo; do
    if [ "$(cat "$logs/$lang.result")" = FAIL ]; then
      echo "== $lang (again, alone, after failing side by side)"
      if "t_$lang"; then echo "PASS-ALONE" > "$logs/$lang.result"; fi
    fi
  done
fi
for lang in "$@"; do
  if [ -f "$logs/$lang.skip" ]; then line=$(cat "$logs/$lang.skip"); summary="$summary\n$line"; case $line in FAIL*) fail=1;; esac
  elif [ -f "$logs/$lang.result" ]; then r=$(cat "$logs/$lang.result")
    if [ "$r" = PASS-ALONE ] && [ "${UNCODE_ALLOW_ALONE:-0}" = 1 ]; then summary="$summary\nPASS  $lang  (it FAILED side by side and passed alone, allowed by UNCODE_ALLOW_ALONE=1; see its log above)"
    elif [ "$r" = PASS-ALONE ]; then fail=1  # since 30 Nov 2026 this is a failure: a test that passes only on a quiet machine hides faults that show under load
      summary="$summary\nFAIL  $lang  (it failed side by side and passed alone: a test that depends on load; fix it, or set UNCODE_ALLOW_ALONE=1 to accept; see its log above)"
    else summary="$summary\n$r  $lang"; [ "$r" = PASS ] || fail=1; fi
  fi
done
rm -rf "$logs"
printf "%b\n" "$summary"
exit $fail
