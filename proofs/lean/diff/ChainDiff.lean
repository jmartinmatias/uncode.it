import Std.Data.HashMap
import Uncode.Level1

/-!
Runs chain's Lean definitions (`chainBuild`, `chainValid`, `chainHead`, `chainTamper`) on cases read from
standard input, so that chain in each language can be compared with the very definitions its theorems are
about. Not a proof.

Run: `lake env lean --run diff/ChainDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `entries ; edits ; harm ; rows`. An entry is the number of a value. An edit is a letter, the number of
the chain it starts from, `:`, a place, `:` and a second number (see `change`). The harm is the number of a
chain, `:`, a place, `:` and a number for the languages (see `harmed`). A row is the seal hash gives one pair,
`prev:entry:seal`: the theorems hold for any seal, and here it is the real one, looked up. The seal is `none`
when hash refuses the entry. Out: every chain of the case, first the one built, then one per edit, then the
verdict on the harmed one.
-/

open Uncode.L1

abbrev Chain := List (Link String Nat)

def g : String := String.ofList (List.replicate 64 '0')

/-- `chainValid` is a statement; this decides it, one link at a time. -/
instance validDec (f : String → Nat → String) : (p : String) → (c : Chain) → Decidable (chainValid f p c)
  | _, [] => isTrue trivial
  | p, l :: rest =>
    have := validDec f l.sealed rest
    inferInstanceAs (Decidable (l.prev = p ∧ l.sealed = f l.prev l.entry ∧ chainValid f l.sealed rest))

/-- Another text in the place of the seal `old`: the seal of link j or, counting on past the last link, genesis,
no text, `old` in capitals, `old` without its last character, `old` with an x for its last character. -/
def other (c : Chain) (old : String) (j : Nat) : String :=
  let cut := String.ofList old.toList.dropLast
  (c.map Link.sealed ++ [g, "", old.toUpper, cut])[j]?.getD (cut ++ "x")

def lastSeal (c : Chain) : String := (c.getLast?.map Link.sealed).getD g

/-- What is done to a chain. `a` add value j. At link i: `e` change its entry to value j, `f` the same and seal
that link again, `r` the same and write every later link again, `p` point it at another seal (see `other`) and
seal it again, `q` point it at another seal and leave its own, `s` give it another seal, `x` take out j links
from i on, `w` swap it with link j, `d` put a copy of link j before it. -/
def change (f : String → Nat → String) (c : Chain) (kind : Char) (i j : Nat) : Chain :=
  match kind, c[i]? with
  | 'a', _ => c ++ chainBuild f (lastSeal c) [j]
  | 'e', _ => chainTamper c i j
  | _, none => c
  | 'f', some l => c.take i ++ chainBuild f l.prev [j] ++ c.drop (i + 1)
  | 'r', _ => c.take i ++ chainBuild f (lastSeal (c.take i)) (j :: (c.drop (i + 1)).map Link.entry)
  | 'p', some l => c.take i ++ chainBuild f (other c l.prev j) [l.entry] ++ c.drop (i + 1)
  | 'q', some l => c.set i { l with prev := other c l.prev j }
  | 's', some l => c.set i { l with sealed := other c l.sealed j }
  | 'x', _ => c.take i ++ c.drop (i + j)
  | 'w', some l => (c.set i (c[j]?.getD l)).set j l
  | _, _ => c.take i ++ c[j]?.toList ++ c.drop i

/-- The edit, or `!` and the chain as it was when it would seal an entry that hash refuses. -/
def tried (f : String → Nat → String) (c : Chain) (kind : Char) (i j : Nat) : String × Chain :=
  let new := change f c kind i j
  if new.any (·.sealed == "none") then ("!", c) else ("", new)

/-- The first broken link is the last link of the shortest beginning that is not valid. -/
def firstBroken (f : String → Nat → String) (c : Chain) : String :=
  match (List.range c.length).find? fun i => !decide (chainValid f g (c.take (i + 1))) with
  | some i => toString i
  | none => "-1"

/-- A link with a part missing, and a chain that is no list, for the languages that can hold one. The model has
neither: here link i gets a seal that is no hash, so that it is broken whatever its entry. -/
def harmed (c : Chain) (i : Nat) : Chain := c.set i ⟨0, g, "no part"⟩

def commas (xs : List String) : String := if xs.isEmpty then "-" else ",".intercalate xs

/-- One chain: first broken link, valid or not, the head, the head of a chain built from its entries, its
entries, and the first 8 characters of each link's two seals. The head of a chain that is not valid is its last
seal, by the spec: `chainHead` is about entries and does not speak of it. -/
def shown (f : String → Nat → String) : String × Chain → String
  | (mark, c) =>
    let es := c.map Link.entry
    if (c ++ chainBuild f g es).any (fun l => f l.prev l.entry == "no row") then "no row" else
    let head := chainHead f g es
    let short := fun (s : String) => String.ofList (s.toList.take 8)
    " ".intercalate [mark ++ firstBroken f c, if chainValid f g c then "valid " ++ head else "broken " ++ lastSeal c, head,
      commas (es.map fun e => "#" ++ toString e), commas (c.map fun l => short l.prev ++ "/" ++ short l.sealed)]

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")
def nums (s : String) : List Nat := (s.splitOn ":").map fun n => n.toNat?.getD 0

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [xs, edits, harm, rows] =>
    let table : Std.HashMap String String := .ofList <| (words rows).map fun r =>
      match r.splitOn ":" with | [p, e, s] => (p ++ ":" ++ e, s) | _ => (r, "bad row")
    let f := fun (p : String) (e : Nat) => if p == "none" then p else table.getD (p ++ ":" ++ toString e) "no row"
    let step := fun (chains : Array (String × Chain)) (w : String) =>
      match nums (String.ofList (w.toList.drop 1)) with
      | [from_, i, j] => chains.push (tried f (chains.getD from_ ("", [])).2 (w.toList.headD ' ') i j)
      | _ => chains
    let built := chainBuild f g ((words xs).filterMap String.toNat?)
    let chains := (words edits).foldl step #[("", built)]
    let last := match nums ((words harm).headD "") with
      | [k, i, _] => harmed (chains.getD k ("", [])).2 i
      | _ => []
    " | ".intercalate (chains.toList.map (shown f) ++ [firstBroken f last ++ if chainValid f g last then " valid" else " broken"])
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
