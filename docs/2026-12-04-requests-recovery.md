# Requests 2.27.1 recovery rerun

The upstream grader recorded 0/2 target tests and zero scored regressions for the previous two-hour Heuristic run. Two long responses failed at the JSON boundary on valid Unicode escapes. The updated decoder reads both saved responses. Runtime feedback now includes completed tool effects during rejection and continues after intermediate forms. A six-call offline fixture exercised three successive rejections, a nonzero shell exit with output, a definition and a final reply.

A fresh Heuristic run started December 4 using the same model snapshot, base commit, agent image, release note, isolated journal, xhigh reasoning, thinking enabled, temperature 1.0, two-hour deadline and upstream grader. It has no experimental call or token limit. The benchmark manifest records per-file hashes for the modified runtime and editor, based on runtime c33c211 and Heuristic 667f4ea. A replay on this release measures recovery on a previously seen task.

The frozen patch matched the upstream submission byte for byte (SHA-256 `4c2c066109afc4886d470a5e8f9a2bb5ba64b9b76ed7c22d1154cf42dc724c98`). The single grading attempt took 37.90 seconds. The call ledger reconciles with the recorded token totals. [Execution metrics](/home/lain/experiments/swe-evo-2h-recovery/results.json)

## Result

The agent emitted a final reply after 3,860.25 seconds and 13 calls. It used 175,951 input tokens and 134,712 output tokens, including 132,429 reasoning tokens. Context compactions totaled zero. The first official grade was unresolved with 0/2 target tests and 185/185 preservation tests passing. The log shows that the grader's patch fallback reversed the submitted implementation before testing. The same issue occurred in the previous two-hour run.

In two diagnostic containers the intact old and new submissions each passed 2/2 targets and 185/185 scored preservation tests with the original benchmark test module copied to a separate name. Pytest also reported eight unscored missing-mocker fixture errors. Both official grades stand. The rerun demonstrates completion in this trial but does not establish a correctness gain over the previous patch.

Ten focused runtime tests passed with 87 assertions. Six broader import-fixture errors reproduced against the unchanged snapshot.
