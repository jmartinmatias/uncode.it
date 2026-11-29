import Uncode.Level5

/-!
Runs the cli-tool's Lean definition (`Uncode.L5.cRun`) on command lines read from standard input,
so that the command line parser in each language can be compared with the very definition its
theorems are about. Not a proof.

Run: `lake env lean --run diff/CliDiff.lean < cases.txt` (interpreted, no binary to build).

The command tree: `a`, `a b`, `a b c`, `d`. The options: `--v`/`-v` a flag and `--o`/`-o` with a
value, for every command; `--x`/`-x` a flag of `a`; `--y`/`-y` with a value, of `b`; `--r`/`-r`
with a value, of `d`, required; `--w`/`-w` with a value, of `b`, required (so `a b c` needs it too).
The handler fails when an argument is `boom`. A line is the tokens,
separated by spaces. Out: `help`, `usage`, or `<exit> <path> <options> <arguments>`, the options
with their last value, by name.
-/

open Uncode.L5

def cliCfg : CCfg :=
  ⟨[⟨"v", "v", true, none, false⟩, ⟨"o", "o", false, none, false⟩, ⟨"x", "x", true, some 0, false⟩,
    ⟨"y", "y", false, some 1, false⟩, ⟨"r", "r", false, some 3, true⟩, ⟨"w", "w", false, some 1, true⟩],
   [⟨"a", none⟩, ⟨"b", some 0⟩, ⟨"c", some 1⟩, ⟨"d", none⟩]⟩

def optName (o : Nat) : String := (cliCfg.opts.getD o ⟨"?", "", false, none, false⟩).long

def lastValues (given : List (Nat × String)) : List String :=
  ((List.range cliCfg.opts.length).filterMap fun o =>
    (given.filter (·.1 == o)).getLast?.map fun g => s!"{optName o}={g.2}")

def runLine (line : String) : String :=
  let argv := (line.splitOn " ").filter (· ≠ "")
  match cRun cliCfg argv with
  | .help => "help"
  | .usage => "usage"
  | .ran path given args =>
    let names := path.map fun k => (cliCfg.cmds.getD k ⟨"?", none⟩).name
    s!"{cExit (fun a => a.contains "boom") (.ran path given args)} {".".intercalate names} [{",".intercalate (lastValues given)}] [{",".intercalate args}]"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runLine (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
