# Reasoning Recipes

Real-world decisions solved by composing [uncode.it](https://github.com/jmartinmatias/uncode.it) thinking patterns.

Each recipe is a `pipe()` of reasoning primitives applied to a problem everyone faces.

## Recipes

| Recipe | Patterns Used | Time |
|--------|--------------|------|
| [Should I Quit My Job?](./should-i-quit-my-job.md) | `guard → split → map → reduce → circuit-breaker → flip → not` | 30 min |
| [Is This Startup Idea Good?](./is-this-startup-idea-good.md) | `identity → guard → clone → split → map → circuit-breaker → reduce → fallback` | 2 hours |

## How to Read These

1. Each step is a named reasoning primitive from L0-L3
2. Steps compose left-to-right like a pipeline
3. The output of each step feeds into the next
4. Failure at any step can short-circuit the whole chain

## Make Your Own

Pick your question. Then compose:

```
pipe(
  guard(preconditions),        // Am I ready to think about this?
  split(perspectives),          // What lenses should I use?
  map(score_each),             // How does each lens see it?
  reduce(synthesize),          // What's the combined signal?
  circuit_breaker(patterns),   // Have I been here before?
  flip(reverse_the_question),  // What does the opposite reveal?
)
```

The primitives are at [`implementations/reasoning/`](../../implementations/reasoning/).
