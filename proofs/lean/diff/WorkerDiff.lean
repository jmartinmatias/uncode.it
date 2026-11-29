import Uncode.Level3

/-!
Runs the worker's Lean definition (`Uncode.L3.wStep`) on cases read from standard input, so that
the worker in each language can be compared with the very definition its theorems are about.
Not a proof.

Run: `lake env lean --run diff/WorkerDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `limit ; event event ...`, an event `start`, `stop`, `kill`, `s<task>` (submit), `ok` or
`fail` (the oldest running task ends). The code begins tasks by itself while there is room, so after
every event `begin` is applied until nothing changes: one of the orders the theorems cover.
Out, for each event: `<status>/<waiting>/<running>/<completed>/<failed>/<rejected>`; a killed
worker is shown as `stopped`, as the code reports it.
-/

open Uncode.L3

def wName : WStatus → String
  | .idle => "idle" | .running => "running" | .stopping => "stopping" | .stopped => "stopped" | .killed => "stopped"

def wEvent (w : String) : Option WEvent :=
  match w with
  | "start" => some .start | "stop" => some .stop | "kill" => some .kill
  | "ok" => some (.finish true) | "fail" => some (.finish false)
  | _ => match w.toList with
    | 's' :: n => (String.ofList n).toNat?.map WEvent.submit
    | _ => none

def fill (limit : Nat) (w : Worker) : Worker :=
  (List.range (limit + 1)).foldl (fun w _ => wStep limit w .begin) w

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, evs] =>
    let limit := ((head.splitOn " ").filterMap String.toNat?).headD 1
    let words := (evs.splitOn " ").filter (· ≠ "")
    let (_, out) := words.foldl (fun (acc : Worker × List String) e =>
      let (w, out) := acc
      match wEvent e with
      | none => (w, out ++ ["bad"])
      | some ev =>
        let w' := fill limit (wStep limit w ev)
        (w', out ++ [wName w'.status ++ "/" ++ toString w'.queue.length ++ "/" ++ toString w'.active ++ "/" ++
                     toString w'.completed ++ "/" ++ toString w'.failed ++ "/" ++ toString w'.rejected])) (wNew, [])
    " ".intercalate out
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
