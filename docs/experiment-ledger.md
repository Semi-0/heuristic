# Heuristic and Wired Chat experiment ledger

Inventory checked 2026-12-16 at 11:16 CET. **100 documented study-level rounds started** from November 4 through December 16, 2026. **74** are Heuristic studies outside Wired and **26** are Wired program studies. The Wired total includes **19** studies in the goal-dispatch and team-orchestration sequence starting with SymPy 13480. The latest of those is in progress.

One row is one identifiable study or campaign with evidence of execution and its own research question, comparison, or separately reported follow-up. Count a study once even when both systems participate. A study can contain several model arms, tasks, stages, repeated trials, unsolved submissions, or tuning retries. Functional live-chat studies count and are labeled. This is a conservative inventory across the Heuristic worktrees, local experiment scorecards and benchmark reports. Some notes group multiple protocols. Earlier records do not supply one common identifier for every chat, so the all-time individual-run total remains unknown.

## Latest benchmark

At 11:16 CET the three-project Flash replication had **1/12 planned arms started, 0 frozen, 0/6 pairs scored**. The latest recorded arm was Almanac solo, repetition 1. This campaign contributes one study to the total as soon as its first real arm starts. [Current checkpoint](/home/lain/reports/wired-flash-goal-replication-20261216/progress-monitor/latest.json) · [Protocol](/home/lain/projects/wired-qwen4-workers/benchmarks/goal-replication/README.md)

At 13:09 CET the thermal watchdog stopped the first Almanac team attempt. The solo was frozen, zero pairs were scored and the team retry was queued for normal admission. [Preserved attempt](/home/lain/reports/wired-flash-goal-replication-20261216/1-almanac/team/attempt-001/excluded.json)

## Updating the record

Append a row under the relevant table using the next unused H or W number. Record the date, question, unit of comparison and a receipt showing real execution. Use the same ID for repairs, replays or reused baselines of that study and link the original attempt. Add a row when a fresh study starts, then update the totals above. When the current campaign ends, replace its dated snapshot with its final number of frozen arms, paired scores and a link to verification.

## Heuristic studies outside Wired

