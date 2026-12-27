import Std.Data.HashMap
import Uncode.Level3
import Verify.Read

/-!
# Judging a log: the decision, and what is proved of it

The gate's theorems (`proofs/lean/Uncode/Level3.lean`) are about `stepHeld`: one request, one event,
taken or refused, after the approvals whose end has passed were taken out. This file runs that definition over a real log, and the theorems in
`Verify/Proved.lean` are about `judge`, the function that runs, not about a model of it.

They speak in the words defined here, and no theorem says that these mean what the spec means. Get one
wrong and the proofs still build; only the comparison with the other checkers can tell:

- what a rule of the file means (`Clause.of`, `Clause.rule`) and whose key a name has (`Clause.keyOf`);
- what a record is and means (`fields`, `valid`, `timeOf`, `reading`, `fits`, `endFits`);
- which words must be signed or stamped (`askVouched`, `vouched`, `stampFits`), and `sealOf` and `signed`
  (`Verify/Read.lean`).

Outside the theorems altogether: the carry record (`carry`); the head and the limits on numbers and depth
(`Main.lean`); and the words of a refusal (`askFault`, `fault`). A mistake in those words lets through
nothing that `stepHeld`, a signature or a stamp refuses. Three refusals rest on the words alone: a rule
that asks for more people than it lists, a table of rules that names two logs, and a check whose `passed`
is not true or false. Lean's compiler is trusted.
-/

namespace Uncode.Verify
open Uncode.L1 (Link chainValid)
open Uncode.L2 (Good)
open Uncode.L3 (Status Req Ev Rule Dated Held stepHeld)

/-! ## The rules -/

/-- One rule of the rules file. -/
structure Clause where
  sound : Bool                    -- well formed
  approval : Bool
  needs : Nat
  approvers : List String
  check : Bool
  checkers : List String
  keys : List (String × String)
  askers : List (String × String)
  stamped : Bool
  log : Option String             -- the name of the one log it is for
  stamp : String

abbrev Law := List (String × Clause)

/-- The rule as the proofs have it: an empty list lets anyone but the asker decide. -/
def Clause.rule (c : Clause) : Rule String :=
  ⟨c.approval, c.needs, fun a => c.approvers.isEmpty || c.approvers.contains a, c.check, fun a => c.checkers.isEmpty || c.checkers.contains a⟩

/-- Who stands behind a name: the key the rule lists for it, the asker's under `askers`; without one, the name. -/
def Clause.keyOf (c : Clause) (asker a : String) : String ⊕ String :=
  match (if a = asker then c.askers else c.keys).lookup a with
  | some key => .inl key
  | none => .inr a

private def names : List String := ["approval", "approvers", "needs", "keys", "check", "checkers", "askers", "stamped", "log"]

/-- A rule as it stands in the file (`specs/level-3/gate/SPEC.md`). One that says something the gate cannot mean is not sound. -/
def Clause.of (rule : Json) : Clause :=
  let given := fun (name : String) => match rule.get? name with | some .null | none => none | some v => some v
  let texts : String → Option (List String) := fun name => match given name with | some (.arr xs) => xs.mapM Json.text? | some _ => none | none => some []
  let table : String → Option (List (String × String)) := fun name => match given name with
    | some (.obj fs) => fs.mapM fun f => (Json.text? f.2).map (f.1, ·)
    | some _ => none
    | none => some []
  let flag := fun name => match rule.get? name with | some (.bool b) => some b | some _ => none | none => some false
  let log := match given "log" with | some (.str s) => if s.isEmpty || s.contains '\uFFFD' then none else some s | _ => none
  let many := match given "needs" with | some (.whole n _) => n | _ => 1
  let silent := fun name others => (rule.get? name).isNone && others.any fun other => (given other).isSome
  let odd := fun (name : String) => !names.contains name && names.contains (name.map fun c => if c = '\u212A' then 'k' else c.toLower)
  let isRule := match rule with | .obj fs => !fs.any fun f => odd f.1 | _ => false
  let sound := isRule && (texts "approvers").isSome && (texts "checkers").isSome && (table "keys").isSome && (table "askers").isSome
    && (flag "approval").isSome && (flag "check").isSome && (flag "stamped").isSome && many ≤ 2 ^ 53 - 1
    && !silent "approval" ["approvers", "needs"] && !silent "check" ["checkers"]
    && ((given "log").isNone || (log.isSome && flag "stamped" == some true))
  let needs := if many > 1 then many.toNat else 1
  let yes := fun name => flag name == some true
  let list := fun name => match given name with | some (.arr xs) => Json.arr xs | _ => .arr []
  let pairs := fun name => match given name with | some (.obj fs) => Json.obj fs | _ => .obj []
  let parts := [("approval", .bool (yes "approval")), ("approvers", list "approvers"), ("askers", pairs "askers"), ("check", .bool (yes "check")),
    ("checkers", list "checkers"), ("keys", pairs "keys"), ("needs", .whole needs true), ("stamped", .bool (yes "stamped"))]
    ++ (log.map fun name => ("log", Json.str name)).toList
  { sound, approval := yes "approval", needs, approvers := (texts "approvers").getD [], check := yes "check", checkers := (texts "checkers").getD [],
    keys := (table "keys").getD [], askers := (table "askers").getD [], stamped := yes "stamped", log,
    stamp := hashOf (.arr [.str "uncode-gate", .str "rule", Json.of parts]) }

