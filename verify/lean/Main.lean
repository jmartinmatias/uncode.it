import Verify.Proved

/-!
Check a gate log again, with the gate's Lean definition: `uncode-verify <log.json> <rules.json> [<stamps.txt>]`.
One line of JSON out, as from `verify/verify.py`, and the exit code: 0 for a log that checks out. See `verify/README.md`.
What is proved is in `Verify/Proved.lean`; here files are found, read and handed over, which is only tested.
-/

open Uncode.Verify
open Uncode.L1 (Link)

/-- Why a value cannot be kept in a log, in the keeper's words. -/
partial def unkept (room : Nat) (j : Json) : Option String :=
  let inside := fun (xs : List Json) => if room = 0 then some "data nested more than 100 levels deep cannot be kept in a log" else xs.findSome? (unkept (room - 1))
  match j with
  | .whole n _ => if n.natAbs ≥ 2 ^ 53 then some "a whole number beyond 9007199254740991 (2^53 - 1) cannot be kept in a log: write it as text" else none
  | .real bits => if (bits >>> 52) % 2048 = 2047 then some "a number that is NaN or infinite cannot be kept in a log" else none
  | .arr xs => inside xs
  | .obj fs => inside (fs.map (·.2))
  | _ => none

/-- One file of a log. `older` is the number and the last stamp of the file before it, by its carry record. -/
structure Stored where
  file : File
  older : Option (Nat × String) := none
  extra : Option String := none  -- the first words in it that no stamp covers
  second : Bool := false         -- its carry record is of the second form (7 to 25 Dec 2026)

def baseName (path : String) : String := (path.splitOn "/").getLast?.getD path

def linksOf (stored : Json) : Option (String × List Json) :=
  match ["log", "rolled", "goes_on"].filterMap fun name => (stored.get? name).map (name, ·) with
  | [(name, .arr xs)] => some (name, xs)
  | _ => none

/-- A link without its three parts gets a stamp that no record has. -/
def linkOf (j : Json) : Link String Json :=
  match j.get? "entry", (j.get? "prev").bind Json.text?, (j.get? "seal").bind Json.text? with
  | some entry, some prev, some stamp => ⟨entry, prev, stamp⟩
  | _, _, _ => ⟨.null, "", ""⟩

def carried (links : List (Link String Json)) : Option Json :=
  (links.head?.bind (·.entry.get? "detail")).filter fun d => (d.get? "kind").bind Json.text? == some "carry"

/-- Whether a carry record has the fields the keeper gives it. What they say is judged later, by working them out again. -/
def carryHolds (d : Json) : Bool :=
  let isId := fun (j : Option Json) => match j with | some (.str s) => s.length = 64 && s.all (fun c => c.isDigit || ('a' ≤ c && c ≤ 'f')) | _ => false
  let row := fun (j : Json) => match j with
    | .obj fs =>
      fs.all (fun f => (Json.text? f.2).isSome && ["id", "who", "rule", "how", "key", "machine", "slip"].contains f.1)
        && isId (j.get? "id") && ["who", "rule"].all (fun name => (j.get? name).any fun v => v.text? != some "")
        && ["done", "failed", "denied"].any (fun how => (j.get? "how").bind Json.text? == some how) && ((j.get? "slip").isNone || isId (j.get? "slip"))
    | _ => false
  isId (d.get? "from") && isId (d.get? "first") && ["finished", "slips", "keys", "machines"].all (fun name => (d.get? name).isNone)
    && (match d.get? "file", d.get? "records" with | some (.whole n true), some (.whole all true) => 1 ≤ n && n ≤ all | _, _ => false)
    && (match d.get? "open" with | some (.arr rows) => rows.all (· matches .obj _) | _ => false)
    && (match d.get? "ended" with | some (.arr rows) => rows.all row | _ => false)

