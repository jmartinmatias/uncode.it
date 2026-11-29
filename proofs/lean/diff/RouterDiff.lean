import Uncode.Level3

/-!
Runs the router's Lean definition (`Uncode.L3.rMatch`) on cases read from standard input, so that
the router in each language can be compared with the very definition its theorems are about. Not
a proof.

Run: `lake env lean --run diff/RouterDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `input|fallback|route;route;...`, the fallback a handler number or `-`. A route is
`p <h> <path>`, a path route to handler h, or `m <prefix> <fallback> <h>=<path>,<h>=<path>`, a
router mounted at a prefix with its own routes and fallback. In a path a segment `@x` is a
parameter x, `#x` a parameter x that must be digits, anything else literal text. Out: `h<n>` and
the parameters sorted by name (`h3 x=7,y=a`), or `none`.
-/

open Uncode.L3

def segsOf (path : String) : List String := ((path.drop 1).toString.splitOn "/")

def digits (v : String) : Bool := v.all Char.isDigit

def pattern (path : String) : List RSeg :=
  (segsOf path).map fun s =>
    match s.toList with
    | '@' :: n => .par (String.ofList n) (fun _ => true)
    | '#' :: n => .par (String.ofList n) digits
    | _ => .lit s

def subRoutes (w : String) : List RRoute :=
  ((w.splitOn ",").filter (· ≠ "")).filterMap fun r =>
    match r.splitOn "=" with
    | [h, p] => h.toNat?.map (RRoute.path (pattern p))
    | _ => none

def route (w : String) : Option RRoute :=
  match w.splitOn " " with
  | ["p", h, p] => h.toNat?.map (RRoute.path (pattern p))
  | ["m", pre, fb, subs] => some (.mount (segsOf pre) (rMatch (subRoutes subs) fb.toNat?))
  | ["m", pre, fb] => some (.mount (segsOf pre) (rMatch [] fb.toNat?))
  | _ => none

def insertSorted (q : String × String) : List (String × String) → List (String × String)
  | [] => [q]
  | r :: rs => if decide (q.1 < r.1) then q :: r :: rs else r :: insertSorted q rs

def runCase (line : String) : String :=
  match line.splitOn "|" with
  | [input, fb, routes] =>
    let rs := ((routes.splitOn ";").filter (· ≠ "")).filterMap route
    match rMatch rs fb.toNat? (segsOf input) with
    | none => "none"
    | some (h, ps) =>
      "h" ++ toString h ++ " " ++ ",".intercalate ((ps.foldr insertSorted []).map fun q => q.1 ++ "=" ++ q.2)
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
