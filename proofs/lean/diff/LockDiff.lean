import Uncode.Level4
/-!
Runs the keeper's Lean definition of two writers and a lock (`Uncode.L4.kStepA`, `kStepB`) on
schedules read from standard input, so that the lock models in Rust and lunna can be compared
with the very definition the lock's theorems are about. Not a proof.
Run: `lake env lean --run diff/LockDiff.lean < cases.txt` (interpreted, no binary to build).
A line: whose turn it is, step by step, as a word of `a` and `b`. Out, for each step, the state
afterwards as `file,lock,placeA,placeB,copyA,copyB`: lock is `-`, `a` or `b`; a place is 0 (idle),
1 (holds the lock), 2 (has loaded), 3 (finished).
-/
open Uncode.L4
def pcNum : KPc → Nat
  | .idle => 0 | .locked => 1 | .loaded => 2 | .finished => 3
def showDisk (d : KDisk) : String :=
  let lock := match d.lock with | none => "-" | some true => "a" | some false => "b"
  s!"{d.file},{lock},{pcNum d.pcA},{pcNum d.pcB},{d.copyA},{d.copyB}"
def runCase (line : String) : String :=
  let turns := line.toList.filter fun c => c == 'a' || c == 'b'
  let (_, out) := turns.foldl (fun (acc : KDisk × List String) c =>
    let d := if c == 'a' then kStepA acc.1 else kStepB acc.1
    (d, acc.2 ++ [showDisk d])) (kDisk0, [])
  " ".intercalate out
partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o
def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
