# Cli-Tool — Scenarios

Behavioral scenarios that any implementation of cli-tool must satisfy.

---

## S1: Valid command + args → correct output and exit code 0
Input/Given: A valid command with all required arguments supplied.
Expected: The tool produces correct output on stdout; exits with code 0.
Must NOT: Exit with a non-zero code on success; produce output on stderr for normal operation.

---

## S2: Unknown command → help text and exit code 1
Input/Given: A command name that is not registered with the tool.
Expected: Help text or usage information is printed; the tool exits with code 1.
Must NOT: Exit with code 0 for an unknown command; exit with no output; crash with an unhandled exception.

---

## S3: Missing required arg → error message identifying missing arg, exit code 1
Input/Given: A valid command invoked without a required argument.
Expected: An error message that names the missing argument is printed; the tool exits with code 1.
Must NOT: Silently use a default for a required arg; produce a generic error that does not name the missing arg.

---

## S4: --help flag → usage documentation, exit code 0
Input/Given: The --help flag passed to any command.
Expected: Usage documentation is printed to stdout; exit code is 0.
Must NOT: Exit with a non-zero code for --help; produce an error message in response to --help.

---

## S5: CLI output goes to stdout; errors go to stderr
Input/Given: Any invocation — success or failure.
Expected: Normal output is written to stdout; error messages are written to stderr.
Must NOT: Write error messages to stdout; write normal output to stderr.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level5.lean` (`cli_*`) on a model; implementations are tested against them.
- **After the end-of-options mark, everything is taken as it is.**
- **An instruction nobody understands stops the work; it is never guessed at.**
- **Follow the request as deep as it names things, then treat the rest as material.**
- **Say plainly which kind of failure it was:** a misunderstood request, or work that failed.
