import Uncode.Level4

/-!
Runs the auth system's Lean definition (`Uncode.L4.aStep`, `Uncode.L4.aMay`) on cases read from
standard input, so that the auth system in each language can be compared with the very definition
its theorems are about. Not a proof.

Run: `lake env lean --run diff/AuthDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `ttl max lock empty ; op op ...`. User 0 has the role admin (`*`), user 1 the role user
(`read`); with `empty` 1 the permission table is empty. Ops: `l<u><g|b>@<t>` log in with a good or
bad password, `r<k>` revoke session k, `f<k>@<t>` refresh it, `a<k><r|w>@<t>` may session k read or
write. Sessions are numbered as opened. Out, per op: `ok`, `locked`, `bad`, `-`, `no`, `1`, `0`.
-/

open Uncode.L4

def cfgOf (ttl mx lock empty : Nat) : ACfg :=
  ⟨ttl, mx, lock, fun u => [u], fun r => if empty = 1 then [] else if r = 0 then ["*"] else if r = 1 then ["read"] else []⟩

def numAt (s : String) : Nat × Nat :=
  match s.splitOn "@" with
  | [a, b] => (a.toNat?.getD 0, b.toNat?.getD 0)
  | _ => (0, 0)

def runOps (c : ACfg) : ASt → List String → List String
  | _, [] => []
  | st, w :: ws =>
    match w.toList with
    | 'l' :: u :: g :: rest =>
      let user := u.toNat - '0'.toNat
      let t := (String.ofList (rest.drop 1)).toNat?.getD 0
      let out := if t < st.lockedUntil user then "locked" else if g = 'g' then "ok" else "bad"
      out :: runOps c (aStep c st (.login user (g = 'g') t)) ws
    | 'r' :: k => "-" :: runOps c (aStep c st (.revoke ((String.ofList k).toNat?.getD 0))) ws
    | 'f' :: rest =>
      let (k, t) := numAt (String.ofList rest)
      (if aLive st k t then "ok" else "no") :: runOps c (aStep c st (.refresh k t)) ws
    | 'a' :: rest =>
      let act := if rest.contains 'w' then "write" else "read"
      let (k, t) := numAt (String.ofList (rest.filter (fun ch => ch ≠ 'r' && ch ≠ 'w')))
      (if aMay c st k act t then "1" else "0") :: runOps c st ws
    | _ => "?" :: runOps c st ws

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ops] =>
    match ((head.splitOn " ").filter (· ≠ "")).filterMap String.toNat? with
    | [ttl, mx, lock, empty] =>
      let st0 : ASt := ⟨[], fun _ => 0, fun _ => 0, fun _ => 0⟩
      " ".intercalate (runOps (cfgOf ttl mx lock empty) st0 ((ops.splitOn " ").filter (· ≠ "")))
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
