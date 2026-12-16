# SWE-bench Verified, 20 paired issues

The serial comparison started at 2026-12-04T23:50:35.446279+00:00 with Plain Flash on Django issue 12155. The 20 tasks include five each from Django, SymPy, Sphinx and pytest. Within each project the five lowest SHA-256 values of `paired-20-v1/` plus the instance ID were selected from the pinned test split. Both agents receive the same issue text and begin at the same base commit with one visible Git commit. Arm order alternates across projects and selection ranks.

The model is qwen3.8-flash-next with xhigh reasoning, thinking enabled and temperature 1.0. Each run has a two-hour wall clock without a turn or token allowance. The context window is 131,072 tokens. A fresh container grades each frozen patch, with a 30-minute grading slot and one retry for infrastructure failure. Each pair requires valid unchanged-base and upstream-reference controls. Control failures and grader fallback issues remain visible in the scorecard.

Dataset revision `c104f840cc67f8b6eec6f759ebc8b2693d585d4a`. Upstream grading harness v3.0.17 at `3f01bd622c0a22c00406139f69a234ef08225f22`. The two published recovery changes are Heuristic `ce199de` and runtime `ea75bab`. The measured engine is the prior two-hour recovery snapshot. The case manifest and separate file hashes identify its exact inputs. The official grader runs the published x86-64 images under emulation.

[Task manifest](/home/lain/experiments/swe-verified-20/manifest.json) · [Paired scorecard](/home/lain/experiments/swe-verified-20/scorecard.md) · [Live checkpoint](/home/lain/experiments/swe-verified-20/current.json)

## First grade and Java startup recovery

Plain Flash resolved Django issue 12155 on its first grading attempt. It repaired the target test and preserved all six scored regression tests. The 112-call ledger records 1,641,663 input tokens and 139,089 output tokens, including 127,773 reasoning tokens. Elapsed agent time was 3,789.86 seconds with zero compactions. The frozen patch matched the upstream grade input byte for byte.

The service defaulted to Java 8 and could not load `java.net.http.HttpClient` while starting Heuristic. No task or call was delivered to that process. The startup evidence was archived under `startup-incident-01`. The resumed service uses the previously tested Java 21 installation. Its fresh Heuristic workspace received the same issue and reached model call two. At this checkpoint one arm has a valid grade and all 20 pairs await a result from at least one arm. [Verified ledger](/home/lain/experiments/swe-verified-20/audit.json)

## Mid-campaign change to script feedback

On December 5 at approximately 02:19 UTC, while Plain Flash worked on SymPy 13480, the Heuristic launcher was updated for subsequent trials. The Django 12155 and SymPy 13480 Heuristic runs used the original feedback. Both passed. Subsequent Heuristic run directories record the loaded source hashes in `feedback-version.sha256`. The updated campaign feedback module has SHA-256 `353c85d7232122f4eebb38a1a53f1ecec520118d00761fbce4eaa9bcb20e26ed`. Report these groups separately when interpreting overall results.

The new feedback labels script writes in a turn with no CLI call and flags a Python missing-file diagnostic for the written path even when a trailing command succeeds. Other mixed turns direct Flash to the command output. The temporary filesystem behavior is still open. [Deployed source](/home/lain/experiments/swe-verified-20/editor_compaction-script-feedback.clj) · [SymPy evidence](/home/lain/experiments/swe-verified-20/runs/sympy__sympy-13480-heuristic/events.jsonl)

## December 5 transport interruption and second resume

At 12:57 UTC, 13 of 40 submissions had valid upstream grades. Of six completed pairs, both arms solved four, Plain alone solved Sphinx 9230, and Heuristic alone solved SymPy 23413. Each arm resolved 5/6 (83.3%). There were no regressions in the scored preservation tests on those six pairs. Plain reached the two-hour limit on both Sphinx 9230 and SymPy 23413; their frozen-patch grades were resolved and unresolved respectively.

| Six completed pairs | Turns | Input tokens | Output tokens | Reasoning within output | Agent time | Compactions / time |
|---|---:|---:|---:|---:|---:|---:|
| Plain | 1,050 | 26,975,626 | 865,806 | 776,732 | 7h 15m 04s | 0 / 0s |
| Heuristic | 63 | 900,422 | 522,159 | 511,434 | 4h 20m 45s | 0 / 0s |