| ID | Date | Study | Scope or outcome | Record |
|---|---|---|---|---|
| H001 | 2026-11-04 | First live model I/O | Reply admission and semantic trace. | [Evidence](2026-11-04-first-model-io-experiment.md) |
| H002 | 2026-11-06 | Arithmetic reuse and inventory premises | Multi-turn reuse and premise revision. | [Evidence](2026-11-06-arithmetic-reuse-and-premises.md) |
| H003 | 2026-11-06 | Generalization across problems | Related questions and reusable operators. | [Evidence](2026-11-06-generalize-reuse-experiment.md) |
| H004 | 2026-11-06 | Look-back instruction | Retrieval and reuse across questions. | [Evidence](2026-11-06-lookback-reuse-experiment.md) |
| H005 | 2026-11-06 | Optional partial networks | Three fresh real-model trials. | [Evidence](2026-11-06-partial-network-experiment.md) |
| H006 | 2026-11-06 | Structured print-shop inputs | Live behavior and a scripted baseline. | [Evidence](2026-11-06-printshop-struct-experiment.md) |
| H007 | 2026-11-06 | Analysis before implementation | Strict phase-order treatment. | [Evidence](2026-11-06-printshop-strict-procedure.md) |
| H008 | 2026-11-06 | Diagnostic feedback | Adds corrective information to the strict treatment. | [Evidence](2026-11-06-printshop-diagnostic-feedback.md) |
| H009 | 2026-11-07 | Runtime composition | Fresh provider trial after separating the runtime. | [Evidence](2026-11-07-clear-runtime-composition.md) |
| H010 | 2026-11-07 | Recovery from environment feedback | Live run and controlled comparison. | [Evidence](2026-11-07-environment-recovery-experiment.md) |
| H011 | 2026-11-07 | Requiring executable checks | Measures model-written tests. | [Evidence](2026-11-07-executable-checks-experiment.md) |
| H012 | 2026-11-07 | Inspection examples and response format | Three fresh trials. | [Evidence](2026-11-07-inspection-context-experiment.md) |
| H013 | 2026-11-07 | Explicit inventory planning | Three two-stage trials. | [Evidence](2026-11-07-planned-inventory-experiment.md) |
| H014 | 2026-11-07 | Three-stage interface generalization | Corrected three-session condition. | [Evidence](2026-11-07-three-stage-generalization-experiment.md) |
| H015 | 2026-11-07 | Three-stage print-shop transfer | Includes the continuation under the restored runtime. | [Evidence](2026-11-07-three-stage-printshop-experiment.md) |
| H016 | 2026-11-08 | Runtime and dependency recovery variants | Includes a provider trial. The tested kernel variant was subsequently reverted. | [Evidence](2026-11-08-runtime-and-dependency-recovery-fixes.md) |
| H017 | 2026-11-10 | Autonomous repair | Fresh trials and repair controls. | [Evidence](2026-11-10-autonomous-repair-experiment.md) |
| H018 | 2026-11-10 | Catalog discovery and reuse | Real-model discovery against an accumulated catalog. | [Evidence](2026-11-10-catalog-discovery-experiment.md) |
| H019 | 2026-11-10 | Cumulative catalog closures | Real-model database and closure task. | [Evidence](2026-11-10-cumulative-catalog-closures.md) |
| H020 | 2026-11-10 | Durable source restoration | New run reconstructs saved executable source. | [Evidence](2026-11-10-durable-source-restoration.md) |
| H021 | 2026-11-11 | Agent-directed durable accumulation | Model selects the restoration root. | [Evidence](2026-11-11-agent-directed-durable-accumulation.md) |
| H022 | 2026-11-11 | Repair of missing outputs | Bounded repair with provider-generated work. | [Evidence](2026-11-11-missing-output-repair.md) |
| H023 | 2026-11-13 | Dependency-aware catalog reuse | Tests reuse after a policy changes. | [Evidence](2026-11-13-dependency-aware-catalog-reuse.md) |
| H024 | 2026-11-13 | Semantic validation and repair | Includes a real repair against a replayed failure. | [Evidence](2026-11-13-semantic-validation-repair.md) |
| H025 | 2026-11-14 | Cumulative history | Includes the fresh-only follow-up recorded in the same study. | [Evidence](2026-11-14-cumulative-history-pilot.md) |
| H026 | 2026-11-15 | Shared production-cost relation | One real attempt per arm with three cases each. | [Evidence](/home/lain/reports/heuristic-reuse-20261115/RESULTS.md) |
| H027 | 2026-11-16 | Pi versus direct model transport | Backend comparison using the print-shop episode. | [Evidence](2026-11-16-pi-model-extension.md) |
| H028 | 2026-11-16 | Scaled print-shop study | 93 sessions ran and 92 were evaluated before the evaluator failure. | [Evidence](/home/lain/reports/heuristic-printshop-scale-20261116/RESULTS.md) |
| H029 | 2026-11-17 | Queryable context | Live negative pilot retained. | [Evidence](2026-11-17-queryable-context.md) |
| H030 | 2026-11-18 | Context prompt repair | Fresh follow-up to the queryable-context pilot. | [Evidence](2026-11-18-context-prompt-repair.md) |
| H031 | 2026-11-21 | Delegation under ambiguity | Optional scoped assignment ports. | [Evidence](2026-11-21-planner-delegation.md) |
| H032 | 2026-11-22 | General planner and durable notes | Environment-defined roles and pricing tasks. | [Evidence](2026-11-22-general-planner.md) |
| H033 | 2026-11-22 | Voluntary planner observation | Also includes the changed sampling condition. | [Evidence](2026-11-22-optional-planner-observation.md) |
| H034 | 2026-11-22 | Planner audit of the Lain guide | Tests evidence, assignments and compiler checks. | [Evidence](2026-11-22-planner-guide-audit.md) |
| H035 | 2026-11-25 | Observing a changed binding | Includes the same-binding comparison. | [Evidence](2026-11-25-context-history.md) |
| H036 | 2026-11-25 | Planner choice of CLI | Budget and repair variants retained in this study. | [Evidence](2026-11-25-planner-cli-results.md) |
| H037 | 2026-11-26 | Compiler diagnostics and repair | Offline audit verifies the real follow-up. | [Evidence](2026-11-26-compiler-reader.md) |
| H038 | 2026-11-26 | Question-rooted dependency context | Includes the indexed, described, thinking-budget and Pi variants reported together. | [Evidence](2026-11-26-dependency-context.md) |
| H039 | 2026-11-26 | Tool reuse under selected context | Compares archive use and retrieval time. | [Evidence](2026-11-26-reuse-context.md) |
| H040 | 2026-11-26 | Soul self-compaction and recovery | Umbrella record includes the twelve retrieval rounds and lineage, session and CLI variants. | [Evidence](2026-11-26-self-compaction.md) |
| H041 | 2026-11-26 | Hosted editor import and chat | Saved-file import and two-turn Flash recall in the browser. | [Evidence](model-io.md) · [Receipt](/home/lain/reports/heuristic-editor-20261126/reply.log) |
| H042 | 2026-11-26 | Native chat widget and context | Live two-turn recall with the native textbox and a stale-token check. | [Evidence](model-io.md) · [Receipt](/home/lain/reports/heuristic-editor-native-20261126/browser.log) |
| H043 | 2026-11-26 | Executable replies in the editor | Generated network evaluated to 25 and then to 58 on a new input in the same session. | [Evidence](model-io.md) · [Receipt](/home/lain/reports/heuristic-editor-execution-20261126/browser-execution.log) |
| H044 | 2026-11-26 | File-backed editor prompts | Fresh browser session tested the externalized prompt and generated network. | [Evidence](model-io.md) · [Receipt](/home/lain/reports/heuristic-editor-prompts-20261126/final-packet.log) |
| H045 | 2026-11-26 | Queued chat chronology | Compared sequential and queued live turns and retained their order. | [Evidence](model-io.md) · [Receipt](/home/lain/reports/heuristic-editor-chronology-20261126/queue.json) |
| H046 | 2026-11-26 | Inline tools and CLI feedback | Live file, compiler and shell operations with a separate CLI feedback receipt. | [Evidence](model-io.md) · [Receipt](/home/lain/reports/heuristic-editor-inline-tools-20261126/cli-feedback.json) |
| H047 | 2026-11-27 | Active prompting and action plans | Includes the stopped pilot and the four-way factorial. | [Evidence](/home/lain/projects/heuristic-context-attention/docs/2026-11-27-active-prompt.md) |
| H048 | 2026-11-27 | Autocomplete project across context policies | Four successive tickets per arm. Pilot work kept with the scored release. | [Evidence](/home/lain/projects/heuristic-context-attention/docs/2026-11-27-autocomplete-project.md) |
| H049 | 2026-11-27 | Context-policy crossover | Direct and mixed lookups at different history depths. | [Evidence](/home/lain/projects/heuristic-context-attention/docs/2026-11-27-context-crossover.md) |
| H050 | 2026-11-27 | Reranker and answering policy | Includes 0.6B, 4B and routing conditions. | [Evidence](/home/lain/projects/heuristic-context-attention/docs/2026-11-27-reranker.md) |
| H051 | 2026-11-27 | Chronological agent loop | Independent experiment following the context-policy pilots. | [Evidence](/home/lain/projects/lain-subworld-study/docs/2026-11-27-chronological-agent-loop.md) |
| H052 | 2026-11-27 | Isolated editor subworld | Live editor, forked contexts and controller results. | [Evidence](/home/lain/projects/lain-subworld-study/docs/2026-11-27-editor-subworld.md) |
| H053 | 2026-11-27 | Main editor world switching | Stopped launch retained under its own question. | [Evidence](/home/lain/projects/lain-subworld-study/docs/2026-11-27-main-editor-worlds.md) |
| H054 | 2026-11-27 | Model revision of a print-shop policy | Tests a generated network against development and unseen inputs. | [Evidence](/home/lain/projects/lain-subworld-study/docs/2026-11-27-printshop-revision-policy.md) |
| H055 | 2026-11-27 | Simple jobs in a fresh editor session | Started after the earlier world-switch experiment stopped. | [Evidence](/home/lain/projects/lain-subworld-study/docs/2026-11-27-simple-editor-jobs.md) |
| H056 | 2026-11-27 | Subworld implementation speed | Five sequential solves of an autocomplete ticket. | [Evidence](/home/lain/projects/lain-subworld-study/docs/2026-11-27-subworld-speed.md) |
| H057 | 2026-11-28 | Five order batches in a live world | One continuing editor session. | [Evidence](/home/lain/projects/heuristic-live-printshop-five/docs/2026-11-28-live-printshop-world.md) |
| H058 | 2026-11-28 | Single supervised child rewrite | Baseline child and revised child in a live editor. | [Evidence](/home/lain/reports/supervised-child-once/REPORT.md) |
| H059 | 2026-11-28 | Five supervised child rewrites | Five child-description trials. | [Evidence](/home/lain/reports/supervised-child-five/REPORT.md) |
| H060 | 2026-11-28 | Autonomous child-policy repairs | Five development pairs plus held-out checks. | [Evidence](/home/lain/reports/repair-world-five/REPORT.md) |
| H061 | 2026-11-28 | Journal-composed child context | Three development rounds and a held-out reuse. | [Evidence](/home/lain/reports/context-composition/REPORT.md) |
| H062 | 2026-11-28 | Six-project policy pilot | Repeated policy revisions on common development checkpoints. | [Evidence](/home/lain/reports/six-project-pilot/REPORT.md) |
| H063 | 2026-11-30 | Six-project follow-up from v5 | Separate follow-up with development, validation and holdout receipts. | [Evidence](/home/lain/reports/six-project-18-from-v5/results.json) |
| H064 | 2026-12-01 | Context selection and routing | Paired tasks, later stock-publisher probes and feedback variants. | [Evidence](2026-12-01-context-attention.md) · [Seed-101 replayed table](/home/lain/reports/wire-reply-context-20261202/scores.json) |
| H065 | 2026-12-01 | Live editor context composition | Includes the live gating test in the existing Soul conversation. | [Evidence](2026-12-01-editor-composition.md) |
| H066 | 2026-12-01 | Editing the intake policy | Includes incident-routing feedback and its held-out tests. | [Evidence](2026-12-01-intake-policy.md) |
| H067 | 2026-12-02 | Saving and cold-loading a world policy | Separate cold-load task with its own trial receipt. | [Evidence](/home/lain/reports/lain-disk-world-20261202-live/trial.json) |
| H068 | 2026-12-02 | Dependency and overlapping requests | Compares full and selected context in overlapping and serial conditions. | [Evidence](/home/lain/reports/wire-reply-dependency-20261202/exit.json) |
| H069 | 2026-12-03 | SWE-EVO milestone 1 | Three upstream release-note tasks with Plain and Heuristic arms. | [Evidence](2026-12-03-swe-evo.md) |
| H070 | 2026-12-04 | Requests recovery rerun | Fresh recovery condition for Requests 2.27.1. | [Evidence](2026-12-04-requests-recovery.md) |
| H071 | 2026-12-04 | Two-hour SWE-EVO comparison | Separate budgeted study between milestone 1 and the Requests recovery rerun. | [Evidence](/home/lain/experiments/swe-evo-2h/results.md) |
| H072 | 2026-12-05 | SWE-bench Verified 20-issue campaign | 17 graded pairs in the final scorecard. Plain has 17 grades and Heuristic 19. | [Evidence](2026-12-05-swe-bench-verified-20.md) · [Final scorecard](/home/lain/experiments/swe-verified-20/scorecard.json) |
| H073 | 2026-12-08 | GX10 Qwen4 capability baseline | Three tasks with a 4,096-token call budget. | [Evidence](/home/lain/reports/qwen4-heuristic-gx10/summary.json) |
| H074 | 2026-12-09 | Qwen4 single versus delegated Heuristic | Three fixtures by two configurations. | [Evidence](/home/lain/projects/heuristic-context-attention/docs/2026-12-09-gx10-qwen4.md) |