def lawOf : Json → Law
  | .obj fs => fs.map fun (name, rule) => (name, Clause.of rule)
  | _ => []

/-! ## A record, read -/

structure Rec where
  who : String
  what : String
  rule : String
  when : String
  detail : Json

/-- A time in the one shape a record has, 2026-11-22T10:00:00Z, as the number its digits make: later is larger. -/
def timeOf (t : String) : Option Nat :=
  let shape := "0000-00-00T00:00:00Z".toList
  if t.length = 20 ∧ (t.toList.zip shape).all fun (c, s) => if s = '0' then c.isDigit else c = s
  then some (t.toList.foldl (fun n c => if c.isDigit then n * 10 + (c.toNat - 48) else n) 0) else none

/-- The five fields of a record, and no others. An object's names are in order. -/
def fields : Json → Option Rec
  | .obj [("detail", detail), ("rule", .str rule), ("what", .str what), ("when", .str when_), ("who", .str who)] =>
    if rule.isEmpty || what.isEmpty || who.isEmpty || (timeOf when_).isNone then none else some ⟨who, what, rule, when_, detail⟩
  | _ => none

/-- No text in the value is half a character. -/
partial def valid : Json → Bool
  | .half _ => false
  | .arr xs => xs.all valid
  | .obj fs => fs.all fun f => valid f.2
  | _ => true

def isRecord (e : Json) : Bool := (fields e).isSome && valid e
def time (e : Json) : Nat := ((fields e).bind fun r => timeOf r.when).getD 0

def part (r : Rec) (name : String) : Json := (r.detail.get? name).getD .null

/-- What a record of the gate says: someone asks under a rule, or an event names a request by its id. The event comes
with the time of its record and, for an approval, with the end it was given, if it was given one. -/
inductive Said where
  | ask (r : Rec) (c : Clause)
  | on (r : Rec) (id : String) (x : Dated String)

/-- An approval has no end, or one that is a time. -/
def endFits (r : Rec) (e : Ev String) : Bool :=
  !(e matches .approve _) || match part r "until" with | .null => true | .str s => (timeOf s).isSome | _ => false

def reading (law : Law) (entry : Json) : Except String Said :=
  match fields entry with
  | none => .error "not a record"
  | some r =>
    let on := fun (e : Ev String) => match r.detail.get? "ref" with
      | some (.str id) => .ok (.on r id ⟨time entry, e, match e with | .approve _ => (part r "until").text?.bind timeOf | _ => none⟩)
      | _ => .error "no such request"
    match (r.detail.get? "kind").bind Json.text? with
    | some "request" => match law.lookup r.rule with
      | some c => .ok (.ask r c)
      | none => .error "unknown rule"
    | some "approval" => on (.approve r.who)
    | some "denial" => on (.deny r.who)
    | some "check" => on (.check r.who (match r.detail.get? "passed" with | some (.bool b) => b | _ => false))
    | some "start" => on (.start r.who)
    | some "done" => on (.done r.who)
    | some "failure" => on (.fail r.who)
    | _ => .error "not a gate record"

