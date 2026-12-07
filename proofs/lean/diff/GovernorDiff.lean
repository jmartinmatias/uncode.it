import Uncode.Level8

/-!
Runs the governor's definitions (`Uncode.L8.gvCascade`, and since 7 Dec 2026 the life of a rule,
conflicts and the rule audit: `gvTry`, `gvFindings`, `gvHeard`) on cases read from standard input,
so that the governor in each language can be compared with the very definitions its theorems are
about. Not a proof.

Run: `lake env lean --run diff/GovernorDiff.lean < cases.txt` (interpreted, no binary to build).

A cascade line: `<cascade depth> ; <primitive> ; ... ; c <root> ; ...`. A primitive is `p <name> <deps>`
(the deps `.` separated, `-` for none); names are numbers. `c <root>` asks what a change to `root`
reaches: `name:distance` for each, by distance then name (as text, as the code orders names), `-` for nothing, `bad` when no primitive
has that name. The line ends with `#` and how many of the changes reached something.

A line that starts with `L` is a new governor and what it is asked, one operation after the other:
  `a <n|b> <check>`       add a rule (`b`: a blank name)
  `e <rule> <check>`      evolve the rule made `rule`-th
  `d <rule>`              deprecate it
  `r <names> <g|b|v>`     register a conflict between primitives (`b`: no description; `v`: an unknown severity)
  `s <conflict> <g|b>`    resolve the conflict made `conflict`-th (`b`: no words)
  `u <primitives>`        audit; a primitive is `name:score`, `,` separated, `-` for none
A check is `lt.<t>` (fails under score t), `all` (always fails), `none` (never), `throw` and `junk`
(a check that fails to run or gives no verdict: counted as failed), or `x` (not a function).
Each operation answers what it made (`+id`, with `v` and the version for an evolved rule, `ok`, or
the findings as `rule@primitive` with the checks passed and failed), or `missing` or `refused`,
then what was announced. The line ends with every rule (`id:version:state`), every conflict
(`id:r` or `id:u`) and the counts: active rules, rules, conflicts, resolved, audits.
-/

open Uncode.L8

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?

def lexLe (a b : Nat × Nat) : Bool := a.2 < b.2 || (a.2 == b.2 && compare (toString a.1) (toString b.1) != .gt)

def runCascade (line : String) : String :=
  match words line ";" with
  | head :: rest =>
    let depth := (head.replace " " "").toNat!
    let g : List GvPrim := rest.filterMap fun part => match words part with
      | ["p", n, d] => some ⟨n.toNat!, nums d⟩
      | _ => none
    let qs := rest.filterMap fun part => match words part with
      | ["c", r] => some r.toNat!
      | _ => none
    let known := qs.filter fun r => g.any (·.name == r)
    " ; ".intercalate (qs.map fun r =>
      if !(g.any (·.name == r)) then "bad" else
      let c := (gvCascade g r depth).mergeSort lexLe
      if c.isEmpty then "-" else ",".intercalate (c.map fun (m, d) => s!"{m}:{d}"))
      ++ s!" # {(known.filter fun r => !(gvCascade g r depth).isEmpty).length}"
  | _ => "bad case"

/-- A primitive under audit: its name and its score. -/
abbrev Prim := Nat × Nat

def parseCheck (w : String) : Option (Prim → Bool) :=
  match words w "." with
  | ["lt", t] => some fun p => decide (p.2 < t.toNat!)
  | ["all"] => some fun _ => true
  | ["throw"] => some fun _ => true
  | ["junk"] => some fun _ => true
  | ["none"] => some fun _ => false
  | _ => none

def parsePrims (w : String) : List Prim :=
  if w = "-" then [] else (words w ",").filterMap fun x => match words x ":" with
    | [n, sc] => some (n.toNat!, sc.toNat!)
    | _ => none

def dash (xs : List String) : String := if xs.isEmpty then "-" else ",".intercalate xs

def parseOp (s : GvState Prim) (part : String) : Option (GvOp Prim × Bool × (GvState Prim → String)) :=
  let never : Prim → Bool := fun _ => false
  match words part with
  | ["a", flag, chk] =>
    let c := parseCheck chk
    some (.add (flag == "n" && c.isSome) (c.getD never), false, fun s' => s!"+{s'.rules.length}")
  | ["e", idx, chk] =>
    let c := parseCheck chk
    some (.evolve idx.toNat! c.isSome (c.getD never), (gvFind s idx.toNat!).isNone,
      fun s' => s!"+{s'.rules.length}v{(s'.rules.getLast?.map (·.version)).getD 0}")
  | ["d", idx] => some (.deprecate idx.toNat!, (gvFind s idx.toNat!).isNone, fun _ => "ok")
  | ["r", names, flag] => some (.register (nums names) (flag == "g"), false, fun s' => s!"+{s'.conflicts.length}")
  | ["s", idx, flag] =>
    some (.resolve idx.toNat! (flag == "g"), (s.conflicts.find? (·.id == idx.toNat!)).isNone, fun _ => "ok")
  | ["u", ps] =>
    let prims := parsePrims ps
    let found := gvFindings s prims
    some (.audit prims, false,
      fun _ => s!"{dash (found.map fun (i, p) => s!"{i}@{p.1}")} p{gvPassed s prims} f{found.length}")
  | _ => none

def runLife (parts : List String) : String :=
  let (said, s) := parts.foldl (fun (acc : List String × GvState Prim) part =>
    let (out, s) := acc
    match parseOp s part with
    | none => (out ++ ["bad op"], s)
    | some (op, missing, text) =>
      match gvTry s op with
      | some s' => (out ++ [s!"{text s'} {dash (gvHeard s op)}"], s')
      | none => (out ++ [(if missing then "missing" else "refused") ++ s!" {dash (gvHeard s op)}"], s)) ([], gvEmpty Prim)
  let st : GvStatus → String := fun | .active => "a" | .deprecated => "d" | .superseded => "s"
  let rules := dash (s.rules.map fun r => s!"{r.id}:{r.version}:{st r.status}")
  let conflicts := dash (s.conflicts.map fun c => s!"{c.id}:{if c.resolved then "r" else "u"}")
  " ; ".intercalate (said ++
    [s!"S {rules} {conflicts} {gvCount s .active},{s.rules.length},{s.conflicts.length},{(s.conflicts.filter (·.resolved)).length},{s.audits}"])

def runCase (line : String) : String :=
  match words line ";" with
  | head :: rest => if head.replace " " "" = "L" then runLife rest else runCascade line
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
