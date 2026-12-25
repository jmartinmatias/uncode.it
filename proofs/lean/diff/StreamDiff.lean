import Uncode.Level2

/-!
Runs the stream's Lean definitions (`iterate`, `repeatOf`, `sTake`, `sMap`, `sSkip`, `sZip`,
`sFilterTake`) on cases read from standard input, so that the stream in each language can be compared
with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/StreamDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `stream ; stream ; ... | read ; read ; ...`. Streams are numbered from 0 and made of earlier ones:
`i a f` iterate from `a` with `f`, `g a f` the same, `r a` repeat `a`, `m j f` map, `s j k` skip `k`,
`z j l` zip. A read: `t j n` take `n` of stream `j`; `b j n e k` the same, but the `k`-th call of the
function of stream `e` raises an error; `f j p fuel n after` filter with `p`, then `after` (`-` nothing,
`s2` skip 2, `m` and a function: map, `q` and a test: a second filter, `z4` zip with stream 4 on the right),
then take `n`, where the test raises an error when it is asked about one element more than `fuel`; `again`
the read before once more.
Functions: `i` same, `s` sum, `a3` add, `x3` times, `k2,1,7` (x * 2 + 1) mod 7. Tests: `y`, `n`,
`m3,1` sum mod 3 is 1, `g4` sum above 4.

Out, joined by ` | `: the calls when nothing is read, then for each read its elements, `!` when the error came,
`;` and how often the function of every `i` and `m` stream was called (not for a `b` read that was stopped);
for a filter also `;` how many elements it looked at, and `;` the calls of the map or second test after it.
Last, for every `g` stream, the calls that the furthest of all the reads needs: a source that is read once and
kept is asked no more. The definitions are polymorphic, so the elements carry how far each stream below had
been read to have them. That is where the calls come from.
-/

open Uncode.L2

/-- A number, or a pair that zip made. -/
inductive V where
  | num (x : Int)
  | pair (a b : V)
deriving Inhabited

def V.show : V → String
  | num x => toString x
  | pair a b => "(" ++ a.show ++ ":" ++ b.show ++ ")"

def V.sum : V → Int
  | num x => x
  | pair a b => a.sum + b.sum

def V.each (f : Int → Int) : V → V
  | num x => num (f x)
  | pair a b => pair (a.each f) (b.each f)

/-- An element, and for every place in its making where a function is called (which side of which zip, and
the number of the stream) how many elements that stream had given. -/
structure El where
  v : V
  far : List (String × Nat × Nat)
deriving Inhabited

def nat (s : String) : Nat := s.toNat?.getD 0
def int (s : String) : Int := s.toInt?.getD 0
def words (sep s : String) : List String := (s.splitOn sep).filter (· ≠ "")

def fn (w : String) : V → V :=
  let ks := (words "," (String.ofList (w.toList.drop 1))).map int
  match w.toList.head?, ks with
  | some 's', _ => fun v => .num v.sum
  | some 'a', [k] => V.each (· + k)
  | some 'x', [k] => V.each (· * k)
  | some 'k', [a, b, m] => V.each (fun x => (x * a + b) % m)
  | _, _ => id

def test (w : String) : V → Bool :=
  let ks := (words "," (String.ofList (w.toList.drop 1))).map int
  match w.toList.head?, ks with
  | some 'm', [m, r] => fun v => v.sum % m == r
  | some 'g', [k] => fun v => v.sum > k
  | some 'y', _ => fun _ => true
  | _, _ => fun _ => false

