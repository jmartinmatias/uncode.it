/-!
# Reading a log: JSON, the seal and the signature. Tested, not proved.

The proved part of this checker (`Verify/Judge.lean`) takes a log as values. This file makes those
values out of bytes, and computes the two functions the proofs take as given: the seal (SHA-256 over
the canonical encoding of `specs/level-0/hash/SPEC.md`) and the check of a signature (Ed25519,
RFC 8032). The examples at the end are the official ones; a build in which one fails stops.
-/

namespace Uncode.Verify

/-! ## Values -/

/-- A JSON value as the seal sees it. An object has its names in order, each once. -/
inductive Json where
  | null
  | bool (b : Bool)
  | whole (n : Int) (plain : Bool)  -- a number with no fraction; `plain` when written without a point or an exponent
  | real (bits : Nat)               -- any other number: the 64 bits of its double
  | str (s : String)
  | half (s : String)               -- text with half a surrogate pair in it, which is not valid Unicode; `s` has U+FFFD there
  | arr (xs : List Json)
  | obj (fields : List (String × Json))
  deriving Inhabited

def Json.get? (j : Json) (name : String) : Option Json :=
  match j with
  | .obj fs => (fs.find? (·.1 == name)).map (·.2)
  | _ => none

def Json.text? : Json → Option String
  | .str s => some s
  | _ => none

/-- An object out of its fields in any order. -/
def Json.of (fields : List (String × Json)) : Json := .obj (fields.mergeSort fun a b => decide (a.1 ≤ b.1))

/-- The double nearest to `digits * 10 ^ exp`, a tie going to the even one. -/
def nearest (minus : Bool) (digits : Nat) (exp : Int) : Json :=
  let sign := fun (n : Nat) => if minus then -(n : Int) else (n : Int)
  let places : Int := (toString digits).length + exp
  if digits = 0 ∨ places < -400 then .whole 0 false
  else if places > 400 then .real (2047 <<< 52)
  else
    let top := digits * 10 ^ exp.toNat
    let bottom := 10 ^ (-exp).toNat
    let part := fun (s : Int) => let d := bottom <<< s.toNat; let n := top <<< (-s).toNat; (n / d, n % d, d)
    let s0 := max ((top.log2 : Int) - bottom.log2 - 53) (-1074)
    let s := if (part s0).1 ≥ 2 ^ 53 then s0 + 1 else s0
    let (q, r, d) := part s
    let q := if 2 * r > d ∨ (2 * r = d ∧ q % 2 = 1) then q + 1 else q
    if s ≥ 0 then (if q <<< s.toNat ≥ 2 ^ 1024 then .real (2047 <<< 52) else .whole (sign (q <<< s.toNat)) false)
    else if q % 2 ^ (-s).toNat = 0 then .whole (sign (q >>> (-s).toNat)) false
    else .real ((if minus then 1 <<< 63 else 0) + ((s + 1074).toNat <<< 52) + q)

/-! ## From bytes to values -/

private def at! (b : ByteArray) (i : Nat) : UInt8 := if h : i < b.size then b[i] else 0

private partial def blank (b : ByteArray) (i : Nat) : Nat :=
  if at! b i == 32 || at! b i == 10 || at! b i == 13 || at! b i == 9 then blank b (i + 1) else i

private def hexDigit (c : UInt8) : Option Nat :=
  if 48 ≤ c && c ≤ 57 then some (c.toNat - 48) else if 97 ≤ c && c ≤ 102 then some (c.toNat - 87)
  else if 65 ≤ c && c ≤ 70 then some (c.toNat - 55) else none

private def hex4 (b : ByteArray) (i : Nat) : Except String Nat :=
  match hexDigit (at! b i), hexDigit (at! b (i + 1)), hexDigit (at! b (i + 2)), hexDigit (at! b (i + 3)) with
  | some w, some x, some y, some z => .ok (((w * 16 + x) * 16 + y) * 16 + z)
  | _, _, _, _ => .error "an escape that is not one"

private def piece (b : ByteArray) (i j : Nat) : Except String String :=
  match String.fromUTF8? (b.extract i j) with
  | some s => .ok s
  | none => .error "text that is not UTF-8"

