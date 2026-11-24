import Uncode
import Lean

/-!
# Graph: what every declaration in the library uses

Run with `lake env lean Graph.lean` (scripts/build_lean_graph.py does). For every constant in the
`Uncode` namespace it prints one line: its name, its kind, and the `Uncode` constants its
statement and its proof or body mention. Lean is asked directly, so the links are exact: they
are what the checked terms contain, not what a text search guesses.
-/

open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let mut lines : Array String := #[]
  for (n, ci) in env.constants.toList do
    if (`Uncode).isPrefixOf n then
      let kind := match ci with
        | .thmInfo _ => "theorem"
        | .defnInfo _ => "def"
        | .inductInfo _ => "inductive"
        | .ctorInfo _ => "ctor"
        | .recInfo _ => "rec"
        | .opaqueInfo _ => "opaque"
        | .axiomInfo _ => "axiom"
        | .quotInfo _ => "quot"
      let used := ci.type.getUsedConstants ++ (match ci.value? (allowOpaque := true) with | some v => v.getUsedConstants | none => #[])
      let deps := (used.filter fun d => (`Uncode).isPrefixOf d && d != n).toList.eraseDups
      lines := lines.push s!"GRAPH|{n}|{kind}|{",".intercalate (deps.map toString)}"
  logInfo ("\n".intercalate lines.toList)
