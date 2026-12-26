import DriverLines
import Uncode.Level4

/-!
Runs the keeper's Lean definition of acting with tries (`Uncode.L4.kStepTry`) on cases read from
standard input, one per line, and prints what it does with each event, so that the keeper in
each language can be compared with the very definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/KeeperDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `start ; event event ...` where start is `allowed` or `waiting`, and an event is
- `t<limit>:<outs>`: act, with up to `limit` attempts; attempt i succeeds when the i-th character of
  outs is `+` and fails when it is `-` or missing;
- `x<limit>:<outs>`: the same act, but the process dies while the effect runs;
- `r+` / `r-`: a person resolves a request left started, as done or as failed.
Out, one line per case: for each event `<status>/<attempts made by it>`.

A line that starts with `roll` runs the keeper that goes on in a new file (`Uncode.L4.rWrite`,
the definition the `keeper_roll_*` theorems are about): `roll <limit> ; record record ...`, where
a record is `a<id>:<who>:<needs>` (a request is asked; needs is how many approvals its rule
wants), `p<id>:<who>` (approve), `n<id>:<who>` (deny), `s<id>:<who>` (start), `d<id>:<who>`
(done) or `f<id>:<who>` (fail). Out: for each record `<answer>/<older files>/<records in the
newest file>`, the answer being `ok` or the reason of the refusal; then `|` and where each of the
requests 0, 1, ... up to the number of `a` records stands at the end (`Uncode.L4.rSees`); then `|`
and what walking back through the carry records gathers of the finished requests
(`Uncode.L4.rFacts rKeyStep` over the files before the newest, which is the same list, by
`keeper_roll_walk_back_gathers_the_same_list`): `<id>:<file>` for each request that ended in one of
them, by id; then `|` and, for each asker 1, 2, 3 with a request done in those files, `<who>:<file of
the last one done>:<how many are done>`; then `|` and the ids of the finished requests the newest
carry record itself names (`Uncode.L4.rBegan`): those that ended in the file before it.
-/

open Uncode.L4

def kName : KState → String
  | .waiting => "waiting" | .allowed => "allowed" | .started => "started" | .done => "done" | .failed => "failed"

def outsOf (s : String) : Nat → Except Unit Unit :=
  fun i => if (s.toList[i - 1]?) == some '+' then .ok () else .error ()

def kEvent (w : String) : Option KTry :=
  match w.toList with
  | 'r' :: ['+'] => some (.resolve true)
  | 'r' :: ['-'] => some (.resolve false)
  | c :: rest =>
    match (String.ofList rest).splitOn ":" with
    | [lim, outs] => lim.toNat?.bind fun l =>
        if c == 't' then some (.act l (outsOf outs) false)
        else if c == 'x' then some (.act l (outsOf outs) true) else none
    | _ => none
  | _ => none

def rNoName : RNo → String
  | .known => "known" | .unknown => "unknown" | .notAllowed => "notAllowed" | .notStarted => "notStarted"
  | .wrongActor => "wrongActor" | .noApprovalNeeded => "noApprovalNeeded" | .alreadyDecided => "alreadyDecided"
  | .selfApproval => "selfApproval" | .twice => "twice"

def rStatusName : RStatus → String
  | .waiting => "waiting" | .allowed => "allowed" | .denied => "denied" | .started => "started"
  | .done => "done" | .failed => "failed"

def rRecOf (w : String) : Option RRec :=
  match w.toList with
  | c :: rest =>
    match ((String.ofList rest).splitOn ":").map String.toNat? with
    | [some id, some who, some needs] => if c == 'a' then some (.ask id who needs) else none
    | [some id, some a] =>
      if c == 'p' then some (.approve id a) else if c == 'n' then some (.deny id a)
      else if c == 's' then some (.start id a) else if c == 'd' then some (.done id a)
      else if c == 'f' then some (.fail id a) else none
    | _ => none
  | _ => none

