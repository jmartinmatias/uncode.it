#!/usr/bin/env python3
"""Mutation sweep for the Lean proofs: change one rule in a definition, build that level, and see
whether any theorem notices. A change nobody notices "survives": it is a rule no theorem states.
The other sweeps (mutation_sweep.py, _go, _ts) do this to the code; this one does it to the models.

    python3 scripts/mutation_sweep_lean.py            every change
    python3 scripts/mutation_sweep_lean.py Level3     one level

The changes are written by hand and cover part of the library only: the level -3 laws, level 0,
tap, memo and chain, record, and the gate. It works on a temporary copy, never on the repository.

Read the names it prints. A caught change can mean that a theorem stating the rule became false, or
only that some proof was written in a way that no longer runs. The second is luck, not a guarantee.
Exit 1 if a change survives, or if a definition moved so that a change no longer applies."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

LEAN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "proofs", "lean")
LAKE = shutil.which("lake") or os.path.expanduser("~/.elan/bin/lake")

# (file, what the change means, the text it replaces, the new text)
CHANGES = [
    ('LevelNeg3', 'map reverses',
     'List β := List.map f',
     'List β := fun xs => (List.map f xs).reverse'),
    ('LevelNeg3', 'map returns nothing',
     'List β := List.map f',
     'List β := fun _ => []'),
    ('LevelNeg3', 'filter keeps the rejects',
     ':= xs.filter p',
     ':= xs.filter (fun a => !p a)'),
    ('LevelNeg3', 'filter returns everything',
     ':= xs.filter p',
     ':= xs'),
    ('LevelNeg3', 'filter returns nothing',
     ':= xs.filter p',
     ':= []'),
    ('LevelNeg3', 'reduce ignores the list',
     ':= xs.foldl f init',
     ':= init'),
    ('LevelNeg3', 'reduce runs backwards',
     ':= xs.foldl f init',
     ':= xs.reverse.foldl f init'),
    ('LevelNeg3', 'merge drops the second',
     ':= xs ++ ys',
     ':= xs'),
    ('LevelNeg3', 'merge swaps the order',
     ':= xs ++ ys',
     ':= ys ++ xs'),
    ('Level0', 'isType: number and string swapped',
     '.number _ => "number" | .string _ => "string"',
     '.number _ => "string" | .string _ => "number"'),
    ('Level0', 'isType: list reported as pair',
     '.list _ => "list"',
     '.list _ => "pair"'),
    ('Level0', 'isType: boolean and function swapped',
     '"boolean"\n  | .function => "function"',
     '"function"\n  | .function => "boolean"'),
    ('Level0', 'isNumber always false',
     'isType v == "number"\ndef',
     'false\ndef'),
    ('Level0', 'isNothingType tests object',
     'isType v == "nothing"',
     'isType v == "object"'),
    ('Level0', 'andFn is or',
     'p a && q a',
     'p a || q a'),
    ('Level0', 'andAll is any',
     'ps.all (fun',
     'ps.any (fun'),
    ('Level0', 'composeAll drops tail',
     'compose f (composeAll fs)',
     'f'),
    ('Level0', 'composeAll runs in reverse',
     'compose f (composeAll fs)',
     'compose (composeAll fs) f'),
    ('Level0', 'withDefault always default',
     'o.getD d',
     'd'),
    ('Level0', 'specEq NaN differs',
     '| .nan, .nan => true',
     '| .nan, .nan => false'),
    ('Level0', 'compareBy ignores order of args',
     'fun a b => cmp (key a) (key b)',
     'fun a b => cmp (key b) (key a)'),
    ('Level0', 'reverseCompare does nothing',
     'fun a b => cmp b a',
     'fun a b => cmp a b'),
    ('Level0', 'compare puts NaN first',
     'Num → Num → Int := compareNaNLast',
     'Num → Num → Int := compareNaNFirst'),
    ('Level0', 'NaNLast: NaN vs number wrong sign',
     'def compareNaNLast : Num → Num → Int\n  | .nan, .nan => 0\n  | .nan, .val _ => 1\n  | .val _, .nan => -1',
     'def compareNaNLast : Num → Num → Int\n  | .nan, .nan => 0\n  | .nan, .val _ => -1\n  | .val _, .nan => 1'),
    ('Level0', 'composeRight same as compose',
     'def composeRight (f : β → γ) (g : α → β) : α → γ := fun a => f (g a)',
     'def composeRight (f : α → β) (g : β → γ) : α → γ := fun a => g (f a)'),
    ('Level1', 'memo never caches',
     '| none => (f a, (a, f a) :: cache)',
     '| none => (f a, cache)'),
    ('Level1', 'memo forgets the rest of the cache',
     '| none => (f a, (a, f a) :: cache)',
     '| none => (f a, [(a, f a)])'),
    ('Level1', 'memo lookup always misses',
     'if k = a then some v else lookup a rest',
     'if k = a then lookup a rest else lookup a rest'),
    ('Level1', 'memo caches under a wrong value',
     '| some b => (b, cache)',
     '| some b => (b, [])'),
    ('Level1', 'tap drops the effect',
     'α × List String := (a, effect a)',
     'α × List String := (a, [])'),
    ('Level1', 'chain valid ignores links',
     '| g, l :: rest => l.prev = g ∧ l.sealed',
     '| g, l :: rest => l.sealed'),
    ('Level1', 'chain valid ignores seals',
     'l.prev = g ∧ l.sealed = sealOf l.prev l.entry ∧ chainValid',
     'l.prev = g ∧ chainValid'),
    ('Level1', 'chain valid checks first link only',
     '∧ chainValid sealOf l.sealed rest',
     ''),
    ('Level2', 'log refuses everything',
     'if good e = true ∧ lastTime time log ≤ time e then',
     'if False ∧ good e = true ∧ lastTime time log ≤ time e then'),
    ('Level2', 'log accepts bad records',
     'if good e = true ∧ lastTime time log ≤ time e then',
     'if lastTime time log ≤ time e then'),
    ('Level2', 'log accepts the past',
     'if good e = true ∧ lastTime time log ≤ time e then',
     'if good e = true then'),
    ('Level2', 'log refuses equal times',
     'lastTime time log ≤ time e then',
     'lastTime time log < time e then'),
    ('Level2', 'log drops history',
     'then some (e :: log) else none',
     'then some [e] else none'),
    ('Level3', 'self-approval allowed',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy',
     'if r.needs = true ∧ r.status = .waiting ∧ r.may a = true ∧ a ∉ r.approvedBy'),
    ('Level3', 'duplicate approver counted twice',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true'),
    ('Level3', 'anyone may approve',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ a ∉ r.approvedBy'),
    ('Level3', 'approval accepted after a denial',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy',
     'if r.needs = true ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy'),
    ('Level3', 'one approval is enough whatever `need` says',
     'if r.need ≤ r.approvedBy.length + 1',
     'if 0 ≤ r.approvedBy.length + 1'),
    ('Level3', 'required check ignored',
     '\n        ∧ (r.needsCheck = true → r.checkedBy.isSome = true)',
     ''),
    ('Level3', 'requester may deny their own request',
     'if r.needs = true ∧ (r.status = .waiting ∨ r.status = .allowed) ∧ a ≠ r.who ∧ r.may a = true\n    then some { r with status := .denied }',
     'if r.needs = true ∧ (r.status = .waiting ∨ r.status = .allowed) ∧ r.may a = true\n    then some { r with status := .denied }'),
    # 27 Dec 2026: approvals that end, and a no after a yes
    ('Level3', 'a yes cannot be taken back (liveness)',
     'if r.needs = true ∧ (r.status = .waiting ∨ r.status = .allowed) ∧ a ≠ r.who',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who'),
    ('Level3', 'an approval never ends',
     '(h.ends.lookup a).join.any (· < t)',
     '(h.ends.lookup a).join.any (fun _ => false)'),
    ('Level3', 'an approval counts a second past its end',
     '(h.ends.lookup a).join.any (· < t)',
     '(h.ends.lookup a).join.any (· + 1 < t)'),
    ('Level3', 'an approval without an end ends',
     '(h.ends.lookup a).join.any (· < t)',
     '(h.ends.lookup a).join.all (· < t)'),
    ('Level3', 'an approval is over at its end, not after it (liveness)',
     '(h.ends.lookup a).join.any (· < t)',
     '(h.ends.lookup a).join.any (· ≤ t)'),
    ('Level3', 'a request left with too few approvals stays allowed',
     'status := if r.needs = true ∧ (r.approvedBy.filter fun a => !over a).length < r.need then .waiting else r.status',
     'status := r.status'),
    ('Level3', 'an approval runs out after the start too',
     'def lapse (over : A → Bool) (r : Req A) : Req A :=\n  if r.status = .waiting ∨ r.status = .allowed then',
     'def lapse (over : A → Bool) (r : Req A) : Req A :=\n  if True then'),
    ('Level3', 'the end written is not the one that was signed',
     '| .approve a => (a, x.ends) :: h.ends',
     '| .approve a => (a, none) :: h.ends'),
    ('Level3', 'anyone may start the action',
     'if r.status = .allowed ∧ a = r.who then some { r with status := .started }',
     'if r.status = .allowed then some { r with status := .started }'),
    ('Level3', 'gate refuses every approval (liveness)',
     'if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy',
     'if False ∧ r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy'),
    ('Level3', 'requester may check their own request',
     'if r.needsCheck = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.mayCheck a = true',
     'if r.needsCheck = true ∧ r.status = .waiting ∧ r.mayCheck a = true'),
    ('Level3', 'anyone may check',
     'a ≠ r.who ∧ r.mayCheck a = true\n    then some { r with checkedBy',
     'a ≠ r.who\n    then some { r with checkedBy'),
    ('Level3', 'failed check counts as passed',
     'checkedBy := if passed then some a else none',
     'checkedBy := some a'),
    ('Level3', 'failed check keeps the old pass',
     'checkedBy := if passed then some a else none',
     'checkedBy := if passed then some a else r.checkedBy'),
    ('Level3', 'failed check opens a no-approval request',
     'if passed = true ∧ r.needs = false then',
     'if r.needs = false then'),
    ('Level3', 'passing check skips approval',
     'if passed = true ∧ r.needs = false then',
     'if passed = true then'),
    ('Level3', 'passing check never opens (liveness)',
     'if passed = true ∧ r.needs = false then .allowed else r.status',
     'r.status'),
    ('Level3', 'anyone may finish',
     '(r.status = .allowed ∨ r.status = .started) ∧ a = r.who then',
     '(r.status = .allowed ∨ r.status = .started) then'),
    ('Level3', 'anyone may report failure',
     'if r.status = .started ∧ a = r.who then some { r with status := .failed }',
     'if r.status = .started then some { r with status := .failed }'),
    ('Level3', 'unpermitted person may deny',
     'a ≠ r.who ∧ r.may a = true\n    then some { r with status := .denied }',
     'a ≠ r.who\n    then some { r with status := .denied }'),
    ('Level3', 'denial does nothing',
     'then some { r with status := .denied }',
     'then some r'),
    ('Level3', 'failure can never be reported (liveness)',
     'if r.status = .started ∧ a = r.who then some { r with status := .failed }',
     'if False then some { r with status := .failed }'),
]


def build(project, level):
    r = subprocess.run([LAKE, "build", f"Uncode.{level}"], cwd=project, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def theorem_at(lines, number):
    for line in reversed(lines[:number]):
        m = re.match(r"\s*theorem\s+(\S+)", line)
        if m:
            return m.group(1)
    return "(before any theorem)"


def main():
    wanted = sys.argv[1:]
    changes = [c for c in CHANGES if not wanted or c[0] in wanted]
    if not changes:
        sys.exit(f"no changes for {wanted}; levels: {sorted({c[0] for c in CHANGES})}")
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        project = os.path.join(tmp, "lean")
        shutil.copytree(LEAN, project, ignore=shutil.ignore_patterns("examples"))
        for level in sorted({c[0] for c in changes}):  # a failure below must come from the change
            code, log = build(project, level)
            if code:
                sys.exit(f"{level} does not build before any change:\n{log[-3000:]}")
        for level, label, old, new in changes:
            path = os.path.join(project, "Uncode", level + ".lean")
            source = open(path, encoding="utf-8").read()
            if source.count(old) != 1:
                print(f"STALE     {level} {label}: its text is found {source.count(old)} times, not once", flush=True)
                bad += 1
                continue
            changed = source.replace(old, new)
            with open(path, "w", encoding="utf-8") as f:
                f.write(changed)
            code, log = build(project, level)
            with open(path, "w", encoding="utf-8") as f:
                f.write(source)
            hits = [int(n) for n in re.findall(rf"error: [^\n]*{level}\.lean:(\d+):", log)]
            if code and not hits:
                sys.exit(f"the build failed for another reason:\n{log[-3000:]}")
            names = sorted({theorem_at(changed.split("\n"), n) for n in hits})
            bad += not code
            print(f"{'caught   ' if code else 'SURVIVED '} {level} {label}: {', '.join(names)}", flush=True)
    print(f"{len(changes) - bad} of {len(changes)} changes caught")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
