# Current design

The optional [typed action translator](../src/lain_harness/action_tools.clj) turns complete batches into ordinary Lain source. [Completion](../src/lain_harness/completion.clj) preserves the raw provider event in the private trace. The normal launcher retains its source interface. [Flash solo results](2026-12-18-flash-actions.md)

The BITS benchmark keeps one native Flash lead across authored graph planning, progress updates and integration. The lead sees high-level conditions and evidence while the workers receive implementation details. Its Lain graph authorizes ready work. Versioned component receipts, an executable integration check and a decision on the exact candidate govern final acceptance. [Research and protocol](2026-12-16-goal-dispatch-research.md)

Database benchmark repair prompts direct each role back to its own artifact. The goal compiler includes valid symbols in expression errors. [Trial runner](/home/lain/projects/wired-qwen4-workers/benchmarks/database-inquiry/trial.py) · [Goal compiler](/home/lain/projects/wired-qwen4-workers/benchmarks/packet-decoder/graph.clj)

Heuristic records provider request bodies and outcomes at the shared HTTP transport. Editor and native Wired journals preserve tool arguments, output and dependencies for comparison with the next provider request. [December 15 evidence](2026-12-15-agent-run-traces.md)

Script-write receipts now tell the model when a turn wrote a script without issuing a CLI call. Mixed turns retain command output and flag Python’s missing-file diagnostic for the written path. [Feedback projection](../experiments/editor-chat/editor_compaction.clj)

In model requests, prior assistant messages carry submitted Lain source. Tool-call journal rows and premise annotations are supplied as labeled evidence. The editor displays the last admitted top-level `reply` from the turn, including when a later form installs a wire. A standalone file read or write feeds its receipt into the next model request. Rejected forms, contradictions and intermediate results feed the next request. The editor records already completed tools with their results during recovery and keeps accepting repairs until a final reply, cancellation or the caller’s deadline. [Journal projection](../src/lain_harness/conversation_journal.clj) · [Editor prompt](../experiments/editor-chat/prompts/editor-system.txt)

The editor child can subscribe a result to its own chronology and gate it with a TTMS premise. The incident experiment compiles a session-owned intake filter before delivering records to the same worker. [Context repair](2026-12-01-context-attention.md) · [Intake trial](2026-12-01-intake-policy.md)

The shared startup prompt teaches evidence lookup and gated context inputs. The world-enabled entry also teaches fork, test and selection by receipt. [Context prompt](../experiments/editor-chat/prompts/editor-context.txt) · [World prompt](../experiments/editor-chat/prompts/editor-world.txt)

The shared editor scope exports `context:input` for wiring result cells into the chronological request queue. A wire can use a dedicated TTMS premise as its switch condition. Retracting that premise pauses future publications on the wire. [Editor composition](2026-12-01-editor-composition.md)


Soul exposes tool outputs to composed networks through the caller-owned result cell. [Reactive tool results](2026-12-01-reactive-tool-results.md)

The shared [editor seed](../lib/editor-session.lain) exports the library pipe for first-turn use. The Soul editor language prompt teaches reusable relationships through one network calling another and shows how to inspect a pending result. [Prompt source](../experiments/editor-chat/prompts/lain-language.txt) [Composition check](2026-12-01-editor-composition.md)

An isolated question-rooted context prototype uses a shared Lain model worker, Datomic event and dependency records, lexical bindings and TTMS observations. A session-side driver resolves model-selected evidence and delivers revision-checked fixture receipts. [Experiment and results](2026-11-26-dependency-context.md)

Reviewed 2026-11-14 against heuristic `00c1ead`. This is an implementation map; the [original proposal](lain-agent-harness-proposal.md) remains the research specification. See [status](STATUS.md) for acceptance limits.

## One Lain orchestration path

1. A Lain seed installs task, role, language documentation, capabilities, memory and output ports as lexical bindings.
2. Lain captures an environment description and constructs the request, including explicit role-tagged messages where used.
3. The existing model worker sends the request and exposes source separately from provider thinking.
4. `soul-refined.lain/runtime` creates a lexical child and connects completed model output to `incremental-compile`.
5. Admission validates completion, admits forms sequentially and records identities/receipts. A failed form retains its accepted prefix.
6. Experiment-specific Lain policies observe outputs, select subsequent phases and request bounded repairs. Host probes supply external inputs and independently evaluate outcomes.