/-- The text from `i` on, after its opening quote: the text, whether it is valid Unicode, and the place after it. -/
private partial def text (b : ByteArray) (i : Nat) : Except String (String × Bool × Nat) :=
  let rec go (from_ i : Nat) (out : String) (valid : Bool) : Except String (String × Bool × Nat) := do
    let c := at! b i
    if c == 34 then return (out ++ (← piece b from_ i), valid, i + 1)
    else if c < 32 then throw "a text without an end, or with a control character in it"
    else if c != 92 then go from_ (i + 1) out valid
    else
      let out := out ++ (← piece b from_ i)
      let add := fun (n : Nat) => go (i + 2) (i + 2) (out.push (Char.ofNat n)) valid
      match (at! b (i + 1)).toNat with
      | 34 => add 34 | 92 => add 92 | 47 => add 47 | 98 => add 8 | 102 => add 12 | 110 => add 10 | 114 => add 13 | 116 => add 9
      | 117 =>
        let n ← hex4 b (i + 2)
        if 0xD800 ≤ n ∧ n < 0xE000 then
          let low := if at! b (i + 6) == 92 && at! b (i + 7) == 117 then (hex4 b (i + 8)).toOption.getD 0 else 0
          if n < 0xDC00 ∧ 0xDC00 ≤ low ∧ low < 0xE000 then
            go (i + 12) (i + 12) (out.push (Char.ofNat (0x10000 + (n - 0xD800) * 1024 + (low - 0xDC00)))) valid
          else go (i + 6) (i + 6) (out.push (Char.ofNat 0xFFFD)) false
        else go (i + 6) (i + 6) (out.push (Char.ofNat n)) valid
      | _ => throw "an escape that is not one"
  go i i "" true

private partial def digits (b : ByteArray) (i : Nat) (n : Nat) : Nat × Nat :=
  let c := at! b i
  if 48 ≤ c && c ≤ 57 then digits b (i + 1) (n * 10 + (c.toNat - 48)) else (n, i)

/-- The place after the characters a number is made of. -/
private partial def numberEnd (b : ByteArray) (i : Nat) : Nat :=
  let c := at! b i
  if (48 ≤ c && c ≤ 57) || c == 43 || c == 45 || c == 46 || c == 69 || c == 101 then numberEnd b (i + 1) else i

private def number (b : ByteArray) (i : Nat) : Except String (Json × Nat) := do
  let bad := "not JSON"
  if numberEnd b i - i > 1000 then throw "a number of more than 1000 characters"  -- no keeper writes one, and working it out takes for ever
  let minus := at! b i == 45
  let i := if minus then i + 1 else i
  let (n, j) := digits b i 0
  if j = i ∨ (at! b i == 48 ∧ j > i + 1) then throw bad
  let (m, k) ← if at! b j == 46 then (let (m, k) := digits b (j + 1) n; if k = j + 1 then throw bad else pure (m, k)) else pure (n, j)
  let shift : Int := if k = j then 0 else (k : Int) - j - 1
  if at! b k == 101 || at! b k == 69 then
    let down := at! b (k + 1) == 45
    let from_ := if down || at! b (k + 1) == 43 then k + 2 else k + 1
    let (e, l) := digits b from_ 0
    if l = from_ then throw bad
    return (nearest minus m ((if down then -(e : Int) else e) - shift), l)
  return (if k = j then .whole (if minus then -(n : Int) else n) true else nearest minus m (-shift), k)

private partial def value (b : ByteArray) (i depth : Nat) : Except String (Json × Nat) := do
  if depth = 0 then throw "nested too deep"
  let i := blank b i
  let word := fun (w : String) (j : Json) => if b.extract i (i + w.length) == w.toUTF8 then .ok (j, i + w.length) else .error "not JSON"
  match (at! b i).toNat with
  | 34 => let (s, valid, j) ← text b (i + 1); return (if valid then .str s else .half s, j)
  | 123 =>
    let rec fields (i : Nat) (out : Array (String × Json)) : Except String (Json × Nat) := do
      let i := blank b i
      if at! b i != 34 then throw "not JSON"
      let (name, valid, j) ← text b (i + 1)
      if !valid then throw "a name that is not valid Unicode"
      let j := blank b j
      if at! b j != 58 then throw "not JSON"
      let (v, k) ← value b (j + 1) (depth - 1)
      let k := blank b k
      let out := out.push (name, v)
      if at! b k == 44 then fields (k + 1) out
      else if at! b k != 125 then throw "not JSON"
      else
        let sorted := out.toList.mergeSort fun a b => decide (a.1 ≤ b.1)
        if (sorted.zip (sorted.drop 1)).any fun (a, b) => a.1 == b.1 then throw "gives a name twice in one object, so two readers can read two"
        return (.obj sorted, k + 1)
    let j := blank b (i + 1)
    if at! b j == 125 then return (.obj [], j + 1) else fields j #[]
  | 91 =>
    let rec items (i : Nat) (out : Array Json) : Except String (Json × Nat) := do
      let (v, k) ← value b i (depth - 1)
      let k := blank b k
      if at! b k == 44 then items (k + 1) (out.push v)
      else if at! b k == 93 then return (.arr (out.push v).toList, k + 1)
      else throw "not JSON"
    let j := blank b (i + 1)
    if at! b j == 93 then return (.arr [], j + 1) else items j #[]
  | 116 => word "true" (.bool true)
  | 102 => word "false" (.bool false)
  | 110 => word "null" .null
  | _ => number b i

