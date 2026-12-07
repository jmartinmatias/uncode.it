import Uncode.Level7

/-!
Runs the registry's Lean definition (`Uncode.L7.rgPublish`, `rgFind`, `rgResolve`, `rgDependents`,
`rgBreaking`, `rgDeprecate`) on cases read from standard input, so that the registry in each
language can be compared with the very definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/RegistryDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<max results> ; <op> ; <op> ...`. Names are numbers (0 is the empty name, 90 to 99 are
names with ":"), and so are languages and tags. A word is a number too, and its characters are its
decimal digits: the name 1234561 is the word 1234561, which matches the tag 1234599 (the same first
five characters) and not the tag 1234 (`matchWord` below is `rgMatch`, the match of the theorems, on
the digits). An op is `p <name> <lang> <level> <deps> <tags>`
(lists `.` separated, `-` for none), `f <words>` (numbers), `r
<name> <lang or ->`, `x <name>` (deprecate), `k <name> <new deps>` (breaking changes), `e <name>`
(dependents), `l` (list) or `s` (status). Out: the answer of each op, `;` between them.
-/

open Uncode.L7

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?

/-- The characters of a word: its decimal digits. -/
def digits (n : Nat) : List Nat := (Nat.toDigits 10 n).map Char.toNat

/-- The match of the code, on numbers: equal, or the same first five digits. -/
def matchWord (a b : Nat) : Bool := rgMatch (digits a) (digits b)

def show1 (e : RgEntry) : String := s!"{e.name}/{e.lang}"
def showAll (es : List RgEntry) : String := if es.isEmpty then "-" else ",".intercalate (es.map show1)
def showNums (xs : List Nat) : String := if xs.isEmpty then "-" else ",".intercalate (xs.map toString)

def colon (n : Nat) : Bool := decide (90 ≤ n) && decide (n < 100)

def step (max : Nat) (cat : List RgEntry) (op : String) : List RgEntry × String :=
  match words op with
  | ["p", n, l, lv, d, t] =>
    let name := n.toNat!
    let deps := nums d
    let e : RgEntry := ⟨name, l.toNat!, lv.toNat!, deps, nums t ++ [name] ++ deps, [name], false⟩
    (rgPublish colon cat e, if rgValid colon e then "ok" else "bad")
  | "f" :: ws => (cat, showAll (rgFind max matchWord (ws.filterMap String.toNat?) cat))
  | ["r", n, l] => (cat, match rgResolve cat n.toNat! (if l = "-" then none else some l.toNat!) with
      | some e => show1 e | none => "-")
  | ["x", n] => let (c, b) := rgDeprecate cat n.toNat!; (c, toString b)
  | ["k", n, d] => (cat, showNums (rgBreaking cat n.toNat! (nums d)))
  | ["e", n] => (cat, showNums (rgDependents cat n.toNat!))
  | ["l"] => (cat, showAll (cat.filter (!·.deprecated)))
  | ["s"] =>
    let live := cat.filter (!·.deprecated)
    (cat, s!"{cat.length} {cat.length - live.length} {(live.map (·.deps.eraseDups.length)).sum}")
  | _ => (cat, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | head :: ops =>
    let max := (head.replace " " "").toNat!
    let (_, out) := ops.foldl (fun (acc : List RgEntry × List String) op =>
      let (c, s) := step max acc.1 op; (c, acc.2 ++ [s])) ([], [])
    " ; ".intercalate out
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
