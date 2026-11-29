import Uncode.Level4

/-!
Runs the data-pipeline's Lean definition (`Uncode.L4.dStep`) on cases read from standard input, so
that the data pipeline in each language can be compared with the very definition its theorems are
about. Not a proof.

Run: `lake env lean --run diff/DataPipelineDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<policy: stop|skip|dead> <dedup: 0|1> <load fails on multiples of L> ; <stages> ; <records>`.
A stage is `aK` (add K), `kM` (drop multiples of M) or `fM` (fail on multiples of M). Out:
`<loaded values, comma separated> | <dead letter, sorted> | <processed> <failed> <skipped>`.
-/

open Uncode.L4

def stageOf (s : String) : Option DStage :=
  match s.toList with
  | 'a' :: n => (String.ofList n).toNat?.map DStage.add
  | 'k' :: n => (String.ofList n).toNat?.map DStage.keep
  | 'f' :: n => (String.ofList n).toNat?.map DStage.fail
  | _ => none

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")

def csv (xs : List Nat) : String := ",".intercalate (xs.map toString)

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ss, rs] =>
    match words head with
    | [p, d, l] =>
      let pol := if p = "stop" then DPolicy.stop else if p = "dead" then DPolicy.dead else DPolicy.skip
      let L := l.toNat!
      let c : DCfg := ⟨(words ss).filterMap stageOf, fun v => v % L == 0, pol, d = "1"⟩
      let st := ((words rs).filterMap String.toNat?).foldl (dStep c) dStart
      s!"{csv st.loaded} | {csv (st.dead.mergeSort)} | {st.processed} {st.failed} {st.skipped}"
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
