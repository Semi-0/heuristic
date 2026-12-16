# What Heuristic can learn from Autolith

Source review, December 16, 2026. These are proposed Heuristic experiments. No head-to-head performance comparison was run.

## Recover a policy without repeating its effects

Autolith has a small launcher that can load a recovery runtime independently of the normal application. In Heuristic, keep an admitted Lain policy version and its validated predecessor outside the worker world. Inject an invalid policy after one worker submits a result. Measure whether the lead can restore the last valid graph, identify the outstanding goal and finish with one submission per accepted version. Reverting code alone cannot undo a CLI write. [Recovery launcher](https://github.com/lambda-symbolics/autolith/blob/2dc772c718ebf11b55f9b02f2b522542d104cf14/recovery/launcher.lisp)

## Make compaction a concurrency test

Autolith's scripted provider can inject new work while a summary is being produced. Its tests check whether the correlated tool output and later user instruction survive restart. Heuristic already records tool and model activity. Give the planner a compacted view of its goal graph, deliver a worker receipt during compaction, then replay. Check that the successor runs once on the right artifact digest, and that the next model request sees the receipt. Run this offline before spending Flash time. [Unfinished-work tests](https://github.com/lambda-symbolics/autolith/blob/2dc772c718ebf11b55f9b02f2b522542d104cf14/tests/compaction/unfinished-work-tests.lisp)

## Give each role a reproducible view

Autolith tests projecting a provider-specific compacted item into a small portable handoff. For a Heuristic worker, project the goal, permitted tools, predecessor versions and unresolved checks from the journal. Keep the complete record available for replay. Compare this with the existing worker prompt using the same issue, model and budget. Measure input tokens, stale dependencies, held-out accuracy and time to verified delivery. [Conversation replay tests](https://github.com/lambda-symbolics/autolith/blob/2dc772c718ebf11b55f9b02f2b522542d104cf14/tests/conversation/replay-tests.lisp)