/-- The value a file holds. A name given twice in one object is refused: two readers could read two values. -/
def parse (b : ByteArray) : Except String Json := do
  let (v, i) ← value b 0 1000
  if blank b i = b.size then return v else throw "not JSON"

/-! ## The seal -/

private def hexOf (n width : Nat) : String :=
  let ds := Nat.toDigits 16 n
  String.ofList (List.replicate (width - ds.length) '0' ++ ds)

/-- The canonical encoding, written after `out`. -/
partial def canon (out : String) : Json → String
  | .null => out ++ "n"
  | .bool b => out ++ if b then "t" else "f"
  | .whole n _ => out ++ "di" ++ toString n
  | .real bits => out ++ "dx" ++ hexOf bits 16
  | .str s | .half s => out ++ "s" ++ toString s.utf8ByteSize ++ ":" ++ s
  | .arr xs => xs.foldl canon (out ++ "l" ++ toString xs.length ++ ":")
  | .obj fs => fs.foldl (fun out (name, v) => canon (canon out (.str name)) v) (out ++ "o" ++ toString fs.length ++ ":")

/-- What SHA-256 and SHA-512 differ in: the bytes of a word, the rounds, the turns of a word. The
constants are the first bits of the square and cube roots of the first primes, worked out here. -/
structure Sha2 where
  size : Nat
  big0 : UInt64 × UInt64 × UInt64
  big1 : UInt64 × UInt64 × UInt64
  small0 : UInt64 × UInt64 × UInt64
  small1 : UInt64 × UInt64 × UInt64
  first : Array UInt64
  round : Array UInt64

/-- The bits after the point of the `k`-th root of `p`, `bits` of them. -/
private def rootBits (k bits p : Nat) : UInt64 :=
  let n := p <<< (k * bits)
  let rec go : Nat → Nat → Nat
    | 0, r => r
    | i + 1, r => let more := r + 2 ^ i; go i (if more ^ k ≤ n then more else r)
  ((go (bits + 6) 0) % 2 ^ bits).toUInt64

private def primes (n : Nat) : List Nat :=
  ((List.range 410).filter fun p => p ≥ 2 && (List.range p).all fun d => d < 2 || p % d ≠ 0).take n

private def sha (size rounds : Nat) (big0 big1 small0 small1 : UInt64 × UInt64 × UInt64) : Sha2 :=
  ⟨size, big0, big1, small0, small1, ((primes 8).map (rootBits 2 (size * 8))).toArray, ((primes rounds).map (rootBits 3 (size * 8))).toArray⟩

def sha256 : Sha2 := sha 4 64 (2, 13, 22) (6, 11, 25) (7, 18, 3) (17, 19, 10)
def sha512 : Sha2 := sha 8 80 (28, 34, 39) (14, 18, 41) (1, 8, 7) (19, 61, 6)

@[inline] private def Sha2.mask (s : Sha2) : UInt64 := if s.size = 4 then 0xffffffff else 0xffffffffffffffff

@[inline] private def Sha2.turn (s : Sha2) (x n : UInt64) : UInt64 := ((x >>> n) ||| (x <<< (s.size.toUInt64 * 8 - n))) &&& s.mask