The remaining graded submission was Heuristic on Sphinx 8595. After 13 completed calls, its next local request contained 26 unescaped ESC characters. Python rejected the JSON before the model received that request. The runner froze the current patch on exit. The recovered submission failed the target test on its first grading attempt. This trial used 225,933 input tokens and 96,610 output tokens including 94,701 reasoning tokens, over 48m 33s with zero compactions. Preserve its runner-error status alongside the valid unresolved grade.

The new session encoder escapes all JSON control characters. A strict decoder recovered the original request contents exactly, and a separate test round-tripped all 32 control characters. Subsequent Heuristic runs record the encoder digest in their per-run source ledger. The original source pins still verify. Resume service 02 reused the already frozen Sphinx patch (SHA-256 `d02f5502d74e9bc83ac3517207dcfbc348b3e93063c4ecddfdd301c7be6f3efc`) and moved on to Plain Flash for that pair. The scheduler registered a completion/interruption wake-up. The 13 patch hashes and upstream reports were checked against raw grading evidence, and call numbers, model settings and token totals reconciled to the raw ledgers. The final comparison remains open.

[Verified ledger](/home/lain/experiments/swe-verified-20/audit.json) · [Frozen Sphinx grade](/home/lain/experiments/swe-verified-20/runs/sphinx-doc__sphinx-8595-heuristic/grades.json) · [Original terminal receipt](/home/lain/experiments/swe-verified-20/interruption-sphinx-8595/terminal.json) · [Scorecard](/home/lain/experiments/swe-verified-20/scorecard.md)

## December 5, 16:00 UTC checkpoint

All 16 frozen submissions from the first eight pairs have valid first-attempt grades. I reconciled their patch bytes, SHA-256 digests, upstream results, base/reference controls, source fingerprints, model settings and numbered call ledgers. Both arms resolved six tasks and failed two (75%). Five shared successes were Django 12155, SymPy 13480, pytest 7571, Django 11179 and pytest 10051. Plain alone resolved Sphinx 9230, Heuristic alone resolved SymPy 23413, and both failed Sphinx 8595. Each arm repaired six scored target tests and recorded zero scored regressions.

| Eight completed pairs | Turns | Input tokens | Output tokens | Reasoning within output | Agent time | Compactions / time |
|---|---:|---:|---:|---:|---:|---:|
| Plain | 1,320 | 31,244,360 | 944,809 | 830,743 | 8h 05m 17s | 0 / 0s |
| Heuristic | 93 | 1,455,663 | 730,852 | 716,205 | 6h 07m 44s | 0 / 0s |

The monitor received SIGTERM and exited 75. The campaign continued to produce live events for Plain Flash on Django 13315, task 9. There was no terminal campaign receipt and no eligible interrupted trial to restart. The watchdog declined immediate observer admission while latched. User service `verified20-observer-admission03` retries admission every three minutes up to the existing deadline, subject to the same watchdog checks. Completion notification is pending admission. The first two Heuristic runs predate the script-feedback change, and the seventh Heuristic run ended with the recorded transport error. [Grade and call audit](/home/lain/experiments/swe-verified-20/audit.json) · [Scorecard](/home/lain/experiments/swe-verified-20/scorecard.md) · [Observer receipt](/home/lain/.local/state/lain-watchdog/receipts/5a31254313f94ebda8a37ba4294908ec.json)

## December 6, 21:17 UTC audit

The resumed serial campaign is active on task 19, Plain Flash on Sphinx 7462. Its live ledger contained 199 numbered requests and 198 returned calls at inspection. The host service holds the campaign lock. There is no terminal receipt. Four arm slots on the final two tasks remain unfinished, including the active arm. No trial or grade was relaunched.

Of 34 frozen submissions, 32 have valid upstream grades and two exhausted both grading attempts. Across the **15 tasks with grades for both arms**, Plain resolved 12 and failed 3 (80.0%). Heuristic resolved 11 and failed 4 (73.3%). Nine tasks were shared successes. Both failed Sphinx 8595. Plain alone resolved Sphinx 9230, Django 13315 and Django 12663. Heuristic alone resolved SymPy 23413 and SymPy 13031.

