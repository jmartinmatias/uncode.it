import Uncode.Level3

/-!
Runs the monitor's Lean definition (`Uncode.L3.mnRun`) on cases read from standard input, so that
the monitor in each language can be compared with the very definition its theorems are about. Not
a proof.

Run: `lake env lean --run diff/MonitorDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `cooldown window ; threshold ... ; reading ...`. A threshold is `>k` (breached when the
value is above k) or `<k` (below k), with `!` after it when critical. A reading is `t:v` (value v
at time t) or `t:x` (the probe failed). Out: the events (`r<t>` reading, `a<i>@<t>` alert of
threshold i, `v<i>` its recovery, `e<t>` error), then `/` and the status (`h`, `d`, `c`), then `/`
and the history.
-/

open Uncode.L3

def thOf (w : String) : Option MTh :=
  let crit := w.endsWith "!"
  let body := if crit then (w.dropEnd 1).toString else w
  match body.toList with
  | '>' :: k => (String.ofList k).toNat?.map fun k => ⟨fun v => decide (k < v), crit⟩
  | '<' :: k => (String.ofList k).toNat?.map fun k => ⟨fun v => decide (v < k), crit⟩
  | _ => none

def obsOf (w : String) : Option MObs :=
  match w.splitOn ":" with
  | [t, "x"] => t.toNat?.map MObs.fail
  | [t, v] => match t.toNat?, v.toNat? with
    | some t, some v => some (.ok t v)
    | _, _ => none
  | _ => none

def ev : MEv → String
  | .reading t => "r" ++ toString t
  | .alert i t => "a" ++ toString i ++ "@" ++ toString t
  | .recovery i => "v" ++ toString i
  | .error t => "e" ++ toString t

def ob : MObs → String
  | .ok t v => toString t ++ ":" ++ toString v
  | .fail t => toString t ++ ":x"

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ths, obs] =>
    match (words head).filterMap String.toNat? with
    | [cd, w] =>
      let ths := (words ths).filterMap thOf
      let os := (words obs).filterMap obsOf
      let st0 : MSt := ⟨ths.map (fun _ => ⟨false, none⟩), false, []⟩
      let (st, evs) := mnRun ths cd w st0 os
      let s := match mStatus ths st with | .healthy => "h" | .degraded => "d" | .critical => "c"
      ",".intercalate (evs.map ev) ++ "/" ++ s ++ "/" ++ ",".intercalate (st.hist.map ob)
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
