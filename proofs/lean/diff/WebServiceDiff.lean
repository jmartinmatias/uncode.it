import DriverLines
import Uncode.Level5

/-!
Runs the web-service's Lean definition (`Uncode.L5.wStart`, `wStop`, `wHealth`) on cases read from
standard input, so that the web service in each language can be compared with the very definition
its theorems are about. Not a proof.

Run: `lake env lean --run diff/WebServiceDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<start failures> ; <stop failures> ; <ops>`, one word of 0 and 1 per part for each (1: that
start, or stop, of the part fails; past the end, they succeed). An op is `start`, `stop`, `health`,
`sick<i>` or `well<i>`. Out: the answer to each op (`ok`, `fail`, `healthy`, `degraded`, `stopped`,
`-`), then `|` and the calls made on the parts, `s<i>` or `x<i>`.
-/

open Uncode.L5

def bits (w : String) : List Bool := w.toList.map (· == '1')

def runOps (c : WCfg) : WSt → List String → List String × WSt
  | st, [] => ([], st)
  | st, o :: os =>
    let (said, st') :=
      if o = "start" then let r := wStart c st; (if r.2 then "ok" else "fail", r.1)
      else if o = "stop" then let r := wStop c st; (if r.2 then "ok" else "fail", r.1)
      else if o = "health" then
        (match wHealth st with | .healthy => "healthy" | .degraded => "degraded" | .stopped => "stopped", st)
      else if o.startsWith "sick" then ("-", { st with unwell := st.unwell ++ [(o.drop 4).toString.toNat!] })
      else if o.startsWith "well" then ("-", { st with unwell := st.unwell.filter (· != (o.drop 4).toString.toNat!) })
      else ("?", st)
    let (rest, fin) := runOps c st' os
    (said :: rest, fin)

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [sf, xf, ops] =>
    let s := (words sf).map bits
    let x := (words xf).map bits
    let c : WCfg := ⟨s.length, fun i n => (s.getD i []).getD n false, fun i n => (x.getD i []).getD n false⟩
    let (said, st) := runOps c ⟨false, [], [], []⟩ (words ops)
    let calls := st.calls.map fun | .start i => s!"s{i}" | .stop i => s!"x{i}"
    s!"{" ".intercalate said} | {" ".intercalate calls}"
  | _ => "bad case"

def main : IO Unit := eachLine runCase
