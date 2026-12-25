# North Star

Status: set by Krish, 2026-11-24.
Owner: Krish Raja

Serves: the goal "Leaders name Mindmake first when asked who helps with AI", which is one of Krish's goals (they are kept in ai-harness `state/goals.yaml`). It checks the jokes in Krish's public writing before they go out, so that people understand them the way he means them. The goal comes from this line of his Ikigai, which is his written purpose, in his own words: "I see what is coming before it is obvious and make it legible to people while it still counts."

Job: make sure a joke in Krish's name is understood the way he means it, and test whether the project which remembers his taste can tell which jokes he likes.

Ambition: when an engine asks this repository why a line is funny, a person agrees with the answer more often than with a plain prompt's.

## The number

```yaml north-star-metric
metric: "Human-judged mechanism accuracy on the sealed family-grouped set: the engine minus the plain-prompt baseline"
unit: "percentage points"
direction: up
target: 10            # and the paired 95% interval excludes zero
deadline: 2027-02-22
ladder_shape: linear
source: "evals/: the human evaluation of the bounded live run, paired against the plain-prompt baseline"
status: active
ladder: pending-baseline
```

What it needs first: the bounded live run (`evals/protocols/live_run_plan.json`, approved spend) and the human evaluation it feeds. Until both run, the number cannot be measured, and the ladder waits on that baseline.

Only Krish changes this file.