/-- The rounds from the `i`-th on: the next 16 words of the message, and the eight of the state. -/
private partial def Sha2.rounds (s : Sha2) (i : Nat) (w0 w1 w2 w3 w4 w5 w6 w7 w8 w9 w10 w11 w12 w13 w14 w15 a b c d e f g h : UInt64) : Array UInt64 :=
  if i = s.round.size then #[a, b, c, d, e, f, g, h]
  else
    let t1 := h + (s.turn e s.big1.1 ^^^ s.turn e s.big1.2.1 ^^^ s.turn e s.big1.2.2) + ((e &&& f) ^^^ ((e ^^^ s.mask) &&& g)) + s.round[i]! + w0
    let t2 := (s.turn a s.big0.1 ^^^ s.turn a s.big0.2.1 ^^^ s.turn a s.big0.2.2) + ((a &&& b) ^^^ (a &&& c) ^^^ (b &&& c))
    let s0 := s.turn w1 s.small0.1 ^^^ s.turn w1 s.small0.2.1 ^^^ (w1 >>> s.small0.2.2)
    let s1 := s.turn w14 s.small1.1 ^^^ s.turn w14 s.small1.2.1 ^^^ (w14 >>> s.small1.2.2)
    s.rounds (i + 1) w1 w2 w3 w4 w5 w6 w7 w8 w9 w10 w11 w12 w13 w14 w15 ((w0 + s0 + w9 + s1) &&& s.mask) ((t1 + t2) &&& s.mask) a b c ((d + t1) &&& s.mask) e f g

/-- The word that starts at byte `i`. -/
private def Sha2.word (s : Sha2) (m : ByteArray) (i : Nat) : UInt64 := s.size.fold (fun j _ w => (w <<< 8) ||| (m.get! (i + j)).toUInt64) 0

/-- The digest of a message. Every word is held in 64 bits; for SHA-256 the upper half is cleared after each sum. -/
def Sha2.digest (s : Sha2) (msg : ByteArray) : ByteArray := Id.run do
  let block := 16 * s.size
  let zeros := (2 * block - 1 - 2 * s.size - msg.size % block) % block
  let mut m := msg.push 0x80 ++ ⟨Array.replicate (zeros + 2 * s.size - 8) 0⟩
  for i in [0:8] do m := m.push ((msg.size * 8) >>> (56 - 8 * i)).toUInt8
  let mut state := s.first
  for n in [0:m.size / block] do
    let w := fun i => s.word m (n * block + i * s.size)
    let h := fun i => state[i]!
    let after := s.rounds 0 (w 0) (w 1) (w 2) (w 3) (w 4) (w 5) (w 6) (w 7) (w 8) (w 9) (w 10) (w 11) (w 12) (w 13) (w 14) (w 15) (h 0) (h 1) (h 2) (h 3) (h 4) (h 5) (h 6) (h 7)
    state := (state.zip after).map fun (x, y) => (x + y) &&& s.mask
  let mut out := ByteArray.empty
  for x in state do
    for j in [0:s.size] do out := out.push (x >>> (8 * (s.size - 1 - j)).toUInt64).toUInt8
  return out

def hexText (b : ByteArray) : String :=
  let digit := fun (n : UInt8) => Char.ofNat (if n < 10 then n.toNat + 48 else n.toNat + 87)
  b.foldl (fun out x => (out.push (digit (x >>> 4))).push (digit (x &&& 15))) ""

/-- The level 0 hash of a value. -/
def hashOf (j : Json) : String := hexText (sha256.digest (canon "" j).toUTF8)

/-- The stamp of a record: the hash of the stamp before it and the record. -/
def sealOf (before : String) (entry : Json) : String := hashOf (.arr [.str before, entry])

/-! ## The signature: Ed25519, RFC 8032 section 5.1 -/

private def p : Nat := 2 ^ 255 - 19
private def order : Nat := 2 ^ 252 + 27742317777372353535851937790883648493

private partial def power (b e : Nat) (out : Nat := 1) : Nat :=
  if e = 0 then out else power (b * b % p) (e / 2) (if e % 2 = 1 then out * b % p else out)

private def curve : Nat := (p - 121665) * power 121666 (p - 2) % p

private structure Point where
  (x y z t : Nat)