| Population | Arm | Agent turns | Input tokens | Output tokens | Reasoning within output | Agent time | Compactions / time |
|---|---|---:|---:|---:|---:|---:|---:|
| 15 matched pairs | Plain | 3,162 | 90,237,541 | 2,408,725 | 2,124,960 | 20h 38m 26s | 0 / 0s |
| 15 matched pairs | Heuristic | 219 | 3,819,064 | 1,690,361 | 1,652,933 | 14h 24m 22s | 0 / 0s |
| All 17 frozen runs per arm | Plain | 4,000 | 119,808,669 | 2,893,096 | 2,554,551 | 24h 38m 27s | 0 / 0s |
| All 17 frozen runs per arm | Heuristic | 255 | 4,447,461 | 2,020,673 | 1,978,050 | 17h 07m 35s | 0 / 0s |

Across all valid individual grades, Plain resolved 12/15 and Heuristic 13/17. Heuristic's two additional successes were Sphinx 10435 and 8721. On 10435 the Plain evaluator could not decode the frozen diff as UTF-8. On 8721 the grader failed to apply the patch. Both grading receipts recorded the frozen hash, but the grader's copy normalized line endings (14,448 bytes versus 14,452 frozen). Neither task has a valid Plain verdict. Django 15098 failed its unchanged-base control because neither required target test had an observed status. Both arms were skipped.

The audit reconciled all 34 frozen call ledgers to outcomes, the recorded sampling settings, source pins, and compaction logs. All 32 valid grades match the upstream reports and byte-identical frozen patches. All 36 attempt receipts match their submission's SHA-256. The 19 available task control records agree with their raw observed results. Nine frozen Plain runs and two Heuristic runs reached the wall limit. Heuristic also had one runner error on Sphinx 8595. Its frozen patch received a valid unresolved grade. The first two Heuristic trials used the original script feedback, and both resolved. The subsequent 15 frozen Heuristic trials resolved 11. Interpret aggregate differences in light of this mid-campaign change.

The previous observer exited 75. The replacement monitor's initial admission was declined while the resource watchdog was latched. User service `verified20-final-admission04` retries admission at ten-minute intervals until its deadline. The campaign runs independently. [Reconciled frozen ledgers](/home/lain/experiments/swe-verified-20/audit.json) · [Per-task scorecard](/home/lain/experiments/swe-verified-20/scorecard.md)

## December 6, 21:38 UTC observer review

The observer exited 75 before campaign completion. The serial campaign is still active on task 19, Plain Flash on Sphinx 7462. Its live ledger contained 277 numbered requests and 276 returned calls. No terminal receipt exists. No trial or grade was repeated.

The frozen-patch and call audit passed again for 34 submissions. All 32 valid upstream grades match the frozen bytes, and all 36 grade-attempt receipts match the frozen hashes. In the 15 comparable pairs, Plain resolved 12 and failed 3; Heuristic resolved 11 and failed 4. Nine shared successes and one shared failure account for the ten ties. The two exhausted Plain grading slots and the failed Django control remain unscored.

| Population | Arm | Turns | Input tokens | Output tokens | Reasoning within output | Agent seconds | Compactions / seconds |
|---|---|---:|---:|---:|---:|---:|---:|
| Paired | plain | 3,162 | 90,237,541 | 2,408,725 | 2,124,960 | 74,306.4 | 0 / 0 |
| Paired | heuristic | 219 | 3,819,064 | 1,690,361 | 1,652,933 | 51,862.4 | 0 / 0 |
| All frozen | plain | 4,000 | 119,808,669 | 2,893,096 | 2,554,551 | 88,706.5 | 0 / 0 |
| All frozen | heuristic | 255 | 4,447,461 | 2,020,673 | 1,978,050 | 61,654.6 | 0 / 0 |

The replacement path unit verified20-receipt-review05.path is active and waiting for terminal.json. Receipt creation triggers watchdog admission for the scheduler wake. [Frozen audit](/home/lain/experiments/swe-verified-20/audit.json) · [Scorecard](/home/lain/experiments/swe-verified-20/scorecard.md)