/-- Writes down, on each element, that stream `j` had given that many. -/
def meter (place : String) (j : Nat) (s : Stream' El) : Stream' El :=
  fun i => { s i with far := (place, j, i + 1) :: (s i).far }

def pairUp : El × El → El := fun (x, y) => ⟨.pair x.v y.v, x.far ++ y.far⟩

partial def build (streams : Array (List String)) (place : String) (j : Nat) : Stream' El :=
  match streams[j]?.getD [] with
  | ["r", a] => repeatOf ⟨.num (int a), []⟩
  | ["m", k, f] => meter place j (sMap (fun x => { x with v := fn f x.v }) (build streams place (nat k)))
  | ["s", k, n] => sSkip (nat n) (build streams place (nat k))
  | ["z", k, l] => sMap pairUp (sZip (build streams (place ++ "l") (nat k)) (build streams (place ++ "r") (nat l)))
  | [_, a, f] => meter place j (iterate ⟨.num (int a), []⟩ (fun x => ⟨fn f x.v, []⟩))
  | _ => repeatOf default

def showCalls (cs : List Nat) : String := if cs.isEmpty then "-" else ".".intercalate (cs.map toString)

/-- How far stream `j` was read to have these elements, at each place where it is read. -/
def furthest (xs : List El) (j : Nat) : List Nat :=
  let mine := (xs.flatMap El.far).filter (·.2.1 == j)
  (mine.map (·.1)).eraseDups.map fun p => ((mine.filter (·.1 == p)).map (·.2.2)).foldl max 0

/-- How often the function of stream `j` is called to have these elements. The first element of `iterate`
needs no call. -/
def callsOf (streams : Array (List String)) (xs : List El) (j : Nat) : Nat :=
  let far := furthest xs j
  (if (streams[j]?.getD []).head? == some "i" then far.map (· - 1) else far).sum

def calls (streams : Array (List String)) (xs : List El) : String :=
  showCalls <| ((List.range streams.size).filter fun j =>
    (streams[j]?.getD []).head? == some "i" || (streams[j]?.getD []).head? == some "m").map (callsOf streams xs)

/-- The calls of the read-once sources when these are all the elements that were ever read. -/
def callsOnce (streams : Array (List String)) (xs : List El) : String :=
  showCalls <| (List.range streams.size).filterMap fun j =>
    if (streams[j]?.getD []).head? == some "g" then some ((furthest xs j).foldl max 0 - 1) else none

def showAll (vs : List V) : String := if vs.isEmpty then "-" else ",".intercalate (vs.map V.show)

/-- A list as the beginning of a stream. Nothing here reads further than the list goes. -/
def listed (l : List El) : Stream' El := fun i => l.getD i default

/-- The answer of a read, and the elements that were read for it. -/
def answer (streams : Array (List String)) : List String → String × List El
  | ["t", j, n] =>
    let got := sTake (nat n) (build streams "" (nat j))
    (showAll (got.map El.v) ++ ";" ++ calls streams got, got)
  | ["b", j, n, e, k] =>
    let s := build streams "" (nat j)
    let fails := fun m => callsOf streams (sTake m s) (nat e) ≥ nat k
    -- How many come out: the most that need fewer than `k` calls.
    let got := sTake (((List.range (nat n + 1)).filter (!fails ·)).foldl max 0) s
    (showAll (got.map El.v) ++ (if fails (nat n) then "!" else ";" ++ calls streams got), got)
  | ["f", j, p, fuel, n, after] =>
    let (s, fuel, n) := (build streams "l" (nat j), nat fuel, nat n)
    let (kind, arg) := (after.toList.head?, String.ofList (after.toList.drop 1))
    let right := build streams "r" (nat arg)
    -- The filter gives a list. The step after it is made on a stream that begins with that list.
    let passed := sFilterTake (fun x => test p x.v) s
    -- The answer when the filter looks at the first `f` elements of `s`.
    let upTo : Nat → List El := fun f => match kind with
      | some 's' =>
        let l := passed f (nat arg + n)
        sTake (l.length - nat arg) (sSkip (nat arg) (listed l))
      | some 'm' =>
        let l := passed f n
        sTake l.length (sMap (fun x : El => { x with v := fn arg x.v }) (listed l))
      | some 'q' =>
        let l := passed f f
        sFilterTake (fun x => test arg x.v) (listed l) l.length n
      | some 'z' =>
        let l := passed f n
        sTake l.length (sMap pairUp (sZip (listed l) right))
      | _ => passed f n
    let got := upTo fuel
    -- How many it looks at: the fewest that hold the whole answer; one more than allowed when none do.
    let looked := ((List.range (fuel + 1)).find? fun f => (upTo f).length == n).getD (fuel + 1)
    let had := sTake looked s ++ (if kind == some 'z' then sTake got.length right else [])
    let afterCalls := match kind with
      | some 'm' => ";" ++ toString got.length
      | some 'q' => ";" ++ toString (passed (min looked fuel) fuel).length
      | _ => ""
    (showAll (got.map El.v) ++ (if looked > fuel then "!" else "") ++ ";" ++ calls streams had ++ ";"
      ++ toString looked ++ afterCalls, had)
  | _ => ("bad read", [])

def runCase (line : String) : String :=
  match line.splitOn "|" with
  | [made, reads] =>
    let streams := ((made.splitOn ";").map (words " ")).toArray
    let (_, out, had) := (reads.splitOn ";").foldl (fun (acc : List String × List String × List El) r =>
      let r := if words " " r == ["again"] then acc.1 else words " " r
      let (text, xs) := answer streams r
      (r, acc.2.1 ++ [text], acc.2.2 ++ xs)) ([], [calls streams []], [])
    " | ".intercalate (out ++ [callsOnce streams had])
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
