# Current status and evidence

December 25, 09:01 CET. [All 12 Flash slot trials are graded](2026-12-25-flash-slots.md#final-results). Four slots delivered 6/6 with 191 requests. Eight delivered 5/6 with 308. Four was 1.25× faster across five matches. The [submission delay](2026-12-25-flash-slots.md#what-accounted-for-the-difference) explained 96.4% of the aggregate gap. The earlier fixed pair delivered 6/6 with 116 requests. [Private replay](/home/lain/reports/lain-flash-slots-20261225-finish/view/final/index.html#slots) · [Audit](/home/lain/reports/lain-flash-slots-20261225-finish/summary.json). The original four-slot Blazux service was restored and verified.

December 25, 08:07 CET. [The authorized Flash second pass](2026-12-25-flash-slots.md#second-pass-started) is running. The original six grades and traces were verified. The first new requests matched the original protocol. The private Meshnet graph at `#slots` follows [the continuation](/home/lain/reports/lain-flash-slots-20261225-finish/run/progress.json).

December 25, 08:01 CET. The [continuation launcher](2026-12-25-flash-slots.md#continuation-startup) lacked Clojure on its service path. It exited before inference. Six grades remain. The corrected environment passed the controlled no-inference check.

December 25, 07:58 CET. [Finishing the six ungraded trials](2026-12-25-flash-slots.md#authorized-continuation) was authorized after the thermal stop. The second pass is queued for the same Blazux configuration. The first six grades are preserved, with a separate [progress file](/home/lain/reports/lain-flash-slots-20261225-pass2/run/progress.json).

December 25, 07:52 CET. [The Flash slot comparison stopped during trial seven](2026-12-25-flash-slots.md#interrupted-comparison) after a critical temperature reading. The six graded trials yielded 3/3 deliveries at four slots and 2/3 at eight. Four was 1.61× faster on two shared deliveries. Five trials never started. Blazux is restored and independently verified at four slots. [Partial audit](/home/lain/reports/lain-flash-slots-20261225/partial.json) · [Replay](/home/lain/reports/lain-flash-slots-20261225/view/final/index.html#slots). No retry.

December 25, 07:46 CET. [First pass across three Flash projects](2026-12-25-flash-slots.md#first-pass) delivered 3/3 with four slots and 2/3 with eight. Four slots finished sooner on both matched successes. The eight-slot Snailfish candidate passed publicly and failed independent grading. The second pass is running. The DDB research goal has resumed. No additional campaigns are authorized.

December 25, 07:06 CET. [Both requested concurrency levels were observed](2026-12-25-flash-slots.md#live-capacity-check) on the first Aplenty pair. The four-slot arm delivered. The eight-slot arm had reached eight simultaneous generations and was still running. The private website at `#slots` follows the active assignment.

December 25, 07:04 CET. The [first four-slot delivery](2026-12-25-flash-slots.md#first-live-delivery) passed all checks in 260.83 s. The eight-slot Aplenty trial opened next. The paired campaign remains in progress.

December 25, 07:01 CET. [Four versus eight available Flash slots](2026-12-25-flash-slots.md) started at 06:59:38 CET. The first Aplenty trial expanded from two to four workers. The server measured four simultaneous requests. [Progress](/home/lain/reports/lain-flash-slots-20261225/run/progress.json) and the Meshnet Observatory at `#slots` follow the 12 trials.

December 25, 05:44 CET. [All 12 Flash trials finished](2026-12-25-flash-ddb.md#final-results) in 1 h 36 min 52 s. Parallel DDB delivered 6/6 and adaptive DDB 5/6. Adaptive took 1.55× as long on their five matched deliveries. Parallel beat historical Heuristic on all four shared deliveries by a geometric mean of 6.00×. The [final replay and audit](2026-12-25-flash-ddb.md#completion-evidence) are available. The broader research goal remains paused.

December 25, 04:26 CET. [Both first-pass Aplenty arms delivered](2026-12-25-flash-ddb.md#live-observation-and-first-pair). The Meshnet Observatory now follows the active Flash assignment at `#flash`, with replay and a link back to SWE. Snailfish adaptive was in progress at this checkpoint.

December 25, 04:09 CET. [Paired Flash programming assignments](2026-12-25-flash-ddb.md) began with parallel Aplenty. Two concurrent workers received feedback and the journal recorded two backjumps. The [controlled preflight](/home/lain/reports/lain-flash-ddb-20261225/preflight.log) changed its diagnostic choice when the evidence changed. [Live progress](/home/lain/reports/lain-flash-ddb-20261225/run/progress.json) covers six assignments per policy.

December 25, 03:34 CET. [Three-task SWE run graph-mo4de0nm](2026-12-25-swe-observatory.md#final-results-for-graph-mo4de0nm) finished without interruption. Lain resolved **3/3** within two hours per issue and historical Heuristic **2/3**. On Django and SymPy together, Lain took 599.61 s including planning and selected checks versus 2,997.82 s, **5.00× faster** (3.92× with official grading). Sphinx preserved an independent winning patch across a backjump. Six parallel tool trials ran. No agent invoked adaptive selection or authored a strategy. [Private replay](/home/lain/reports/lain-swe-observatory/launch-2026-12-25-0309/review/index.html#goal) · [Verified timing](/home/lain/reports/lain-swe-observatory/launch-2026-12-25-0309/review/audit.json). The research goal remains paused.

December 25, 02:14 CET. [Four paired local repairs](2026-12-25-swe-observatory.md#planner-library-scopes) produced identical verified patches. Their combined wall time fell from 146.78 to 108.06 seconds including planning and synchronization. Loading the trusted libraries in separate OpenSession scopes reduced callback time by 45.8%. Time to first request barely changed. [Replay a decision](/home/lain/reports/lain-swe-observatory/planner-profile-2026-12-25/final.html#doubled-distance/question-2). All model replies were scripted. The [historical SWE comparison](2026-12-24-swe-observatory.md#where-the-historical-time-went) remains unchanged.

December 25, 01:59 CET. [Four cases](2026-12-25-swe-observatory.md#choosing-the-next-measurement) used one Lain plan to select two out of three diagnostic tools and four different repair agents. All four passed independent checks. [Journal timings](/home/lain/reports/lain-swe-observatory/active-questions-2026-12-25/durations.log) were 52.33 seconds including cold opening, then 28.43, 27.48 and 28.77 seconds. Planning took 22.73–23.79 seconds per case. [Headless tests](/home/lain/reports/lain-swe-observatory/active-questions-2026-12-25/laws-final.log) passed 180 assertions in 13 tests. [The local graph](/home/lain/reports/lain-swe-observatory/active-questions-2026-12-25/final.html#doubled-distance/question-2) shows the scores, observations and chosen jobs. The model replies were scripted and live SWE speed and resolution remain unverified. No new benchmark or hosted deployment.

December 25, 01:36 CET. [Seven scripted Git cases](2026-12-25-swe-observatory.md#screening-competing-hypotheses) reached verified repairs with the same Lain source. [Replay](/home/lain/reports/lain-swe-observatory/adaptive-diagnosis-2026-12-25/replay-checks.log) and [the remaining journals](/home/lain/reports/lain-swe-observatory/adaptive-diagnosis-2026-12-25/replay-rivals.log) reproduced the winners across 151 decisions and 18 plans. The [first case](/home/lain/reports/lain-swe-observatory/adaptive-diagnosis-2026-12-25/durations.log) took 39.22 s including opening. The next six took 8.59–15.02 s. All seven included 5.21–9.82 s in planning. [Headless tests](/home/lain/reports/lain-swe-observatory/adaptive-diagnosis-2026-12-25/laws.log) passed 167 assertions in 11 tests. [Firefox](/home/lain/reports/lain-swe-observatory/adaptive-diagnosis-2026-12-25/browser-final.log) checked the [local diagram](/home/lain/reports/lain-swe-observatory/adaptive-diagnosis-2026-12-25/final.html#delegate-repair/predictions-2) and links to the evidence. No live model, new SWE run or hosted update. The historical speed comparison is unchanged.

December 25, 01:20 CET. The [headless scheduler tests](/home/lain/reports/lain-swe-observatory/conditional-tools-2026-12-25/laws-late.log) passed 534 assertions in 39 tests, including different late-bound providers and clocks in two child situations. The [updated team guide](/home/lain/reports/lain-swe-observatory/conditional-tools-2026-12-25/briefings.log) passed its briefing check. [All five conditional tool cases](/home/lain/reports/lain-swe-observatory/conditional-tools-2026-12-25/hedge-final.log) passed again under controller 34. [Timing, replay and limits](2026-12-25-swe-observatory.md#queuing-a-fallback-on-evidence)

December 25, 01:18 CET. [Seven scripted Git cases](2026-12-25-swe-observatory.md#queuing-a-fallback-on-evidence) reached supported joins. In two warm pairs the [queued edit](/home/lain/reports/lain-swe-observatory/conditional-tools-2026-12-25/final.html#queued-repair/launch) averaged 6.15 s through verification against 7.51 s for the [saved callback](/home/lain/reports/lain-swe-observatory/conditional-tools-2026-12-25/final.html#callback-repair/launch). After the first refutation, launch took 0.46 s versus 1.45 s. A [competing success](/home/lain/reports/lain-swe-observatory/conditional-tools-2026-12-25/final.html#no-extra-edit/signal) avoided the fallback entirely. Replay reproduced all seven winners. The local comparison uses one scripted reply per case. No new SWE runs or grades. Faster matched success against historical Heuristic remains unverified.

December 25, 01:00 CET. [Three scripted Git cases and a rejected subscription](2026-12-25-swe-observatory.md#continuing-an-earlier-watch) reached supported joins. Lain handled a [failure during planning](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/final.html#during-planning/result), a [later result](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/final.html#after-planning/result) and a [winning rival](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/final.html#peer-succeeds/result) with one reply each. The rejected job name required a second reply. [Replay](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/replay-controls.log) reproduced 103 decisions and nine accepted plans. [299 new](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/render-start.log) and [569 earlier](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/render-v31.log) graph prefixes matched. After correcting the isolated weather example, [36 focused headless tests](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/broad-final.log) passed 488 assertions. The [timings](/home/lain/reports/lain-swe-observatory/continued-watches-2026-12-25/timing.log) include deliberate delays and different startup conditions. No new benchmark, provider request, deployment or kernel change. The matched Heuristic target remains open.

December 25, 00:45 CET. [Eight scripted Git cases](2026-12-25-swe-observatory.md#learning-from-competing-edits) reached verified solutions with one reply each. Across two matched pairs the [parallel path](/home/lain/reports/lain-swe-observatory/parallel-feedback-2026-12-25/final.html#two-failures/feedback) averaged 9.00 s and the [serial path](/home/lain/reports/lain-swe-observatory/parallel-feedback-2026-12-25/final.html#serial-control/feedback) averaged 10.72 s through verification, including planning. Both used one isolated worker. The [combined edit](/home/lain/reports/lain-swe-observatory/parallel-feedback-2026-12-25/final.html#pending-rival/feedback) could start before the other verdict. Both original edits could still win. [Matched cases](/home/lain/reports/lain-swe-observatory/parallel-feedback-2026-12-25/replay-matched.log) and [the remaining cases](/home/lain/reports/lain-swe-observatory/parallel-feedback-2026-12-25/replay-races.log) reproduced 188 decisions and 17 plans. All [569 new](/home/lain/reports/lain-swe-observatory/parallel-feedback-2026-12-25/render-final.log) and [474 earlier](/home/lain/reports/lain-swe-observatory/parallel-feedback-2026-12-25/render-memory.log) journal prefixes matched replay. No new benchmark, model call, deployment or kernel change. Live performance against historical Heuristic remains open.

December 25, 00:30 CET. [Six scripted Git cases](2026-12-25-swe-observatory.md#learning-across-repairs-and-author-replies) reached verified solutions with no repeated edit. On the four matched local cases [recursive repair](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/final.html#recursive-repair/learn-2) took 11.10 s on average against 17.27 s with [two author handoffs](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/final.html#two-revisions/inherit-2), including planning. [Before any worker restart](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/latency.log), the first retry started 2.23 s after the refutation on average compared with 3.63 s. The second retry includes a worker restart only on the handoff path. [All 474 journal prefixes](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/render-final.log) matched replay. The [first](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/replay-a.log) and [second](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/replay-b.log) groups replayed 170 decisions and 20 plans with both supports. An [earlier journal](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/replay-previous.log) passed separately after the grouped process exited with status 143. [37 headless tests](/home/lain/reports/lain-swe-observatory/strategy-memory-2026-12-25/headless-check.log) passed with no editor loaded. No kernel changes, new benchmark, provider call or official grade. The Heuristic speed and resolution targets remain open.

December 25, 00:12 CET. [Two policies on one observation](2026-12-25-swe-observatory.md) verified three scripted Git repairs with one reply apiece. The cold case took 31.91 s through the supported join. The warm cases took 7.62 s and 10.46 s. The [last case](/home/lain/reports/lain-swe-observatory/strategy-probes-2026-12-24/final.html#reversed-bounds/revision) preserved the accepted check and used the saved alternative after a refutation. [All 174 journal prefixes](/home/lain/reports/lain-swe-observatory/strategy-probes-2026-12-24/prefix-final.log) matched replay. [80 decisions and nine plans](/home/lain/reports/lain-swe-observatory/strategy-probes-2026-12-24/replay.log) reproduced the winners across three new journals and one earlier journal. The editor remains optional. No new benchmark, provider call or official grade. Faster matched SWE resolution remains unproven.

December 24, 23:56 CET. [All 23 replays](2026-12-24-swe-observatory.md#evidence-for-planner-preparation-and-replay) reproduced the original winners and proof supports across 468 decisions and 36 admitted plans. They cover the 19 final journals and four earlier ones. [Firefox](/home/lain/reports/lain-swe-observatory/solo-reservation-2026-12-24/browser-final.log), [15 Python checks](/home/lain/reports/lain-swe-observatory/solo-reservation-2026-12-24/compat-final.log), [26 Observatory tests](/home/lain/reports/lain-swe-observatory/solo-reservation-2026-12-24/laws-release.log) and [37 headless tests](/home/lain/reports/lain-swe-observatory/solo-reservation-2026-12-24/headless-release.log) passed. The [private replay](/home/lain/reports/lain-swe-observatory/solo-reservation-2026-12-24/final.html#prepare-during-reply/reserve) links planner startup to the pending request. This verifies local execution. The Heuristic speed and resolution targets remain open.

December 24, 23:53 CET. [One-author planner startup](2026-12-24-swe-observatory.md#preparing-a-planner-for-one-author) reduced warm wall time through the supported join from 10.71 s to 8.55 s with a scripted four-second wait. The [initial plan](/home/lain/reports/lain-swe-observatory/solo-reservation-2026-12-24/final.html#prepare-during-reply/phases) took 0.60 s after submission, down from 2.73 s. Direct trials left an [unused worker](/home/lain/reports/lain-swe-observatory/solo-reservation-2026-12-24/final.html#unused-worker/timing). The same solver retained one model slot and one author throughout. Edition 28 also fixes late-bound caller name collisions. These are local Git controls. No new benchmark, provider or official grade.

December 24, 23:38 CET. [One solver with a conditional tool graph](2026-12-24-swe-observatory.md#one-solver-with-a-conditional-tool-graph) reached the same verified Git edit with one scripted reply or two. With a five-second wait for the second reply, warm times averaged 6.77 s with a saved handler and 8.27 s with direct trials. With no added wait they were 6.75 s and 3.42 s. [See the repair](/home/lain/reports/lain-swe-observatory/solo-strategy-2026-12-24/graph.html#one-reply/resume) or [the return to the author](/home/lain/reports/lain-swe-observatory/solo-strategy-2026-12-24/graph.html#missing-evidence/return). Fifteen journals replayed 316 decisions and 22 plans with matching winners and proof. No new benchmark, provider or official grade. Faster resolution than historical Heuristic remains unproven.

December 24, 23:19 CET. [All ten final journals](2026-12-24-swe-observatory.md#verification-of-independent-scheduling) reproduced the winner with two supports across 275 decisions and 30 plans. [The headless checks](/home/lain/reports/lain-swe-observatory/callback-slots-2026-12-24/headless-release.log) passed 430 assertions without editor dependencies. The [fallback control](/home/lain/reports/lain-swe-observatory/callback-slots-2026-12-24/fallback-scoped.log) waited for a free model slot. [Firefox](/home/lain/reports/lain-swe-observatory/callback-slots-2026-12-24/browser-scoped-final.log) and all 878 final live projection checks passed.

December 24, 23:17 CET. [Saved Lain networks](2026-12-24-swe-observatory.md#running-saved-networks-while-model-slots-are-full) ran through a failed edit and its correction with both model slots still occupied. Mean time through verification in two local pairs fell from 14.49 to 8.86 s with a scripted six-second review and rose from 8.03 to 8.26 s with spare capacity. [Inspect the second callback](/home/lain/reports/lain-swe-observatory/callback-slots-2026-12-24/scoped.html#independent-callback/resume-2). [Explicit local cells](/home/lain/reports/lain-swe-observatory/callback-slots-2026-12-24/scoped-cell.log) fixed a caller name collision. No new SWE tasks, provider calls, grades, deployment or kernel changes.

December 24, 23:00 CET. [Timed Lain follow-ups](2026-12-24-swe-observatory.md#choosing-who-repairs-a-failed-edit) took 7.56 s with immediate scripted replies and 9.60 s with 1.5 s replies on a local Git repair. They chose the faster path in the two stable settings and the slower one in both reversals. [Inspect the two clocks](/home/lain/reports/lain-swe-observatory/adaptive-wake-2026-12-24/graph.html#slow-reply/cost). All 20 local traces and two older ones replayed successfully. No new benchmark, model, grades, deployment or kernel changes.

December 24, 22:45 CET. [All ten new issue journals and one earlier journal](2026-12-24-swe-observatory.md#checks-and-corrections) reproduced the winning patch and both supports. The [three-case local export](/home/lain/reports/lain-swe-observatory/continuation-chain-2026-12-24/export.log) passed, including rejection of a spent tool grant, altered history and stale continuation links. No new SWE run.

December 24, 22:44 CET. [Successive Lain wakes](2026-12-24-swe-observatory.md#reacting-to-a-refutation-with-a-saved-network) reduced scripted requests from four to three. With immediate replies, mean time to the same verified edit rose from 7.28 to 7.82 s. With a 1.5 s delay on the fourth reply it fell from 8.81 to 7.80 s. Each condition used two warm pairs. The [second wake](/home/lain/reports/lain-swe-observatory/continuation-chain-2026-12-24/graph.html#saved-repair/resume-2) follows a refutation into a new edit while the analyst is still active. [All 18 earlier controller hashes](/home/lain/reports/lain-swe-observatory/continuation-chain-2026-12-24/catalog-final.log) match. [Headless tests](/home/lain/reports/lain-swe-observatory/continuation-chain-2026-12-24/headless.log) passed 430 assertions and [focused tests](/home/lain/reports/lain-swe-observatory/continuation-chain-2026-12-24/laws-release.log) passed 163. No kernel changes, new benchmark, model calls, official grading or deployment.

December 24, 22:28 CET. [All twelve Git replays](/home/lain/reports/lain-swe-observatory/worker-startup-2026-12-24/replay.log) reproduced the winner with support two across 251 decisions, including 24 independent evaluations of agent source. [Ten session tests](/home/lain/reports/lain-swe-observatory/worker-startup-2026-12-24/sessions.log) and [eight planner tests](/home/lain/reports/lain-swe-observatory/worker-startup-2026-12-24/isolation.log) passed. The [timing report](2026-12-24-swe-observatory.md#starting-planners-with-read-only-compiler-classes) covers one scripted edit. The historical speed and resolution targets remain open.

December 24, 22:26 CET. [Read-only compiler classes](2026-12-24-swe-observatory.md#starting-planners-with-read-only-compiler-classes) reduced time to the same verified Git edit from 29.40 to 27.26 s in two cold pairs and from 8.28 to 6.05 s in four warm pairs on average. The first cold request came 0.31 s later. All replies were scripted. [Compare the wait for a planner](/home/lain/reports/lain-swe-observatory/worker-startup-2026-12-24/graph.html#compiled-once/phases). [Headless OpenSession](/home/lain/reports/lain-swe-observatory/worker-startup-2026-12-24/headless.log) passed 430 assertions, [planner checks](/home/lain/reports/lain-swe-observatory/worker-startup-2026-12-24/laws.log) passed 136 and [779 live prefixes](/home/lain/reports/lain-swe-observatory/worker-startup-2026-12-24/prefix-pairs.log) matched replay on the checked fields. No kernel changes, new benchmark, model calls, official grading or deployment.

December 24, 22:12 CET. [Linking trusted Lain modules](2026-12-24-swe-observatory.md#linking-the-controller-in-separate-scopes) reduced mean time to the first model request from 58.65 to 19.13 s and time to the verified edit from 82.68 to 30.31 s in two cold pairs. [Warm pairs](/home/lain/reports/lain-swe-observatory/policy-cost-2026-12-24/times.log) took 8.77 and 8.56 s on average. Both used scripted replies and temporary Git trees. [Inspect the first request](/home/lain/reports/lain-swe-observatory/policy-cost-2026-12-24/graph.html#linked-modules/request). Headless checks passed 430 assertions. All 18 controller hashes matched. The live extension needs a fresh base session before relinking. No new benchmark, model, grade, deployment or kernel change.

December 24, 22:00 CET. [Reusing proof declarations](2026-12-24-swe-observatory.md#reusing-proof-declarations-in-a-private-interpreter) reduced mean time to the same verified Git edit from 4.30 to 2.13 s for [one agent](/home/lain/reports/lain-swe-observatory/session-opening-2026-12-24/times.log) and 10.66 to 8.55 s for [parallel investigations](/home/lain/reports/lain-swe-observatory/session-opening-2026-12-24/route-times.log). Each comparison used four warm pairs with scripted replies. Parallel planning stayed near 5.83 s. The cold parallel case took 81.34 s. [View the opening](/home/lain/reports/lain-swe-observatory/session-opening-2026-12-24/graph.html#reuse-and-split/opening). Headless OpenSession, the optional editor, isolation and replay checks passed. No new benchmark, model call, deployment or kernel change.

December 24, 21:47 CET. The [four guide cases](/home/lain/reports/lain-swe-observatory/briefing-guides-2026-12-24/guides.log) passed private replay. Missing, resized and reordered instruction receipts failed verification. [Seven related tests](/home/lain/reports/lain-swe-observatory/briefing-guides-2026-12-24/profiles.log) covered selective recovery, strategy revision, timing feedback and evidence across turns. Live projection and replay matched on the checked fields at [2,269 journal prefixes](2026-12-24-swe-observatory.md#inspection-and-replay). These were offline controls.

December 24, 21:44 CET. [Lain-selected instructions](2026-12-24-swe-observatory.md#selecting-instructions-in-lain) reduced the opening system message from 1,716 to 954 tokens per request. The [four warm pairs](/home/lain/reports/lain-swe-observatory/briefing-guides-2026-12-24/timings.log) each used two scripted requests and three tool trials. The verified Git edit was identical. Mean time increased from 10.291 to 10.602 seconds. See [the agent's instructions and evidence](/home/lain/reports/lain-swe-observatory/briefing-guides-2026-12-24/graph.html#agent-fallback/latest). [Headless OpenSession](/home/lain/reports/lain-swe-observatory/briefing-guides-2026-12-24/headless.log) passed 333 assertions and the [optional editor adapter](/home/lain/reports/lain-swe-observatory/briefing-guides-2026-12-24/editor.log) passed 35. No kernel changes, new benchmark, provider or deployment. The historical speed and resolution targets remain open.

December 24, 21:29 CET. [Waiting for a trial exit](2026-12-24-swe-observatory.md#waiting-for-a-trial-exit) used two scripted requests versus three in every warm pair. [Mean time to verification](/home/lain/reports/lain-swe-observatory/trial-outcomes-2026-12-24/timings.log) was 10.258 versus 10.369 seconds. Three pairs improved and one took 1 ms longer. The fixture controls the order of the two Git inspections, which affects the timing. All five [private replays](/home/lain/reports/lain-swe-observatory/trial-outcomes-2026-12-24/graph.html#wait-for-exit/outcome) verified the same edit. All 2,444 assessed prefixes matched replay on the checked fields. No kernel changes, new benchmark or deployment. Speed and resolution against historical Heuristic remain open.

December 24, 21:26 CET. The [five trial outcome controls](/home/lain/reports/lain-swe-observatory/trial-outcomes-2026-12-24/routes.log) verified the same Git edit and passed private replay. After a successful sign check, waiting for the endpoint assertion to fail avoided a third scripted model request. The [first-report replay](/home/lain/reports/lain-swe-observatory/trial-outcomes-2026-12-24/graph.html#first-report/outcome) and [filtered replay](/home/lain/reports/lain-swe-observatory/trial-outcomes-2026-12-24/graph.html#wait-for-exit/outcome) show which report reached the saved network. [Nine compatibility cases](/home/lain/reports/lain-swe-observatory/trial-outcomes-2026-12-24/compat2.log) and [314 Lain assertions](/home/lain/reports/lain-swe-observatory/trial-outcomes-2026-12-24/laws3.log) passed. Local scripted controls only.

December 24, 21:12 CET. The [planner timing audit](2026-12-24-swe-observatory.md#replay-and-limits) matched live projection to replay at 1,952 points after fixing a test that overwrote its own evidence. Firefox passed all four private timing links and the mobile layout check. The [prepared library replay](/home/lain/reports/lain-swe-observatory/planner-startup-2026-12-24/graph.html#prepared-library/phases) shows how startup overlaps a pending reply. The editor remains optional. No kernel changes, new benchmark or deployment.

December 24, 21:04 CET. [Preparing the strategy library](2026-12-24-swe-observatory.md#measuring-planner-startup) during a pending 6.5-second scripted reply reduced time from submission to first-plan admission from 1.250 s to 0.554 s. The mean through verification fell from 13.78 s to 13.05 s across four warm pairs. All four saved time with identical verified outputs and request counts. The [ten journal measurements](/home/lain/reports/lain-swe-observatory/planner-startup-2026-12-24/timings.log) include both cold observations. This local control used simulated repositories. The historical comparison is unchanged.

December 24, 20:53 CET. The [six final continuation controls](/home/lain/reports/lain-swe-observatory/wake-continuations-2026-12-24/final.log) passed after fixes to empty observations and retained strategies in replay. In the [timing breakdown](/home/lain/reports/lain-swe-observatory/wake-continuations-2026-12-24/phases.log), 299 ms of the 301 ms added first-plan delay preceded the admission query. The [report](2026-12-24-swe-observatory.md#resuming-an-agent-authored-lain-network) records the scope and the remaining uncertainty.

December 24, 20:50 CET. [Saved Lain networks](2026-12-24-swe-observatory.md#resuming-an-agent-authored-lain-network) eliminated one scripted parent request in each of four warm pairs. Correction launch after the last report improved from 2.003 to 1.759 seconds. Total time through verification rose from 11.237 to 11.354 seconds on simulated repositories. The [early case](/home/lain/reports/lain-swe-observatory/wake-continuations-2026-12-24/graph.html#early-result/resume) verified while the analyst was still working. All 999 journal prefixes matched replay on the checked graph fields. No new benchmark or model invocation. Speed versus Heuristic remains unproven.

December 24, 20:34 CET. [Direct tool assignments](2026-12-24-swe-observatory.md#assigning-tool-jobs-in-lain) used three scripted requests versus six and verified the same edit in 9.573 versus 11.447 seconds, including planning. These are means of two warm pairs on one local Git task. In a separate [strategy experiment](/home/lain/reports/lain-swe-observatory/direct-jobs-2026-12-24/graph.html#tool-first/compare), reversing the arrival order changed the next job from a tool to a reasoning agent. [The graph](/home/lain/reports/lain-swe-observatory/direct-jobs-2026-12-24/graph.html#direct-tools/received) shows the first result reaching the fixing agent while another inspection is still running. All 979 tested journal prefixes matched replay. Headless checks passed 333 assertions and the optional editor passed 35. No kernel changes, new benchmark, provider or deployment. The historical speed and resolution targets remain open.

December 24, 20:06 CET. [Competing patch verification](2026-12-24-swe-observatory.md#deferring-repair-during-competing-verification) used one scripted call instead of two on a temporary Git repository. The delay alone raised the warm mean from 5.085 to 5.234 seconds. With the prepared check selector the mean fell from 5.117 to 4.839 seconds in a separate comparison. Each comparison had two warm pairs. The same patch verified in every case. The [local graph](/home/lain/reports/lain-swe-observatory/repair-window-2026-12-24/graph.html#bounded-repair/repair) shows the refutation and competing check. All 519 journal prefixes matched replay. Headless checks passed 333 assertions and the optional editor passed 35. No kernel changes, new benchmark, provider or deployment. The historical speed and resolution targets remain open.

December 24, 19:43 CET. [Routing experiments](2026-12-24-swe-observatory.md#reducing-the-cost-of-a-routing-experiment) used the same nine scripted requests, retained actions, jobs and verified patch for each arrival order. The three planning intervals fell from 13.269 to 6.724 seconds on the first solve and from 13.121 to 6.603 with the bridge warm. Time through verification fell from 42.616 to 37.220 and from 18.987 to 12.524 seconds respectively. The [local graph](/home/lain/reports/lain-swe-observatory/plan-costs-2026-12-24/costed/timed.html#east-first/compare) shows each arrival gap and planning cost. All 215 journal prefixes matched replay. Headless checks passed 333 assertions and the optional editor passed 35. No kernel changes, new benchmark, provider or deployment. The historical speed and resolution targets remain open.

December 24, 19:27 CET. [Learning a route from observed events](2026-12-24-swe-observatory.md#learning-a-route-from-observed-events) used the same Lain plans to [change a rule](/home/lain/reports/lain-swe-observatory/learning-2026-12-24/final/graph.html#east-first/compare) or [retain it](/home/lain/reports/lain-swe-observatory/learning-2026-12-24/final/graph.html#west-first/compare) as the order of findings changed. Both cases verified the same scripted edit. The switching decision cost 4.828 seconds on a 21 ms arrival difference. The first solve took 42.616 seconds, the second 18.987 with the bridge already warm. This demonstrates adaptation. Speed and resolution remain open. The 214 final journal prefixes matched replay. OpenSession passed 96 assertions without the editor and 35 with the optional editor. No benchmark or deployment ran.

December 24, 19:08 CET. [Starting on either diagnosis](2026-12-24-swe-observatory.md#starting-on-either-diagnosis) cut the warm mean from 17.45 to 12.61 seconds on one scripted Git case with a five-second mapper delay. The [same five requests](/home/lain/reports/lain-swe-observatory/providers-2026-12-24/graph.html#either-diagnosis/start) produced the identical verified patch. Opening and planning are included. One withdrawn source preserved the other path, and losing both cancelled only the pending consumer and affected work. All 552 journal prefixes agreed between observation and replay. No new benchmark, model, grade or hosted deployment ran. The historical comparison and the resolution target remain open.

December 24, 18:54 CET. [Sharing a finding while checking it](2026-12-24-swe-observatory.md#sharing-a-finding-while-checking-it) saved one scripted request on a temporary Git repository. The paired and separate cases both averaged 12.29 seconds through verification over two warm solves each. The [peer received the diagnosis](/home/lain/reports/lain-swe-observatory/handoff-2026-12-24/ready/graph.html#share-and-check/peer) before the check returned. Skipping empty provisional work in Lain saved about 0.37 seconds per affected decision. All four saved controller editions replayed. OpenSession passed 96 headless assertions with editor sources removed and 35 with the optional editor. No benchmark or deployment ran. The historical speed and resolution targets remain open.

December 24, 18:31 CET. [Closing a goal on a passing check](2026-12-24-swe-observatory.md#closing-the-goal-on-a-passing-check) selected the same patch with two supported premises. The [local Git replay](/home/lain/reports/lain-swe-observatory/conclusion-2026-12-24/verified/graph.html#competing-patches/timing) reached the join in 24.734 seconds, including startup, compared with 25.830 in the earlier fixture. The time from admitted pass to join was 0.115 vs 1.962 seconds. The new test forced a passing reply first. Headless OpenSession tests passed 96 assertions and independent editor attachment passed 35. The historical SWE comparison is unchanged. No new benchmark or hosted deployment ran.

December 24, 18:15 CET. [Competing patch verification](2026-12-24-swe-observatory.md#checking-competing-patches-before-the-regression-settles) exercised one scripted request, two tracked edits and three independent checkouts in a temporary Git repository. The owner [held both results](/home/lain/reports/lain-swe-observatory/competing-2026-12-24/verified/graph.html#competing-patches/held), learned one refutation and [verified the other edit](/home/lain/reports/lain-swe-observatory/competing-2026-12-24/verified/graph.html#competing-patches/timing) at 25.830 seconds including cold startup. A later branch also won while its sibling remained blocked in a separate control. Computational replay matched. Firefox exercised 71 positions and all 55 journal prefixes matched playback. No new benchmark, provider, grade or deployment. The [historical SWE comparison](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) stands.

December 24, 18:01 CET. [Rerunning a team through OpenSession](2026-12-24-observatory.md#rerunning-a-team-through-opensession) preserved the source and session ID with a fresh run ID. It rejected consumed, parked and active tickets from the previous run. The updated session suite passed eight tests and 86 assertions. With the World, Observatory and editor checks below, the latest total is 82 tests and 871 assertions.

December 24, 17:57 CET. [Standalone OpenSession checks](2026-12-24-observatory.md#checking-public-interactions-as-results-arrive) now use verified inputs as they arrive. A [decoder backjump](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-71) preserved arithmetic and the pending symbol author. The [operator check](/home/lain/reports/lain-observatory/arrival-2026-12-24/graph.html#event-87) passed during repair. All 18 final checks passed in 20.441 seconds from journal creation, including planning. A separate control withdrew a worker whose input was rejected. World, headless Observatory, session and optional editor tests passed 81 tests and 860 assertions in total. Both interaction journals replayed and the local browser feed updated. No kernel changes, model calls, new benchmark, grading or deployment. [SWE results](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) are unchanged.

December 24, 17:38 CET. [Headless Observatory](/home/lain/reports/lain-observatory/integration-2026-12-24/headless.log), [session controls](/home/lain/reports/lain-observatory/integration-2026-12-24/sessions.log) and [optional editor integration](/home/lain/reports/lain-observatory/integration-2026-12-24/editor.log) passed 49 tests and 518 assertions in total. The [session example](../experiments/world-search/docs/execution.md#attaching-to-a-running-team) uses the compiler's existing host observation API.

December 24, 17:36 CET. [The same OpenSession](2026-12-24-observatory.md#repairing-an-interaction-in-an-open-session) ran a scripted team headlessly and supported optional editor observation in a separate test. The view detached during recovery and rejoined the running session. After a [public check failed](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-58), Lain [reopened the decoder](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-81), kept two independent jobs and a check, then [rechecked the interpreter](/home/lain/reports/lain-observatory/integration-2026-12-24/graph.html#event-92) without another author request. All 18 final checks passed in 19.348 seconds from journal start. Computational replay matched. No provider, benchmark or grading run. [SWE results](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) are unchanged.

December 24, 17:14 CET. [Three concurrent authors](/home/lain/reports/lain-observatory/competition-2026-12-24/graph.html#event-62) shared a single Lain goal. Two supported backjumps used one failed check. Table won, the running repair was interrupted, and the final program passed 16 checks. [Capture timing](2026-12-24-observatory.md#timing-the-outer-projection) fell from 11.310 to 0.880 seconds on the scripted example. Journal time fell from 27.375 to 16.670 seconds. First implementation dispatch took 10.570 seconds including planning. All three journal formats replayed. Verification passed 376 Observatory assertions, 77 browser positions and [two focused SWE cases](2026-12-24-swe-observatory.md#shared-author-validation). No kernel changes, new benchmark, model calls or deployment. The speed and resolution targets remain unmet.

December 24, 16:54 CET. [Standalone DDB](2026-12-24-observatory.md#release-on-verified-dependencies) now admits work on verified dependencies in the existing OpenSession. The [repair decision](/home/lain/reports/lain-observatory/dependencies-2026-12-24/graph.html#event-39) preserved symbols and dispatched the arithmetic repair 39 ms after failure while the first decoder was still outstanding. Scripted acceptance took 15.923 seconds including 3.854 seconds of capture. The first job launched at 9.287 seconds. World, Observatory, headless and optional editor checks passed 312, 334, 71 and 25 assertions respectively. Both journal formats replayed. [Six focused SWE cases](2026-12-24-swe-observatory.md#reusing-the-current-goal-planner) passed across two processes after the first exited with status 143. No kernel changes, new benchmark or deployment. The speed and resolution targets remain unmet.

December 24, 16:32 CET. [DDB now runs in the existing OpenSession](2026-12-24-swe-observatory.md#ddb-in-an-open-session). The [headless example](../experiments/world-search/docs/execution.md#running-ddb-in-an-open-session) accepts a separate worker and an optional read-only editor in the same JVM. A [verifier correction](2026-12-24-swe-observatory.md#closing-a-probe-and-releasing-its-world) prevents a second authorization for a closed probe. Heap after forced collection held at 109 MiB across four corrected replays. The initial combined Python check lost protocol framing. All 76 Python cases passed in five processes before the correction, with six focused cases rerun after it. Checks passed 299 World, 307 Observatory, 56 headless and 25 optional editor assertions. No kernel changes, new benchmark or deployment. The historical speed and resolution targets remain unmet.

December 24, 15:50 CET. An [agent-authored dependency](2026-12-24-swe-observatory.md#starting-a-job-before-its-provider-finishes) can start a job on evidence while its provider continues. [Two warm pairs](/home/lain/reports/lain-swe-observatory/dependencies-2026-12-24/comparison.html) saved 3.542 and 2.913 seconds through verification with a five-second scripted delay. Both policies used five requests. A [temporary Git reviewer](/home/lain/reports/lain-swe-observatory/dependencies-2026-12-24/git.html#review-on-proposal) started from the author's frozen diff and supplied the missing regression while the original agent remained occupied. [Verification](2026-12-24-swe-observatory.md#evidence-late-binding-and-replay) passed 76 Python tests, 606 Clojure assertions and 41 main browser cases. No kernel changes, new benchmark or hosted update. The historical speed and resolution targets remain unmet.

December 24, 15:33 CET. [Late-bound response rules](2026-12-24-swe-observatory.md#selecting-the-relevant-response-in-lain) remained in Lain. All 176 response comparisons matched. [Seven scripted Git searches](2026-12-24-swe-observatory.md#measuring-delivery-and-first-use) verified the same edit. Opening source saved a request but cost 275 ms on first solo use, then saved 365 and 307 ms. [Reply delivery](/home/lain/reports/lain-swe-observatory/replies-2026-12-24/git.html#two-readers/timing) now separates time waiting for a poll from processing a received result. [Verification](2026-12-24-swe-observatory.md#verification-of-response-selection-and-delivery) passed 70 Python tests, 583 Clojure assertions and 38 browser cases after correcting an assumption about request order. No new benchmark or deployment. The historical speed and resolution targets remain unmet.

December 24, 15:27 CET. The [interactive timeline](/home/lain/reports/lain-swe-observatory/replies-2026-12-24/archived/timeline.html) reconciles all 309 archived graph requests against provider traces. On Django, model calls occupied 9,778.03 seconds against 1,179.35 for Heuristic. Only 83.69 seconds of the graph run fell outside both model and tool intervals. [A rule comparison](/home/lain/reports/lain-swe-observatory/replies-2026-12-24/compare.log) matched 176 Lain decisions. [The first late-binding tests](/home/lain/reports/lain-swe-observatory/replies-2026-12-24/initial/observatory.log) exposed a name collision and an incorrect assumption about sibling support timestamps. See [the report](2026-12-24-swe-observatory.md#selecting-the-relevant-response-in-lain) for the corrected checks. No new benchmark ran.

December 24, 15:11 CET. [All 69 Python tests](/home/lain/reports/lain-swe-observatory/opening-2026-12-24/suite.log) and [571 Clojure assertions across two suites](2026-12-24-swe-observatory.md#implementation-and-verification-of-opening-context) passed. [Firefox checked the seven Git controls](/home/lain/reports/lain-swe-observatory/opening-2026-12-24/git-browser.log). [Two readers](/home/lain/reports/lain-swe-observatory/opening-2026-12-24/git.html#two-readers) shows role-specific excerpts in the opening request. [The timing analysis](2026-12-24-swe-observatory.md#where-the-saved-request-went) found a 571 ms earlier paired reply followed by 680 ms more waiting to start the probe. First use of the paired action remains a confound. No new benchmark or hosted update.

December 24, 15:07 CET. [Three temporary Git searches](/home/lain/reports/lain-swe-observatory/opening-2026-12-24/opening.log) produced the same independently verified patch. With source in the first request, a scripted solo solver used one request and took 2.424 seconds. The fallback used two requests and took 2.287 seconds. [The timing audit](/home/lain/reports/lain-swe-observatory/opening-2026-12-24/timing.log) includes lookup, dispatch and verification. [The dated report](2026-12-24-swe-observatory.md#opening-context-from-the-clean-git-tree) records an initial selection miss and replay failures caused by mixing two lists of indices. [Rescoring the existing archive](/home/lain/reports/lain-swe-observatory/opening-2026-12-24/archived/score.log) left Django at 9.16 times Heuristic's time. No benchmark was launched.

December 24, 14:53 CET. [All 67 Python tests](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/suite.log) passed, including the [35-case rerun](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/remaining.log) of the interrupted group. [Verification of selective cancellation](2026-12-24-swe-observatory.md#verification-of-selective-cancellation) covers 569 Clojure assertions, 3,216 timeline positions and Firefox on the simulated, Git and archived data. No new benchmark ran. Faster time to a verified result and official resolution for the new controller remain unproven.

December 24, 14:52 CET. [Both interrupted checks](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/index.html#adaptive-order) released their slots within one recorded millisecond in the cooperative fixture. The [slow-worker test](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/index.html#selective-release) began the repair's verification before a late failure arrived. The [warmed pair](2026-12-24-swe-observatory.md#what-selective-cancellation-changed) reached verification in 33.536 seconds adaptive versus 33.473 fixed. [Historical evidence](2026-12-24-swe-observatory.md#does-this-address-the-historical-slowdown) shows no failed patch verdict to interrupt. [The larger Python group](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/initial/partial-remaining.log) exited with status 143. The [old pass count](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/initial/old-pass-count.log) and [panel height](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/initial/order-height.log) failed browser checks. The corrected [31 controls](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/controls-browser.log) passed.

December 24, 14:44 CET. [Selective cancellation](2026-12-24-swe-observatory.md#stopping-checks-on-a-refuted-candidate) now links a supported pruning decision to individual outstanding checks. An isolated test omitted the exploration library. Adding the missing dependency fixed [four errors](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/initial/missing-library.log) and the Observatory suite passed 270 assertions. [Replay](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/initial/focused.log) and [projection](/home/lain/reports/lain-swe-observatory/cancellation-2026-12-24/initial/projection-message.log) rejected altered records at earlier validation steps than the tests expected. The assertions now check those errors. Historical dashboard checks passed. No new benchmark ran.

December 24, 14:36 CET. [Warmed controls](2026-12-24-swe-observatory.md#how-much-time-the-earlier-failure-saved) reached the same verified edit. [Adaptive ordering](/home/lain/reports/lain-swe-observatory/adaptive-2026-12-24/index.html#adaptive-order) reduced the wait for a repair request from 3.822 to 0.596 seconds. Total time to verification rose from 33.355 to 33.627 seconds, and elapsed time through worker shutdown rose from 33.356 to 34.746 seconds. [All 65 Python cases](/home/lain/reports/lain-swe-observatory/adaptive-2026-12-24/suite.log), 299 world assertions, 266 Observatory assertions and the [browser and replay checks](2026-12-24-swe-observatory.md#verification-of-adaptive-ordering) passed. This includes the complete rerun of the interrupted group. [Archive scoring](/home/lain/reports/lain-swe-observatory/adaptive-2026-12-24/archived/score.log) is unchanged. No new benchmark ran.

December 24, 14:32 CET. The [adaptive policy](2026-12-24-swe-observatory.md#ordering-checks-after-the-failure-moves) changed the next candidate's check order after the failure moved, without another isolated plan. The [first offline pair](/home/lain/reports/lain-swe-observatory/adaptive-2026-12-24/initial/shift.html#adaptive-order) required 15 versus 16 patch checks with nine scripted replies each. Cold startup confounds that pair. The [initial test](/home/lain/reports/lain-swe-observatory/adaptive-2026-12-24/initial/first-observatory.log) passed a continuation where the network expected its board. The corrected [Observatory tests](/home/lain/reports/lain-swe-observatory/adaptive-2026-12-24/observatory.log) passed all 266 assertions. A [separate Python group](/home/lain/reports/lain-swe-observatory/adaptive-2026-12-24/initial/partial-remaining.log) exited with status 143 before completion.

December 24, 14:18 CET. [All 63 Python tests](/home/lain/reports/lain-swe-observatory/diagnostic-2026-12-24/suite.log), 299 world assertions and 248 Observatory assertions passed. [Firefox and timeline coverage](2026-12-24-swe-observatory.md#verification-of-private-command-references) exercised 32 graphs. In the [local Git replay](/home/lain/reports/lain-swe-observatory/diagnostic-2026-12-24/git.html#reuse-command/timing), the private failure reached the next request in 308 ms. Reusing the command alongside the fix reached verification at 2.214 seconds versus 1.944 seconds for a solver that already had both actions ready. Both used scripted replies and a reused interpreter. [Rescoring](/home/lain/reports/lain-swe-observatory/diagnostic-2026-12-24/archived/score.log) preserved the historical result. No new benchmark ran. Protocol 3 speed and official resolution remain unmeasured.

December 24, 14:14 CET. [Private command references](2026-12-24-swe-observatory.md#reusing-a-private-diagnostic) allow an agent to submit a failed private diagnostic for independent verification in its next request. The [first permission check](/home/lain/reports/lain-swe-observatory/diagnostic-2026-12-24/initial/focused.log) lacked an open goal. Opening one and retaining the negative case corrected the setup. The [first Git replays](/home/lain/reports/lain-swe-observatory/diagnostic-2026-12-24/initial/git.html#reuse-command) passed. A [size audit](/home/lain/reports/lain-swe-observatory/diagnostic-2026-12-24/size.log) on the archived Django action sequence reduced the estimated extra input from 82,614 to 6,220 bytes by shortening the excerpt and showing it once. These numbers assume the regression stays open. Actual use and wall-time effects remain unknown.

December 24, 13:58 CET. [All 61 Python tests](/home/lain/reports/lain-swe-observatory/conditional-2026-12-24/suite.log), 299 world assertions and 248 Observatory assertions passed. Firefox checked the three Git replays, [27 simulated cases](/home/lain/reports/lain-swe-observatory/conditional-2026-12-24/index.html#discarded-results/timing) and historical data. [Coverage and corrections](2026-12-24-swe-observatory.md#conditional-verification-coverage) include 752 timeline positions. The archived Django agent reported a private diagnostic pass 5,425.874 seconds before the join, with 158 intervening requests. That observation cannot certify an earlier solution. No benchmark was launched.

December 24, 13:56 CET. [Conditional verification](2026-12-24-swe-observatory.md#checking-a-patch-before-the-regression-is-established) now tests a patch while the regression is running on the original code. The [Git replays](/home/lain/reports/lain-swe-observatory/conditional-2026-12-24/git.html) show two mapper cases and [a solo response](/home/lain/reports/lain-swe-observatory/conditional-2026-12-24/git.html#one-turn/timing) reaching the same supported patch at 20.730, 7.238 and 1.879 seconds respectively. The mapper cases used four scripted requests each. The solo case used one scripted answer and a reused interpreter. The verification stage shortened in the mapper cases, with little change to total time. The [first export](/home/lain/reports/lain-swe-observatory/conditional-2026-12-24/initial/first-git.log) failed due to a shadowed name in the projector. The [fixed Git test](/home/lain/reports/lain-swe-observatory/conditional-2026-12-24/git.log) and [browser checks](/home/lain/reports/lain-swe-observatory/conditional-2026-12-24/git-browser.log) passed. There is still no live comparison for protocol 3.

December 24, 13:35 CET. [All 57 Python tests](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/suite.log) passed. The [reproducible Git replay](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/git.html#reused-interpreter/timing) measured **20.800 s** cold and **7.328 s** on reuse in a second pair. [Cancellation](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/proof.log) kept earlier positive support and learned refutations out of the next problem. Firefox checked both local Git traces, all 24 scripted graphs and the archive. [Report](2026-12-24-swe-observatory.md#reproducing-the-interpreter-comparison) · [Instructions](../experiments/world-search/observatory/swe/README.md#interpreter-lifetime-and-timing). This is an offline result. No new benchmark or deployment.

December 24, 13:31 CET. In the [paired Git control](2026-12-24-swe-observatory.md#reusing-an-idle-interpreter) a [cold interpreter](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/mapper.html#cold-interpreter/timing) reached a verified join at **20.490 s** and an [idle interpreter](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/mapper.html#reused-interpreter/timing) at **7.279 s** on a new copy. Each solve used four scripted requests, a new planner, separate proof tickets and the same verified edit. [Firefox](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/firefox.log) and [31 other checks](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/remaining.log) passed. This measures initialization under scripted conditions. The [archived comparison](/home/lain/reports/lain-swe-observatory/initialization-2026-12-24/archive/score.log) still has one matched official success, 9.16× slower for protocol 2. No live task was started.

December 24, 13:18 CET. All 52 offline Python tests, 299 world assertions, 241 Observatory assertions and Firefox checks passed. In the [24 scripted controls](2026-12-24-swe-observatory.md#end-to-end-local-checks), 22 finished sooner and the sum of times to a verified join fell from 174.144 to 164.244 seconds. The winning roles and request counts were unchanged. The separate Git case was nearly unchanged. [Parent feedback](/home/lain/reports/lain-swe-observatory/selection-2026-12-24/index.html#helper-deadline/timing) now shows elapsed time from a finding to selection. Live advantage over Heuristic is still unproven. No new benchmark was launched.

December 24, 13:15 CET. [The mapper test](/home/lain/reports/lain-swe-observatory/selection-2026-12-24/mapper.html#early-mapper-edit/timing) passed with four scripted requests and a real Git diff. Time to a verified join was 20.431 seconds versus 20.475 previously. The 44 ms gap in two individual examples is inconclusive. The [other 27 checks](/home/lain/reports/lain-swe-observatory/selection-2026-12-24/remaining.log) passed. The 24-case replay export is still in progress.

December 24, 13:12 CET. The [same-input comparison](2026-12-24-swe-observatory.md#conditional-work-in-the-scheduler) matched 515 decisions under all three versions. Filtering alone increased total dispatch time by 2.4%. Conditional Lain rules and the filter together reduced it by **20.6%** relative to the starting version. [World](/home/lain/reports/lain-swe-observatory/selection-2026-12-24/world-final.log) and [Observatory](/home/lain/reports/lain-swe-observatory/selection-2026-12-24/observatory-final.log) passed 299 and 241 assertions. Local integration tests and export are running. No new benchmark was launched.

December 24, 13:03 CET. [Helper deadline](/home/lain/reports/lain-swe-observatory/delegation-2026-12-24/index.html#helper-deadline) recovered with both model slots occupied and verified a scripted edit at **13.568 s**. The first plan set a 1.500 s limit. Withdrawal was issued 1.983 s after acceptance and the parent was selected at 2.686 s. The [report](2026-12-24-swe-observatory.md#recovery-with-both-model-slots-occupied) records the costs and limitations. All 52 offline Python tests, 234 Observatory assertions, 287 world assertions and Firefox checks passed. The historical speed gap is unchanged. No new benchmark was launched.

December 24, 13:01 CET. The [corrected group](/home/lain/reports/lain-swe-observatory/delegation-2026-12-24/corrected.log) passed all 28 cases, including verified completion at a helper deadline. The [archived comparison](/home/lain/reports/lain-swe-observatory/delegation-2026-12-24/score.log) still has one shared success. The separate replay export is running.

December 24, 12:58 CET. The [focused delegation checks](2026-12-24-swe-observatory.md#recovery-with-both-model-slots-occupied) passed. An added simultaneous completion test omitted the observation list and stopped the shared bridge. The corrected test and the other 27 cases are running again. The separate offline export is still in progress. No new benchmark or model request was sent.

December 24, 12:46 CET. [Both scheduler versions](2026-12-24-swe-observatory.md#results-on-identical-decision-inputs) reproduced all 515 decisions in 22 unaltered scripted cases. Total time in 218 dispatches fell from 43.200 to 35.686 seconds. The final policy passed six fresh tests, including the independent priority case. The [local Git replay](/home/lain/reports/lain-swe-observatory/routing-2026-12-24/mapper.html) used four requests versus five originally, but took 20.475 seconds to verify versus 18.608. The change has no measured end-to-end speedup. The benchmark remains on hold. Historical scoring and the kernel are unchanged.

December 24, 12:41 CET. The [placement rules](2026-12-24-swe-observatory.md#selecting-the-placement-rule-once) passed 221 assertions. A conditional version took 21.349 seconds in the Git example. The additional replay comparison rejected a deliberately altered priority from a negative test. It now excludes that altered input and is checking the other scripted decisions against two policies. No benchmark or live model requests.

December 24, 12:35 CET. All [50 offline Python tests](/home/lain/reports/lain-swe-observatory/deadline-2026-12-24/full.log), 23 scripted exports and 287 world assertions passed with the first deadline implementation. The [timing audit](2026-12-24-swe-observatory.md#cost-of-the-first-deadline-implementation) found a median increase of 53 ms per dispatch in 13 comparable cases with no timed deferral. Testing separate placement rules in Lain began at 12:35 CET. The archived results are unchanged.

December 24, 12:28 CET. [Waiting briefly for the regression agent](2026-12-24-swe-observatory.md#waiting-briefly-for-the-regression-agent) reduced scripted requests from five to four on the same local Git problem. The verified join took 19.638 seconds versus 18.608 previously. Five focused tests and 219 Observatory assertions passed after two compatibility fixes. The [local replay](/home/lain/reports/lain-swe-observatory/deadline-2026-12-24/mapper.html) shows the pending probe, the retained edit and the skipped editor. The full offline suite and 23 scripted exports started at 12:26 CET. Historical scoring is unchanged. No new benchmark or model calls.

December 24, 12:18 CET. In a [matched offline pair](2026-12-24-swe-observatory.md#sandbox-startup-results), starting one sandbox during a scripted model wait cut verification from 15.337 to 11.099 seconds. The [local timing replay](/home/lain/reports/lain-swe-observatory/reserve-2026-12-24/index.html#early-startup) separates reservation and planning. A [temporary Git case](/home/lain/reports/lain-swe-observatory/reserve-2026-12-24/mapper.html) verified the mapper's edit after a late probe, skipping the dependent editor. The archived Django mapper displayed the final diff before 186 further requests. All 47 Python regression tests, the separate mapper test, 207 Observatory assertions, 287 world-search assertions, 21 scripted exports and Firefox checks passed. Live speed and resolution remain unproved. No new benchmark, model, grade or hosted deployment.

December 24, 12:10 CET. [Sandbox reservation](2026-12-24-swe-observatory.md#starting-the-planner-during-a-model-call) passed four focused Python tests after correcting an allowance error and a replay timestamp collision. The composed Observatory suite passed 207 assertions and world search passed 287. The full five-module regression suite and 21 scripted replay exports started at 12:10. No provider, benchmark or grading requests.

December 24, 12:03 CET. [Waiting on a helper](2026-12-24-swe-observatory.md#what-waiting-cost) saved one scripted request but took 8.588 seconds versus 6.463 with an immediate continuation. Planning increased by 1.723 seconds. In the [local revision replay](/home/lain/reports/lain-swe-observatory/wake-2026-12-24/index.html#revised-wake-rule) a parent revised its rule after a refutation, received the reviewer's finding first and repaired the edit. All 44 Python tests, 192 Observatory assertions, 287 world-search assertions, 18 exported controls and Firefox checks passed. The staged feed used intercepted updates. No new benchmark, provider, grade or hosted deployment. Speed and resolution versus historical Heuristic remain open.

December 24, 11:59 CET. [Delegation tests](2026-12-24-swe-observatory.md#waiting-for-useful-evidence) exposed a mismatch between completed role keys and helper names. The corrected fallback and two related tests passed. The full offline suite and eighteen scripted exports started at 11:56 CET. Historical scoring reproduced the same outcomes and times. No provider, benchmark or grade started.

December 24, 11:46 CET. The [paired probe and trial control](2026-12-24-swe-observatory.md#one-reply-for-a-probe-and-two-trials) used one scripted request versus two for the same work submitted separately. First patch came at 0.904 versus 1.228 seconds. The supported join came at 1.251 versus 1.571 seconds. [Fifteen local replays](/home/lain/reports/lain-swe-observatory/paired-2026-12-24/index.html#one-turn) show the first candidate and first verification dispatch. All 38 Python regression tests, an additional checkout test, 185 Observatory assertions and 287 world-search assertions passed. The historical Firefox check printed success and then exited 143 on one attempt. A separate repeat passed and exited zero. No new benchmark, model, grade or hosted deployment. The live speed and resolution goals remain open.

December 24, 11:42 CET. [Checking and editing in one turn](2026-12-24-swe-observatory.md#checking-and-editing-in-one-turn) passed six focused Python tests, 185 Observatory assertions and 287 world-search assertions. A solver tried two competing edits and checked a regression from one scripted reply. Another solver repaired its rejected probe without repeating the edit. The full offline suite and fifteen local replays started at 11:41. No benchmark or live model calls.

December 24, 11:34 CET. [Check order now accounts for parallel workers and measured planning time](2026-12-24-swe-observatory.md#timed-revision-results). The [local Order view](/home/lain/reports/lain-swe-observatory/cost-2026-12-24/index.html#check-order) separates forecasts from recorded times. With scripted service times the solver predicted 21 seconds versus 1 second to the first failure. The actual scripted case took **12.564 seconds**, up from 11.370 in the previous export. The comparison itself cost 1.566 seconds across two proposals. All 33 Python tests, 182 Observatory assertions, 287 world-search assertions, ten scripted controls and Firefox checks passed. In the archived Django journal 208 of 212 requests preceded final integration. Speed and resolution remain unproved. No new benchmark, provider, grade or hosted deployment.

December 24, 11:32 CET. The [planning cost and check order](2026-12-24-swe-observatory.md#planning-cost-and-check-order) controls passed 182 Observatory assertions, 287 world-search assertions and the cheap-check admission test. The four Python modules started at 11:29 and ten scripted replay exports started at 11:30. Read-only scoring of the archived graph and Firefox checks of the historical dashboard passed. No new benchmark, model, grade or deployment.

December 24, 11:22 CET. [Planning and foreground work](2026-12-24-swe-observatory.md#when-the-planner-and-actor-overlap) progressed independently in four new scripted cases. A solver requested its next turn at 0.964 seconds while the team plan arrived at 6.550. Another trial won at 1.195 seconds and cancelled outstanding planning. The [local timing replay](/home/lain/reports/lain-swe-observatory/alongside-2026-12-24/index.html#parallel-revision/timing) includes ten examples. All 31 Python tests, 179 Observatory assertions, 287 world-search assertions and Firefox checks passed after fixing mobile card overflow. Scripted completion order establishes concurrency. Time savings, live model adoption and matched SWE resolution remain unverified. No new benchmark or model calls.

December 24, 11:17 CET. [Concurrent planning](2026-12-24-swe-observatory.md#concurrent-planning) passed the focused checks for foreground repair, late strategy results, incompatible pairs, cancellation and stale rankings. Observatory passed 179 assertions. Full offline regression checks and ten scripted replay exports started at 11:17 CET. No live model or benchmark was started.

December 24, 11:08 CET. [Bounded planner reuse](2026-12-24-swe-observatory.md#isolated-planner-reuse) reduced scripted time to verification from 16.216 to 10.879 seconds for [check order](/home/lain/reports/lain-swe-observatory/planning-2026-12-24/index.html#check-order/timing) and from 14.236 to 9.152 seconds for [team revision](/home/lain/reports/lain-swe-observatory/planning-2026-12-24/index.html#strategy-revision/timing). The same six winners passed the same obligations. After the interrupted check below, all 26 Python tests, 178 Observatory assertions, 287 world-search assertions and Firefox checks passed. The kernel is unchanged. No new benchmark or model calls. The matched speed and resolution goals remain open.

December 24, 11:04 CET. During the [planner isolation checks](2026-12-24-swe-observatory.md#isolated-planner-reuse), a worker source edit overlapped a replay, the child failed to load and the bridge exited. The affected Python suite failed. The bridge now reports child failure locally. A JVM startup setting increased first-plan times in all three applicable controls and was removed. The 11:08 results supersede this intermediate check.

December 24, 10:55 CET. [Scheduling and feedback time](2026-12-24-swe-observatory.md#scheduling-and-feedback-time) fell in six scripted examples. The [updated check-order trace](/home/lain/reports/lain-swe-observatory/dispatch-2026-12-24/index.html#check-order/timing) reached a verified join in 16.216 seconds against 34.885 in the [prior trace](/home/lain/reports/lain-swe-observatory/dispatch-2026-12-24/prior.html#check-order/timing). Dispatch fell from 21.447 to 2.551 seconds. Two isolated plans took 10.214 seconds. All six winners and proof sizes were unchanged. Offline checks passed 25 Python tests, 287 world-search assertions, 151 Observatory assertions and Firefox checks. No new benchmark or live model results. The Heuristic gate remains open.

December 24, 10:42 CET. [Learning from verifier results](2026-12-24-swe-observatory.md#learning-from-verifier-results) saved one check launch in each of two scripted domains. The [local check order replay](/home/lain/reports/lain-swe-observatory/learning-2026-12-24/index.html#check-order) reached a verified edit in 34.885 seconds including 9.969 seconds of isolated planning. Scheduling calls totaled 21.447 seconds. The solver still had to pass all four checks. The four Python modules passed 25 tests, world search passed 266 assertions and Observatory passed 146 assertions. All six offline replays passed in Firefox. Speed and resolution versus Heuristic remain open. No new benchmark, provider, grade or hosted deployment.

December 24, 10:24 CET. [Agent feedback and context replay](2026-12-24-swe-observatory.md#agent-feedback-and-context-replay) passed 24 Python tests, 266 search assertions, 128 Observatory assertions and Firefox checks. A solver still saw a refutation after ten newer observations and received all six accepted checks. In the [local replay](/home/lain/reports/lain-swe-observatory/feedback-2026-12-24/index.html), choose **Repair context** to follow evidence back to its producer. Live speed and resolution remain unverified. No new provider, benchmark, grade or hosted deployment.

December 24, 10:04 CET. [Team size and priority controls](2026-12-24-swe-observatory.md#team-size-and-priority-controls) passed 20 Python tests, 260 search assertions, 126 Observatory assertions and Firefox checks. One solver satisfied both proof goals. A child strategy changed the dispatch order and a pending check prevented a redundant model request in a scripted repair. The [five interactive replays](/home/lain/reports/lain-swe-observatory/controls-2026-12-24/index.html) are local. Speed and resolution against Heuristic remain unmeasured for this version. No new benchmark, provider call, grade or deployment.

December 24, 09:42 CET. The [strategy and replay controls](2026-12-24-swe-observatory.md#strategy-inheritance-and-decision-replay) passed 16 Python tests, 109 Observatory assertions and Firefox checks with a simulated live feed. A child planner used the refutation count, retained selected source across sandbox boundaries and produced a checked edit. The historical graph still took 9.16× Heuristic’s time on the only shared success. No new benchmark, model calls, grades or hosted deployment.

December 24, 09:23 CET. [Exploratory search controls](2026-12-24-swe-observatory.md#exploratory-search-controls) passed 12 Python tests, 99 Observatory assertions and local Firefox checks. The same Lain network evaluated isolated SWE hypotheses and a vehicle-count puzzle. Live performance remains unmeasured. No new SWE run or grade.

December 24, 08:54 CET. Two [offline response checks](2026-12-24-swe-observatory.md#response-handling-after-the-pilot) passed. The SWE worker now keeps its turn history after an unsupported native tool response. The three historical outcomes are unchanged.

December 24, 07:25 CET. [Agent-authored SWE results](2026-12-24-swe-observatory.md#final-review-of-graph-2rum4eoy) are final for this attempt. The watchdog interrupted Sphinx at 07:20 CET. Django passed in 3h 02m 15s, taking 9.16× Heuristic’s 19m 53s on the only shared success. SymPy stopped on an unsupported model response. Both stopped cases are ungraded. The graph team had zero verified solves within two hours versus two for historical Heuristic. The private dashboard has the reconciled snapshot. No further benchmark was launched.

December 24, 02:10 CET. [Django](2026-12-24-swe-observatory.md#first-accepted-graph) compiled a live four-job graph after 484 seconds. The mapper started with verified tool continuations. The private dashboard now contains the graph. No grade yet.

December 24, 02:01 CET. Started the [agent-authored SWE pilot](2026-12-24-swe-observatory.md#agent-authored-pilot). The first Django architect request matched the private transport trace. No result yet.

December 24, 01:55 CET. Stopped the [fixed two-agent pilot](2026-12-24-swe-observatory.md#cancellation) on request before the first grade. No result from it enters the comparison.

December 24, 01:42 CET. The [live SWE pilot](2026-12-24-swe-observatory.md#dashboard-checkpoint) reached 20 model requests on Django. The direct completion monitor and local viewer are active. No official verdict yet.

December 24, 01:39 CET. The private dashboard was published with a local progress option. The [DDB pilot](2026-12-24-swe-observatory.md#live-three-issue-run) recorded 16 real requests on Django. Neither branch had submitted yet.

December 24, 01:33 CET. The [live SWE pilot](2026-12-24-swe-observatory.md#live-three-issue-run) started under the host watchdog. Both Django agents received Flash replies and executed offline Docker commands. Grading is pending.

December 24, 01:28 CET. [SWE DDB controls](2026-12-24-swe-observatory.md#ddb-solve-path) passed both branch retries and the driver integration check. Live preflight stopped before inference. No new scores.

December 24, 01:24 CET. Started a [SWE DDB integration check](2026-12-24-swe-observatory.md). The direct DDB and search suites passed 120 assertions.

December 24, 00:55 CET. The [three-issue SWE pilot](2026-12-24-swe-observatory.md) reproduced three historical verdicts. Median batch replay took 695 ms serially and 286 ms concurrently. No new solve or grade ran.

December 24, 00:43 CET. Started the [SWE Observatory comparison](2026-12-24-swe-observatory.md) against the frozen Verified 20 manifest.

December 24, 00:29 CET. [Lain Observatory](2026-12-24-observatory.md) completed four scripted source-world demonstrations and a 49-event computational replay. All 12 benchmark trials passed. The team median was 3195 ms with semantic capture and 2269 ms without it. Three focused suites passed 36 tests and 394 assertions. Firefox verified offline playback and local observation. The Flash probe received no model reply.

December 24, 00:24 CET. The [local Flash probe](2026-12-24-observatory.md) stopped at transport. TCP socket creation is denied. The local observation feed worked in Firefox.

December 24, 00:03 CET. Started the [observatory control](2026-12-24-observatory.md) with isolated Lain source worlds and semantic tracing.

December 23, 20:42 UTC. Completed the [guided search control](2026-12-23-guided-search.md). Three scripted replies produced one supported retry and a verified joint answer. The guided suite passed 49 assertions and the existing search suite passed 260. No live provider calls ran.

December 23, 20:39 UTC. Started the [model-guided search control](2026-12-23-guided-search.md) with scripted replies and the existing search cursor.

December 23, 19:40 UTC. Completed [composable search](2026-12-23-composable-search.md) through M7. The experiment passed 23 tests and 260 assertions. All 12 tutorial examples ran independently. Both Lain solvers matched six exhaustive oracles across 48 checked runs with zero withdrawals. The new implementation took more time and allocated more memory in every median comparison. The goal and improvement inputs were scripted.

December 23, 19:20 UTC. Started the [composable search experiment](2026-12-23-composable-search.md) after verifying the original solver digest and runtime pin.

December 23, 19:03 UTC. Cancelled the [opaque collection optimization](2026-12-23-world-search-profile.md) and removed it from both profiling runs. The solver and runtime are unchanged. The earlier measurements remain historical.

December 23, 18:57 UTC. The [world search profile](2026-12-23-world-search-profile.md) completed. Opaque policy collections reduced the Pythagorean median from 7.84 s to 4.51 s with the same search results. The stock solver took 3.31 s. The control is confined to the benchmark.

December 23, 18:06 UTC. The [standalone world and search experiment](2026-12-23-world-search.md) completed through M6. All 145 focused assertions passed. The Lain solver matched the reference and exhaustive answers on six fixtures with zero withdrawals. It took more time and allocated more memory on each fixture.

The question-rooted context prototype has run serial and interleaved real-model trials against a full-history control. The report records compiler and TTMS outcomes, question latency, and recognition plus answer costs. [Experiment and results](2026-11-26-dependency-context.md)

Updated 2026-11-14. Reviewed source: heuristic `00c1ead`; historical trials retain their own runtime pins. This document summarizes recorded evidence; no model or runtime test was rerun for this documentation update. [Design](DESIGN.md) · [Plan](PLAN.md) · [Issues](ISSUES.md).

## What exists

The harness has a working Lain-owned environment → model → compilation path and bounded demonstrations of executable reuse, discovery, source-based persistence, dependency-aware updates and repair. It is not yet a generally reliable long-horizon harness.

The following 12 groups are a documentation inventory, not equal-weight completion percentages. Eleven have implemented mechanisms and experimental evidence; the broader lifecycle/scaling group remains partial. Evidence ranges from controlled checks to real-model trials, as specified below.

| Capability | Evidence and qualification |
| --- | --- |
| Single Lain orchestrator and existing model worker | Real staged trials; historical host-controlled trials are not current-design acceptance |
| Environment-supplied context and capabilities | Real trials use lexical bindings; exact contents depend on the seed |
| Completed-response admission and receipts | Controlled and live evidence; rejected forms preserve successful prefixes |
| Sequential questions, history and reply connections | Arithmetic and print-shop sequences; supplied infrastructure is not agent construction of a complete conversation network |
| Value, output and immediate-edge inspection | Used by real repair trials; full causal provenance remains incomplete |
| Generated callable reuse | Five-question print-shop: 15 real calls, four retained-callable reuses, 84 numerical/dependency/mutation checks plus 9 stability/history and 8 integrity checks |
| Datalog discovery and composition | Real catalog and cumulative composition trials; no general hybrid semantic retrieval claim |
| Durable source restoration | Separate process restores selected source/dependencies; directed accumulation producer and consumer each report all 16 acceptance flags true, with conditional flags identified |
| Dependency-aware reuse | Thinking-enabled changed-policy trial 41/41; two earlier non-thinking trials 30/41 |
| Missing-output repair | Real correction 23/23, one provider correction after replayed setup; fresh three-call trial also 23/23 without repair |
| Semantic candidate validation/repair | Real correction 47/47 after replayed setup; fully fresh three-call integration 43/43 without repair |
| General lifecycle, scalability and long-term management | Partial mechanisms; sustained reliability, safe durable effect replay and long-horizon benefit not accepted |

These are successes under recorded conditions, often after failed attempts or context revisions. Do not aggregate assertions into a reliability rate or claim the full repository suite is green.

## Primary reports

- [Arithmetic and premise-supported networks](2026-11-06-arithmetic-reuse-and-premises.md).
- [Single-Lain five-question continuation](2026-11-10-autonomous-repair-experiment.md).
- [Catalog discovery](2026-11-10-catalog-discovery-experiment.md) and [cumulative composition](2026-11-10-cumulative-catalog-closures.md).
- [Source restoration](2026-11-10-durable-source-restoration.md) and [agent-directed durable accumulation](2026-11-11-agent-directed-durable-accumulation.md).
- [Missing-output repair](2026-11-11-missing-output-repair.md).
- [Dependency-aware catalog reuse](2026-11-13-dependency-aware-catalog-reuse.md).
- [Semantic validation and bounded repair](2026-11-13-semantic-validation-repair.md).

## Current cumulative-history pilot

[Compact report](2026-11-14-cumulative-history-pilot.md). Both the historical retained arm and the fresh-only rerun now have 3/3 correct outputs; neither produced a reusable callable. Cumulative reuse remains unproved. Earlier source/callable reuse remains demonstrated; this pilot asks a different question about less-guided reuse on benchmark questions.

Original system-only requests reproduced HTTP 400, `No user query found in messages.` Corrected Lain seeds add a user message from current-task. Controlled checks passed; the first corrected real attempt sent no recorded HTTP call and was ultimately stopped by the thermal watchdog. `corrected-2` is now terminal: retained produced three admitted correct answers (three HTTP 200 responses), but no reusable callable. Later requests contain earlier generated source. Fresh made no recorded HTTP call and rejected an incomplete response before source admission; idle timeout is likely but not definitively captured. Runner exit 0 does not override fresh child exit 1. The completion notification was received and reviewed; no restart. See the [pilot review](2026-11-14-cumulative-history-pilot.md#terminal-review--2026-11-15).

## Verification boundary

November 13 reports record focused session API (36 assertions), runtime composition (15), source-selection checks where applicable, and formatting/lint checks. These are recorded runs, not checks repeated today. Backend/editor CI is separate from harness acceptance. The old experimental kernel variant is reverted and not an accepted dependency.

The [November 8 evidence map](research-status-2026-11-08.md) preserves corrections to earlier conclusions and later additions. The [archived root README](historical-root-readme-2026-11-14.md) preserves early migration/behavior measurements; its old current-status language is superseded here.

## Completion notifier — November 14

The [small scheduler](../tools/scheduler/README.md) is deployed as a bounded user service attached to corrected-2. Compiled policy tests cover all 64 Boolean input combinations; notification warning/replay controls pass. A real finished-test receipt led to Lain selecting wake and the installed Codex CLI accepting a message with --resume, with no warning. The queued smoke event subsequently arrived as a new user-channel turn after the implementation turn ended; the agent read its receipts and updated these documents. This verifies deferred delivery and follow-up review for this thread. Enqueueing into an already idle/disconnected client and recovery across daemon restarts remain untested. Evidence is local under `/home/lain/reports/heuristic-scheduler-20261114/`.

## Shared-clock queue run — November 15

The [executable live-queue draft](../tools/scheduler/live_queue/README.md) passed a controlled run on 3c3f643: one real clock, three tasks (one appended through session extension), exactly three notification attempts, receipt acknowledgment, replay suppression, continued ticking and owner-close cleanup. Alert selection and queue traversal run in Lain; notifications use a recording capability. This draft is not deployed and does not establish durable queue lifecycle or long-run retention. The earlier deployed monitor remains unchanged.

## Real queue IO and lifecycle follow-up — November 15

[The full IO run](../tools/scheduler/live_queue/FULL-RUN.md) passed using real receipt files and one Codex CLI notification. Extension replay, duplicate queue entry and a fresh owner with saved acknowledgment caused no duplicate send; closed-owner callbacks were rejected. The queued self-test event subsequently arrived in this conversation and both receipts were reviewed. The shared-clock version remains undeployed. That map-list version retains completed watchers; the disposable-session map-task implementation below supersedes the earlier proposal, but does not remove parent queue nodes.

## Disposable task scopes — November 15

Implemented and tested [map-task](../tools/scheduler/map_task/README.md) on clean runtime `3c3f643`, without kernel edits. The final controlled run passed: one shared clock; four child sessions created/retired and listeners subscribed/unsubscribed; three expected alerts; no polling after retirement; extension replay and duplicate completed identity created no extra child; a late callback returned `:closed`; parent shutdown cleaned up an unfinished child. All four weak owner references and final network references cleared after explicit GC. Formatting/lint: zero errors/warnings. This is controlled IO, not a new real Codex delivery trial or deployment. Evidence: `/home/lain/reports/heuristic-scheduler-20261115/map-task-2/`.

### Plural operator name and parent GC boundary

The public operator is now [`map-tasks`](../tools/scheduler/map_task/runtime.lain).
This symbol-only rename does not change the measured child cleanup behavior or
add parent-entry GC; previous tests used the singular name. Code review found
whole-session retirement/replacement but no public selective graph deletion API.
Complete per-task reclamation requires changing ownership so parent per-task nodes
are disposable too, or a runtime scope-removal facility. Whole-parent replacement
would retire its clock and active effects, so it was not substituted silently.
Kernel remains unchanged; no deployment or new JVM run.

## Disk-backed map-tasks effect — November 15

The [disk-backed implementation](../tools/scheduler/disk_tasks/README.md) supersedes
the map-list prototype. One managed parent effect admits bounded child sessions
from a disk queue; Lain workers choose completion/deadline, notification and
acknowledgment. An acknowledged completion record is synced to disk before the
child is retired. Completed identities are checked on disk, not accumulated in a
RAM index or parent result cell. The queue producer is a capability, not per-task
parent source extension. Public session APIs only; kernel unchanged.

Final controlled test on runtime `3c3f643`: 10 completed tasks, parent unchanged at
595 graph nodes and 2 effect receipts, zero live sampled weak owners/networks.
A concurrent waiting task did not block a deadline alert. Fresh-owner completed
replay was suppressed; unfinished disk records were not automatically restarted.
Injected persistence failure retained the active task. Format/lint: 0 errors and
0 warnings. Guarded combined job exited 0, 50.240 s wall, 48.698 s CPU, 288.9 MiB
peak. Evidence: `/home/lain/reports/heuristic-scheduler-20261115/disk-tasks-2/`.

This is controlled IO, not real notification integration or deployment. Remaining
gates: real durable notification adapter; process-kill/restart and reconciliation
tests; coordinated multiprocess producers; queue fairness and disk retention;
long-lived active-task growth and sustained-load measurements. Directory iteration
is not FIFO, concurrency defaults to four, diagnostics retain 16 samples. No claim
of whole-JVM bounded memory or exactly-once external delivery.

## Production replacement — November 15

The [single-writer disk scheduler](../tools/scheduler/disk_tasks/README.md) now has
real notification integration and deployment acceptance tests. Producers submit
immutable inbox requests; one effect executor owns queue changes. Priority then
admission-time ordering is explicit. Lain workers renew after 900 seconds, keeping
notification claims on disk and leaving the shared clock alive. Completed records
are intentionally retained, not deleted; six tasks measured 3,024 logical bytes
for archive plus replay records (504 bytes/task; 8 KiB/task filesystem allocation).

Tests passed: ten producer processes yielded six unique ordered deliveries; fresh
processes suppressed completed replay; SIGKILL during a synthetic send quarantined
the task; explicit operator-confirmed reconciliation completed it without resend.
Two controlled renewals produced one eventual alert. Parent remained 595 nodes /
2 receipts, and sampled retired networks were collected. Python Ruff and Clojure
format/lint passed. One real Codex smoke queued message
`01a1dcb9-aba0-75c3-8f00-1378658ae815` with exit 0 and no warning, persisted the result
and retired the child. The queued self-test subsequently arrived in this conversation and its recorded result was reviewed. This confirms delivery and follow-up in this thread, not disconnected-client or daemon-restart recovery.

The replacement service uses the same name, `heuristic-experiment-scheduler.service`,
with config `/home/lain/.local/state/lain-scheduler/config.json`. It monitors only;
no experiment-launch capability. The previous pilot is finished and not requeued.
Deployment health/result and backup unit are under
`/home/lain/reports/heuristic-scheduler-20261115/deployment/`. Read its result.json
for confirmed service state; pre-deployment historical sections above are superseded.

Remaining operational boundaries: ambiguous external delivery still needs verified
operator evidence; finite tests do not prove lifetime reliability or power-loss
behavior; priority can starve low-priority work; large backlogs and slow IO add
latency. Disk records deliberately grow. No kernel changes, commits or pushes.

## Lain ingress and separate observers — November 15

[The reactive scheduler](../tools/scheduler/reactive_scheduler/README.md) adds actual
`receive-tasks` and `observe-scheduler` networks while reusing the task runner.
New commands are versioned values from `inbox:subscribe`; Lain connects them to
`queue:enqueue`, then its admission receipt to `inbox:acknowledge`. Native runner
polling no longer reads/admit the inbox. The write effect waits for the exclusive
runner lease. `map-tasks` still selects the registered `:watch-task` Lain module;
it is not an arbitrary closure-taking operator.

Independent queue/runtime observation streams connect to `log:append`. Logs are
immutable JSON event files under `/home/lain/.local/state/lain-scheduler/queue/log/`.
A compiled negative control kept a request untouched without ingress; adding the
network admitted it. Attaching observers later drained prior events. An injected
sink failure did not stop a task. Command replay and duplicate-runner rejection
passed. The real smoke logged runtime-start, queue-admission, worker-create and
worker-retire, and queued one Codex message without warnings.

Retention is explicit: ten further tasks kept the warmed graph at 1459 nodes but
raised receipts from 11 to 61. Post-GC heap grew about 0.5 MB in this short controlled
run (not a long-run slope); serialized network growth was about 0.85 MB. Per user
preference, this small live history and disk records are retained; no bounded-parent
history claim. Observer failure retains the event until restart. Worker renewal,
priority among admitted tasks, durable replay and manual ambiguity reconciliation
remain unchanged.

Evidence: `/home/lain/reports/heuristic-scheduler-20261115/ingress-final/`,
`ingress-lease/`, `ingress-real/`. Formatting/lint, concurrent producers, fresh-process
replay and crash/reconciliation checks passed. Deployment health/rollback is in
`ingress-deployment/`; the previous disk scheduler is preserved. No experiment
launch/restart, kernel change, commit or push.

The ingress self-test event subsequently arrived in this conversation. Its successful receipt and four observer events were reviewed; production status showed an advancing clock, zero active tasks, and no scheduler/observer errors. This confirms follow-up delivery in this thread, not universal recovery guarantees. No experiments were launched or restarted.

## Fresh-only pilot follow-up — 2026-11-15T06:24:49.404387+00:00

The user authorized one fresh-arm rerun using the same corrected seed and settings.
It was registered as `lain-test-b0893239ea334e73b58ff95b0552ca6c.service`. The initial
idle-wait checkpoint is superseded by the completed terminal review below.
Per-call idle timeout is six hours instead of fifteen minutes; a separate copied
probe driver allows nineteen hours for the arm, preserving the ten-minute HTTP
timeout and all generation settings. The wrapper now records full exceptions from
both idle wait and transport. The harness/seeds remain byte-identical to corrected-2.

Retained will not be rerun: its historical 3/3 correct result is the comparison arm.
It produced no reusable callable; q1/q2 constructed separate networks, so cumulative
reuse is not yet shown. Evidence and automatic side-by-side report:
`/home/lain/reports/heuristic-cumulative-20261114/fresh-rerun-20261115/`.
The deployed Lain scheduler watches the terminal receipt. No automatic retry,
watchdog reset, kernel/heuristic implementation change, commit or push.

## Fresh-only pilot terminal review — November 15

The single authorized fresh rerun completed: three HTTP 200 responses with `stop`,
three admitted results, answers 3611 / 89 / UNKNOWN, 3/3 correct, zero reusable
callables, clean owner closure. Historical corrected-2 retained also had 3/3 correct
and zero reusable callables; it was not rerun. Retained q1/q2 built separate networks.
Thus correctness is demonstrated for both arms, but cumulative callable reuse and
a retained-history benefit are **not** demonstrated. The earlier fresh failure
remains a separate no-call attempt.

Seed/harness hashes and recorded generation settings were independently verified
unchanged. Six-hour idle limits and full exception capture were installed; no
exception occurred. Job receipt: exit 0, not interrupted, 12 min 19.995 s wall,
56.279 s client CPU, 432.5 MiB peak client memory. These exclude server resources;
noncontemporaneous arm timings are not a performance comparison.

Side-by-side report:
`/home/lain/reports/heuristic-cumulative-20261114/fresh-rerun-20261115/RESULTS.md`.
The scheduler delivered the terminal event and receipts were reviewed. No additional
attempt, restart, kernel change, commit or push. Next scientific question is whether
a task/context elicits a reusable abstraction; no new experiment is authorized here.


## Staged cumulative pilot — November 15

Staged pilot prepared; controlled two-arm wiring check running. Real-provider acceptance pending. No 150-item run launched. Evidence and executable Lain: [/home/lain/reports/heuristic-cumulative-20261114/staged-20261115](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/README.md).

Checkpoint 2026-11-15T08:50:17.768948+00:00: controlled retained/fresh checks passed (nine stages each; shared versus separate callable identities verified). Real-Qwen two-arm pilot launched as `lain-test-5b43220bebde45628f6a4dad4867c960.service`; acceptance and scale gate pending.


## Staged pilot terminal review — November 15

Staged pilot terminated unsuccessfully: retained 7/9 calls, fresh 5/9; all HTTP 200/stop. Planning format failed at retained q3 analysis and fresh q2 generalization. No 150-item run launched. See [reviewed evidence](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/RESULTS.md). Prior running checkpoints are superseded.


## Print-shop scale campaign — November 16

Print-shop scale campaign prepared; retained/fresh controlled compatibility checks running. Real campaign not started yet. Planned 150 questions per arm in 30 independent five-question episodes. [Frozen plan and evidence](/home/lain/reports/heuristic-printshop-scale-20261116/PLAN.md).

Scale checkpoint: control run active (known first quote 212.76 observed); historical saved source matches copied baseline. Lain scheduler completion review registered. Real 150-question-per-arm campaign has not yet started. [Checkpoint](/home/lain/reports/heuristic-printshop-scale-20261116/CHECKPOINT.md).


### Scale launch checkpoint — November 16

Compatibility controls passed (retained 5/5 quotes, four later callable reuses; fresh 1/1; all fields/premises correct). Real campaign launched at 2026-11-16T00:04:35.966877+00:00 as `lain-test-eabf07756a6f4dcc9c7c59d2dac3953c.service`. 150 questions per arm, 30 five-question episodes; real acceptance pending. [Evidence](/home/lain/reports/heuristic-printshop-scale-20261116/CHECKPOINT.md). Earlier prepared/control-running checkpoints are superseded.


## Print-shop scale terminal review — November 16

Print-shop scale stopped early on evaluator EDN parsing after 92 evaluated / 93 executed sessions; no watchdog interruption. Real retained reuse observed in 33 later rounds across 10 episodes. Matched correctness: retained 49/75, fresh 60/75. No restart; launch/running checkpoints superseded. [Reviewed report](/home/lain/reports/heuristic-printshop-scale-20261116/RESULTS.md).


## Pi model extension — November 16

Separate Pi model session extender implemented and controlled checks passed. Small direct-versus-Pi five-question comparison launched at 2026-11-16T22:06:23.381399+00:00; real results pending. See [implementation and evidence](2026-11-16-pi-model-extension.md).


## Pi comparison terminal review — November 17

Pi comparison completed and reviewed: direct 5/5 correct, four later quote-pricing reuses, one implementation repair. Pi made six successful inspection calls but stopped at question-one generalization on string ":construct" instead of keyword :construct; no source admitted. No improvement demonstrated; no rerun. [Full evidence](/home/lain/reports/heuristic-pi-20261116/RESULTS.md). Previous running checkpoints are superseded.

## Queryable context — November 17 checkpoint

Partial draft only; [report](2026-11-17-queryable-context.md). Storage/inspection
extensions and controlled tests are written. The watchdog launcher could not
connect to the systemd user bus from this sandbox (exit 2); no JVM or Qwen call
started. Static delimiter and shell syntax checks are not runtime verification.
Full context-cycle implementation and acceptance remain incomplete.

### Queryable context resumed — November 17

The host-access block is resolved. Four controlled storage/inspection tests pass
30 assertions; the new Lain context policy is undergoing controlled integration
checks. Initial policy installation exceeded its 30-second propagation allowance.
No Qwen acceptance trial yet. [Checkpoint](2026-11-17-queryable-context.md).

Request preparation now passes a compiled controlled check (`checks-17`), with
archive-before-count and no provider calls. Full attempt/cycle checks and real
Qwen acceptance remain pending; prior failed diagnostics are preserved in the
[dated report](2026-11-17-queryable-context.md).

Complete task/index cycle passes focused check 23 (5 assertions). Full controlled
suite and a new evicted-source/live-callable retrieval check are running in
check 25. The composition now has one shared model input, with per-attempt
lexical environments and immutable stage snapshots. No Qwen call yet.

Check 25 passed all 12 controlled tests / 53 assertions. Check 26 verifies the
remaining compiled chunk/pagination and stale-reference cases. Real Qwen
preparation remains gated on tokenizer verification; no provider call yet.

Controlled gates pass: check 28 (14 tests / 60 assertions) and check 29
(positive/forged-index controls, 2 tests / 8 assertions). Serving-tokenizer
preflight is now running under the watchdog; real preparation is queued after it.

Tokenizer calibration passed (30 measured = 30 provider input tokens). Initial
HTTP/2 observation failure is preserved; HTTP/1.1 adapter matches the established
model transport. Shared Qwen preparation is now running, with no comparison
continuations started yet.

Shared preparation succeeded: correct initial quote, valid index with one
correction, 3 provider calls. Indexed continuation condition is now running
from source replay in its own session. Full-history and two ablations remain.

Indexed condition failed terminally on continuation 1: truncated first response,
then an incorrect-arity application in its sole correction caused host failure.
Continuations 2–4 were unreached; indexed acceptance is not met. Full-history
control is running independently. No indexed restart.

Full-history control completed: 1/4 continuation quotes correct, 3 budget
rejections, 9 new provider calls; all sent requests within budget. Continuation
indexing succeeded for 2/4. First targeted ablation is running in an empty prior
context; the second follows serially. Indexed acceptance remains failed.

First ablation completed: unresolved quote, valid index, 2 provider calls and no
repairs. Second ablation (final composition question) is now running without
prior evidence/callable access. Cost/reuse reconciliation and final regressions
follow after it; no more real trials are planned in this pilot.

All planned Qwen runs are terminal. Final ablation: unresolved, invalid index,
4 calls and two bounded corrections. Regression checks and offline evidence/cost
reconciliation are in progress. No further generation or trial restart planned.

## Queryable context final — November 17

Implementation and controlled verification are complete; **real indexed acceptance
failed**. [Final report](2026-11-17-queryable-context.md).

- Shared preparation: correct initial quote and valid index after one correction.
- Indexed: first continuation failed after its one correction; three later tasks
  were unreached. No restart and no successful omitted-evidence recovery.
- Full history: one correct continuation with measured original-callable reuse;
  three quote requests were refused at the 12,000-token input boundary.
- Ablations: both unresolved; the first indexed successfully, the second did not.
- Context checks 14/60, focused index checks 2/8, and catalog/HTTP regressions 5/30
  all pass. Tokenizer/provider counts agree. Every sent prompt stayed in budget.
- All runs are terminal and closed. Failure reconciliation and cost/reuse analysis
  are complete. Twenty task/preparation Qwen calls plus one calibration call;
  no performance or reliability benefit established. LifelongAgentBench stays paused.

No commit, push, deployment or kernel change. Frozen sources, failed controls,
HTTP records, immutable archives and source/reuse observations remain in
[/home/lain/reports/heuristic-context-20261117](/home/lain/reports/heuristic-context-20261117).

## Context prompt repair — November 18

See [repair and verification](2026-11-18-context-prompt-repair.md). Prompt feedback,
history wording and operation examples were corrected. Focused checks passed
(16 tests / 67 assertions, plus 1 test / 4 assertions after stronger reuse wording).
The first Qwen diagnostic retrieved omitted source and delivered $533.30 with a
valid index but rebuilt arithmetic. The second exhausted retrieval; no callable
reuse is demonstrated. Full acceptance and performance benefit remain unproved.
Remaining work: explicit retrieval allowance in the model environment, reliable
retention of agent-selected evidence, query/index contract compliance, and late
application-error containment through public session surfaces. Then repeat the
matched sequence; LifelongAgentBench remains paused.

The [2026-11-21 planner delegation pilot](2026-11-21-planner-delegation.md) observed recognition with zero dispatches for the explanatory task, followed by two concurrent implementation calls for the executable task. Invoice-dependent verification worked, with one advertised pricing interpretation missing from the planner's candidates.

The described-link trial completed in four scripted and four live sessions. Selected context passed 6/6 serial and 3/6 overlapping roots. All scripted historical-reference checks passed. [Stored descriptions and measurements](2026-11-26-dependency-context.md#stored-descriptions-for-dependency-links)

The xhigh trace trial finished at 19:36 UTC on 26 November. With the matching Pi Flash profile’s 32,768 completion-token allowance, all 24 live roots passed. All 48 returned traces passed checksum verification. One full-history selector exhausted the cap before the answer stage recovered. [Trial record](2026-11-26-dependency-context.md#pi-budget-xhigh-trace-trial)

Lain reused her original functions, selected the applicable tariff and cited the supporting records on all 18 scored answers. Dependency selection took 12 calls for six answers and used more generated tokens than full history. [Run and evidence](2026-11-26-reuse-context.md)