| Responsibility | Source |
| --- | --- |
| Small runtime composition | [soul-refined.lain](../soul-refined.lain) |
| Existing model and IO | [model-refined.lain](../model-refined.lain), [model_io.clj](../src/lain_harness/model_io.clj) |
| Completed-response compilation/admission | [compiler.lain](../lib/compiler.lain), [soul_session.clj](../src/lain_harness/soul_session.clj) |
| Environment seeds | [environments](../environments/) |
| Request construction example | [catalog-common.lain](../experiments/catalog-common.lain), `stage-in` |
| Language guide and examples | [language-context.lain](../lib/language-context.lain), [guide](how-to-think-in-lain.md), [examples](how-to-think-in-lain-examples.md) |
| Immediate value/edge observation | [experiment_observation.clj](../src/lain_harness/experiment_observation.clj) |
| Catalog and source restoration | [catalog.clj](../src/lain_harness/catalog.clj), [catalog_selection.clj](../src/lain_harness/catalog_selection.clj), [source_restore.clj](../src/lain_harness/source_restore.clj) |
| Missing-output repair | [output-repair.lain](../lib/output-repair.lain) |
| Candidate semantic repair | [semantic-repair.lain](../lib/semantic-repair.lain) |
| Public extension producers | [session_publication.clj](../src/lain_harness/session_publication.clj) |

## Environment and prompt

There is no single universal prompt file. The selected seed determines the task and capabilities. The conversation seed provides the four default context/language/observation/memory cells and source history; catalog seeds add discovery, restoration and phase-specific contracts. Documentation examples are text, not preinstalled solved task networks. Details: [conversation environment](environment-conversation.md).

The current cumulative pilot deliberately uses a smaller environment: `role-cell`, `current-task`, `language-introduction-cell`, `memory-cell`, `user-output`, arithmetic/string/reference/inspection capabilities. Its isolated `retained.lain` and `fresh.lain` seeds are under the local report directory, not replacements for repository environment seeds. The corrected request has an environment-derived system message and a user message from the current-task cell, following `stage-in`. The task is currently repeated in both. See [pilot record](2026-11-14-cumulative-history-pilot.md) for exact locations and scope.

## Memory and validity

Conversation and source journals pass independent event sources to `behavior:latest-journal`. The helper collects events in semantic order and projects the current vector, with an empty vector before the first event. [Journal helper](../lib/behavior-journal.lain)

Distinguish generated source, provider thinking, delivered conversation replies, current cell values, supported observations and catalog metadata. They are not interchangeable histories. Callable reuse is checked through actual applications and declaration/environment identity; a model claiming reuse is insufficient.

Durability currently stores selected source and dependency metadata, then reconstructs fresh runtime objects. The demonstrated subset does not cover arbitrary-depth restoration, persistent suspended TTMS state, full causal provenance, or automatic safe replay of external effects.

## Repair boundaries

Missing-output repair can add connections to existing parent ports in the same child. Semantic repair uses descendant candidate environments with fresh output ports; rejected candidates stay inspectable and only an accepted candidate reaches public outputs. Current inequalities are necessary conditions, not a universal correctness proof. These experiments repair before public delivery; correction of already-delivered wrong answers is separate work.

## Scope boundaries

Keep `soul-refined.lain` small, environment seeding separate, one existing model, and scheduling/repair policy in Lain. Use public session extension/admission paths rather than pre-seeded domain cells or hand-built low-level networks. Numeric external publication has its documented public API. Kernel changes, production restarts and broad integration work require separate scope decisions. Proposal-only Xiaobao integration is not an implemented second controller.

## Experiment completion scheduling

A small [Lain scheduler](../tools/scheduler/README.md) now observes job state and selects wait/launch/wake actions through a public session extension. Its bounded host adapter performs watchdog launch and `codex queue --resume` effects. The deployed instance monitors the existing pilot; it does not replace Lain model-stage orchestration or launch another benchmark. Notification claims/receipts are durable and interrupted jobs are not automatically restarted.

### Executed shared-clock refinement

The [live-queue runtime](../tools/scheduler/live_queue/runtime.lain) now expresses queue traversal, per-task observation, `cond` alert selection, notification and acknowledgment in Lain. One clock is shared; task completion does not stop it. A public session extension supplies managed IO capabilities. A controlled real-clock run passed; durable production adapters and lifecycle work remain separate from this executable draft.

