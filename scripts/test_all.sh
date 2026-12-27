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
# One brick used from a folder outside the checkout, as catalog/using.md says (24 Dec 2026).
t_outside() { bash examples/from-each-language/run.sh "$1" || { echo "$1: the steps in catalog/using.md do not work"; return 1; }; }
t_typescript() { local dir t; npx tsc --noEmit -p . || { echo "typescript: the type check failed"; return 1; }
    # Node ends with code 0 when it has nothing left to wait for, also in the middle of a file whose
    # promise never settles; until 25 Dec 2026 a brick that never answered passed here with the rest
    # of its tests not run. So a file that waits says "failed" until its last test has ended.
    for t in $(grep -lE '\bawait\b|^[^ ].*\.then\(' implementations/typescript/level-*/*/*.test.ts); do
    grep -q '^ *process\.exitCode = 1' "$t" || { echo "typescript: $t waits for promises and does not set process.exitCode = 1 until it has ended"; return 1; }; done
    for dir in implementations/typescript/level-*/*/; do
    # one at a time: tsx runs the first file it is given and hands it the others as arguments, so
    # until 24 Dec 2026 a second test file in a folder (signature has one) was skipped here
    for t in "$dir"*.test.ts; do [ -e "$t" ] || continue; npx tsx "$t" || return 1; done; done; t_outside typescript; }
t_python() { "$PY" -c "import pytest, pytest_asyncio" 2>/dev/null || { echo "python tests need: pip install pytest pytest-asyncio ruff"; return 1; }
    # pyflakes' checks (undefined names, unused imports and variables), added 29 Nov 2026
    command -v ruff >/dev/null || { echo "python checks need: pip install ruff"; return 1; }
    ruff check --select F -q implementations/python examples scripts verify broker command || { echo "python: ruff found faults"; return 1; }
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
    "$PY" -B examples/errand-runner/test_errands.py > /dev/null || { echo "examples/errand-runner failed"; return 1; }
    t_outside python; }
t_go() { local bad; bad=$(gofmt -l implementations/go scripts) && [ -z "$bad" ] || { echo "go: not gofmt-formatted:"; echo "$bad"; return 1; }
    find implementations/go scripts -name go.mod -exec dirname {} \; | sort -u | while read -r d; do
    (cd "$d" && go vet ./...) || { echo "go: vet failed in $d"; exit 1; }; done || return 1
    # scripts too: rolled_cross_go is the test of one log written by Python and Go in turn, and
    # until 25 Dec 2026 no group ran it
    find implementations/go scripts -name '*_test.go' -exec dirname {} \; | sort -u | while read -r d; do
    (cd "$d" && go test -race ./...) || exit 1; done || return 1
    t_outside go; }
t_rust() { cargo clippy -q --manifest-path implementations/rust/Cargo.toml --workspace --all-targets -- -D warnings || { echo "rust: clippy found faults"; return 1; }
    cargo test --manifest-path implementations/rust/Cargo.toml && t_outside rust; }
t_lunna() { local t; "$PY" implementations/lunna/lunna.py test implementations/lunna || return 1
    for t in names parse host budget runner; do "$PY" implementations/lunna/${t}_selftest.py || return 1; done; t_outside lunna; }
t_readme() { "$PY" scripts/check_readme_counts.py && "$PY" scripts/build_changelog.py --check && "$PY" scripts/build_catalog.py --check &&
    "$PY" scripts/build_taxonomy.py --check && "$PY" scripts/build_patterns_page.py --check; }
t_package() { "$PY" scripts/build_packages.py --verify && "$PY" scripts/build_python_package.py --verify; }
t_verify() { "$PY" verify/selftest.py &&
    # Logs forged at random (24 Dec 2026), then writers in Python, TypeScript and Go on one log at once,
    # some killed (29 Nov 2026).
    "$PY" verify/forge.py && "$PY" scripts/mixed_writers.py 2 20 6 &&
    # The first program a reader is sent to: an agent, an approval, a restart and the check, in three languages.
    bash examples/first-payment/run.sh && "$PY" -B broker/test_ready.py &&
    as_root broker/test_broker.py && as_root broker/test_operate.py && as_root examples/test_cases.py; }
# The broker, an agent that attacks it and a person, as three users of the system (25 Dec 2026), then uncode
# setup and what else OPERATE.md says, at the real places, and the use cases, run from the package (27 Dec 2026).
# That needs Linux and root. Where it cannot run it says so, and in CI it then fails.
as_root() { local root=""; [ "$(id -u)" = 0 ] || root="sudo -n env PATH=$PATH CI=$CI"
    if [ "$(uname)" = Linux ] && $root true 2>/dev/null; then $root "$(command -v "$PY")" -B "$1"
    else echo "$1: NOT RUN here, it needs Linux and root: sudo python3 $1"; [ -z "$CI" ]; fi; }
# Each comparison runs the Lean definitions a brick's theorems are about beside its code in every
# language, on this many random cases: name, cases, options (28 Nov 2026 on; pure is one driver for 42
# bricks of levels 0 to 2, 7 Dec 2026). They share no file, so they run COMPARE_JOBS at a time: every
# processor (up to 4) when the group is named, one when the other groups run beside it (24 Dec 2026).
COMPARISONS="
    gate_diff 3000, gate_diff 600 --keys, keeper_diff 600, machine_diff 400, toolbox_diff 300, slips_diff
    300, record_diff 400, hash_diff 3000, hash_diff 3000 7 --surrogates, valid_text_diff 3000,
    signature_diff 600, lock_diff 500, clock_diff 300, queue_diff 400, worker_diff 400, cache_diff 600,
    store_diff 600, middleware_diff 800, pipeline_diff 800, router_diff 1000, monitor_diff 800,
    api_client_diff 600, task_engine_diff 600, event_bus_diff 800, auth_diff 800, gateway_diff 800,
    notification_diff 800, data_pipeline_diff 800, bug_detector_diff 800, agent_diff 800, cli_diff 800,
    web_service_diff 800, council_diff 800, factory_diff 800, evolver_diff 800, registry_diff 800,
    federation_diff 800, genesis_diff 800, observer_diff 800, discoverer_diff 800, governor_diff 800,
    philosopher_diff 800, synthesizer_diff 800, transcender_diff 800, mirror_diff 800, empathy_diff 800,
    narrative_diff 800, debounce_diff 300, throttle_diff 300, defer_diff 300, retry_diff 300, timeout_diff 300,
    race_diff 300, chain_diff 300, emitter_diff 300, stream_diff 300, circuit_breaker_diff 300, scheduler_diff
    300, pool_diff 300, fetcher_diff 300, pure_diff 300"
t_lean() { "$PY" scripts/check_proofs.py &&
    # The checker of a log compiled from those definitions (27 Dec 2026), beside the other three.
    (cd verify/lean && lake build) && "$PY" verify/selftest.py && "$PY" verify/forge.py 1000 400 &&
    echo "$COMPARISONS" | tr ',\n' '\n ' | sed 's/^ *//; s/ *$//; /^$/d' |
    PY="$PY" xargs -P "${COMPARE_JOBS:-1}" -I{} bash -c 'set -- $1; name=$1; shift
        out=$("$PY" "scripts/$name.py" "$@" 2>&1) && echo "$out" || { echo "$out"; echo "FAILED $name $*"; exit 1; }' _ {}; }
t_nolo() { local n=implementations/nolo e=implementations/nolo/examples l=implementations/lunna
    "$PY" $n/nolo.py test $e/median.nolo $e/triage.nolo $e/support.nolo $e/refunds.nolo $e/wires.nolo $e/notify.nolo &&
    "$PY" $n/nolo.py audit $e/refunds.nolo $e/wires.nolo $e/notify.nolo &&
    for t in gate effects parse lock model build parallel format; do "$PY" $n/${t}_selftest.py || return 1; done &&
    "$PY" $n/nolo.py test $l/level-0/*.lunna $l/level-1/*.lunna $l/level-2/*.lunna $l/level-3/*.lunna $l/level-4/*.lunna $l/level-5/*.lunna $l/level-6/*.lunna $l/level-7/*.lunna $l/level-8/*.lunna $l/level-9/*.lunna $l/level-10/*.lunna $l/level-neg1/substrate.lunna $l/level-neg2/storage.lunna &&
    "$PY" $n/nolo.py format --check $e $l; }

# Every tool a group cannot do its work without. The comparisons of the lean group leave out a
# language whose tool is missing, and verify leaves out its writers: until 25 Dec 2026 only lake and
# go were asked for here, so both passed on a machine where Go, Rust or TypeScript was never compared.
needs() { case $1 in typescript|package) echo npx;; lean) echo lake npx go cargo;; verify) echo go npx;; go) echo go;; rust) echo cargo;; *) echo "${PY:-python}";; esac; }

ALL="typescript python go rust lunna nolo readme package verify lean"
named=1; [ $# -eq 0 ] && { named=0; set -- $ALL; }
# Run everything: groups side by side, at most JOBS at a time (the number of processors, up to 4;
# JOBS=1 runs them one after another). The longest group sets the time: about 3 minutes instead of
# 9 on four processors (29 Nov 2026). Named groups, as CI runs them, run one after another as before.
JOBS=${JOBS:-$( (nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 1) | head -1)}
[ "$JOBS" -gt 4 ] 2>/dev/null && JOBS=4
[ $named -eq 1 ] && { COMPARE_JOBS=${COMPARE_JOBS:-$JOBS}; JOBS=1; }
fail=0; summary=""; logs=$(mktemp -d)
run_one() {  # group -> its log file and its result file
  if "t_$1" > "$logs/$1.log" 2>&1; then echo PASS > "$logs/$1.result"; else echo FAIL > "$logs/$1.result"; fi
}
todo=""
for lang in "$@"; do
  case " $ALL " in *" $lang "*) ;; *) echo "unknown language: $lang (one of: $ALL)"; exit 2;; esac
  missing=""; for tool in $(needs "$lang"); do command -v "$tool" >/dev/null 2>&1 || missing="${missing:+$missing, }$tool"; done
  if [ -n "$missing" ]; then
    if [ $named -eq 1 ]; then echo "FAIL  $lang (no $missing on this machine)" > "$logs/$lang.skip"
    else echo "SKIP  $lang (no $missing on this machine)" > "$logs/$lang.skip"; fi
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
