import Uncode.Level5

/-!
Runs the toolbox's whole-call definition (`Uncode.L5.tStep`) on cases read from standard input,
one per line, so that the toolbox in each language can be compared with the very definition its
theorems are about. Not a proof.

Run: `lake env lean --run diff/ToolboxDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `rep gated ; event event ...` with rep and gated 0 or 1, and an event one of
- `cY<limit>:<outs>` / `cN...`: a call with the key, the tool's only_if saying yes (Y) or no (N);
  up to `limit` attempts, attempt i succeeding when the i-th character of outs is `+`;
- `kY<limit>:<outs>` / `kN...`: the same call, but the process dies while the tool runs;
- `a` / `d`: a person approves or denies the newest request; `r+` / `r-`: a person resolves it;
- `R`: ask once more after a failure (retry).
Out, one line per case: for each event the statuses of the key's requests, oldest first, joined
with commas (`-` for none), then `/` and how many attempts the event made.
-/

open Uncode.L4 Uncode.L5

def tName : TSt → String
  | .waiting => "waiting" | .allowed => "allowed" | .denied => "denied"
  | .started => "started" | .done => "done" | .failed => "failed"

def outsOf (s : String) : Nat → Except Unit Unit :=
  fun i => if (s.toList[i - 1]?) == some '+' then .ok () else .error ()

def tEvent (w : String) : Option TEv :=
  match w.toList with
  | ['a'] => some .approve
  | ['d'] => some .deny
  | ['R'] => some .retry
  | ['r', '+'] => some (.resolve true)
  | ['r', '-'] => some (.resolve false)
  | c :: yn :: rest =>
    match (String.ofList rest).splitOn ":" with
    | [lim, outs] => lim.toNat?.bind fun l =>
        if c == 'c' || c == 'k' then some (.call (yn == 'Y') l (outsOf outs) (c == 'k')) else none
    | _ => none
  | _ => none

def showRs (rs : List TSt) : String := if rs.isEmpty then "-" else ",".intercalate (rs.map tName)

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, evs] =>
    match (head.splitOn " ").filter (· ≠ "") with
    | [rep, gated] =>
      let tool : TTool := ⟨rep == "1", gated == "1"⟩
      let words := (evs.splitOn " ").filter (· ≠ "")
      let (_, out) := words.foldl (fun (acc : (List TSt × Nat) × List String) w =>
        let (s, out) := acc
        match tEvent w with
        | none => (s, out ++ ["bad"])
        | some e => let s' := tStep tool s e; (s', out ++ [showRs s'.1 ++ "/" ++ toString (s'.2 - s.2)])) (([], 0), [])
      " ".intercalate out
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