## Real queue IO and lifecycle follow-up — November 15

[The full IO run](../tools/scheduler/live_queue/FULL-RUN.md) passed using real receipt files and one Codex CLI notification. Extension replay, duplicate queue entry and a fresh owner with saved acknowledgment caused no duplicate send; closed-owner callbacks were rejected. The queued self-test event subsequently arrived in this conversation and both receipts were reviewed. The shared-clock version remains undeployed. That map-list version retains completed watchers; the disposable-session map-task implementation below supersedes the earlier proposal, but does not remove parent queue nodes.

## Disposable task scopes — November 15

[map-task runtime](../tools/scheduler/map_task/runtime.lain) maps an open Lain queue to `task:run` effects. Each effect admits [worker source](../tools/scheduler/map_task/worker.lain) through session extension into a separate owned session; Lain chooses completion/deadline, notification, acknowledgment and retirement. The [adapter](../tools/scheduler/map_task/adapter.clj) owns session creation/closure and a shared tick broadcaster. Retirement closes the child on a separate executor, removes its subscription, releases the owner, and then delivers its receipt. This uses registered source modules, not transported captured lexical closures. Duplicate active entries return `already-active`; completed identities return cached receipts. Parent graph nodes are retained. See the [contract and evidence](../tools/scheduler/map_task/README.md).

## Corrected pilot transport boundary — November 15

The corrected-2 retained arm confirms Lain-built system/user messages reach the provider (three HTTP 200 responses); later requests include earlier generated source. It does not confirm callable reuse: generated arithmetic uses separate definitions. The fresh arm failed before HTTP/source admission, likely in its idle gate. That wrapper waits outside its exception recorder, leaving a diagnostic gap; the runner can exit 0 after recording an arm's exit 1. These are experiment-adapter limitations, not established heuristic/kernel faults. See the [dated pilot review](2026-11-14-cumulative-history-pilot.md).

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

The isolated staged pilot binds phase, stage-guide, analysis-record and generalization-record into each environment snapshot. Lain gates successive requests using the existing print-shop plan validator. Only qN implementation replies enter the unchanged runtime. The host records calls and checks outcomes; it does not choose phases or answers. Evidence and executable Lain: [/home/lain/reports/heuristic-cumulative-20261114/staged-20261115](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/README.md).


## Staged pilot terminal review — November 15

Observed Lain phase gating rejected non-plan responses before admission. The implementation phase was supplied the generalization record, but the real model emitted direct arithmetic instead of its proposed callable. Format validation does not enforce plan-to-code consistency. Failure-path observer currently omits partial answer/topology snapshots. See [reviewed evidence](/home/lain/reports/heuristic-cumulative-20261114/staged-20261115/RESULTS.md). Prior running checkpoints are superseded.


## Print-shop scale campaign — November 16

Scale experiment preserves the successful historical Lain stage policy, main runtime and model unchanged, on a clean 2773dff runtime export. Retained uses five-question episodes; fresh uses one independent session per matched question. The host only publishes questions and records observations; Lain chooses phases and bounded repairs. This measures five-question reuse repeatability, not one continuously growing 150-question context. [Frozen plan and evidence](/home/lain/reports/heuristic-printshop-scale-20261116/PLAN.md).


### Scale launch checkpoint — November 16

Launch review verified frozen driver/case hashes and clean control closure. Lain stage/repair orchestration remains the historical version. Real retained sessions span five questions; fresh sessions one matched question. Host scheduling changes no model answer or phase decision. [Evidence](/home/lain/reports/heuristic-printshop-scale-20261116/CHECKPOINT.md). Earlier prepared/control-running checkpoints are superseded.


## Print-shop scale terminal review — November 16

Real scale evidence verifies recurring reuse at five-question horizon using declaration/captured-environment identity, stable reference and new applications. It does not establish 150-question accumulated memory or an accuracy benefit. Printed internal runtime symbols can make diagnostic evidence unreadable by the offline EDN evaluator; this stopped the campaign without modifying kernel. [Reviewed report](/home/lain/reports/heuristic-printshop-scale-20261116/RESULTS.md).


## Pi model extension — November 16

