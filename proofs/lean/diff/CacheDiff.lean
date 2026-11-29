import Uncode.Level3

/-!
Runs the cache's Lean definition (`Uncode.L3.cGet`, `cSet`, `cHas`, `cDelete`) on cases read from
standard input, so that the cache in each language can be compared with the very definition its
theorems are about. Not a proof.

Run: `lake env lean --run diff/CacheDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `cap ; op op ...`, an op one of `g<k>@<now>`, `h<k>@<now>`, `s<k>=<v>@<now>` (no expiry),
`s<k>=<v>+<ttl>@<now>` (good until now + ttl), `d<k>`, `c` (clear). Out, for each op: what it
answered (`v<value>`, `miss`, `yes`, `no`, `-`), then `/` and the keys held, least recent first.
-/

open Uncode.L3

def num (s : String) : Nat := s.toNat?.getD 0

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ops] =>
    let cap := ((head.splitOn " ").filterMap String.toNat?).headD 1
    let words := (ops.splitOn " ").filter (· ≠ "")
    let (_, out) := words.foldl (fun (acc : List CEntry × List String) w =>
      let (s, out) := acc
      let (s', said) : List CEntry × String :=
        match w.toList with
        | 'g' :: rest => match (String.ofList rest).splitOn "@" with
          | [k, now] => let r := cGet (num now) s (num k); (r.1, match r.2 with | some v => "v" ++ toString v | none => "miss")
          | _ => (s, "bad")
        | 'h' :: rest => match (String.ofList rest).splitOn "@" with
          | [k, now] => let r := cHas (num now) s (num k); (r.1, if r.2 then "yes" else "no")
          | _ => (s, "bad")
        | 's' :: rest => match (String.ofList rest).splitOn "@" with
          | [kv, now] => match kv.splitOn "=" with
            | [k, v] => match v.splitOn "+" with
              | [v] => (cSet cap s (num k) (num v) none, "-")
              | [v, ttl] => (cSet cap s (num k) (num v) (some (num now + num ttl)), "-")
              | _ => (s, "bad")
            | _ => (s, "bad")
          | _ => (s, "bad")
        | 'd' :: k => let r := cDelete s (num (String.ofList k)); (r.1, if r.2 then "yes" else "no")
        | ['c'] => ([], "-")
        | _ => (s, "bad")
      (s', out ++ [said ++ "/" ++ (if s'.isEmpty then "-" else ",".intercalate (s'.map (toString ·.key)))])) ([], [])
    " ".intercalate out
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