/-- A state read from a table of its requests: `rLook (rRows n s)` is `s` as long as no request has an
id of `n` or more. A state is a function, and what a carry keeps asks the state before it twice, so
without the table each file would double the work of the interpreter. -/
def rLook (rows : Array (Option RReq)) (j : Nat) : Option RReq := (rows[j]?).join
def rRows (n : Nat) (s : RState) : Array (Option RReq) := ((List.range n).map s).toArray

def runRoll (limit : Nat) (words : List String) : String :=
  let asked := (words.filter (fun w => w.toList.head? == some 'a')).length
  let once := fun (k : RKeeper) => { k with state := rLook (rRows asked k.state), carries := k.carries.map fun c => (c.1, rLook (rRows asked c.2)) }
  let (k, out, files) := words.foldl (fun (acc : RKeeper × List String × List (List RRec)) w =>
    let (k, out, files) := acc
    match rRecOf w with
    | none => (k, out ++ ["bad"], files)
    | some r =>
      let refused := rTold limit k r
      let answer := match refused with
        | none => "ok"
        | some e => rNoName e
      let k' := once (rWrite limit k r)
      -- the records of each file, as the keeper wrote them: a record that is refused is in none
      let files' := if refused.isSome then files
        else if k'.carries.length > k.carries.length then files ++ [[r]]
        else files.dropLast ++ [files.getLast?.getD [] ++ [r]]
      (k', out ++ [answer ++ "/" ++ toString k'.carries.length ++ "/" ++ toString k'.count], files')) (⟨0, rEmpty, []⟩, [], [[]])
  -- where each request stands, as the keeper sees it: in its newest file, or walking back
  let ends := (List.range asked).map fun id =>
    match rSees k.state k.carries id with
    | none => "none"
    | some q => rStatusName q.status
  let before := files.dropLast
  let facts := rFacts rKeyStep [] 1 before
  let keys := (List.range asked).filterMap fun id =>
    (facts.find? (fun p => p.1 == id)).map fun p => toString id ++ ":" ++ toString p.2
  -- who asked a request: read from the records, because the state forgets it once the request is finished
  let asker := fun (id : Nat) => files.flatten.findSome? fun r =>
    match r with
    | .ask j who _ => if j == id then some who else none
    | _ => none
  let machines := [1, 2, 3].filterMap fun w =>
    let done := (List.range before.length).flatMap fun i =>
      (before[i]?.getD []).filterMap fun r =>
        match r with
        | .done id _ => if asker id == some w then some (i + 1) else none
        | _ => none
    if done.isEmpty then none
    else some (toString w ++ ":" ++ toString (done.getLast?.getD 0) ++ ":" ++ toString done.length)
  -- the finished requests the newest carry record itself names: those that ended in the file before it
  let named := ((List.range asked).filter (rOver (rBegan k))).map toString
  " ".intercalate (out ++ ["|"] ++ ends ++ ["|"] ++ keys ++ ["|"] ++ machines ++ ["|"] ++ named)

def runCase (line : String) : String :=
  if line.startsWith "roll " then
    match (String.ofList (line.toList.drop 5)).splitOn ";" with
    | [limit, recs] =>
      match ((limit.splitOn " ").filter (· ≠ "")).map String.toNat? with
      | [some l] => runRoll l ((recs.splitOn " ").filter (· ≠ ""))
      | _ => "bad case"
    | _ => "bad case"
  else
  match line.splitOn ";" with
  | [start, evs] =>
    let s0 : KState × Nat := (if (start.splitOn " ").contains "waiting" then .waiting else .allowed, 0)
    let words := (evs.splitOn " ").filter (· ≠ "")
    let (_, out) := words.foldl (fun (acc : (KState × Nat) × List String) w =>
      let (s, out) := acc
      match kEvent w with
      | none => (s, out ++ ["bad"])
      | some e => let s' := kStepTry s e; (s', out ++ [kName s'.1 ++ "/" ++ toString (s'.2 - s.2)])) (s0, [])
    " ".intercalate out
  | _ => "bad case"

def main : IO Unit := eachLine runCase
