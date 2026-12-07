import Uncode.Level0

/-!
Runs the Lean definitions of valid-text (`Uncode.L0.vtValid`, `vtRepaired`, `vtEncoded`, and for a
value `vtFits` and `vtValueChecked`) on cases read from standard input, so that the brick in each language can be compared with the very
definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/ValidTextDiff.lean < cases.txt` (interpreted, no binary to build).

A line: the code points of one text as decimal numbers with spaces between them (an empty line is
the empty text). Out: `<1 when valid, else 0> | <the code points of the repaired text> | <its bytes>`.

A line that begins with `v` is a value: `v <limit> <depth> <shape> <leaf> <side>`, five numbers. The
value is the leaf with `depth` lists or objects around it, and perhaps one more list that holds
something beside it:
  shape  0 lists, 1 objects, 2 one of each in turn
  leaf   0 a valid text, 1 a text that is not valid, 2 not a text, 3 an empty list,
         4 an object with a key that is not valid
  side   0 nothing, 1 a text that is not valid before the value, 2 the same after it, 3 a valid text before it
Out: `<1 when it is too deep for the limit, else 0> <1 when validValue accepts it, else 0>`.
-/

open Uncode.L0

def runCase (line : String) : String :=
  let t := ((line.splitOn " ").filter (· ≠ "")).filterMap String.toNat?
  let nums (xs : List Nat) := " ".intercalate (xs.map toString)
  s!"{if vtValid t then 1 else 0} | {nums (vtRepaired t)} | {nums (vtEncoded t)}"

def leafOf : Nat → VtValue
  | 0 => .text [97]
  | 1 => .text [0xD800]
  | 2 => .other
  | 3 => .list []
  | _ => .object [[107, 0xDC00]] [.other]

def wrapped (shape : Nat) : Nat → VtValue → VtValue
  | 0, v => v
  | n + 1, v =>
    let asObject := shape == 1 || (shape == 2 && n % 2 == 1)
    wrapped shape n (if asObject then .object [[107]] [v] else .list [v])

def beside : Nat → VtValue → VtValue
  | 0, v => v
  | 1, v => .list [.text [0xD800], v]
  | 2, v => .list [v, .text [0xD800]]
  | _, v => .list [.text [97], v]

def runValue (nums : List Nat) : String :=
  match nums with
  | [limit, depth, shape, leaf, side] =>
    let v := beside side (wrapped shape depth (leafOf leaf))
    s!"{if vtFits limit v then 0 else 1} {if vtValueChecked limit v then 1 else 0}"
  | _ => "a value case is five numbers"

def run (line : String) : String :=
  if line.startsWith "v" then runValue (((line.splitOn " ").filter (· ≠ "")).filterMap String.toNat?) else runCase line

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (run (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