Pi backend lives in pi_session.clj + SDK subprocess bridge; same model-refined.lain and main Lain runtime. Lain retains phase/admission/repair ownership, Pi has only a scoped bounded inspection tool loop. No shell, hidden persistent history, compaction or second source compiler. See [implementation and evidence](2026-11-16-pi-model-extension.md).


## Pi comparison terminal review — November 17

Same model-refined.lain/main orchestration identity verified in terminal artifacts. Pi inspection loop ran successfully (two scoped sessions, five provider calls, six tools). Existing Lain plan validator rejected the raw provider decision string and stopped before source admission; implementation-only repair policy did not cover this planning error. [Full evidence](/home/lain/reports/heuristic-pi-20261116/RESULTS.md). Previous running checkpoints are superseded.

## Queryable context draft — November 17

[Implementation checkpoint](2026-11-17-queryable-context.md): new session extensions
add immutable evidence, evidence-backed claims, paginated catalog queries and
bounded topology observation to the existing Datomic catalog. Storage effects
dispatch after commit. This is an unverified foundation, not an integrated context
cycle; model/runtime composition remains unchanged. Lain policy, tokenizer budget
enforcement, environment examples and matched Qwen trials remain outstanding.

The draft above is superseded by the implemented composition in
[context-policy.lain](../lib/context-policy.lain), composed with unchanged
`soul-refined.lain` / `model-refined.lain`. Request preparation archives the
packet, then measures it through the serving tokenizer adapter; execution is a
separate network selected in Lain only within the input budget. One-time receipt
and completed-stage snapshots prevent historical supports from delaying later
field projections. Task-boundary evidence selection, bounded retrieval, stage
correction and indexing remain Lain relationships. Native adapters own only
storage, inspection, measurement, independent validation and transport.
[Environment](../environments/context.lain) documents capabilities and individual
operations; [trial driver](../tools/probe_context.clj) provides inputs and measures
outcomes, not retrieval selection. Full-cycle acceptance is still pending.

The shared model has a single temporal ingress in
[experiments/context.lain](../experiments/context.lain). Per-attempt runtime
request ports publish into it; completed-response compilation still belongs to
the main runtime. This avoids conflicting producers when later attempts send
requests. The focused complete task/index check passes.

The current full-history control serializes task/source, selected evidence and
diagnostic transcripts (including indexing/corrections) into `working-evidence`
under `:history`; indexed tasks receive an empty history and the broad paginated
overview. Both use the same fresh capability environment and live catalog access.
This is a strict uncompressed-history control, not an optimized chat-history
representation. Source remains outside prompts unless selected or supplied by
that control. The real pilot exposed both retrieval-contract failures and
full-history overflow; see the dated report before interpreting performance.

## Queryable context final boundary — November 17

The candidate is implemented and its controlled contracts pass, but the real pilot
fails the acceptance gate ([report](2026-11-17-queryable-context.md)). The final
[driver](../tools/probe_context.clj) persists catalog operations as they occur and
archives terminal host failures; [offline reconciliation](../tools/recover_context.clj)
reads retained evidence without restoring live references. [Reuse analysis](../tools/report_context.clj)
compares application identities, declaration and captured environment inside each
condition's session and checks a graph connection to that task's delivered output.
It excludes earlier applications that only influence later orchestration gates.

Core Lain/model/runtime/capability sources match across all experimental conditions.
Historical costs, failed attempts and superseded observations remain available.
The architecture makes no promise of bounded live-graph memory, suspended-state
resumption, or successful automatic recovery from arbitrary dynamic application
errors. No kernel or deployed service change was made.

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

The [planner delegation pilot](2026-11-21-planner-delegation.md) uses two optional Lain assignment ports, separate model workers and lexical children, callable outputs and premise-supported invoice checks. The planner dispatches by publishing a job. Lain gates execution on source admission.

[General planner and memory ports](2026-11-22-general-planner.md). The planner takes an environment and a model, runs the soul runtime and exposes a receipt and a readiness port. Applications supply assignments and decide which outputs to archive. Durable notes use the existing Datomic evidence operations through the session extension.

The [guide audit](../experiments/guide-audit/audit.lain) uses source admission for the planner's two assignments. The research branches select excerpts from an immutable local source corpus and return prose through the model output port. A fresh planner call receives both assignments and reports for synthesis. The corpus adapter can read only entries in the frozen map.

