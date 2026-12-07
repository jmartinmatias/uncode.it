import Uncode.Level9

/-!
Runs the transcender's Lean definitions (`Uncode.L9.trKeep`, `trDeps`, `trLayers`, `trUnlayered`,
`trMappings`, `trUnmapped`) on cases read from standard input, so that the transcender in each
language can be compared with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/TranscenderDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<sn> <sd> ; <concepts> ; <relationships> ; <primitives>`, each list `/` separated, `-` for
an empty one. The strictness is `sn / sd`. A concept is `id:words`, a relationship `a>b:k` (k is 1
for builds-on, 0 for any other kind), a primitive `name:level:words`; words are `.` separated
numbers.

Out: `L` the layers (`|` between layers) ; `U` the unlayered ; `D` how many relationships were
dropped ; `B` what each concept builds on ; `M` the mappings, each `concept>primitive:similarity`
in millionths ; `N` the unmapped ; `I` the spec items, each `concept@layer<builds-on>primitive`.
-/

open Uncode.L9

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?
def parts (s : String) : List String := if s = "-" then [] else words s "/"
def dots (xs : List Nat) : String := if xs.isEmpty then "-" else ".".intercalate (xs.map toString)
def joined (sep : String) (xs : List String) : String := if xs.isEmpty then "-" else sep.intercalate xs

def millionths (x : Nat × Nat) : Nat := (2 * x.1 * 1000000 + x.2) / (2 * x.2)

def numbered {α : Type} : Nat → List α → List (Nat × α)
  | _, [] => []
  | i, x :: xs => (i, x) :: numbered (i + 1) xs

def runCase (line : String) : String :=
  match (line.splitOn ";").map (·.trimAscii.toString) with
  | [head, c, r, p] =>
    match words head with
    | [sn, sd] =>
      let cs : List (Nat × List Nat) := (parts c).filterMap fun x =>
        match x.splitOn ":" with
        | [i, t] => some (i.toNat!, nums t)
        | _ => none
      let rels : List (Nat × Nat × Bool) := (parts r).filterMap fun x =>
        match x.splitOn ":" with
        | [ab, k] =>
          match ab.splitOn ">" with
          | [a, b] => some (a.toNat!, b.toNat!, k == "1")
          | _ => none
        | _ => none
      let prims : List TrPrim := (parts p).filterMap fun x =>
        match x.splitOn ":" with
        | [n, l, t] => some ⟨n.toNat!, l.toNat!, nums t⟩
        | _ => none
      let ids := cs.map (·.1)
      let all := rels.map fun x => (x.1, x.2.1)
      let deps := trDeps (trKeep ids ((rels.filter (·.2.2)).map fun x => (x.1, x.2.1)))
      let layers := trLayers deps ids
      let maps := trMappings sn.toNat! sd.toNat! prims cs
      let mapOf := fun (k : Nat) => ((maps.find? (·.concept == k)).map (toString ·.prim.name)).getD "-"
      let items := (numbered 0 layers).flatMap fun (i, l) => l.map fun k => s!"{k}@{i}<{dots (deps k)}>{mapOf k}"
      " ; ".intercalate [
        "L " ++ joined "|" (layers.map dots),
        "U " ++ dots (trUnlayered deps ids),
        s!"D {all.length - (trKeep ids all).length}",
        "B " ++ joined "," (ids.map fun k => s!"{k}={dots (deps k)}"),
        "M " ++ joined "," (maps.map fun m => s!"{m.concept}>{m.prim.name}:{millionths (trMapSim m)}"),
        "N " ++ dots (trUnmapped sn.toNat! sd.toNat! prims cs),
        "I " ++ joined "," items]
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
