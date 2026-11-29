import Uncode.Level6

/-!
Runs the factory's Lean definition (`Uncode.L6.faBuild`, `faBuildAll`) on cases read from standard
input, so that the factory in each language can be compared with the very definition its theorems
are about. Not a proof.

Run: `lake env lean --run diff/FactoryDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<maxRetries> <lock threshold> ; <levels> ; <tries> ; <ops>`. The bricks are numbered from 0;
the levels are groups of bricks, `/` between levels, `,` between bricks. The tries give, per brick
(space between bricks), its tries in order, `,` between them: `e` (the try fails) or a score in
hundredths; past the end, a try scores 0. An op is `b<brick>` (build it) or `all`. Out, per brick:
`<state>:<tries in its last build>:<tries in all>`.
-/

open Uncode.L6

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")

def tryOf (s : String) : FaTry := if s = "e" then .error else .score s.toNat!

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, lv, tr, ops] =>
    match (words head).filterMap String.toNat? with
    | [r, th] =>
      let levels := (words lv "/").map fun g => (words (g.replace " " "") ",").filterMap String.toNat?
      let tries := (words tr).map fun w => ((words w ",").filter (· ≠ "-")).map tryOf
      let n := tries.length
      let c : FaCfg := ⟨r, th, fun p k => (tries.getD p []).getD k (.score 0)⟩
      let st0 : FaSt := ⟨fun _ => .pending, fun _ => 0, fun _ => 0⟩
      let st := (words ops).foldl (fun st o =>
        if o = "all" then faBuildAll c levels st else faBuild c st ((o.drop 1).toString.toNat!)) st0
      " ".intercalate ((List.range n).map fun p =>
        let s := match st.state p with | .pending => "pending" | .locked => "locked" | .failed => "failed"
        s!"{s}:{st.attempts p}:{st.calls p}")
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