private def Point.add (a b : Point) : Point :=
  let k := (a.y + p - a.x) * (b.y + p - b.x) % p
  let l := (a.y + a.x) * (b.y + b.x) % p
  let m := 2 * a.t * b.t % p * curve % p
  let n := 2 * a.z * b.z % p
  let e := l + p - k; let f := n + p - m; let g := n + m; let h := l + k
  ⟨e * f % p, g * h % p, f * g % p, e * h % p⟩

private partial def Point.times (n : Nat) (a : Point) (out : Point := ⟨0, 1, 1, 0⟩) : Point :=
  if n = 0 then out else (a.add a).times (n / 2) (if n % 2 = 1 then out.add a else out)

private def Point.same (a b : Point) : Bool := a.x * b.z % p == b.x * a.z % p && a.y * b.z % p == b.y * a.z % p

private def little (b : ByteArray) : Nat := b.toList.reverse.foldl (fun n x => n * 256 + x.toNat) 0

private def Point.of (b : ByteArray) : Option Point :=
  let sign := little b >>> 255
  let y := little b % 2 ^ 255
  let x2 := (y * y + p - 1) * power (curve * y * y + 1) (p - 2) % p
  let x := power x2 ((p + 3) / 8)
  let x := if x * x % p == x2 then x else x * power 2 ((p - 1) / 4) % p
  if y ≥ p ∨ x * x % p ≠ x2 ∨ (x = 0 ∧ sign = 1) then none
  else let x := if x % 2 = sign then x else p - x; some ⟨x, y, 1, x * y % p⟩

private def base : Option Point := Point.of ⟨#[0x58] ++ Array.replicate 31 0x66⟩

/-- The keys of small order, under which one signature passes for many messages: y is one of these. -/
private def smallOrder : List Nat :=
  [0, 1, p - 1, 0x5fc536d880238b13933c6d305acdfd5f098eff289f4c345b027b2c28f95e826, 0x7a03ac9277fdc74ec6cc392cfa53202a0f67100d760b3cba4fd84d3d706a17c7]

def ed25519 (key msg sig : ByteArray) : Bool :=
  let s := little (sig.extract 32 64)
  match Point.of key, Point.of (sig.extract 0 32), base with
  | some a, some r, some b =>
    key.size == 32 && sig.size == 64 && s < order && !smallOrder.contains (little key % 2 ^ 255 % p)
      && (b.times s).same (r.add (a.times (little (sha512.digest (sig.extract 0 32 ++ key ++ msg)) % order)))
  | _, _, _ => false

private def unhex (s : String) : Option ByteArray :=
  let rec go : List Char → ByteArray → Option ByteArray
    | [], out => some out
    | a :: b :: rest, out =>
      let digit := fun (c : Char) => if c.isDigit then some (c.toNat - 48) else if 'a' ≤ c && c ≤ 'f' then some (c.toNat - 87) else none
      match digit a, digit b with
      | some x, some y => go rest (out.push (x * 16 + y).toUInt8)
      | _, _ => none
    | _, _ => none
  go s.toList .empty

/-- Whether `sig` is the signature of this value under this public key. Anything malformed is not. -/
def signed (value : Json) (sig : Option Json) (key : String) : Bool :=
  match (sig.bind Json.text?).bind unhex, unhex key with
  | some s, some k => s.size == 64 && k.size == 32 && ed25519 k (hashOf value).toUTF8 s
  | _, _ => false

/-! ## Official examples: FIPS 180-4 (NIST's examples and the empty message), RFC 8032 section 7.1 -/

private def ofHex (s : String) : ByteArray := (unhex s).getD .empty

#guard hexText (sha256.digest "".toUTF8) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
#guard hexText (sha256.digest "abc".toUTF8) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
#guard hexText (sha256.digest "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq".toUTF8)
  == "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
#guard hexText (sha512.digest "abc".toUTF8)
  == "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f"
#guard ed25519 (ofHex "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a") .empty
  (ofHex "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
#guard ed25519 (ofHex "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c") (ofHex "72")
  (ofHex "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")
#guard !ed25519 (ofHex "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c") (ofHex "73")
  (ofHex "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")

/-! A number half way between two doubles goes to the even one, as in the other checkers. -/

private def sealed (text : String) : String := (parse text.toUTF8).toOption.elim "" (canon "")

#guard sealed "[9007199254740993.0, 1.00000000000000011102230246251565404236316680908203125, 5e-324, -0.0]"
  == "l4:di9007199254740992di1dx0000000000000001di0"

end Uncode.Verify