/-! ## Signatures -/

/-- Whether a request is signed as its rule asks: by its asker, for this place in the log (`before` is the stamp before it). -/
def askVouched (c : Clause) (before : String) (r : Rec) : Bool :=
  let stamp := match part r "stamp" with | .null => [] | s => [s]
  c.askers.isEmpty || (c.askers.lookup r.who).any fun key =>
    signed (.arr ([.str "uncode-gate", .str "request", .str before, .str r.who, .str r.what, .str r.rule, .str r.when, part r "data"] ++ stamp)) (r.detail.get? "sig") key

/-- Whether a request names its rule by its stamp, where the rule asks for that. A stamp that is there must fit in any case. -/
def stampFits (c : Clause) (r : Rec) : Bool :=
  match part r "stamp" with | .null => !c.stamped | s => s.text? == some c.stamp

/-- Whether a decision is signed as its rule asks: by who made it, for this request. Start and end are never signed. -/
def vouched (c : Clause) (r : Rec) (id : String) (e : Ev String) : Bool :=
  let by_ := fun (message : List Json) => c.keys.isEmpty || (c.keys.lookup r.who).any fun key => signed (.arr (.str "uncode-gate" :: message)) (r.detail.get? "sig") key
  match e with
  | .approve _ => by_ ([.str "approval", .str id, .str r.who, .str r.when] ++ match part r "until" with | .null => [] | s => [s])
  | .deny _ => by_ [.str "denial", .str id, .str r.who, .str r.when]
  | .check _ passed => by_ [.str "check", .str id, .str r.who, .str r.when, .bool passed, part r "evidence"]
  | _ => true

/-! ## The judge -/

/-- A request of the log: where it stands and the ends of its approvals, its rule, the record that asked for it, how
its last check went. -/
structure Row where
  held : Held String
  clause : Clause
  asked : Rec
  checked : Option Bool := none

abbrev Row.req (row : Row) : Req String := row.held.req

abbrev Rows := Std.HashMap String Row

/-- What is wrong with a request, in the words of the other checkers; "" when nothing is. -/
def askFault (law : Law) (c : Clause) (r : Rec) (vouched : Bool) : String :=
  if !c.sound then "rule is not well formed"
  else if c.approval && !c.approvers.isEmpty && c.needs > (c.approvers.eraseDups.filter (· ≠ r.who)).length then "rule asks for more approvers than it lists"
  else if c.log.isSome && law.any (fun other => other.2.log.isSome && other.2.log != c.log) then "rules name more than one log"
  else if !stampFits c r then if part r "stamp" matches .null then "no rule stamp" else "rule does not match its stamp"
  else if !c.askers.isEmpty && (c.askers.lookup r.who).isNone then "no key for asker"
  else if !vouched then "bad signature"
  else ""

def _root_.Uncode.L3.Ev.word : Ev String → String
  | .approve _ => "approve" | .deny _ => "deny" | .check .. => "check" | .start _ => "start" | .done _ => "done" | .fail _ => "fail"

/-- Whether a record names the event it holds, and the rule of the request it is about. -/
def fits (rule : String) (r : Rec) (e : Ev String) : Bool := r.what = e.word && r.rule = rule

/-- What is wrong with an event on a request, in the words of the other checkers and in their order; "" when nothing is. -/
def fault (row : Row) (r : Rec) (x : Dated String) (vouched : Bool) : String :=
  let q := row.held.at x.time
  let e := x.ev
  let c := row.clause
  let decision := fun (wanted : Bool) (none_ self : String) (may : Bool) (not_ noKey : String) =>
    if !wanted then none_
    else if q.status ≠ .waiting && !(e matches .deny _ && q.status = .allowed) then "already decided"
    else if r.who = q.who ∨ c.keyOf q.who r.who = c.keyOf q.who q.who then self
    else if !may then not_
    else if !endFits r e then "not a gate record"
    else if e matches .check .. && !(part r "passed" matches .bool _) then "not a gate record"
    else if !c.keys.isEmpty && (c.keys.lookup r.who).isNone then noKey
    else if !vouched then "bad signature"
    else ""
  let approving := decision q.needs "no approval needed" "self approval" (q.may r.who) "not an approver" "no key for approver"
  if !fits row.asked.rule r e then "not a gate record" else
  match e with
  | .approve a =>
    if approving ≠ "" then approving
    else if q.needsCheck && q.checkedBy.isNone then "not checked"
    else if a ∈ q.approvedBy then "already approved by this person"
    else if e.keyUsed (c.keyOf q.who) q then "already approved with this key"
    else ""
  | .deny _ => approving
  | .check .. => decision q.needsCheck "no check needed" "self check" (q.mayCheck r.who) "not a checker" "no key for checker"
  | .start a => if q.status ≠ .allowed then "not allowed" else if a ≠ q.who then "wrong actor" else ""
  | .done a => if q.status ≠ .allowed ∧ q.status ≠ .started then "not allowed" else if a ≠ q.who then "wrong actor" else ""
  | .fail a => if q.status ≠ .started then "not started" else if a ≠ q.who then "wrong actor" else ""

