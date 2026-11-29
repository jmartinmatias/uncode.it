import Uncode.Level3

/-!
Runs the state machine's Lean definition (`Uncode.L3.mSend`) on one fixed table and on event
lists read from standard input, one per line, so that the state machine and the kept machine in
each language can be compared with the very definition their theorems are about. Not a proof.

Run: `lake env lean --run diff/MachineDiff.lean < cases.txt` (interpreted, no binary to build).

The table (the same one is written in each language by scripts/machine_diff.py). The context is
one number n, kept below 1000; the machine starts in idle with n = 1.
- idle: entry n+2, exit n*2. START -> busy when n % 3 != 0, doing n+3. PING -> idle, doing n+1.
- busy: entry n+5, exit n*3. STEP -> busy when n < 500, doing n+7. FINISH -> done when n is even,
  doing n+1. CANCEL -> idle, doing nothing.
- done: entry n+11, no way out.
Every result is taken mod 1000. A line is `n ; events` (n the starting number, 1 when left out),
events separated by spaces; out, for each event,
`y:<state>:<n>` when accepted and `n:<state>:<n>` when refused.
-/

open Uncode.L3

inductive MS where | idle | busy | done deriving DecidableEq

def msName : MS → String | .idle => "idle" | .busy => "busy" | .done => "done"

def table : Table MS String Nat where
  on := fun s e => match s, e with
    | .idle, "START" => some ⟨.busy, fun n => n % 3 != 0, fun n => (n + 3) % 1000⟩
    | .idle, "PING" => some ⟨.idle, fun _ => true, fun n => (n + 1) % 1000⟩
    | .busy, "STEP" => some ⟨.busy, fun n => n < 500, fun n => (n + 7) % 1000⟩
    | .busy, "FINISH" => some ⟨.done, fun n => n % 2 == 0, fun n => (n + 1) % 1000⟩
    | .busy, "CANCEL" => some ⟨.idle, fun _ => true, fun n => n⟩
    | _, _ => none
  exit := fun s n => match s with
    | .idle => (n * 2) % 1000 | .busy => (n * 3) % 1000 | .done => n
  entry := fun s n => match s with
    | .idle => (n + 2) % 1000 | .busy => (n + 5) % 1000 | .done => (n + 11) % 1000

def runCase (line : String) : String :=
  let (start, evs) := match line.splitOn ";" with
    | [s, e] => ((s.splitOn " ").filterMap String.toNat? |>.headD 1, e)
    | _ => (1, line)
  let words := (evs.splitOn " ").filter (· ≠ "")
  let (_, out) := words.foldl (fun (acc : (MS × Nat) × List String) e =>
    let (m, out) := acc
    match mSend table m e with
    | none => (m, out ++ ["n:" ++ msName m.1 ++ ":" ++ toString m.2])
    | some m' => (m', out ++ ["y:" ++ msName m'.1 ++ ":" ++ toString m'.2])) ((.idle, start), [])
  " ".intercalate out

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
