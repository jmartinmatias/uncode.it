import Uncode.Level7

/-!
Runs the federation's Lean definition (`Uncode.L7.fdAdd`, `fdRemove`, `fdSelect`, `fdRoute`,
`fdBroadcast`) on cases read from standard input, so that the federation in each language can be
compared with the very definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/FederationDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<strategy> <max factories> ; <op> ; <op> ...`, strategy 0 capability, 1 load, 2 domain.
Names, languages, levels and domains are numbers (name 0 is the empty name, domain 0 is none). An op
is `a <name> <langs> <levels> <domain>` (lists `.` separated, `-` for none), `d <name>` (remove),
`r <lang> <level> <domain>` (route), `h <names that fail>` (a health check), `u` (any other
update), `s` (status) or `n` (the names). Out: the answer of each op, `;` between them.
-/

open Uncode.L7

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?
def showNames (pool : List FdFac) : String :=
  if pool.isEmpty then "-" else ",".intercalate (pool.map (toString ·.name))
def showApplied (hc : Bool) (fails : List Nat) (pool : List FdFac) : String :=
  if pool.isEmpty then "-" else
    ",".intercalate (pool.map fun f => s!"{f.name}:{if hc && fails.contains f.name then 0 else 1}")

def step (s max : Nat) (pool : List FdFac) (op : String) : List FdFac × String :=
  match words op with
  | ["a", n, l, v, d] =>
    let f : FdFac := ⟨n.toNat!, nums l, nums v, d.toNat!, 0, 0⟩
    (fdAdd max pool f, if fdValid max pool f then "ok" else "bad")
  | ["d", n] => let (p, b) := fdRemove pool n.toNat!; (p, toString b)
  | ["r", l, v, d] =>
    let r : FdReq := ⟨l.toNat!, v.toNat!, d.toNat!⟩
    (fdRoute s r pool, match fdSelect s r pool with | some c => toString c.name | none => "-")
  | ["h", fl] => let fails := nums fl; (fdBroadcast true (fails.contains ·) pool, showApplied true fails pool)
  | ["u"] => (fdBroadcast false (fun _ => false) pool, showApplied false [] pool)
  | ["s"] =>
    let c (h : Nat) := (pool.filter (·.health == h)).length
    (pool, s!"{pool.length} {c 0} {c 1} {c 2} {fdTotal pool}")
  | ["n"] => (pool, showNames pool)
  | _ => (pool, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | head :: ops =>
    match words head with
    | [s, m] =>
      let (_, out) := ops.foldl (fun (acc : List FdFac × List String) op =>
        let (p, r) := step s.toNat! m.toNat! acc.1 op; (p, acc.2 ++ [r])) ([], [])
      " ; ".intercalate out
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