def store (path : String) (stored : Json) : Except String Stored := do
  let some (name, items) := linksOf stored | throw s!"keeper: cannot read a log from {path}"
  let some head := stored.get? "head" | throw s!"keeper: cannot read a log from {path}"
  let limited := match stored.get? "limit" with | none | some .null => true | some (.whole n true) => n = 0 || (2 ≤ n && n < 2 ^ 53) | _ => false
  if !limited then throw s!"keeper: cannot read a log from {path}"
  for (item, i) in items.zipIdx do
    if let some why := unkept 110 item then throw s!"keeper: {path}: record {i}: {why}"
  let links := items.map linkOf
  if head.text? != some ((links.getLast?.map (·.sealed)).getD genesis) then throw s!"keeper: {path}: the log was cut or its head changed"
  let beside := fun (known : List String) (j : Json) => match j with | .obj fs => fs.any fun f => !known.contains f.1 | _ => false
  let extra := if beside ["log", "rolled", "goes_on", "head", "limit"] stored then some s!"{baseName path} holds a field beside the log that no stamp covers"
    else (items.findIdx? (beside ["entry", "prev", "seal"])).map fun i => s!"{baseName path}: record {i} holds a field that no stamp covers"
  match name, carried links with
  | "log", none => return { file := ⟨path, links⟩, extra }
  | "log", some _ | _, none => throw s!"keeper: {path} does not hold a log"
  | _, some d => match d.get? "file", (d.get? "from").bind Json.text? with
    | some (.whole (.ofNat (n + 1)) true), some from_ =>
      if name = "goes_on" ∧ !carryHolds d then throw s!"keeper: {path} does not hold a log"
      return { file := ⟨path, links⟩, older := some (n + 1, from_), extra, second := name = "rolled" }
    | _, _ => throw s!"keeper: {path} does not hold a log"

def read (path : String) : IO (Except String Json) := do
  try return parse (← IO.FS.readBinFile path)
  catch _ => return .error "it cannot be read"

def readStored (path : String) : IO (Except String Stored) := do
  match ← read path with
  | .ok j => return store path j
  | .error why => return .error (if why.startsWith "gives" then s!"{baseName path} {why} logs in it" else s!"keeper: cannot read a log from {path}")

/-- The files before one, oldest first, each ending at the stamp that the file after it names. -/
partial def older (real : String) (from_ : Stored) (after : List Stored) : IO (Except String (List Stored)) := do
  let some (n, stamp) := from_.older | return .ok after
  let path := s!"{real}.{n}"
  if !(← System.FilePath.pathExists path) then return .error s!"keeper: {path} is missing: the log goes on from it"
  match ← readStored path with
  | .error why => return .error why
  | .ok s =>
    if (s.file.links.getLast?.map (·.sealed)).getD genesis ≠ stamp then
      return .error s!"keeper: {path} does not end at the stamp the file after it names: it was changed, cut or replaced"
    if (s.older.map (·.1)).getD 0 + 1 ≠ n then return .error s!"keeper: {path} is not file {n} of the log"
    older real s (s :: after)

/-- The stamps of a file of stamps kept earlier (`verify/keep.py`), each with its line; what follows a space is for people. -/
def keptStamps (text : ByteArray) : Except String (List (Nat × String)) := do
  let isBlank := fun (c : UInt8) => c == 32 || c == 9 || c == 13
  let isHex := fun (c : UInt8) => (48 ≤ c && c ≤ 57) || (97 ≤ c && c ≤ 102)
  let lines := (text.toList.splitOn 10).zipIdx 1
  let stamps ← (lines.filter fun (line, _) => !line.all isBlank).mapM fun (line, n) =>
    if (line.take 64).length = 64 && (line.take 64).all isHex && (line.drop 64).head?.all isBlank
    then pure (n, String.ofList ((line.take 64).map fun c => Char.ofNat c.toNat)) else throw s!"line {n} of the kept stamps does not start with a stamp"
  if stamps.isEmpty then throw "the file of kept stamps holds none"
  return stamps

/-- Where the last of the kept stamps is in the log, or which of them is not there. -/
def lastKept (files : List File) (stamps : List (Nat × String)) : Except String Nat :=
  let links := files.flatMap (·.links)
  let places : Std.HashMap String Nat := links.zipIdx.foldl (fun m (l, i) => m.insert l.sealed (i + 1)) (.ofList [(genesis, 0)])
  stamps.foldlM (init := 0) fun last (line, stamp) => match places[stamp]? with
    | some place => .ok (max last place)
    | none => .error s!"the log does not hold the stamp {stamp.take 16} kept earlier (line {line}): it was cut or written anew since"