## Wired Chat and team orchestration

W001–W007 cover adapter behavior, chat reliability and concurrent independent issues. The goal-dispatch sequence begins at W008. Configurations vary across the series, including headless operation, agent budgets, tool feedback and dispatch policy. Only the stated matched arms share the comparison protocol.

| ID | Date | Study | Scope or outcome | Record |
|---|---|---|---|---|
| W001 | 2026-12-07 | Native coding adapters in Wired | Live chat API fixture for Codex, Pi Flash and Heuristic. | [Evidence](2026-12-07-native-adapters.md) |
| W002 | 2026-12-07 | Shared native session | Two Wired commands reused a live worker and retained context. | [Evidence](2026-12-07-shared-session.md) |
| W003 | 2026-12-09 | Three concurrent Wired workers | Three independent assignments dispatched by Main. | [Evidence](/home/lain/reports/qwen4-wired-concurrent-20261209/REPORT.md) |
| W004 | 2026-12-09 | SWE5 original launch | Interrupted. Ten Flash issue submissions graded across two configurations. | [Evidence](/home/lain/reports/wired-swe5-20261209/REPORT.md) |
| W005 | 2026-12-09 | SWE5 repaired launch | 20 issue submissions graded in four configurations. Qualification chats tracked separately. | [Evidence](/home/lain/reports/wired-swe5-repair-20261209/REPORT.md) |
| W006 | 2026-12-11 | Chat reliability | Live root, worker dispatch and resume checks plus offline controls. | [Evidence](/home/lain/reports/wired-chat-reliability-20261211/verification.json) |
| W007 | 2026-12-11 | SWE5 reliability repeat | User-stopped. Seven issue submissions graded. | [Evidence](/home/lain/reports/wired-swe5-reliability-20261211/REPORT.md) |
| W008 | 2026-12-11 | Same-issue SymPy team comparison | Four conditions on SymPy 13480. | [Evidence](/home/lain/reports/wired-lain-team-sympy-20261211/REPORT.md) |
| W009 | 2026-12-12 | SWE-bench goal pilot | Eight independently graded submissions across two issues and two models. | [Evidence](/home/lain/reports/wired-goal-pilot-20261212/RESULTS.md) |
| W010 | 2026-12-12 | One native Heuristic dispatch wave | One scored Django episode. Stopped longer-budget retry retained in this round. | [Evidence](/home/lain/reports/wired-heuristic-round-20261212/RESULTS.md) |
| W011 | 2026-12-12 | Described goal dispatch prototype | Native and revised planner attempts recorded. Revised goal rejected. | [Evidence](/home/lain/reports/wired-goal-dispatch-20261212/revised/planner/events.jsonl) |
| W012 | 2026-12-12 | Private world goals | Live Flash planning round, two workers and separate replays. | [Evidence](/home/lain/reports/wired-world-goals-20261212/RESULTS.md) |
| W013 | 2026-12-12 | Four native Django repairs | Four fresh conditions under the same grader. | [Evidence](/home/lain/reports/wired-heuristic-four-20261212/RESULTS.md) |
| W014 | 2026-12-12 | Django preservation goal | Four fresh treatments compared with prior artifacts. | [Evidence](/home/lain/reports/wired-preservation-django-20261212/RESULTS.md) |
| W015 | 2026-12-12 | Django specialist routing | Six submissions across flat, forced and selective routing. | [Evidence](/home/lain/reports/wired-role-routing-20261212/RESULTS.md) |
| W016 | 2026-12-12 | Multi-release dependency scheduler | Four arms, three release stages per arm. | [Evidence](/home/lain/reports/wired-native-project-20261212/RESULTS.md) |
| W017 | 2026-12-13 | Residual goal dispatch | One live release-three episode and reviewer feedback diagnostics. | [Evidence](/home/lain/reports/wired-residual-dispatch-20261213/RESULTS.md) |
| W018 | 2026-12-14 | Same-session reviewer feedback | One native reviewer, two turns. Deadline outcome retained. | [Evidence](/home/lain/reports/wired-review-loop-20261214/RESULTS.md) |
| W019 | 2026-12-14 | Generalized review dispatch | Two fresh model team arms across three stages. Four historical comparator arms. | [Evidence](/home/lain/reports/wired-general-review-20261214/RESULTS.md) |
| W020 | 2026-12-14 | BITS graph scheduling | Eight main arm rows and follow-up diagnostics. Shared planning charges are identified in the report. | [Evidence](/home/lain/reports/wired-packet-decoder-20261214/RESULTS.md) |
| W021 | 2026-12-15 | Database development and transfer | Nine published condition rows. Shared plans and excluded harness attempts stay within this campaign. | [Evidence](/home/lain/reports/wired-shopify-20261215/RESULTS.md) |
| W022 | 2026-12-15 | Two-hour Flash Shopify repeat | One fresh solo and one fresh generated team. | [Evidence](/home/lain/reports/wired-shopify-flash-2h-20261215/RESULTS.md) |
| W023 | 2026-12-16 | Blind reviews of frozen Shopify reports | Two fresh Flash reviewers. Original launch excluded after a catalog-mount error. | [Evidence](/home/lain/reports/wired-shopify-flash-reviewers-20261216-r2/VERIFICATION.md) |
| W024 | 2026-12-16 | Shopify preset-selection planner | One live planner, one provider call. The BITS solo archived alongside it belongs to the BITS comparison below. | [Evidence](/home/lain/reports/wired-goal-dispatch-20261216/planner-terminal.json) |
| W025 | 2026-12-16 | Authored-only BITS comparison | One independent pair. Earlier solo reused exactly once, fresh team. Both scored 224/224. | [Evidence](/home/lain/reports/wired-bits-authored-flash-20261216/score-replay.json) |
| W026 | 2026-12-16 | Three-project Flash replication | Active. Two planned pairs each on Almanac, Aplenty and Snailfish. See the dated snapshot below. | [Evidence](/home/lain/reports/wired-flash-goal-replication-20261216/launch.json) |

