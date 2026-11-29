import Uncode.Level3

/-!
Runs the api-client's Lean definition (`Uncode.L3.aCall`, `Uncode.L3.aJoin`) on cases read from
standard input, so that the client in each language can be compared with the very definition its
theorems are about. Not a proof.

Run: `lake env lean --run diff/ApiClientDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `k retries calls ; answers ; base path`. `k` is the breaker's threshold (0: no breaker);
the answers, in order, are `o` (200), `c` (404), `s` (503), `n` (network error), `t` (timeout);
once they run out the service answers 200. Out: per call the result (`ok`, `client`, `s`, `n`,
`t` for the last failure, `refused`) and the tries that reached the service, then `|` and the
joined URL.
-/

open Uncode.L3

def outOf : Char → Option AOut
  | 'o' => some .ok | 'c' => some .c4 | 's' => some .s5 | 'n' => some .net | 't' => some .tmo
  | _ => none

def res : AResult → String
  | .ok => "ok" | .client => "client" | .refused => "refused"
  | .failed .s5 => "s" | .failed .net => "n" | .failed .tmo => "t" | .failed _ => "?"

def calls (k r : Nat) : Nat → Nat → List AOut → List String
  | 0, _, _ => []
  | n + 1, f, outs =>
    let c := aCall k r f outs
    (res c.1 ++ toString c.2.2.2) :: calls k r n c.2.1 c.2.2.1

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, answers, urls] =>
    match ((head.splitOn " ").filter (· ≠ "")).filterMap String.toNat? with
    | [k, r, n] =>
      let outs := answers.toList.filterMap outOf
      let joined := match (urls.splitOn " ").filter (· ≠ "") with
        | [b, p] => String.ofList (aJoin b.toList p.toList)
        | [b] => String.ofList (aJoin b.toList [])
        | _ => "?"
      ",".intercalate (calls k r n 0 outs) ++ "|" ++ joined
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
