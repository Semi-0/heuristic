# Heuristic documentation maintenance

## DDB architecture

Derive the organization of work from the [open goal graph](docs/DDB-GOAL.md#how-the-goal-graph-organizes-work). Give planners and workers a way to extend it. Explain decisions about assignment, concurrency, strategies and recovery in terms of goal dependencies, choice domains, evidence and available resources. Keep goal identity independent of worker identity.

Use [distributed context in Lain](docs/DDB-GOAL.md#distributed-context-in-lain). Each subagent should operate on bindings local to its goal and be able to query its parent context. Preserve the provenance of answers so DDB can revisit the conclusions that used them.

For solver work, follow [the DDB research goal](docs/DDB-GOAL.md). Optimize the search in Lain first. Identify the hypothesis, its supporting assumptions, the check that can contradict it and the independent work that should survive. Reuse World, Situation, TTMS, DDB and continuation machinery. Keep host changes at effect and evidence boundaries. Keep the kernel unchanged.

When evaluating a planner change, record what the search actually tried, which evidence altered a decision, what it learned or reopened and what it retained. Include a negative control for unsupported claims. Report coordination, candidate export and the official grade separately. A benchmark success by itself does not establish a DDB improvement.

## Documentation

The current navigation starts at README.md. Keep docs/STATUS.md, docs/DESIGN.md, docs/PLAN.md and docs/ISSUES.md consistent with the work you perform.

- After changing architecture, environment/prompt construction, or capability boundaries, update DESIGN and link the actual source.
- After starting, completing, failing or cancelling an experiment, update its dated report and STATUS when handling that event. Mark a queued run with a timestamp/checkpoint; do not leave it described as active after observing termination.
- New direct Flash experiments inherit the worker sampling defaults (temperature 1.0, thinking on, 12,288 completion tokens per call). Record explicit sampling overrides for comparison arms.
- Record source/runtime pins, context and generation settings, controlled versus real-provider calls, acceptance criteria, outcomes and evidence locations. Distinguish measured results, code reading and inference.
- Update PLAN acceptance gates and ISSUES when evidence advances or limits a claim. A single successful trial is not a reliability estimate; source restoration is not suspended-state resumption; passing focused checks are not a full-suite result.
- Preserve dated failures and historical reports. Add a supersession pointer instead of rewriting history. Do not include large raw experiment artifacts or databases in documentation changes.
- Keep the README and docs index links valid. For documentation-only changes, check local links and diff whitespace; no JVM/provider run is needed.

This is an update-on-work convention, not an unattended monitoring service. User instructions and existing scope/authorization take precedence. Do not commit or push unless requested.