/-- What the checker says. -/
structure Verdict where
  place : Option Nat := none
  files : Option Int := none
  head : String := ""
  kept : Option Nat := none
  ok : Bool := false
  reason : String := ""
  records : Int := 0

/-- The file behind a link, as the keepers find it: the older files of a log stand beside that one. -/
def real (path : String) : IO String := do
  try if (← System.FilePath.symlinkMetadata path).type == .symlink then return (← IO.FS.realPath path).toString else return path
  catch _ => return path

def check (given rulesPath : String) (keptPath : Option String) : IO Verdict := do
  let law ← match ← read rulesPath with
    | .ok j => pure (lawOf j)
    | .error why => return { reason := if why.startsWith "gives" then s!"could not check: {baseName rulesPath} {why} rules in it" else s!"could not check: the rules: {why}" }
  let logPath ← real given
  let raw ← match ← read logPath with
    | .ok j => pure j
    | .error why => return { reason := if why.startsWith "gives" then s!"{baseName logPath} {why} logs in it" else s!"could not check: the log: {why}" }
  let links := ((linksOf raw).map (·.2)).getD []
  let count := fun (carry : Json) (name : String) => match carry.get? name with | some (.whole n true) => some n | _ => none
  let carry := if (raw.get? "log").isSome then none else carried (links.map linkOf)
  let said : Verdict := {
    records := links.length + ((carry.bind (count · "records")).getD 0)
    files := carry.map fun d => ((count d "file").map (· + 1)).getD 0
    head := ((raw.get? "head").bind Json.text?).getD "" }
  let newest : Stored ← match store logPath raw with
    | .ok s => pure s
    | .error why => return { said with reason := why, place := some 0 }
  let all : List Stored ← match ← older logPath newest [newest] with
    | .ok all => pure all
    | .error why => return { said with reason := why, place := some 0 }
  if let some s := all.find? (·.second) then
    return { said with reason := s!"not checked: this checker does not read the carry record of {baseName s.file.name}, of a form that keepers wrote from 7 to 25 Dec 2026", place := some 0 }
  let files := all.map (·.file)
  match judge law files with
  | .error (name, i, why) => return { said with place := some i, reason := if files.length = 1 then why else s!"{why} (in {name})" }
  | .ok _ =>
    let kept ← match keptPath with
      | none => pure none
      | some path =>
        let text ← try IO.FS.readBinFile path catch _ => return { said with reason := s!"could not check: cannot read {path}" }
        match keptStamps text with
        | .error why => return { said with reason := s!"could not check: {why}" }
        | .ok stamps => match lastKept files stamps with
          | .ok place => pure (some place)
          | .error why => return { said with reason := why, kept := some 0 }
    match (newest :: all.dropLast).findSome? (·.extra) with
    | some why => return { said with reason := why, kept }
    | none => return { said with ok := true, kept }

def quoted (s : String) : String :=
  s.foldl (fun out c => if c = '"' ∨ c = '\\' then (out.push '\\').push c else if c.toNat < 32 then out ++ "\\u00" ++ hexText ⟨#[c.toNat.toUInt8]⟩ else out.push c) "\"" ++ "\""

def Verdict.line (v : Verdict) : String :=
  let number := fun (name : String) (n : Option Int) => (n.map fun n => s!"\"{name}\": {n}").toList
  "{" ++ ", ".intercalate (number "at" (v.place.map (↑·)) ++ ["\"checker\": \"lean\""] ++ number "files" v.files ++ [s!"\"head\": {quoted v.head}"] ++ number "kept" (v.kept.map (↑·))
    ++ [s!"\"ok\": {v.ok}", s!"\"reason\": {quoted v.reason}", s!"\"records\": {v.records}"]) ++ "}"

def main (args : List String) : IO UInt32 := do
  let (log, rules, kept) ← match args with
    | [log, rules] => pure (log, rules, none)
    | [log, rules, kept] => pure (log, rules, some kept)
    | _ => IO.println "usage: uncode-verify <log.json> <rules.json> [<stamps.txt>]"; return 2
  let v ← check log rules kept
  IO.println v.line
  return if v.ok then 0 else 1