def _root_.Uncode.L3.Ev.checked : Ev String → Option Bool
  | .check _ passed => some passed
  | _ => none

/-- One record. An event passes only when the gate's own step takes it, whatever the words say. -/
def one (law : Law) (rows : Rows) (l : Link String Json) : Except String Rows :=
  match reading law l.entry with
  | .error why => .error why
  | .ok (.ask r c) =>
    let v := askVouched c l.prev r
    let why := askFault law c r v
    if c.sound = true ∧ v = true ∧ stampFits c r = true ∧ (rows[l.sealed]?).isNone = true ∧ why = "" then .ok (rows.insert l.sealed ⟨⟨c.rule.opens r.who, []⟩, c, r, none⟩)
    else .error (if why = "" then "two requests under one stamp" else why)
  | .ok (.on r id x) =>
    match rows[id]? with
    | none => .error "no such request"
    | some row =>
      let v := vouched row.clause r id x.ev
      let why := fault row r x v
      match stepHeld (row.clause.keyOf row.req.who) row.held x with
      | some held =>
        if v = true ∧ fits row.asked.rule r x.ev = true ∧ endFits r x.ev = true ∧ why = "" then
          .ok (rows.insert id { row with held, checked := x.ev.checked.or row.checked })
        else .error why
      | none => .error (if why = "" then "refused by the gate" else why)

/-- The records from place `i` on. A refusal says at which place. -/
def replay (law : Law) (rows : Rows) (i : Nat) : List (Link String Json) → Except (Nat × String) Rows
  | [] => .ok rows
  | l :: ls => match one law rows l with
    | .error why => .error (i, why)
    | .ok rows => replay law rows (i + 1) ls

/-- Every stamp, that every entry is a record, and that time does not go back. `log` is what was read, newest first. -/
def stamps (before : String) (log : List Json) (i : Nat) : List (Link String Json) → Except (Nat × String) (List Json)
  | [] => .ok log
  | l :: ls =>
    if l.prev = before ∧ l.sealed = sealOf l.prev l.entry then
      match Uncode.L2.add isRecord time log l.entry with
      | some log => stamps l.sealed log (i + 1) ls
      | none => .error (i, if isRecord l.entry then "time goes backwards" else "not a record")
    else .error (i, "broken link")

def genesis : String := String.ofList (List.replicate 64 '0')

structure File where
  name : String
  links : List (Link String Json)

/-- The records of a log in several files, as one history. The first record of each file after the first sums up the
files before it; it is not believed but worked out again (`carry`), so it is no part of the history. -/
def history : List File → List (Link String Json)
  | [] => []
  | f :: fs => f.links ++ fs.flatMap (·.links.drop 1)

private def statusName : Status → String
  | .waiting => "waiting" | .allowed => "allowed" | .denied => "denied" | .started => "started" | .done => "done" | .failed => "failed"

private def isOpen (s : Status) : Bool := s matches .waiting | .allowed | .started

/-- The time whose digits make this number: `timeOf (whenOf n) = some n` for every n that is a time. -/
private def whenOf (n : Nat) : String :=
  let digits := (toString n).toList
  let digits := List.replicate (14 - digits.length) '0' ++ digits
  let take := fun i k => String.ofList ((digits.drop i).take k)
  s!"{take 0 4}-{take 4 2}-{take 6 2}T{take 8 2}:{take 10 2}:{take 12 2}Z"

