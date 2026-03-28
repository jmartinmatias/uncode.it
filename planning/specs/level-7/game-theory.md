---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: multi-agent system with strategic interaction
---

# Game Theory — L7 Planning Primitive

## Primitive
The framework for planning in environments with other rational actors whose decisions affect your outcomes; Nash equilibria, strategic interaction, and adversarial planning.

## Role
Game theory is the planning framework for competitive and collaborative multi-party environments. Most planning treats the environment as passive — the plan is made, execution occurs, the outcome depends only on your actions. In competitive markets, negotiations, bidding processes, and adversarial contexts, the environment responds to your plan. Your competitor adjusts; your counterparty in a negotiation adapts; the market prices in your strategy. Game theory provides the framework for planning in these interactive environments.

## Properties
- **Strategic interdependence** — each player's best action depends on what the other players do
- **Nash equilibrium** — a stable state where no player can improve their outcome by unilaterally changing their strategy
- **Dominant strategies** — actions that are optimal regardless of what others do; the safest strategic foundation
- **Cooperative vs. non-cooperative** — whether binding agreements are possible; changes the available equilibria
- **Information asymmetry** — games differ in whether players have the same information; information advantages create planning leverage

## Behavior
```
Given: a planning problem with other rational actors whose decisions affect outcomes
Apply: game-theoretic analysis — model players, strategies, and payoffs; identify Nash equilibria and dominant strategies
Yield: a strategy that is robust to the rational responses of other players
```

## Interactions
- **decision-theory** — game theory extends decision theory to multi-agent settings
- **scenario-planning** — scenarios in competitive environments are combinations of your strategy and competitor strategies
- **assumption** — game theory requires assumptions about other players' rationality, information, and objectives
- **uncertainty** — information uncertainty about other players' intentions is a core game-theoretic challenge
- **risk** — competitor responses are a risk; game theory helps predict and plan for them

## Failure Modes
- **Assuming passive environments** — planning in a competitive environment without accounting for competitor responses
- **Rationality assumption failure** — game theory assumes rational players; humans are often irrational, especially under stress
- **Game definition error** — modeling the wrong game; defining the wrong players, strategies, or payoffs
- **Equilibrium fixation** — planning to the Nash equilibrium when the opponent is not rational; optimal against a rational opponent may be suboptimal against an actual one
- **Zero-sum framing** — treating cooperative games as zero-sum; misses value-creating collaborative opportunities

## Composes Into
- **scenario-planning** — competitive scenarios incorporate game-theoretic opponent modeling
- **strategic-plan** — competitive strategy is inherently game-theoretic
- **negotiation-planning** — negotiation is a cooperative game with specific payoff structures
- **decision-theory** — game theory is decision theory with multiple decision-makers

## uncode.it Analog
**multi-agent system with strategic interaction** — Game theory is the framework for multi-agent systems where agents have strategic interactions: each agent's optimal action depends on the actions of other agents. Just as distributed systems with multiple competing processes require protocols that remain correct under adversarial or uncoordinated conditions (Byzantine fault tolerance, consensus protocols), plans in competitive environments require strategies that remain effective under rational opponent responses.
