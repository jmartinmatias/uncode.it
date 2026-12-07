import Uncode.Level10

/-!
Runs the empathy's Lean definitions (`Uncode.L10.emOf`, `emExpertise`, `emNavPrefs`, `emCxPref`,
`emGoals`, `emFrustrations`, `emNeeds`, `emRecs`, `emPriority`, `emFirst`, `emLast`, `emUsers`,
`emProfiles`) on cases read from standard input, so that the empathy in each language can be
compared with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/EmpathyDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<depth> <threshold> <cap> ; <observations>`, the observations `/` separated, `-` for none.
An observation is `user.time.kind.value`: kind `q` a query of complexity value (0 simple,
1 moderate, 2 complex), `n` a navigation to destination value, `e` an error of type value, `f` a
feedback (value 2 is negative).

Out: one part for each user in the order first seen, `|` between them: `user k<kept>` and, when the
user has a profile, `x` the expertise, `t` first-last seen, `p` the navigation preferences
(`destination:count:confidence in millionths`), `c` the preferred complexity (the same three),
`g` the goals (`e` or `l`, progress in fifths, interactions behind it), `f` the frustrations
(`e<type>` or `fb`, count, severity, last seen), `n` the needs (`kind:confidence in tenths` and
the frustration's source for a recovery), `r` the priorities of the recommendations. Then `; O`
and the users with a profile, seen last first.
-/

open Uncode.L10

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def parts (s : String) : List String := if s = "-" then [] else words s "/"
def joined (sep : String) (xs : List String) : String := if xs.isEmpty then "-" else sep.intercalate xs

def millionths (n d : Nat) : Nat := (2 * n * 1000000 + d) / (2 * d)

def srcText : Option Nat → String
  | some t => s!"e{t}"
  | none => "fb"

def userPart (depth th cap : Nat) (obs : List (Nat × EmInt)) (u : Nat) : String :=
  let xs := emOf depth obs u
  let head := s!"{u} k{xs.length}"
  if xs.length < th then head else
  let navs := (emDests xs).length
  let qs := (emQueries xs).length
  let prefs := (emNavPrefs xs).map fun (d, k) => s!"{d}:{k}:{millionths k navs}"
  let cx := match emCxPref xs with
    | some c => s!"{c}:{(emQueries xs).count c}:{millionths ((emQueries xs).count c) qs}"
    | none => "-"
  let goals := (emGoals xs).map fun g => s!"{if g.learn then "l" else "e"}:{g.progress}:{g.related}"
  let frs := (emFrustrations xs).map fun f => s!"{srcText f.src}:{f.n}:{f.sev}:{f.last}"
  let needs := (emNeeds xs).map fun n =>
    match n.fr with
    | some f => s!"{n.kind}:{n.conf}:{srcText f.src}"
    | none => s!"{n.kind}:{n.conf}"
  let recs := (emRecs cap xs).map fun n => toString (emPriority n.conf)
  " ".intercalate [head, s!"x{emExpertise xs}", s!"t{emFirst xs}-{emLast xs}",
    "p" ++ joined "," prefs, "c" ++ cx, "g" ++ joined "," goals, "f" ++ joined "," frs,
    "n" ++ joined "," needs, "r" ++ joined "." recs]

def runCase (line : String) : String :=
  match (line.splitOn ";").map (·.trimAscii.toString) with
  | [head, o] =>
    match (words head).map String.toNat! with
    | [depth, th, cap] =>
      let obs : List (Nat × EmInt) := (parts o).filterMap fun x =>
        match x.splitOn "." with
        | [u, t, k, v] =>
          let kind := match k with
            | "q" => EmKind.query v.toNat!
            | "n" => EmKind.nav v.toNat!
            | "e" => EmKind.err v.toNat!
            | _ => EmKind.fb (v == "2")
          some (u.toNat!, ⟨t.toNat!, kind⟩)
        | _ => none
      joined " | " ((emUsers obs).map (userPart depth th cap obs))
        ++ " ; O " ++ joined "." ((emProfiles depth th obs).map toString)
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
