import Uncode.Level5

/-!
Runs the agent's Lean definition (`Uncode.L5.agRun`) on cases read from standard input, so that the
agent's guardrails in each language can be compared with the very definition its theorems are
about. Not a proof.

Run: `lake env lean --run diff/AgentDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<max cost> <max steps> <tries> ; <tools> ; <plan>`. A tool is `<cost>:<allowed 0|1>:<fails>`,
`fails` a string of 0 and 1, one per call of that tool (1: that call fails; past the end, calls
succeed). The plan is tool numbers. Out: `<calls, comma separated> | <spent> | <end>`, the end one
of `ok`, `denied:t`, `cost`, `steps`, `failed:t`.
-/

open Uncode.L5

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")

structure ToolSpec where
  cost : Nat
  allowed : Bool
  fails : List Bool

def toolOf (s : String) : ToolSpec :=
  match s.splitOn ":" with
  | [c, a, f] => ⟨c.toNat!, a = "1", f.toList.map (· == '1')⟩
  | _ => ⟨0, false, []⟩

def endName : AgEnd → String
  | .ok => "ok" | .denied t => s!"denied:{t}" | .overCost => "cost" | .overSteps => "steps" | .failed t => s!"failed:{t}"

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ts, plan] =>
    match (words head).filterMap String.toNat? with
    | [mc, ms, tr] =>
      let tools := (words ts).map toolOf
      let get (t : Nat) : ToolSpec := tools.getD t ⟨0, false, []⟩
      let c : AgCfg := ⟨fun t => (get t).allowed, fun t => (get t).cost, mc, ms, tr, fun t n => (get t).fails.getD n false⟩
      let (st, e) := agRun c ((words plan).filterMap String.toNat?) agStart
      s!"{",".intercalate (st.calls.map toString)} | {st.spent} | {endName e}"
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
