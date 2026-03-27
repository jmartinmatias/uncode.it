---
reviewed: 2026-03-27
---

# Agent — Reasoning Pattern

## Pattern
Deploy an autonomous reasoning process that plans its own approach, selects and uses tools, corrects its own mistakes, and learns from past interactions to accomplish a goal.

## Structure
```
Given: [a goal stated in natural terms, plus a set of available reasoning tools]
Apply: [plan an approach, execute steps using tools, self-correct on failure, remember across interactions]
Yield: [a goal accomplished through autonomous multi-step reasoning]
```

## When to Use
- When the path to the answer isn't known in advance and must be discovered through exploration
- When you need reasoning that can recover from dead ends without external guidance
- When the problem requires selecting from multiple tools and combining their outputs
- When context from previous reasoning sessions should inform current thinking

## How It Works
1. Receive the goal and assess what tools and knowledge are available
2. Form an initial plan — break the goal into steps, estimate which tools each step needs
3. Execute the first step, observe the result, and update the plan based on what you learn
4. If a step fails, re-plan — try a different tool, different approach, or reframe the subgoal
5. Maintain memory across interactions so that future reasoning benefits from past experience

## Example
A researcher is asked: "What's causing our customer churn increase?" The agent plans: Step 1, query the analytics database for churn metrics (tool: data query). The query returns an error — wrong table name. The agent self-corrects: checks the schema, finds the right table, re-queries. Step 2, segment by customer type (tool: statistical analysis). Step 3, cross-reference with recent product changes (tool: changelog search). Step 4, synthesize findings. Months later, asked a similar question, the agent remembers the correct table schema and the useful segmentation approach — it starts further ahead.

## Failure Modes
- Overconfidence in plans — committing to a flawed approach instead of adapting when evidence contradicts it
- Tool fixation — using a familiar tool when a different one would be more appropriate
- Infinite loops — repeatedly trying the same failed approach with minor variations
- Runaway costs — pursuing a goal far beyond the point where the effort exceeds the value

## Composes With
- **cli-tool**: Use structured commands as the agent's tool inventory
- **web-service**: Operate as a persistent agent within a larger reasoning service
- **task-engine**: Formalize the agent's plans as executable workflows

## Antidote
**cli-tool** — When autonomous reasoning becomes unpredictable or wasteful, constrain it to explicit, named operations with defined inputs and outputs.