/-- The summary a file must start with (`specs/level-4/keeper/SPEC.md`, "The carry record"), from the file before it:
its number, its records, how many records stand before those, and the ids of the requests it knew, in their order. -/
def carry (rows : Rows) (number before : Nat) (old : List (Link String Json)) (ids : List String) : Option Json := do
  let first ← old.head?
  let last ← old.getLast?
  let when_ := (← fields last.entry).when
  let known := ids.filterMap fun id => (rows[id]?).map (id, ·)
  let asking := (known.filter fun x => isOpen x.2.req.status).map fun (id, row) =>
    let stamp := match part row.asked "stamp" with | .null => [] | s => [("stamp", s)]
    let given := row.req.approvedBy.reverse
    let ends := given.map fun a => (row.held.ends.lookup a).join
    let until_ := if ends.any (·.isSome) then [("until", Json.arr (ends.map fun e => e.elim .null (.str ∘ whenOf)))] else []
    Json.of ([("id", .str id), ("who", .str row.asked.who), ("what", .str row.asked.what), ("rule", .str row.asked.rule), ("when", .str row.asked.when),
      ("data", part row.asked "data"), ("status", .str (statusName row.req.status)), ("approvals", .arr (given.map .str)),
      ("checked", row.checked.elim .null .bool)] ++ stamp ++ until_)
  let ended := (known.filter fun x => !isOpen x.2.req.status).map fun (id, row) =>
    let r := row.asked
    let data := part r "data"
    let named := ["key", "machine"].filterMap fun name => match data.get? name with | some (.str s) => some (name, Json.str s) | _ => none
    let slip := match data with
      | .obj [("asked_at", at_), ("payload", payload), ("slip", .str slip)] =>
        if slip = hashOf (Json.of [("who", .str r.who), ("what", .str r.what), ("rule", .str r.rule), ("data", payload), ("asked_at", at_)]) then [("slip", Json.str slip)] else []
      | _ => []
    Json.of ([("id", .str id), ("who", .str r.who), ("rule", .str r.rule), ("how", .str (statusName row.req.status))] ++ named ++ slip)
  return Json.of [("who", .str "keeper"), ("what", .str "carry"), ("rule", .str "carry"), ("when", .str when_), ("detail", Json.of [("kind", .str "carry"),
    ("file", .whole number true), ("from", .str last.sealed), ("first", .str first.sealed), ("records", .whole (before + old.length) true), ("open", .arr asking), ("ended", .arr ended)])]

private def asks (links : List (Link String Json)) : List String :=
  (links.filter fun l => ((fields l.entry).bind fun r => (r.detail.get? "kind").bind Json.text?) == some "request").map (·.sealed)

/-- The files after the first: `rows` is what the files before gave, `old` the last of them, `ids` the requests it knew. -/
def goOn (law : Law) (rows : Rows) (number before : Nat) (old : List (Link String Json)) (ids : List String) : List File → Except (String × Nat × String) Rows
  | [] => .ok rows
  | f :: fs =>
    match stamps genesis [] 0 f.links with
    | .error (i, why) => .error (f.name, i, why)
    | .ok _ =>
      if (f.links.head?.map fun l => canon "" l.entry) ≠ (carry rows number before old ids).map (canon "") then
        .error (f.name, 0, "the carry record is not the one the file before it gives")
      else match replay law rows 1 (f.links.drop 1) with
        | .error (i, why) => .error (f.name, i, why)
        | .ok rows' =>
          goOn law rows' (number + 1) (before + old.length) f.links ((ids.filter fun id => (rows[id]?).any fun row => isOpen row.req.status) ++ asks f.links) fs

/-- A log, its oldest file first, judged by the rules: every request and where it stands, or the first fault and where it is. -/
def judge (law : Law) : List File → Except (String × Nat × String) Rows
  | [] => .ok {}
  | f :: fs =>
    match stamps genesis [] 0 f.links with
    | .error (i, why) => .error (f.name, i, why)
    | .ok _ => match replay law {} 0 f.links with
      | .error (i, why) => .error (f.name, i, why)
      | .ok rows => goOn law rows 1 0 f.links (asks f.links) fs

end Uncode.Verify
