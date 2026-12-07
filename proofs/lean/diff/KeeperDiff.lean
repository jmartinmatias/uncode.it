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
requests 0, 1, ... up to the number of `a` records stands at the end.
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

def runRoll (limit : Nat) (words : List String) : String :=
  let (k, out) := words.foldl (fun (acc : RKeeper × List String) w =>
    let (k, out) := acc
    match rRecOf w with
    | none => (k, out ++ ["bad"])
    | some r =>
      let answer := match rAnswer (rRolled limit k).state r with
        | none => "ok"
        | some e => rNoName e
      let k' := rWrite limit k r
      (k', out ++ [answer ++ "/" ++ toString k'.older ++ "/" ++ toString k'.count])) (⟨0, 0, rEmpty⟩, [])
  let asked := (words.filter (fun w => w.toList.head? == some 'a')).length
  let ends := (List.range asked).map fun id =>
    match k.state id with
    | none => "none"
    | some q => rStatusName q.status
  " ".intercalate (out ++ ["|"] ++ ends)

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

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
