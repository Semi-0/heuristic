# Can verified subgoals guide a software team?

The original question is whether a partially satisfied Lain goal can determine which bounded worker may act, restrict the context it receives, and identify which results to revisit when evidence changes. A faster correct release is the performance hypothesis. An admitted plan, actual concurrent work, a repaired dependency, and a lead signing the current assembled candidate are separate observations. A model that groups all work gives a valid result for this protocol and little evidence about parallelism.

## What happened during Shopify planning

From first native turn to completion, Flash used 1h 43m 38s. Of those 6,218 seconds, 6,185 were inside 73 provider calls (99.5%). Ten responses reached the generation limit. Response usage totals 203,327 completion tokens across all calls, including reasoning. These times include any provider-side queueing. The trace cannot separate queueing, prefill and generation. [Timing replay](/home/lain/reports/wired-shopify-flash-2h-20261215/controls/orchestration-research/timeline.json)

| Submissions | Time in this part | What the compiler saw |
|---|---:|---|
| 1 | 20m 40s | An unfinished expression |
| 2 | 25m 42s | Too many jobs for the available evidence ports |
| 3 | 14m 27s | An invented port named `products-artifact` |
| 4 | 25m 15s | Another invented port named `products-sql` |
| 5–8 | 9m 08s | Four further submissions identical to submission 4 |
| 9 | 8m 26s | Two independent report owners, admitted |

Flash tried 19 writes to the goal file, ran five CLI commands and wrote both SQL reports inside the planner checkout. One goal write had an invalid argument. All eight rejected submissions received their diagnostic in the next model request. Replaying all recorded writes found the first admissible source at 1h 37m 44s. Admitting the first valid write immediately would have saved at most about six minutes in this trace. The larger opportunity was helping the model express its first dispatch decision and stay within the planner role. [File-write replay](/home/lain/reports/wired-shopify-flash-2h-20261215/controls/orchestration-research/timeline.json) · [Feedback delivery](/home/lain/reports/wired-shopify-flash-2h-20261215/controls/planner-feedback.json)

For this run, solo took 1h 08m 21s and matched 27/27 columns. The team matched 15/27 with a 44m 49s worker stage. Keeping that worker time constant would leave 23m 32s for planning and integration to tie solo on time. Matching solo quality is a separate hurdle. [Frozen Shopify results](/home/lain/reports/wired-shopify-flash-2h-20261215/RESULTS.md)

## How the research shaped the prompt