[Optional planner observation](../lib/planner-observation.lain) connects a source-generating planner to its own post-admission cell readings. A direct note completes in one call. A selection of references generates a second request on the same model worker with the original task, emitted source and inspected values. The Lain network owns the routing and the native session owns admission and inspection.

The [completion transport](../src/lain_harness/blazux.clj) accepts a per-experiment temperature, with a shared default of zero. The [optional guide-audit driver](../experiments/guide-audit/optional.clj) defaults to temperature 1.0 and medium thinking. Its fourth and fifth command-line arguments override temperature and reasoning effort.

The [context history probe](../experiments/context-history/probe.lain) assembles a chronological view of a subscription from identified user, source and observation events. It supplies the selected prefix explicitly to the existing model worker. The choice of tracked bindings and the readout schedule belong to this experiment.

The [attempt CLI pilot](../experiments/attempt-cli/runtime.lain) lets the model select a plain-text decision, evidence query, bounded CLI command or Lain submission. The Lain network feeds action receipts to the same worker. The [session extension](../experiments/attempt-cli/tools.clj) owns execution and the scratch workspace.

The [harness source reader](../src/lain_harness/source_parser.clj) can explain native delimiter errors with an excerpt, caret and one-based opener and failure positions. It uses the indexed Edamame reader already on the runtime classpath to locate the error. The [repair tool](../experiments/attempt-cli/tools.clj) returns that diagnostic in its regular action receipt, which the [Lain turn network](../experiments/attempt-cli/runtime.lain) delivers to the model.

The standalone [Lain compiler reader](2026-11-26-compiler-reader.md) now owns the diagnostic used by Flash's CLI and SUBMIT checks. The incremental harness stream remains a separate entry point.

### Editor conversation

The [editor entry](../experiments/editor-chat/soul-editor.lain) instantiates `runtime` from [Soul](../soul-refined.lain) with the textbox request stream, a lexical seed and one model. Every response uses Soul’s existing `incremental-compile` path. A [session extension](../experiments/editor-chat/editor_soul.clj) reads the correlated admission receipt and strongest final form value into the turn archive. A versioned feedback declaration commits the next request, and `(interact (textbox chat-io))` displays the conversation in the native result layer. All new definitions are scoped to the open child. The [deep link](../experiments/editor-chat/open.mjs) opens the saved editor entry and runs it in one compiler admission.

The entry composes the [editor role](../experiments/editor-chat/prompts/editor-role.txt) and [language guide](../experiments/editor-chat/prompts/lain-language.txt) into the system message. The guide adapts [How to Think in Lain](how-to-think-in-lain.md) to the operations available in the editor. The [prompt extension](../experiments/editor-chat/editor_prompts.clj) reads UTF-8 text when preparing the session. The entry passes the environment instructions, three ingress channels and completed turns to [`editor:chronicle`](../experiments/editor-chat/conversation_history.clj). Its session-local cell appends accepted events with a sequence number and an ISO 8601 UTC timestamp. Ingress provenance records the source cell and observed TTMS premise. Explicit dependency links connect replies and execution observations to the triggering input.

The Lain network `conversation-request` takes that journal as its input. The base branch of `editor:next-request` formats the role-tagged packet in journal order. The standard layered procedure carries the current journal premise and its TTMS state. The mailbox dispatches one request per user turn. The provider sees the generated source and each execution or tool observation with its own event header.

The [workspace tools](../experiments/editor-chat/editor_workspace.clj) use session-managed effects. Lain explicitly supplies the editor's current execution environment to `file:compile`, which submits the file through the owner's extension API. A [receipt observer](../experiments/editor-chat/tool_observation.clj) waits when an admitted result is still unknown and a workspace effect is pending. The [textbox projection](../experiments/editor-chat/dated_transcript.clj) takes the displayed times from the journal. The frontend places that textbox at the source location of `interact`.

### Soul speaker provenance and environment observations

The [editor entry](../experiments/editor-chat/soul-editor.lain) exports separate Semi, Codex, and fixture channels. The [journal projection](../experiments/editor-chat/conversation_history.clj) records accepted input, model source, and correlated workspace receipts. The [shared event format](../src/lain_harness/conversation_journal.clj) keeps authorship and dependency separate, with fixed event identity, acceptance time and TTMS evidence. Speaker metadata derives from the channel and is inspectable in the lexical parent.

