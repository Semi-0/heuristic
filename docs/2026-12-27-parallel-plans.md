# Combining Flash plans at a shared worker pool

## 21:25 CET result

**Both archived repairs and all seven controls passed the [independent audit](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/archived-clocks-2123/audit.json).** The [watchdog](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/archived-clocks-2123/ledger-watchdog.json) exited 0 with no signals after 133.807 s. [Evidence hashes](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/archived-clocks-2123/evidence.sha256) cover both ledgers and the private clock adjustment. The repository driver still reconstructs remaining time, so use the archived clock fixture below for reproduction.

| Case | Rejected | Kept through rollover | Due on the controlled clock | Measured overlap of independent checks |
| --- | --- | --- | ---: | ---: |
| Keep a suffix | Tool | Late | 1,090,901 ms | 24.006 ms |
| Convert seconds | Late | Tool | 1,215,174 ms | 25.792 ms |

Both workers received grants together. Each pair kept three credits after its first two grants. The surviving request and deadline stayed identical after rejection and after eight timer events replaced the recent history. Neither case made a further grant. Both winners matched the archived passing patch and both ledgers closed. Duplicate nominations, one slot, one call, nesting, mixed continuations before and after rollover and rejection of an inner alarm all matched expectations. These local checks used no model calls. The [SCC comparison](2026-12-27-scc-pair.md) offers the combinator to Flash.

## 21:23 CET clock reconciliation

The [first resumed ledger](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/resume-2119/ledger.jsonl) reached both clean closures and all seven controls. The watchdog exited 0 after 133.372 s. The independent audit rejected the opening clocks. Subtracting elapsed time from 7,200,000 ms gave 6 ms more remaining on case 4 and 4 ms more on case 5 than the archived observations.

At 21:23:31 CET [a second offline run](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/archived-clocks-2123/ledger.log) started with a [one-line change to a private fixture copy](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/archived-clocks-2123/clock.diff). It subtracts the simulated interval from the archived remaining time. Both runs use identical input files and the same Lain implementation. The independent audit still requires exact clock equality.

## 21:20 CET resumed check

At 21:20:22 CET [a fresh run](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/resume-2119/ledger.log) started from `bd84550` under watchdog `lain-test-34af4cf3c95340f9b0f0ef51e9fa31b1.service` with two CPUs and 3,072 MiB. The archived consultations, staged library and driver matched the checkpoint. Use the seven-control audit from that commit. No live calls. The earlier attempts below remain separate.

## 20:51 CET pause

**Paused on December 27 at 20:51 CET. The revised plan has no completed runtime check.** The offline check started as the pause arrived. It was stopped during startup. The [watchdog receipt](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/final/ledger-watchdog.json) reports SIGTERM and exit 75 after [8.013 seconds](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/final/ledger.log). There are no decision rows from the new version. The first implementation granted two workers but could not process the first refutation. No live model or DeepSWE run was started.

## What the checkpoint contains

[The Lain combinator](../experiments/world-search/observatory/parallel_plans.lain) has the signature `plan:parallel (worker plan, worker plan) → worker plan`. A worker plan provides an opening and a continuation that consume a common board and give ordinary worker nominations. Following the composition principle in SICP §2.2.4, a pair can occupy either input of another pair. A typical single plan `(plan:attempt 1 first-order)` becomes the following when an author chooses to combine alternatives.

```clojure
(define plan
  (plan:parallel (plan:attempt 1 first-order)
                 (plan:attempt 1 second-order)))
```

The proposed order keeps running requests, gives the left plan priority for distinct choices, limits new work by available slots, grants and calls, and takes the earlier wake. Repeated nominations should cost one grant. Under contention a waiting worker should retain a zero deadline. After the same failure reaches both children, each can advance its own handler or resample. Inner alarms, retained actions and budget edits fall outside this interface. Apply extra supervision around the pair.

[The driver](../experiments/world-search/observatory/deepswe/check_parallel_plans.clj) supplies the combination. Flash supplied the individual programs during earlier checks. The test removes the consultant after that single historical consultation and uses controlled timestamps. It deliberately withholds a successful verifier reply until after rejection and history rollover. The [audit](../experiments/world-search/observatory/deepswe/audit_parallel_plans.py) expects two completed cases and seven controls. It has no complete ledger to audit. Any subsequent check must distinguish actual verifier overlap from concurrent outstanding requests. No speed or reliability claim follows.

Workspace base `55e2c888b9c5ddcfd344da0d9bb95767b8db8915` plus local work, kernel `9f8516b3706a2eaa6b1f8816fc4395dc9ff4af16` unchanged. The watchdog limit was two CPUs and 3,072 MiB. No sampling settings apply. The private evidence directory is [parallel-plans-20261227](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227).

## 20:50 CET revised check

A [fresh build](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/final/stage.log) uses two `data:pick` expressions to select values. Only the next handler is captured. Neither child runs an extra turn. The installed library occupies 32,712 of 32,768 UTF-16 units. [Mocked clients](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/final/bindings.json) matched all 20 bindings. The policy and assembly changed. The [frozen settings](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/final/frozen.json) preserve the ten assignments and budgets. No actual model call.

## 20:50 CET isolated wake

[Six expressions](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/inspect.log) used [the two saved observations](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/ledger.jsonl) without a ledger or patches. The merged offer kept Late with no new credits. Both child callbacks and both validations succeeded. Connecting the handlers directly returned a continuation. A single conditional around the validated offer reproduced the pending result. This locates a failing expression in this composition. It does not establish a general compiler defect.

## 20:49 CET probe

The first [probe](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/probe.log) specified 16 queries per isolated process. The pool rejected this before evaluating any network. The corrected probe uses the same limit of eight as the original driver.

## 20:47 CET pending wake

[The first ledger](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/ledger.jsonl) opened Tool and Late together. The Tool check failed as expected, then the isolated author reported a pending first wake. The driver closed the ledger. [The watchdog](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/ledger-watchdog.json) exited 1 after 36.547 s. The case is incomplete. The independent request was still outstanding at the failed observation.

## 20:45 CET checkpoint

The [previous transfer](2026-12-27-plan-transfer.md) ran one choice at a time. Here the question is whether two unchanged Flash programs can share slots and still remember failed work independently. The [four archived revisions](/home/lain/reports/lain-deepswe-20261225/parallel-plans-20261227/inputs.json) matched their source digests and the earlier export. The first path check read a literal shell variable and stopped before the archive opened. Passing the paths as arguments fixed the lookup.

The [optional assembly](../experiments/world-search/observatory/deepswe/stage_parallel_plans.py) installs 32,698 UTF-16 units. Check the two most recent local repairs with programs from earlier cases. Require a single grant per distinct role, no extra grants on refutation or after the recent history rolls over, unchanged independent request and deadline, an exact passing patch and a clean ledger. Check contention and duplicate proposals separately. Controlled clocks and local fixtures only. No inference or official evaluation.