- Magentic-One gives one lead responsibility for planning, checking progress and recovering from failed steps. In this experiment that same lead stays live through the release and receives changes in public evidence. [Microsoft Research](https://www.microsoft.com/en-us/research/publication/magentic-one-a-generalist-multi-agent-system-for-solving-complex-tasks/)
- LLMCompiler separates choosing dependencies from releasing ready work. A lead can approve a graph once, then let Lain release a worker as soon as its declared inputs become verified. Its published performance numbers concern function calls. Our coding comparison measures elapsed time separately. [ICML paper](https://proceedings.mlr.press/v235/kim24y.html)
- Anthropic's research agents work from scoped objectives, outputs, tools and task boundaries. Here, each owner gets its own writable modules, public interface examples and explicitly declared input snapshots. The MAST authors identified task-verification failures across agent frameworks. Here, executable public checks and a version-specific decision support final acceptance. The sealed grader independently measures the result. [Anthropic engineering report](https://www.anthropic.com/research/multi-agent-research-system) · [MAST paper](https://arxiv.org/abs/2503.13657)

The prompt asks the lead to name one owner, necessary inputs and a falsifiable check per deliverable. A shared interface can be specified before either implementation exists. A true prerequisite needs the actual upstream artifact. The scanner releases verified successors automatically. At a progress or integration checkpoint the lead can inspect receipts and return a concrete repair to its owner. In the amended authored-only condition the lead sees versioned outcomes, component and end-to-end public results and the original high-level goal. The host executes tests on the merged package. The lead can sign the digest, request a targeted repair or explain an open condition. [Actual reusable prompt](/home/lain/projects/wired-qwen4-workers/benchmarks/packet-decoder/orchestrator.txt)

## Fresh trial protocol

1. Repeat the Shopify planner alone with the same project and sampling profile. Flash can explicitly select a prepared grouped or independent Lain graph or author a different graph. Compiler admission still applies. An empty turn cannot select a prepared graph. Compiler controls exercised both choices, custom dependencies, a corrected invalid selection and missing output. Several improvements changed together, so a change in timing cannot isolate one prompt sentence. [Controlled results](/home/lain/reports/wired-shopify-flash-2h-20261215/controls/orchestration-research/planning-choices.json)
2. Run a fresh solo and a fresh supervised team sequentially on the BITS Packet Decoder. Both see the same contract and public examples, use Flash, and get 7,200 seconds per agent, temperature 1 and xhigh thinking with native length recovery. Charge the team for planning, waiting and signoff. No prior candidate or historical model output enters either checkout. This is a new run of a previously used public puzzle. The previous Flash generated team failed to admit a graph and the previous Flash solo already solved it. [Earlier pilot](/home/lain/projects/wired-qwen4-workers/benchmarks/packet-decoder/RESULTS.md)
3. The project requires a hex parser and two tree operations. All three are needed to obtain an end-to-end answer. Their specified tree interface permits independent implementation. Flash chooses grouping and dependencies, with up to three worker slots. Lain checks the component graph. The final goal requires current component evidence, a public integration pass and the lead's signoff on the assembled bytes. A repair reopens its owner and transitive dependents. Native agents retain their individual clocks through repairs. Verification here uses executable checks with the lead as final reviewer. [Runner](/home/lain/projects/wired-qwen4-workers/benchmarks/packet-decoder/supervised.py)
4. Freeze both packages before grading 56 private cases each for parser, version sum, evaluation and integration. Report the integration score, elapsed wall time, graph choice, actual overlap, progress, repair and final signoff. One pair on a previously used puzzle can demonstrate feasibility and observed cost. It cannot establish a typical speedup. [Frozen protocol and version hashes](/home/lain/reports/wired-goal-dispatch-20261216/protocol.json)

The scripted control exercised the real compiler, real dependency scanner and sandboxed public and private graders. A stale digest was rejected. Repairing the parser reran its declared dependent and preserved the independent module. Each missing or false final condition prevented acceptance. The simulated model supplied the actions in this control. [Control run](/home/lain/reports/wired-goal-dispatch-20261216/controls/terminal.json)

The ordered live run was queued at approximately 01:14 UTC on December 16 behind the earlier Shopify reviewers. [Sequence status](/home/lain/reports/wired-goal-dispatch-20261216/sequence.json) · [Live agent counts](/home/lain/reports/wired-goal-dispatch-20261216/activity.json)

## Separate Shopify planner trial with preset selection

Flash selected the prepared independent graph for products and daily in one provider call. The real compiler admitted it on the first submission. Total planner time was 78.9 seconds including setup, with 1,847 completion tokens and zero length stops. Historical time was 6,218 seconds and 73 calls. This run measures explicit graph selection. Custom dependency authorship was exercised separately by the control. The fresh BITS solo arm started after this receipt. [Planner receipt](/home/lain/reports/wired-goal-dispatch-20261216/planner-terminal.json) · [Measured results](/home/lain/reports/wired-goal-dispatch-20261216/RESULTS.md)

## Authored-only amendment, December 16 at 01:28 UTC

The operator chose the authored-only team before the solo froze. The original Shopify planner selection remains a separate timing measurement. The Packet Decoder team must supply its own Lain network. The lead starts with only PROJECT.md, the names and behavioral meanings of the three observable conditions, and graph grammar in the prompt. It chooses the number of owners, their names and roles, ownership, prerequisites, verification briefs, and root. Worker implementations, test code, worked graphs, and a menu of decompositions are absent from its context. Workers receive detailed contracts in isolated checkouts. At integration the lead gets versioned public results and concrete failures. The harness independently checks its signed release decision. A scripted control rejected an unbacked reply, accepted a custom graph and checked that the lead checkout contained no Python sources during planning or integration. The fresh solo is reused by digest and both hidden grades are deferred until the authored team freezes. [Amended protocol](/home/lain/reports/wired-bits-authored-flash-20261216/protocol.json) · [Actual orchestrator instructions](/home/lain/projects/wired-qwen4-workers/benchmarks/packet-decoder/orchestrator.txt) · [Compiler control receipts](/home/lain/reports/wired-bits-authored-flash-20261216/controls/packet-team/lead/compiler-receipts.json)

At 02:46 UTC the solo froze after 1h 25m 30s with 13/13 public checks passing. Its trace retained 48 requests. The older menu-team launcher was retired at this boundary and made zero provider calls. The authored-only coordinator started with PROJECT.md as its sole seeded file. Both private grades remain sealed through the team stage. [Solo freeze](/home/lain/reports/wired-goal-dispatch-20261216/packet-solo/frozen.json) · [Lead context](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/lead/context.json)

## Literal BITS graph and dispatch

Flash wrote the following file from the high-level project brief, the three public condition names and the Lain grammar. The first submitted graph was admitted after 2m 07s and two provider calls. Its source matches the lead's checkout and compiler receipt. [Lead context](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/lead/context.json) · [Compiler receipt](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/lead/compiler-receipts.json)

```lisp
(define parse-transmission (job true wire "Decode valid hexadecimal transmissions into packet trees with literal integer payloads and ordered operator children, preserving exact nesting and order. Accept when public examples produce the expected packet tree."))
(define version-and-value (job parse-transmission (all versions value) "Using the parsed packet tree, sum every packet version including the root and all nested occurrences, and evaluate literal or operator semantics over ordered child values. Accept when public examples match the version total and evaluated value."))
(define accepted (all parse-transmission version-and-value))
```

| Worker | Prerequisite | Scope and evidence available at dispatch |
|---|---|---|
| `parse-transmission` | `true`, ready immediately | Owns `scheduler/wire.py`. Its checkout included the fixed driver and a parser-only `check.py`. |
| `version-and-value` | Verified `parse-transmission` | Owns `scheduler/versions.py` and `scheduler/value.py`. Its checkout included the fixed driver, its public checks and the verified parser at `inputs/scheduler/wire.py`. |

The second worker's input file matched the first worker's submitted bytes. The workers shared a specified tree interface, so the second worker could have developed against example trees independently. Flash chose a prerequisite that serialized execution. [Parser seed manifest](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/job-parse-transmission/context.json) · [Tree-worker seed manifest](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/job-version-and-value/context.json)

| Time from team start | Observed event |
|---|---|
| 2m 07s | The compiler admitted the graph. The scanner released only the parser. |
| 11m 38s | The parser's 3/3 public receipt arrived. The scanner dispatched the tree worker 70 milliseconds later, referencing that parser version. |
| 13m 04s | The second worker saved its two modules. In post-run replay these bytes, combined with the parser and the fixed driver, pass 56/56 hidden integration checks. |
| 13m 09s | The tree worker's 7/7 public receipt arrived. The host verified the merged package on all 13 public cases, including three end-to-end cases. The matched signature was still outstanding. |
| 13m 17s | The lead returned `accept 6a59af46e70d95cc2725b94efe8b714e87ab881746c37333783c80e8e5a0fd42`. The signed digest matches the frozen package. |
| 13m 26s | The host completed the verified freeze. |

Both workers invoked `check.py` and received its full output on the next provider call. The lead received both version identifiers and the merged public results. Its only decisions were authoring the plan and signing the release. Progress between them came from the scanner and worker receipts. The release checker required component acceptance, public integration and an exact-version signature. [Dispatch and signoff](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/dispatch.json) · [Release checker](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/release.lain) · [Trace and readiness replay](/home/lain/reports/wired-bits-authored-flash-20261216/journal-and-readiness-replay.json)

## Completed BITS comparison

| Flash condition | Wall time through verified freeze | Public | Sealed component cases | Sealed end-to-end cases | Provider calls | Completion tokens |
|---|---:|---:|---:|---:|---:|---:|
| Solo | 1h 25m 30s | 13/13 | 168/168 | 56/56 | 48 | 170,298 |
| Authored-graph team | 13m 26s | 13/13 | 168/168 | 56/56 | 12 | 25,210 |

The team finished in 15.7% of the solo elapsed time, an observed 6.36× speedup for this pair. An independent replay matched all four held-out scores for both exact package digests. Both conditions had the same Flash profile, workspace tools and wall-clock allowance per agent. A team has multiple agent allowances. [Final report](/home/lain/reports/wired-bits-authored-flash-20261216/RESULTS.md) · [Score replay](/home/lain/reports/wired-bits-authored-flash-20261216/score-replay.json)

The solo introduced changes to the fixed driver and test script in its checkout. A separate public-only snapshot at 19m 35s already passed all 13 trusted checks. Another 65m 55s elapsed before solo freeze, during which the candidate bytes changed. Each of the solo's eight CLI outputs reached its next model call exactly, including all seven failures. The solo reached the generation limit 16 times. The team had one length stop across all roles. The team used fewer calls and tokens on a serialized graph. This pair demonstrates bounded, evidence-gated dispatch and exact-version integration. It cannot isolate the effect of worker scope on time or establish a general parallel speedup. [Public snapshot](/home/lain/reports/wired-bits-authored-flash-20261216/solo-intermediate-public.json) · [Solo CLI audit](/home/lain/reports/wired-goal-dispatch-20261216/packet-solo/agent/final-trace-audit.json) · [Per-agent measurements](/home/lain/reports/wired-bits-authored-flash-20261216/metrics.json)

## When the saved modules first passed integration

After both arms froze, we reconstructed each batch of acknowledged writes to the three owned modules and ran the same 56 held-out integration cases on the reconstructed package. Each replay used the benchmark’s fixed integration driver. This matters because solo edited its local driver and test script. Both reconstructed final package digests matched their frozen submissions. The solo version at 6m 01s also matched the independently captured 13/13 public snapshot at 19m 35s. These are offline measurements of saved modules. The agents saw only public feedback during the experiment. [Journal and readiness replay](/home/lain/reports/wired-bits-authored-flash-20261216/journal-and-readiness-replay.json)

| Milestone from start of arm | Flash solo | Authored-graph Flash team |
|---|---:|---:|
| First recorded package passing 56/56 hidden integration cases | 6m 01s | 13m 04s |
| Later regression on the same cases | 0/56 at 1h 16m 05s, recovered to 56/56 at 1h 24m 20s | First passing package matches the frozen digest |
| Verified freeze | 1h 25m 30s | 13m 26s |

Solo produced passing modules roughly seven minutes earlier. The team delivered a signed release 1h 12m 03s earlier. The 6.36× elapsed-time ratio measures delivery through freeze on this pair. It includes solo’s test-script changes, further edits and recovery. Both worker assignments ran serially.

Replaying the authored Lain source with no evidence made only the parser ready. Supplying the verified parser fact made only the tree worker ready. Its input file matched the parser submission byte for byte. The release root remained open with passing component and integration facts until the matching signature arrived. The lead’s final provider request contained both worker versions, the public checks and the merged digest. Its recorded response signed that digest 8.6 seconds after the integration checkpoint. The scanner advanced the one eligible successor automatically. The live lead had two assignments in the conversation, planning and signoff, with no intervening model progress decision or repair. [Saved graph and actual dispatch](/home/lain/reports/wired-bits-authored-flash-20261216/packet-team/dispatch.json) · [Gate and signoff replay](/home/lain/reports/wired-bits-authored-flash-20261216/journal-and-readiness-replay.json)

All 61 provider requests across the fresh Shopify planner and both BITS arms had matching responses. Re-running the native journal audit reproduced all five per-role audits. All ten CLI outputs reached the next provider call in full: eight solo (seven failures), one parser and one tree worker. The Shopify planner selected the prepared independent graph, leaving both jobs ready in the readiness replay. The original menu-team launcher exited after the frozen solo was transferred to the authored-only protocol. It made zero team provider calls. Both attempts remain on disk and the amended campaign has a complete terminal receipt. [Supersession receipt](/home/lain/reports/wired-bits-authored-flash-20261216/supersession.json) · [Completed campaign](/home/lain/reports/wired-bits-authored-flash-20261216/terminal.json)

## Three-project delivery replication

December 16, 09:34 UTC. A twelve-arm campaign started on Almanac, Aplenty and Snailfish. Each project has two fresh Flash solo/team pairs with reversed order across repeats. Reference packages and missing-component controls passed before launch. The first Almanac solo request had temperature 1, xhigh thinking, 7,182,841 ms remaining, and a durable journal. The primary metric requires fully correct delivery on both sides. A secondary replay times the earliest observed passing implementation. [Pinned protocol](https://github.com/Semi-0/The-Wired/tree/4113c81d5b8070760e28445a6fc25222a20b1a65/benchmarks/goal-replication) · [Campaign state](/home/lain/reports/wired-flash-goal-replication-20261216/status.json)

### First Almanac team attempt

December 16, 12:09 UTC. The parser submitted and passed both public checks at 1h42m26s. Lain dispatched the point and range workers on the same verified parser version. Both had zero provider requests when the host watchdog stopped the unit at 93.7 °C (SIGTERM, exit 75). The team had no frozen submission. Its original artifacts are preserved as an infrastructure exclusion. The frozen solo remains included at 52m29s, 8/8 public. The recovery launcher requests the same watchdog limits and reruns the team from scratch only upon admission. [Exclusion evidence](/home/lain/reports/wired-flash-goal-replication-20261216/1-almanac/team/attempt-001/excluded.json) · [Recovery state](/home/lain/reports/wired-flash-goal-replication-20261216/recovery-state.json)

December 16, 21:33 UTC. The watchdog admitted a fresh Almanac team attempt after the unused hot-reload editor was stopped. The frozen solo ran with both editor services resident, while the team retry began with only the native editor resident. The headless adapter, model settings and watchdog limits were the same for both runs. [Host change](/home/lain/reports/wired-flash-goal-replication-20261216/progress-monitor/editor-stop-before-almanac-retry.json) · [Retry admission](/home/lain/reports/wired-flash-goal-replication-20261216/recovery-state.json)
