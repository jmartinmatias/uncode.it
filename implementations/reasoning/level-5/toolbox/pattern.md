# toolbox

## Pattern
Keep the tools in a locked cabinet with one door, and a clerk at the door who writes everything down. Nobody uses a tool except through the clerk.

## Structure
- **A slip for every use.** To use a tool you hand the clerk a slip: which tool, on what. The slip has your own number on it.
- **One slip per number.** Hand in the same number again and the clerk shows you the slip already on file; nothing new is written.
- **The clerk checks the rule.** Some tools are free. Some need a signature from a named person. Without it the tool stays in the cabinet.
- **The tool is used once.** When it has been used, the clerk writes what came back. Ask again and you are shown that, not given the tool again.
- **The book tells the whole story:** who asked, who signed or refused, when it was used, what came back, and who cleared it up if something went wrong.

## When to Use
- Something acts for you (an agent, a script, a junior) and some of what it may do needs your say first.
- The work may be interrupted and picked up again, and nothing must happen twice.
- You want to be able to show afterwards exactly what was done and on whose word.

## Composition
The clerk and the book are the keeper (level 4); the rules about signatures are the gate (level 3). The toolbox adds the numbered slips, "use everything that is cleared, two at a time", and reading the whole story back.

## Failure Modes
- **A tool left outside the cabinet.** If the agent holds the tool itself, the clerk is decoration.
- **Numbers reused for different things.** The clerk refuses: one number, one use.
- **Interrupted in the middle.** The book says "started" and nothing more. Do not try again; go and look, then write down what you found.
- **Tools that return a great deal.** Everything that comes back is written in the book, and a thick book is slow to add to.

## Rules Proved (25 Nov 2026)
Proved in `proofs/lean/Uncode/Level5.lean` (`toolbox_*`) on small models; the implementation is tested against them.
- **The same number twice is one slip.**
- **A tool that is not cleared is never used,** however often it is asked for.
- **A use repeated is not a second use.**
- **A tool for one stage of the work is asked for only in that stage.** The slip may be written early, and signed early; the tool is handed over only in its stage, and until then the signed slip stays good.
- **A job nobody finished is done again only if doing it twice is harmless,** and only by whoever has the tool's word for that. Close the old slip before writing the new one, so only one is ever open.
- **Never more hands at work than you allowed.**

## Antidotes
If you need to stop a determined cheat, not a careless helper, a cabinet in the same room is not enough: run the tools where the agent cannot reach them at all, and let it only hand in slips.
