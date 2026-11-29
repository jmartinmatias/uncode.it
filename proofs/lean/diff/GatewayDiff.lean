import Uncode.Level4

/-!
Runs the api-gateway's Lean definition (`Uncode.L4.gStep`) on cases read from standard input, so
that the gateway in each language can be compared with the very definition its theorems are about.
Not a proof.

Run: `lake env lean --run diff/GatewayDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `max window ; op op ...`. An op is `stop`, or a request `<t>,<client>,<user or ->,<G|P>,<path>`:
path 0 is /health, 1 and 2 have routes, 3 has a route whose handler fails, 4 has none. The cache
never expires here. Out, per op: `-` for stop, else `503`, `health`, `401`, `429`, `404`, `500`,
`hit:<path>:<user>` or `miss:<path>:<user>`.
-/

open Uncode.L4

def cfg (mx w : Nat) : GCfg := ⟨mx, w, 1000000000, fun p => p == 1 || p == 2 || p == 3, fun p => p == 3⟩

def reqOf (s : String) : Option GReq :=
  match s.splitOn "," with
  | [t, c, u, m, p] =>
    match t.toNat?, c.toNat?, p.toNat? with
    | some t, some c, some p => some ⟨t, c, u.toNat?, m = "G", p⟩
    | _, _, _ => none
  | _ => none

def said (r : GReq) : GOut → String
  | .unavailable => "503" | .health => "health" | .unauthorized => "401" | .limited => "429"
  | .notFound => "404" | .failed => "500"
  | .cached => s!"hit:{r.path}:{r.user.getD 0}"
  | .fresh => s!"miss:{r.path}:{r.user.getD 0}"

def runOps (c : GCfg) : GSt → List String → List String
  | _, [] => []
  | st, w :: ws =>
    if w = "stop" then "-" :: runOps c { st with running := false } ws
    else match reqOf w with
      | some r => let (o, st') := gStep c st r; said r o :: runOps c st' ws
      | none => "?" :: runOps c st ws

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ops] =>
    match ((head.splitOn " ").filter (· ≠ "")).filterMap String.toNat? with
    | [mx, w] => " ".intercalate (runOps (cfg mx w) ⟨true, [], []⟩ ((ops.splitOn " ").filter (· ≠ "")))
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
