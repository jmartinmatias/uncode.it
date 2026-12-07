import Uncode.Level2

/-!
Runs the Lean definitions of the bricks of levels 0 to 2 that are plain functions on plain values,
on cases read from standard input, so that each brick in each language can be compared with the
very definitions its theorems are about. Not a proof. The table of bricks, the Lean names each one
runs and the way its cases are made is in `scripts/pure_diff.py`.

Run: `lake env lean --run diff/PureDiff.lean < cases.txt` (interpreted, no binary to build).

A line is `<brick> <form> <arguments>`, words with one space between them. Out: one line, the answer.

Numbers are whole numbers in decimal. A list is its length and then its elements. An answer is a
number, `true` or `false`, a list as `[1 2 3]`, `none`, `ok:<answer>` or `err:<text>`.

Functions are named, from a small fixed vocabulary that every language's runner has too:
  number to number   `id`, `neg`, `add:<k>`, `mul:<k>`, `const:<k>`
  number to yes/no   `even`, `lt:<k>` (less than k), `gt:<k>`, `eq:<k>`, `always`, `never`
  two numbers to one `add2`, `sub2`, `mul2`, `fst2`, `snd2`
  one that can fail  `ok:<number to number>` (never fails), `failon:<k>` (fails with the text
                     `e<k>` on k, gives the number back otherwise), `fail:<k>` (always fails with `e<k>`)

A value (for is-type and equals) is written head first: `N` nothing, `i<number>`, `nan`,
`s<letters>` a text, `T`, `F`, `fn` a function, `P` then two values a pair, `L<count>` then the
items a list, `O<count>` then a key (letters) and a value for each field, keys in rising order.
-/

open Uncode

namespace PureDiff

def int (s : String) : Int := s.toInt?.getD 0
def nat (s : String) : Nat := s.toNat?.getD 0

def unary (s : String) : Int → Int :=
  match s.splitOn ":" with
  | ["id"] => fun x => x
  | ["neg"] => fun x => -x
  | ["add", k] => fun x => x + int k
  | ["mul", k] => fun x => x * int k
  | ["const", k] => fun _ => int k
  | _ => fun _ => 424242

def test (s : String) : Int → Bool :=
  match s.splitOn ":" with
  | ["even"] => fun x => x % 2 == 0
  | ["lt", k] => fun x => decide (x < int k)
  | ["gt", k] => fun x => decide (x > int k)
  | ["eq", k] => fun x => x == int k
  | ["always"] => fun _ => true
  | _ => fun _ => false

def binary : String → Int → Int → Int
  | "add2" => fun a b => a + b
  | "sub2" => fun a b => a - b
  | "mul2" => fun a b => a * b
  | "fst2" => fun a _ => a
  | _ => fun _ b => b

def failing (s : String) : Int → Except String Int :=
  match s.splitOn ":" with
  | ["failon", k] => fun x => if x == int k then .error ("e" ++ k) else .ok x
  | ["fail", k] => fun _ => .error ("e" ++ k)
  | "ok" :: rest => fun x => .ok (unary (":".intercalate rest) x)
  | _ => fun _ => .error "unknown"

def bool (s : String) : Bool := s == "true"

def showList (xs : List String) : String := "[" ++ " ".intercalate xs ++ "]"
def ints (xs : List Int) : String := showList (xs.map toString)
def showOpt : Option String → String
  | none => "none"
  | some s => s

/-- A list at the head of the words: its length, then its elements. What is left comes back too. -/
def takeList (words : List String) : List String × List String :=
  match words with
  | [] => ([], [])
  | n :: rest => (rest.take (nat n), rest.drop (nat n))

/-- A value as it is written on a case line. -/
inductive V where
  | null | nan | fn
  | num (n : Int)
  | str (s : String)
  | bool (b : Bool)
  | pair (a b : V)
  | list (xs : List V)
  | obj (fields : List (String × V))
  deriving Inhabited

mutual
partial def readV (words : List String) : V × List String :=
  match words with
  | [] => (.null, [])
  | w :: rest =>
    if w == "N" then (.null, rest)
    else if w == "nan" then (.nan, rest)
    else if w == "fn" then (.fn, rest)
    else if w == "T" then (.bool true, rest)
    else if w == "F" then (.bool false, rest)
    else if w == "P" then
      let (a, r1) := readV rest
      let (b, r2) := readV r1
      (.pair a b, r2)
    else match w.toList with
      | 'i' :: n => (.num (int (String.ofList n)), rest)
      | 's' :: s => (.str (String.ofList s), rest)
      | 'L' :: n => let (xs, r) := readVs (nat (String.ofList n)) rest; (.list xs, r)
      | 'O' :: n => let (fs, r) := readFields (nat (String.ofList n)) rest; (.obj fs, r)
      | _ => (.null, rest)
