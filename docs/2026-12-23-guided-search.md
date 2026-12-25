# Model-guided choices in composable search

The [observatory follow-up](2026-12-24-observatory.md) adds isolated network authorship. The guided-choice command below still exercises the scalar interface.

December 23, 20:39 UTC. Started an opt-in extension of the [composable search experiment](2026-12-23-composable-search.md). The control uses scripted completion replies, the existing host cursor and real Lain verification. No live model call is planned for this check.

Acceptance requires a wrong choice to trigger a supported retry, a verified sibling to survive, a checked joint answer and explicit non-success outcomes for malformed replies and bounded stops.

## Setup

Workspace base `667f4ea09474d384a29a336a73dcbc9f60866dcf`, compiler-2 `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16`. The [standalone launcher](../experiments/world-search/guided/run.sh) adds the existing Heuristic source directory to the experiment classpath. The search library, runtime and deployed harness are unchanged. The [guided source](../experiments/world-search/guided/README.md) and shared transport digest is `ab98ed48386b68c3e504e323917597717121a12c465c01eb9f344699dc25cf35`. Reproduce from the world-search directory.

```bash
LC_ALL=C bash -c 'sha256sum guided/*.clj guided/*.lain guided/run.sh ../../src/lain_harness/{completion,model_trace}.clj | sha256sum'
export WORLD_OFFLINE=1
./guided/run.sh demo
./guided/run.sh test
./run.sh test
```

The [host](../experiments/world-search/guided/guide.clj) supplies two messages. The system asks for one decimal choice ID. The user message contains problem and question lines, previously rejected values and a finite menu. The completion contract excludes tool calls and truncated text. The default control has eight calls and 200 transitions available. The [optional transport](../src/lain_harness/completion.clj) uses temperature 1.0, thinking on, xhigh reasoning effort, 12,288 completion tokens and a 120-second request timeout. No generation settings apply to the scripted control.

## Observations

In the [fleet problem](../experiments/world-search/guided/cycles.lain), proposals 4 and 2 started on separate branches. The tricycle check failed. The [Lain handler](../experiments/world-search/guided/choices.lain) explained that failure, returned to the contributing choice's parent and excluded 2 on retry. The third proposal, 3, satisfied that branch. The joined result had four bicycles and three tricycles after 26 transitions. The independent totals are seven vehicles and seventeen wheels.

The [focused tests](../experiments/world-search/guided/guide_test.clj) passed 3 tests and 49 assertions. They checked call limits and continuation from the paused cursor, three current observations at the joined answer, ID-to-scalar translation, repeated and malformed proposals, tool output rejection, transport failure, unrelated evidence, non-model waits and refusal to infer unsatisfiability from a depleted menu.

This establishes controlled proposal delivery and verified recovery. No provider request ran. Actual model accuracy, latency and benefit relative to deterministic ordering remain open. The next comparison would hold the problem, menu and verifier fixed and measure calls, rejected proposals, time to first verified answer and total cost.

December 23, 20:42 UTC. Completed the controlled run and separate regression suite. The original search suite passed 23 tests and 260 assertions with zero failures or errors. The full harness and compiler suites were outside this check.