## Reconciliation notes

- **SWE-bench denominators.** The 20-issue standalone study finished with 17 matched grades. In the Wired five-issue series, 10 + 20 + 7 = **37 graded issue submissions across three campaigns**. Some cover the same issue under different conditions. The concurrent SWE5 arms ran independent issues. The same-issue team comparison first appears at W008. [Standalone terminal scorecard](/home/lain/experiments/swe-verified-20/scorecard.json) · [Original SWE5](/home/lain/reports/wired-swe5-20261209/REPORT.md) · [Repaired SWE5](/home/lain/reports/wired-swe5-repair-20261209/REPORT.md) · [Stopped repeat](/home/lain/reports/wired-swe5-reliability-20261211/REPORT.md)
- **Shared artifacts.** The generalized scheduler review reprinted four historical arms. BITS reused one frozen solo when the lead changed to an authored-only graph. Both are counted once at their source. The earlier Shopify catalog-mount failure is attached to the corrected reviewer study. The Shopify preset-selection planner has its own live receipt and a different question from BITS graph authorship. [BITS solo reference](/home/lain/reports/wired-bits-authored-flash-20261216/solo-reference.json) · [Excluded reviewers](/home/lain/reports/wired-shopify-flash-reviewers-20261216/terminal.json)
- **Design and controls.** The two direct Flash planning prompts with synthetic worker receipts are useful design evidence. The clean-checkout dispatch smoke is implementation validation for the world-goal work. The proposed branch pilot, read-only durable preflight, simulator-only checks, dated planning notes, scheduler notifications, and provider calls do not add study rows by themselves. [Goal and role study](/home/lain/reports/lain-goal-role-study/STUDY.md) · [Clean-checkout verification](/home/lain/reports/wired-dispatch-commit-test-7dhjk33L/verification.json) · [Branch proposal](2026-11-25-attempt-branch-experiment.md) · [Durability preflight](2026-11-10-durable-executable-preflight.md)
- **Archived variants.** November 27 worktree reports cover active prompting, reranking, project autocomplete and subworlds. A named report directory can hold an attempt, a replay or a control. For example, the six seed-101 context rows archived on December 2 match the table already reported in the context-attention study. Earlier scripts and unpublished work without execution evidence may extend this inventory. [Seed-101 rows](/home/lain/reports/wire-reply-context-20261202/scores.json) · [Earlier report](2026-12-01-context-attention.md)
