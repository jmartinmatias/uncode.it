---
reviewed: 2026-03-27
---

# CLI Tool — Reasoning Pattern

## Pattern
Provide a structured, command-driven interface to your reasoning — where specific thinking operations are invoked by name with explicit parameters, producing deterministic outputs.

## Structure
```
Given: [a named reasoning command with explicit arguments]
Apply: [parse the command, validate inputs, execute the specific thinking operation]
Yield: [a determinate result, or clear error with usage guidance]
```

## When to Use
- When you need disciplined, repeatable thinking that can be invoked precisely
- When reasoning should be decomposed into named operations with clear inputs and outputs
- When you want to build a toolkit of thinking moves that can be called explicitly
- When you need to teach others your reasoning process through an enumerable set of commands

## How It Works
1. Define the command vocabulary — what named thinking operations are available?
2. Parse the incoming request — which operation, with what arguments and options?
3. Validate — is this a known command? Are the arguments well-formed?
4. Execute the specific reasoning operation and return its output
5. On unknown commands, return helpful guidance rather than guessing

## Example
A decision-making framework operates as a CLI tool. "analyze --context 'hiring decision' --options 'candidate-A, candidate-B'" runs a structured comparison. "risks --scenario 'launch next week'" runs a risk assessment. "prioritize --items 'features.txt' --by impact" runs a prioritization. Each command is precise, documented, and produces consistent output. Running "--help" shows all available commands. Running an unknown command like "predict" returns: "Unknown command 'predict'. Did you mean 'forecast'? Run --help for available commands."

## Failure Modes
- Rigidity — refusing to handle anything that doesn't fit a predefined command exactly
- Command proliferation — so many commands that the toolkit becomes unusable
- Losing the forest — executing individual commands correctly but missing the larger purpose
- Flag overload — adding so many options that simple operations become complex

## Composes With
- **web-service**: Wrap the CLI tool's commands as service endpoints for persistent availability
- **task-engine**: Chain CLI commands into multi-step workflows
- **api-gateway**: Route ambiguous requests to the right CLI command

## Antidote
**agent** — When structured commands are too rigid for the problem, switch to an autonomous agent that can plan its own approach rather than requiring explicit instructions.