The [isolated Soul session](../experiments/self-compaction/session.lain) uses the existing [Datomic extension](../src/lain_harness/context_store.clj) for exact event evidence. It dispatches a fixed request per round and pins the lexical target. The experiment uses existing host publication and observation to enqueue accepted environment observations for the same model while user channels are idle. A lexical nomination affects subsequent dispatches. [Experiment record](2026-11-26-self-compaction.md)

During source admission the [application handler](/home/lain/projects/lain-harness-runtime/propagators/compiler_2/compiler/handlers.clj) checks known signatures before operand compilation. An arity rejection includes the operator, expected and actual counts, and declared parameter names when available. The recall driver publishes that receipt to the worker for one autonomous correction. [Experiment](2026-11-26-self-compaction.md#application-arity-and-autonomous-repair)

The self-compaction driver supplies the four-string answer interface only during recall. It returns actionable source and result diagnostics for one repair on each arm. An admitted form with an unresolved result receives a bounded result wait independent of the provider deadline. [Session-only experiment](2026-11-26-self-compaction.md#session-only-recovery)

CLI producer events can carry a typed process result containing job name, originating request ID, exit status, stdout and stderr. The context store archives the journal event and indexes its type, job, exit code and request reference in one Datomic transaction. It checks the request against the tool call's dependencies. For model-authored records, context:store-result accepts a result ID, type, job, evidence ID and value text. It preserves agent authorship, verifies the evidence exists and checks immutable replay. Both use the existing query and read operations. [Store](../src/lain_harness/context_store.clj) · [Experiment](2026-11-26-self-compaction.md#typed-cli-results)

The policy setup and recall packets share executable examples for typed archive operations. The experiment inserts the unrelated sandpiper output's actual evidence ID so the read and write examples can run against the current archive. [Prompt construction](../experiments/self-compaction/probe.clj)

The lexical phase archives the runtime guide as a document. A successful context read links to that archive ID and its journaled tool call. The guide receipt accompanies the nomination and child execution requests. Each stage allows three model attempts; the child becomes active only after a valid nomination from the original target. [Driver](../experiments/self-compaction/probe.clj)

Environment replies in the self-compaction session receive up to two corrective attempts for rejected source or a mismatch with the update's declared event-text return contract. Each correction carries the original context, the failed reply and a journal diagnostic with dependencies on the update and reply. All attempts run on the delivery worker under the same dispatch lock. [Driver](../experiments/self-compaction/probe.clj)

Reference files are snapshotted into Datomic with logical IDs, paths, types and SHA-256 hashes. The experiment pages the stored evidence through context:read. Editor staging publishes a content-versioned catalog and an atomic read-only projection for the native editor JVM. New editor sessions capture that projection. Document pages and settled CLI effects become journaled continuations of the originating textbox turn. Earlier document pages drop out of later turns' prompts. [File catalog](../src/lain_harness/file_library.clj) · [Editor continuation](../experiments/editor-chat/editor_turns.clj)

In dependency-index mode a selection network can return separate vectors of IDs for full events and metadata references. The runtime resolves both against the frozen journal and emits only ID, sequence, kind, speaker and direct parent IDs for each reference. The context:lineage operation expands two predecessor levels at one Datomic basis and marks fan-out truncated beyond eight parents. context:read returns the original archived event. [Driver](../experiments/self-compaction/probe.clj) · [Datomic operations](../src/lain_harness/context_store.clj)

The Soul editor projects each pending user or receipt-driven request from its session journal. Above the Pi Flash autoround profile's 98,304 estimated tokens it appends a compaction notice to the role description and fits a recent suffix within a 20,000-token target. The current input stays exact. Large receipts carry a paged journal reference. The same model input consumes each new description and the lexical execution target remains the session child. [Request construction](../experiments/editor-chat/editor_compaction.clj) · [Runtime wiring](../soul-refined.lain)

The authenticated Soul launcher accepts a session ID and reopens it through the editor's native session operation. Mobile view controls expose the existing source and result layers of the owning pane. Both use the same worker and journal. [Launcher](../experiments/editor-chat/open.mjs) · [Mobile layout](../experiments/editor-chat/mobile.css)

The Soul editor seed exposes a zero-argument clock observation. It samples the host's UTC clock when evaluated, allowing a single conversational form to return the value. [Clock binding](../experiments/editor-chat/editor_time.clj)

Soul includes the short Lain language guide in the base system message. It explains how values propagate through cells and gives executable examples of defining, connecting, and inspecting a network. The role prompt gives the concrete CLI calling form and distinguishes it from the journal's vector representation. [Prompt assembly](../experiments/editor-chat/soul-editor.lain#L9) · [Short language guide](../experiments/editor-chat/prompts/lain-language.txt)

The base role prompt specifies parenthesized S-expressions with the operator first. It includes direct file and CLI calls so the model can distinguish executable syntax from the journal's rendering of a tool event. [Role prompt](../experiments/editor-chat/prompts/editor-system.txt)

The Soul editor preserves the local provider's thinking text in the completed-response archive. The chat widget renders a Thinking row at the journal position of each response with nonblank thinking, including intermediate tool turns. Request projection continues to use the journaled source, results and receipts. [Chat history](../experiments/editor-chat/editor_chat_history.clj)

In the question-rooted prototype, a Datomic dependency record carries a typed relation, target event reference and stored English description. Both the recognition index and the composed evidence packet expose these records. [Implementation](../experiments/dependency-context/probe.clj)

New native Soul editor sessions use the shared Flash dependency profile. The model worker selects historical journal events, reads their archived dependencies and answers with the current question and tool feedback pinned. [Editor worker](../experiments/editor-chat/editor_dependency_worker.clj)

The model extension exposes an optional streaming transport and a request-scoped `model:preview` port. Native Soul chat displays accumulating provider reasoning and answer text in two temporary rows. The compiler consumes `model:output` once the provider stream completes. Dependency selection uses the same model and streams its labeled reasoning and keeps its selected IDs in the selection receipt. [Model worker](../src/lain_harness/model_worker.clj) · [Editor wiring](../experiments/editor-chat/soul-editor.lain)

The Soul editor retains each dispatch's selected and resolved event numbers with its turn and displays them alongside journal parents after execution. Model-issued context operations use the existing document-page continuation. The worker validates references against that turn's visible journal and stores directed claims with Lain as author in the run's Datomic database. Query receipts preserve the distinction between model-authored claims and observed journal links. [Editor archive](../experiments/editor-chat/editor_dependency_archive.clj) · [Response projection](../experiments/editor-chat/editor_chat_history.clj)

The staged textbox view keeps a revision cursor per reader. The editor can read the display cell directly and return row edits without invoking the debug inspector. A new reader starts with a snapshot. [Browser reader](/home/lain/projects/lain-editor/src/graph/lain_editor/frontend/topology/inspection.cljs) · [Textbox update protocol](/home/lain/projects/lain-harness-runtime/editor/src/graph/lain_editor/inspection/textbox_updates.clj)

The Soul launcher uses a browser-scoped session ID independent of the transient workspace ID. Explicit links have priority. [Launcher](../experiments/editor-chat/open.mjs)

The main editor routes compacted chronological packets directly and invokes its database worker on explicit query and indexing receipts. [Request adapter](../experiments/editor-chat/editor_chronological_request.clj)

Soul's editor entry constructs each speaker inbox with the same `chat:inbox` network. Its local `let-cell` owns the endpoint that is initialized and exported for that speaker. A named public input can expose a local endpoint with `(define input (let-cell [port] port))`; callers and publications address the same cell. Value and network definitions require a right-hand side. [Editor entry](../experiments/editor-chat/soul-editor-live.lain)

Both editor entries import a common scope. `env:struct` captures each field’s cell identity, including a port still waiting for input. `env:extend` installs those fields together in a child frame. The live entry adds a second frame for inspection, tracing, world management and API discovery. Adding the binding-struct provider as an independent import lets an already-running editor JVM prepare a new session with this code. [Common scope](../lib/editor-session.lain) · [Live entry](../experiments/editor-chat/soul-editor-live.lain) · [Binding struct implementation](../src/lain_harness/binding_struct.clj)

The editor and The Wired compose the same [conversation session](../lib/conversation-session.lain). The host supplies a numbered request, model worker and scoped bindings. The mailbox gates feedback on the preceding version. The [extension installer](../src/lain_harness/session_exports.clj) targets the existing lexical child. Each host selects its own exports, context sources and effect permissions.

The headless checkout supplies the same [session effect declarations](../lib/session-effects.lain) and [workspace operators](../experiments/editor-chat/editor_workspace.clj) as the editor. Its outer namespace and Git transport constrain effects to the selected checkout and configured origin.
