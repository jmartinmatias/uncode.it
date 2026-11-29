#!/usr/bin/env bash
# One runner for every language's tests. CI calls it once per language; `npm test` calls it for all.
#   scripts/test_all.sh                 every language whose toolchain is installed
#   scripts/test_all.sh python go       only these
# Groups: typescript python go rust lunna nolo readme package verify lean
# A language whose toolchain is missing is SKIPPED when you ask for all, and FAILS when you name it.
cd "$(dirname "$0")/.." || exit 1
PY=$(command -v python3 || command -v python)

t_typescript() { for dir in implementations/typescript/level-*/*/; do
    if ls "$dir"*.test.ts >/dev/null 2>&1; then npx tsx "$dir"*.test.ts || return 1; fi; done; }
t_python() { "$PY" -c "import pytest, pytest_asyncio" 2>/dev/null || { echo "python tests need: pip install pytest pytest-asyncio"; return 1; }
    "$PY" -m pytest implementations/python/ -q --ignore=implementations/python/level-1/tap \
    --ignore=implementations/python/level-3/queue --ignore=implementations/python/level-1/select || return 1
    # tap, select and queue share their names with other modules (select and queue with Python's own),
    # so the run above cannot import their tests. Until 23 Nov 2026 they were left out and never ran.
    for d in level-1/tap level-1/select level-3/queue; do
        (cd implementations/python/$d && "$PY" -m pytest -q --import-mode=importlib) || return 1
    done
    # The first program written with the bricks from outside: it must keep working.
    "$PY" -B examples/errand-runner/test_errands.py > /dev/null || { echo "examples/errand-runner failed"; return 1; }; }
t_go() { find implementations/go -name '*_test.go' -exec dirname {} \; | sort -u | while read -r d; do
    (cd "$d" && go test ./...) || exit 1; done; }
t_rust() { cargo test --manifest-path implementations/rust/Cargo.toml; }
t_lunna() { "$PY" implementations/lunna/lunna.py test implementations/lunna; }
t_readme() { "$PY" scripts/check_readme_counts.py; }
t_package() { "$PY" scripts/build_packages.py --verify && "$PY" scripts/build_python_package.py --verify; }
t_verify() { "$PY" verify/selftest.py &&
    # Writers in Python, TypeScript and Go on one log at once, some killed (29 Nov 2026).
    { ! command -v npx >/dev/null || "$PY" scripts/mixed_writers.py 2 20 6; }; }
t_lean() { "$PY" scripts/check_proofs.py &&
    # The gate's code in each language, against the very Lean definition its theorems are about (28 Nov 2026).
    "$PY" scripts/gate_diff.py 3000 && "$PY" scripts/keeper_diff.py 600 && "$PY" scripts/machine_diff.py 400 && "$PY" scripts/toolbox_diff.py 300 && "$PY" scripts/slips_diff.py 300 && "$PY" scripts/clock_diff.py 300; }
t_nolo() { local n=implementations/nolo e=implementations/nolo/examples l=implementations/lunna
    "$PY" $n/nolo.py test $e/median.nolo $e/triage.nolo $e/support.nolo $e/refunds.nolo $e/wires.nolo $e/notify.nolo &&
    "$PY" $n/nolo.py audit $e/refunds.nolo $e/wires.nolo $e/notify.nolo &&
    "$PY" $n/gate_selftest.py && "$PY" $n/effects_selftest.py &&
    "$PY" $n/nolo.py test $l/level-0/*.lunna $l/level-1/*.lunna $l/level-2/*.lunna $l/level-3/*.lunna $l/level-4/*.lunna $l/level-5/*.lunna $l/level-neg1/substrate.lunna &&
    "$PY" $n/nolo.py format --check $e $l; }

needs() { case $1 in typescript|package) echo npx;; lean) echo lake;; verify) echo go;; go) echo go;; rust) echo cargo;; *) echo "$PY";; esac; }

ALL="typescript python go rust lunna nolo readme package verify lean"
named=1; [ $# -eq 0 ] && { named=0; set -- $ALL; }
fail=0; summary=""
for lang in "$@"; do
  case " $ALL " in *" $lang "*) ;; *) echo "unknown language: $lang (one of: $ALL)"; exit 2;; esac
  tool=$(needs "$lang")
  if [ -z "$tool" ] || ! command -v "$tool" >/dev/null 2>&1; then
    if [ $named -eq 1 ]; then summary="$summary\nFAIL  $lang (no ${tool:-python} on this machine)"; fail=1
    else summary="$summary\nSKIP  $lang (no ${tool:-python} on this machine)"; fi
    continue
  fi
  echo "== $lang"
  if "t_$lang"; then summary="$summary\nPASS  $lang"; else summary="$summary\nFAIL  $lang"; fail=1; fi
done
printf "%b\n" "$summary"
exit $fail