partial def readVs (n : Nat) (words : List String) : List V × List String :=
  if n == 0 then ([], words) else
    let (v, r) := readV words
    let (vs, r') := readVs (n - 1) r
    (v :: vs, r')
partial def readFields (n : Nat) (words : List String) : List (String × V) × List String :=
  if n == 0 then ([], words) else
    match words with
    | [] => ([], [])
    | k :: rest =>
      let (v, r) := readV rest
      let (fs, r') := readFields (n - 1) r
      ((k, v) :: fs, r')
end

instance : Inhabited L0.Json := ⟨.null⟩
instance : Inhabited L0.Value := ⟨.nothing⟩

/-- The value as the data `deepEq` is about. A function and a pair are not data: no case has them. -/
partial def toJson : V → L0.Json
  | .null | .fn | .pair _ _ => .null
  | .nan => .num .nan
  | .num n => .num (.val n)
  | .str s => .str s
  | .bool b => .bool b
  | .list xs => xs.foldr (fun x acc => .cons (toJson x) acc) .nil
  | .obj fs => fs.foldr (fun f acc => .field f.1 (toJson f.2) acc) .empty

/-- The value as the run-time value `isType` is about. -/
partial def toValue : V → L0.Value
  | .null => .nothing
  | .nan => .number 0
  | .fn => .function
  | .num n => .number n
  | .str s => .string s
  | .bool b => .boolean b
  | .pair a b => .pair (toValue a) (toValue b)
  | .list xs => .list (xs.map toValue)
  | .obj _ => .object

def toNum (s : String) : L0.Num := if s == "nan" then .nan else .val (int s)

def toOpt (s : String) : Option Int := if s == "none" then none else some (int s)

/-- Level 0. -/
def run0 (words : List String) : Option String :=
  match words with
  | ["identity", "identity", x] => some (toString (L0.identity (int x)))
  | ["compose", "compose", f, g, x] => some (toString (L0.compose (unary f) (unary g) (int x)))
  | ["compose", "right", f, g, x] => some (toString (L0.composeRight (unary f) (unary g) (int x)))
  | "compose" :: "all" :: rest =>
    let (fs, r) := takeList rest
    some (toString (L0.composeAll (fs.map unary) (int (r.headD "0"))))
  | ["constant", "constant", c, x] => some (toString (L0.constant (β := Int) (int c) (int x)))
  | ["converge", "converge", c, f, g, x] => some (toString (L0.converge (binary c) (unary f) (unary g) (int x)))
  | ["apply", "apply", f, x] => some (toString (L0.apply (unary f) (int x)))
  | ["apply", "to", x, f] => some (toString (L0.applyTo (int x) (unary f)))
  | ["apply", "later", f, x] => some (toString (L0.applyLater (unary f) (int x) ()))
  | ["flip", "flip", f, a, b] => some (toString (L0.flip (binary f) (int a) (int b)))
  | ["curry", "curry", f, a, b] => some (toString (L0.curry (fun (p : Int × Int) => binary f p.1 p.2) (int a) (int b)))
  | ["partial", "partial", f, a, b] => some (toString (L0.partial (binary f) (int a) (int b)))
  | ["not", "not", b] => some (toString (!(bool b)))
  | ["not", "fn", p, x] => some (toString (L0.notFn (test p) (int x)))
  | ["and", "and", a, b] => some (toString (L0.andLazy (bool a) (fun _ => bool b)))
  | ["and", "fn", p, q, x] => some (toString (L0.andFn (test p) (test q) (int x)))
  | "and" :: "all" :: rest =>
    let (ps, r) := takeList rest
    some (toString (L0.andAll (ps.map test) (int (r.headD "0"))))
  | ["or", "or", a, b] => some (toString (L0.orLazy (bool a) (fun _ => bool b)))
  | ["or", "fn", p, q, x] => some (toString (L0.orFn (test p) (test q) (int x)))
  | "or" :: "all" :: rest =>
    let (ps, r) := takeList rest
    some (toString (L0.orAll (ps.map test) (int (r.headD "0"))))
  | ["pair", "pair", a, b] =>
    let p := L0.pair (int a) (int b)
    some (ints [p.1, p.2])
  | ["pair", "map", f, g, a, b] =>
    let p := L0.mapPair (unary f) (unary g) (L0.pair (int a) (int b))
    some (ints [p.1, p.2])
  | ["nothing", "is", o] => some (toString (L0.isNothing (toOpt o)))
  | ["nothing", "default", o, d] => some (toString (L0.withDefault (toOpt o) (int d)))
  | ["noop", "noop", x] => some (match L0.noop (int x) with | () => "unit")
  | "clone" :: "clone" :: rest => some (ints ((L0.clone ((takeList rest).1.map int))))
  | "is-type" :: "type" :: rest => some (L0.isType (toValue (readV rest).1))
  | "is-type" :: "number" :: rest => some (toString (L0.isNumber (toValue (readV rest).1)))
  | "is-type" :: "nothing" :: rest => some (toString (L0.isNothingType (toValue (readV rest).1)))
  | ["equals", "equals", a, b] => some (toString (L0.specEq (toNum a) (toNum b)))
  | "equals" :: "deep" :: rest =>
    let (a, r) := readV rest
    some (toString (L0.deepEq (toJson a) (toJson (readV r).1)))
  | ["compare", "compare", a, b] => some (toString (L0.compare (toNum a) (toNum b)))
  | ["compare", "by", f, a, b] =>
    some (toString (L0.compareBy L0.compare (fun x => L0.Num.val (unary f x)) (int a) (int b)))
  | ["compare", "reverse", a, b] => some (toString (L0.reverseCompare L0.compare (toNum a) (toNum b)))
  | _ => none

def showExcept : Except String String → String
  | .ok v => "ok:" ++ v
  | .error e => "err:" ++ e

/-- What a try-catch handler does with the text of an error: `recover:<k>` gives k, `len` gives
the length of the text, `wrap` fails with `w` and the text. -/
def handler (s : String) : String → Except String Int :=
  match s.splitOn ":" with
  | ["recover", k] => fun _ => .ok (int k)
  | ["len"] => fun e => .ok e.length
  | _ => fun e => .error ("w" ++ e)

/-- What a joiner makes of the values: `sum`, `count`, or `last` (0 when there is none). -/
def joiner : String → List Int → Int
  | "sum" => fun xs => xs.foldl (· + ·) 0
  | "count" => fun xs => xs.length
  | _ => fun xs => xs.getLast?.getD 0

/-- A record with keys 0 to 5, as the flat record `mergeFlat` is about. -/
def toRec (v : V) : L1.Rec Int := fun k =>
  match v with
  | .obj fs => (fs.find? (fun f => f.1 == toString k)).bind (fun f => match f.2 with | .num n => some n | _ => none)
  | _ => none

/-- A record whose values are numbers or flat records, as `mergeDeep` is about. -/
def toDeepRec (v : V) : Nat → Option (L1.Deep Int) := fun k =>
  match v with
  | .obj fs => (fs.find? (fun f => f.1 == toString k)).map
      (fun f => match f.2 with | .num n => .plain n | other => .record (toRec other))
  | _ => none

def showRec (r : L1.Rec Int) : String :=
  showList ((List.range 6).filterMap (fun k => (r k).map (fun v => s!"{k}:{v}")))

def showDeepRec (r : Nat → Option (L1.Deep Int)) : String :=
  showList ((List.range 6).filterMap (fun k => (r k).map (fun d =>
    match d with
    | .plain v => s!"{k}:{v}"
    | .record x => s!"{k}:{showRec x}")))

def listOf : V → List Int
  | .list xs => xs.map (fun x => match x with | .num n => n | _ => 0)
  | _ => []

/-- Pairs at the head of the words: a count, then that many pairs of words. What is left comes back too. -/
def takePairs (words : List String) : List (String × String) × List String :=
  match words with
  | [] => ([], [])
  | n :: rest =>
    let flat := rest.take (2 * nat n)
    ((List.range (nat n)).map (fun i => (flat.getD (2 * i) "", flat.getD (2 * i + 1) "")), rest.drop (2 * nat n))

/-- Level 1. -/
def run1 (words : List String) : Option String :=
  match words with
  | "map" :: "map" :: f :: rest => some (ints (((takeList rest).1.map int).map (unary f)))
  | "filter" :: "filter" :: p :: rest => some (ints (((takeList rest).1.map int).filter (test p)))
  | "filter" :: "noting" :: rest =>
    some (ints (L1.filterNoting (fun (seen : List Int) a => (!seen.contains a, a :: seen)) [] ((takeList rest).1.map int)).1)
  | "reduce" :: "reduce" :: f :: start :: rest => some (toString (((takeList rest).1.map int).foldl (binary f) (int start)))
  | "reduce" :: "nostart" :: f :: rest =>
    some (showOpt ((L1.reduceNoInit (binary f) ((takeList rest).1.map int)).map toString))
  | "pipe" :: "pipe" :: rest =>
    let (fs, r) := takeList rest
    some (toString (L1.pipe (fs.map unary) (int (r.headD "0"))))
  | "pipe" :: "failing" :: rest =>
    let (fs, r) := takeList rest
    some (showExcept ((L1.pipeE (fs.map failing) (int (r.headD "0"))).map toString))
  | ["if-then", "ifThen", p, f, g, x] => some (toString (L1.ifThen (test p) (unary f) (unary g) (int x)))
  | ["if-then", "only", p, f, x] => some (showOpt ((L1.ifThenOnly (test p) (unary f) (int x)).map toString))
  | "guard" :: "guard" :: rest =>
    let (conds, r) := takePairs rest
    some (showExcept (match L1.guard (conds.map (fun c => (test c.1, c.2))) (int (r.headD "0")) with
      | .ok v => .ok (toString v)
      | .error es => .error (showList es)))
  | "select" :: "select" :: rest =>
    let (cases, r) := takePairs rest
    let dflt := match r with | "none" :: _ => none | d :: _ => some (unary d) | [] => none
    some (showOpt ((L1.select (cases.map (fun c => (test c.1, unary c.2))) dflt (int (r.getD 1 "0"))).map toString))
  | "split" :: "split" :: rest =>
    let (fs, r) := takeList rest
    some (ints (L1.split (fs.map unary) (int (r.headD "0"))))
  | "split" :: "failing" :: rest =>
    let (fs, r) := takeList rest
    some (showExcept ((L1.splitE (fs.map failing) (int (r.headD "0"))).map ints))
  | "merge" :: "flat" :: rest =>
    let (a, r) := readV rest
    some (showRec (L1.mergeFlat (toRec a) (toRec (readV r).1)))
  | "merge" :: "deep" :: rest =>
    let (a, r) := readV rest
    some (showDeepRec (L1.mergeDeep (toDeepRec a) (toDeepRec (readV r).1)))
  | "merge" :: "lists" :: rest =>
    let (a, r) := readV rest
    some (ints (listOf a ++ listOf (readV r).1))
  | "join" :: "join" :: j :: rest => some (toString (L1.join (joiner j) ((takeList rest).1.map int)))
  | ["loop", "iterate", step, done, limit, x] =>
    let r := L1.iterate (unary step) (test done) (nat limit) (int x)
    some s!"{r.1} {r.2.1} {r.2.2}"
  | "fallback" :: "fallback" :: rest =>
    let (fs, r) := takeList rest
    let x := int (r.headD "0")
    match fs.map (fun f => failing f x) with
    | [] => some "refused"
    | o :: others => some (showExcept ((L1.fallbackFrom o others).1.map toString))
  | ["try-catch", "tryCatch", f, h, x] => some (showExcept ((L1.tryCatch (failing f (int x)) (handler h)).map toString))
  | ["tap", "tap", x] =>
    let r := L1.tap (fun (a : Int) => ["s" ++ toString a]) (int x)
    some s!"{r.1} {showList r.2}"
  | "memo" :: "memo" :: f :: rest =>
    let (answers, cache) := ((takeList rest).1.map int).foldl
      (fun (acc : List Int × List (Int × Int)) a =>
        let r := L1.memoCall (unary f) acc.2 a
        (acc.1 ++ [r.1], r.2)) ([], [])
    some s!"{ints answers} {cache.length}"
  | _ => none

/-- A result as it is written on a case line: `ok:<number>` or `err:<text>`. -/
def toRes (s : String) : L2.Res Int String :=
  match s.splitOn ":" with
  | ["ok", v] => .ok (int v)
  | "err" :: rest => .err (":".intercalate rest)
  | _ => .err "unreadable"

def showRes : L2.Res String String → String
  | .ok v => "ok:" ++ v
  | .err e => "err:" ++ e

def showResInt (r : L2.Res Int String) : String := showRes (r.map toString)

/-- A result whose failure is a list of messages, as the validators give. -/
def showChecked : L2.Res Int (List String) → String
  | .ok v => "ok:" ++ toString v
  | .err es => "err:" ++ showList es

def rules (pairs : List (String × String)) : List (L2.VRule Int String) :=
  pairs.map (fun c => ⟨test c.1, fun _ => c.2⟩)

/-- The two lenses a pair of numbers has. -/
def pairLens (which : String) : L2.Lens (Int × Int) Int :=
  if which == "fst" then ⟨fun s => s.1, fun s a => (a, s.2)⟩ else ⟨fun s => s.2, fun s a => (s.1, a)⟩

/-- The two lenses from a pair that holds a pair first, `((a, b), c)`, to its inner pair and to c. -/
def outerLens : L2.Lens ((Int × Int) × Int) (Int × Int) := ⟨fun s => s.1, fun s a => (a, s.2)⟩

/-- One step of a transformer: `m:<number to number>`, `f:<number to yes/no>` or `t` (look). -/
def tstep (s : String) : L2.TStep Int :=
  match s.splitOn ":" with
  | "m" :: rest => .map (unary (":".intercalate rest))
  | "f" :: rest => .filter (test (":".intercalate rest))
  | _ => .tap

/-- A pattern of a matcher: `v:<k>` is that very number, anything else is a test of the vocabulary. -/
def pat (s : String) : L2.Pat Int :=
  match s.splitOn ":" with
  | ["v", k] => .value (int k)
  | _ => .test (test s)

/-- The work of a batch on one chunk: its sum, or the failure `boom` when the chunk holds `bad`. -/
def chunkWork (bad : Int) (c : List Int) : L2.Res Int String :=
  if c.contains bad then .err "boom" else .ok (c.foldl (· + ·) 0)

/-- Walk an iterator through a row of asks: `h` has it a next one, `n` the next one, `r` back to
the start, `d` everything that is left. One answer for each. -/
def iterRun : L2.Iter Int → List String → List String
  | _, [] => []
  | it, "h" :: rest => toString it.hasNext :: iterRun it rest
  | it, "n" :: rest =>
    match it.next with
    | some (x, it') => toString x :: iterRun it' rest
    | none => "none" :: iterRun it rest
  | it, "r" :: rest => "r" :: iterRun it.reset rest
  | it, "d" :: rest => ints it.drain.1 :: iterRun it.drain.2 rest
  | it, _ :: rest => "?" :: iterRun it rest

/-- Level 2. -/
def run2 (words : List String) : Option String :=
  match words with
  | ["result", "isOk", r] => some (toString (toRes r).isOk)
  | ["result", "map", r, f] => some (showResInt ((toRes r).map (unary f)))
  | ["result", "mapErr", r] => some (showResInt ((toRes r).mapErr (fun e => "x" ++ e)))
  | ["result", "flatMap", r, g] => some (showResInt ((toRes r).flatMap (fun a => L2.toRes (failing g a))))
  | ["result", "flatMapErr", r, h] => some (showResInt ((toRes r).flatMapErr (fun e => L2.toRes (handler h e))))
  | ["result", "fold", r, f] => some (toString ((toRes r).fold (fun e => (e.length : Int)) (unary f)))
  | ["result", "unwrapOr", r, d] => some (toString ((toRes r).unwrapOr (int d)))
  | "result" :: "all" :: rest => some (showRes ((L2.Res.all ((takeList rest).1.map toRes)).map ints))
  | ["option", "map", o, f] => some (showOpt (((toOpt o).map (unary f)).map toString))
  | ["option", "flatMap", o, p, f] =>
    some (showOpt (((toOpt o).bind (fun x => if test p x then some (unary f x) else none)).map toString))
  | ["option", "filter", o, p] => some (showOpt (((toOpt o).filter (test p)).map toString))
  | ["option", "unwrapOr", o, d] => some (toString ((toOpt o).getD (int d)))
  | ["option", "fold", o, d, f] => some (toString ((toOpt o).elim (int d) (unary f)))
  | ["option", "equals", a, b] => some (toString (L2.optEq (fun (x y : Int) => x == y) (toOpt a) (toOpt b)))
  | ["option", "nullable", v] =>
    let o := L2.fromNullable (toOpt v)
    some s!"{o.isSome} {showOpt ((L2.toNullable o).map toString)}"
  | "list" :: "append" :: rest =>
    let (a, r) := takeList rest
    some (ints (a.map int ++ (takeList r).1.map int))
  | "list" :: "reverse" :: rest => some (ints ((takeList rest).1.map int).reverse)
  | "list" :: "map" :: f :: rest => some (ints (((takeList rest).1.map int).map (unary f)))
  | "list" :: "filter" :: p :: rest => some (ints (((takeList rest).1.map int).filter (test p)))
  | "list" :: "fold" :: f :: start :: rest => some (toString (((takeList rest).1.map int).foldl (binary f) (int start)))
  | "list" :: "length" :: rest => some (toString ((takeList rest).1.map int).length)
  | "list" :: "equals" :: rest =>
    let (a, r) := takeList rest
    some (toString (L2.listEq (fun (x y : Int) => x == y) (a.map int) ((takeList r).1.map int)))
  | "iterator" :: "walk" :: rest =>
    let (xs, asks) := takeList rest
    some (" ".intercalate (iterRun ⟨xs.map int, 0⟩ asks))
  | ["lens", "get", which, a, b] => some (toString ((pairLens which).get (int a, int b)))
  | ["lens", "set", which, v, a, b] => let r := (pairLens which).set (int a, int b) (int v); some (ints [r.1, r.2])
  | ["lens", "modify", which, f, a, b] => let r := (pairLens which).modify (int a, int b) (unary f); some (ints [r.1, r.2])
  | ["lens", "compGet", which, a, b, c] => some (toString ((outerLens.comp (pairLens which)).get ((int a, int b), int c)))
  | ["lens", "compSet", which, v, a, b, c] =>
    let r := (outerLens.comp (pairLens which)).set ((int a, int b), int c) (int v)
    some (ints [r.1.1, r.1.2, r.2])
  | "lens" :: "atGet" :: i :: rest => some (showOpt (((L2.Lens.at (nat i)).get ((takeList rest).1.map int)).map toString))
  | "lens" :: "atSet" :: i :: v :: rest => some (ints ((L2.Lens.at (nat i)).set ((takeList rest).1.map int) (some (int v))))
  | "matcher" :: "match" :: rest =>
    let (cases, r) := takePairs rest
    let dflt := match r with | "none" :: _ => none | d :: _ => some (unary d) | [] => none
    some (showOpt ((L2.matchRun (cases.map (fun c => (pat c.1, unary c.2))) dflt (int (r.getD 1 "0"))).map toString))
  | "transformer" :: "run" :: rest =>
    let (steps, r) := takeList rest
    some (ints (L2.tRun (steps.map tstep) ((takeList r).1.map int)))
  | "transformer" :: "tapped" :: rest =>
    let (steps, r) := takeList rest
    let xs := (takeList r).1.map int
    some s!"{ints (L2.tRun (steps.map tstep) xs)} {showList ((L2.tSeen (steps.map tstep) xs).map ints)}"
  | "validator" :: "validate" :: rest =>
    let (pairs, r) := takePairs rest
    some (showChecked (L2.validate ((rules pairs).map L2.ofRule) (int (r.headD "0"))))
  | "validator" :: "all" :: rest =>
    let (pairs, r) := takePairs rest
    some (showChecked (L2.validateAll (rules pairs) (int (r.headD "0"))))
  | ["validator", "or", p1, m1, p2, m2, x] =>
    some (showChecked (L2.vOr (L2.ofRule ⟨test p1, fun _ => m1⟩) (L2.ofRule ⟨test p2, fun _ => m2⟩) (int x)))
  | ["validator", "map", p, m, f, x] => some (showChecked (L2.vMap (L2.ofRule ⟨test p, fun _ => m⟩) (unary f) (int x)))
  | "batch" :: "chunk" :: n :: rest => some (showList ((L2.chunk (nat n) ((takeList rest).1.map int)).map ints))
  | "batch" :: "run" :: n :: bad :: rest =>
    let r := L2.batchRun (chunkWork (int bad)) (L2.chunk (nat n) ((takeList rest).1.map int))
    some s!"{r.1.length} {showRes (r.2.map ints)}"
  | _ => none

def run (line : String) : String :=
  let words := (line.splitOn " ").filter (· ≠ "")
  match ((run0 words).orElse (fun _ => run1 words)).orElse (fun _ => run2 words) with
  | some s => s
  | none => "no such case"

end PureDiff

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (PureDiff.run (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
