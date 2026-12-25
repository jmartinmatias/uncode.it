import Uncode.Level2

/-!
Runs the pool's two Lean machines (`pAcquire`, `pRelease`, `pGiveUp`, which keep the line of those
waiting, and `plAcquire`, `plRelease`, `plClose`, which follow every resource to the closing) on one
history read from standard input, so that the pool in each language can be compared with the very
definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/PoolDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `size pre ; group group ...`. Before the first group `pre` resources are asked for and given
back. A group is what happens at one instant, steps joined by commas: `a<n>` asker n asks, `f<n>`
asks and making one would fail, `r<k>` holder k (counted round) gives back, `x` something that is not
out is given back, `g<n>` the limit of asker n runs out, `c` close, `-` nothing. `u<k>` cancels one of those
who have had no answer yet, counted round from the first: those just handed a resource, who have not had
their turn, then those in line. One who has it in hand gives it back.
Out, for each group: `said/line/idle,out,made,destroyed`. Said: `<n>` was served, `<n>-` gave up,
`<n>x` was refused by a closed pool, `<n>!` the making failed. The line is `*` once the pool is closed:
the first machine has no closing and the second no line.
-/

open Uncode.L2

instance (size : Nat) (s : PState Nat) : Decidable (pSound size s) := by unfold pSound; infer_instance
instance (s : PLife) : Decidable (plAccounted s) := by unfold plAccounted; infer_instance

def num (cs : List Char) : Nat := (String.ofList cs).toNat?.getD 0

/-- Both machines, who holds a resource, who was served in this group, and what was said in it. -/
structure Both where
  p : PState Nat
  l : PLife
  held : List Nat
  new : List Nat
  said : List (Nat × String)

def Both.say (s : Both) (n : Nat) (what : String) : Both := { s with said := s.said ++ [(n, what)] }
def Both.serve (s : Both) (n : Nat) : Both := { s.say n "" with new := s.new ++ [n] }

def ask (size n : Nat) (fails : Bool) (s : Both) : Both :=
  let (l, served) := plAcquire size s.l
  if s.l.closed then { (if served then s.serve n else s.say n "x") with l := l }
  -- The machines know no failure: the one just made is taken back, and nothing else has happened.
  else if fails && l.made > s.l.made then s.say n "!"
  else
    let (p, atOnce) := pAcquire size s.p n
    let t := { s with p := p, l := l }
    if atOnce != served then t.say n "?" else if atOnce then t.serve n else t

/-- One given back. The second machine has no line: whoever the first one serves asks it again. -/
def give (size : Nat) (s : Both) : Both :=
  if s.l.closed then { s with l := plRelease s.l }
  else match pRelease s.p with
    | (p, none) => { s with p := p, l := plRelease s.l }
    | (p, some w) => { s with p := p, l := (plAcquire size (plRelease s.l)).1 }.serve w

/-- Something that is not out is given back. The machines count, so they are asked only when nothing is out. -/
def extra (size : Nat) (s : Both) : Both := if s.l.inUse = 0 then give size s else s

def step (size : Nat) (s : Both) (w : String) : Both :=
  match w.toList with
  | 'a' :: n => ask size (num n) false s
  | 'f' :: n => ask size (num n) true s
  | 'r' :: k => if s.held.isEmpty then extra size s else give size { s with held := s.held.eraseIdx (num k % s.held.length) }
  | ['x'] => extra size s
  | 'g' :: n =>
    let p := pGiveUp s.p (num n)
    if s.l.closed || p.waiting.length = s.p.waiting.length then s else { s with p := p }.say (num n) "-"
  | 'u' :: k =>
    let open_ := s.new ++ s.p.waiting
    if open_.isEmpty then s else
      let n := open_.getD (num k % open_.length) 0
      if s.new.contains n then
        (give size { s with new := s.new.erase n, said := s.said.filter (·.1 != n) }).say n "-"
      else { s with p := pGiveUp s.p n }.say n "-"
  | ['c'] => { s with l := plClose s.l }
  | _ => s

def commas (xs : List String) : String := if xs.isEmpty then "-" else ",".intercalate xs

def token (size : Nat) (s : Both) : String :=
  let said := (s.said.mergeSort fun a b => a.1 ≤ b.1).map fun (n, w) => toString n ++ w
  let line := if s.l.closed then "*" else commas (s.p.waiting.map toString)
  let counts := ",".intercalate ([s.l.idle, s.l.inUse, s.l.made, s.l.destroyed].map toString)
  let one := s.l.closed || (s.p.idle = s.l.idle && s.p.inUse = s.l.inUse)
  commas said ++ "/" ++ line ++ "/" ++ counts ++ (if one then "" else "?two-machines-differ")
    ++ (if decide (pSound size s.p) then "" else "?unsound") ++ (if decide (plAccounted s.l) then "" else "?lost")

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, groups] =>
    let nums := (head.splitOn " ").filterMap String.toNat?
    let (size, pre) := (nums.headD 0, (nums.drop 1).headD 0)
    let start : Both := ⟨pStart, plStart, [], [], []⟩
    let warm := (List.range pre).foldl (fun s _ => give size s) ((List.range pre).foldl (fun s n => ask size n false s) start)
    let (_, out) := ((groups.splitOn " ").filter (· ≠ "")).foldl (fun (acc : Both × List String) g =>
      let s := (g.splitOn ",").foldl (step size) { acc.1 with new := [], said := [] }
      ({ s with held := s.held ++ s.new.mergeSort }, token size s :: acc.2)) ({ warm with new := [], said := [] }, [])
    " ".intercalate out.reverse
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
