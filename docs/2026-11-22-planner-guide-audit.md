# Can a Flash planner identify one omission in How to Think in Lain?

The task asks the planner to find one teachable omission, choose two assignments, consider the closest contrary passage and propose an executable example with a predicted observation. The supervisor checks the report against the source and tries the proposed example. No preselected topic or target answer is supplied.

The [Lain audit](../experiments/guide-audit/audit.lain) connects the two assignments from the existing planner to independent research branches. Each branch chooses up to eight excerpts of 110 lines from a [frozen source inventory](../experiments/guide-audit/corpus.py). Each receives its selected excerpts and the complete numbered upstream guide. The final planner call receives the two assignments, reports and full guide. Each inference has an explicit request and its own model worker. This exercises bounded delegation with explicit handoffs. It does not exercise automatic compaction or measure what the model knows without the sources.

The corpus contains 404 kernel or upstream example files, 125 Heuristic files and 37 geometry files in addition to the 1,430-line guide. Geometry means the standalone Lain geometry canvas constraint workbench. The workspace heads at collection were datalog-research 90f74fc, Heuristic 791a7ff and geometry a6ad19a. File hashes capture local content including uncommitted work. Model calls use local qwen3.8-flash-next with temperature zero, medium thinking, 2,048 thinking tokens and a 4,608 completion-token limit. The session uses runtime checkout 2773dff. The [driver](../experiments/guide-audit/run.clj) freezes model traffic and source admission receipts. Raw evidence is under /home/lain/reports/heuristic-guide-audit-20261122/.

## Research result

The first planner response contained two investigations in prose outside the Lain string literals. Admission rejected it after accepting a prefix. Neither worker ran. The retry kept the corpus and research question and changed the dispatch contract to a two-line example with the actual instructions inside each string. Its two assignment forms were admitted. Both research branches returned reports and the planner synthesized them. All six retry calls returned HTTP 200 and stopped normally. The largest request used 31,798 input tokens. The retry used explicit context per call, including the whole guide in each research and synthesis request.

Flash assigned the geometry worker to compare conflicting and redundant declarations against kernel merge behavior. The second worker investigated how Heuristic observes required outputs and requests repairs. The first selected seven excerpts from four files, the second five from three files. The final planner chose a narrower finding: the guide warns that conflicting writes may yield a contradiction, but does not show a runnable comparison of a pending condition and a contradictory condition viewed through a downstream branch. Guide lines 905, 955, 1235 and 1397 already teach aspects of availability, conflicting writes and revision. The finding is a missing worked example. The source inventory and selected code do not establish how all Lain projects handle contradiction.

The Heuristic example is particularly relevant: [repair:attempt](../lib/output-repair.lain) checks two inspected output states after admission. The [inspection adapter](../src/lain_harness/premise_experiment.clj) maps a cell's absent or contradictory base to a diagnostic value. The geometry examples have equal-length sums in the redundant case (55 + 75 = 130) and violate the triangle inequality in the contradictory case (160 > 130). These are solver constraints. They do not establish that the geometry solver uses the kernel's default cell-merge path. The planner's claim that a programmer must read kernel source to distinguish the states is stronger than the evidence.

## Executable check

The [verifier](../experiments/guide-audit/verify.clj) admitted the planner's exact fenced example through a fresh public compiler session, inspected both strongest payloads, and repeated the observations with controlled writes. The example imports combinator.lain, declares flag, connects both booleans, defines answer as (if flag :yes :no), and reads answer.

| Inputs and timing | flag | answer |
| --- | --- | --- |
| No writes, fresh session | Nothing | Nothing |
| True alone | true | :yes |
| False alone | false | :no |
| Both writes in the original program | Contradiction | Nothing |
| After a true-only session produces :yes, extend with the false write | Contradiction | :yes |

Flash predicted that answer would itself be contradictory. That prediction failed. Reading only the downstream cell could hide both the conflict and the fact that a previously selected result is stale. These observations cover this boolean conditional and these publication patterns on the stated runtime. The sequential case adds a plain write in another extension; versioned retraction and recovery were outside this experiment.

Evidence under /home/lain/reports/heuristic-guide-audit-20261122/retry/ includes planner-report.md, the extracted example.lain, verify.clj, verification.edn and per-stage requests and usage. The parent directory preserves the first rejected dispatch and the corpus manifest. No edits to the upstream or workspace guides were made.

## Planner response to the compiler readings

A [fresh planner call](../experiments/guide-audit/readback.lain) received the original report and all six observations. It acknowledged the falsified prediction, correctly distinguished a contradictory flag from a pending downstream answer, and recommended inspecting the input. Its corrected-note.md overgeneralizes with “never” inspect the derived value. Inspecting both bindings revealed the retained :yes after a later conflict, which its note did not make explicit. Heuristic's repair example observes required outputs; it does not automatically inspect every upstream condition. The readback finished with HTTP 200, 1,120 input tokens and 627 completion tokens. In total there were eight real calls across the first dispatch, six-call retry and readback, plus the independent compiler checks.

The [subsequent optional observation experiment](2026-11-22-optional-planner-observation.md) replaced the audit's terminal prose-only synthesis with a Lain editor that can use its own live child. The original prompt, reports and program are preserved in the evidence tree.
