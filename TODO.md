# TODO

- [ ] Distinguish progress replies from explicit patch submission in the coding
  harness. On call 8 of `sphinx-doc__sphinx-9230`, Flash sent
  `(reply "I need to inspect the current working tree before patching.")`.
  The harness ended the run at 7m 20s and froze a patch containing only
  `inspect.sh`. The target test failed and all 44 preservation tests passed.
  Replay that reply and verify Flash receives another turn and can edit the
  repository. Verify that an explicit submission freezes the current diff,
  including partial work, and that the deadline still freezes it.
  [Turn 8](/home/lain/experiments/swe-verified-20/runs/sphinx-doc__sphinx-9230-heuristic/events.jsonl:31) · [Frozen patch](/home/lain/experiments/swe-verified-20/runs/sphinx-doc__sphinx-9230-heuristic/submission.patch) · [Grade](/home/lain/experiments/swe-verified-20/runs/sphinx-doc__sphinx-9230-heuristic/grades.json)

- [ ] Preserve temporary files across tool calls within one SWE-bench agent run.
  On turn 5 of `sympy__sympy-13480`, `file:write` successfully wrote
  `/tmp/run_coth.py`, then `cli:run` reported that Python could not open it.
  The benchmark runner starts a fresh container with a private `/tmp` for
  each tool call. Even waiting for the write receipt cannot preserve that file.
  Verify that a second call can execute the script and produce its expected
  output, and that a separate run cannot see it. Check the script output:
  the trailing `git diff` in this incident made the shell report exit 0.
  [Run log](/home/lain/experiments/swe-verified-20/runs/sympy__sympy-13480-heuristic/events.jsonl) · [Runner](/home/lain/experiments/swe-verified-20/pilot.py)

- [x] Tell Flash when it has written a diagnostic script without running it.
  On turns 6 and 7 of `sympy__sympy-13480`, Flash wrote Python scripts. The
  next model requests showed `:write` with `exit 0` for each file, without
  saying that execution was still outstanding. Include the path and an explicit
  status in the feedback, for example “Wrote /tmp/check_coth.py. No execution
  recorded for this version.” Verify the actual next model input for a write-only
  turn, a write followed by a successful run, and an attempt where Python could
  not open the file. The latter should report the failed attempt even if a later
  shell command succeeds.
  [SymPy call and feedback log](/home/lain/experiments/swe-verified-20/runs/sympy__sympy-13480-heuristic/events.jsonl)

- [ ] Show declared but unknown struct slots in the editor's value display as
  `the-nothing`. For `model-refined.lain`, display `:output`, `:thinking`, and
  `:actions` even before they have values. Preserve the distinction between an
  undeclared field and a connected field awaiting a value; do not seed the cells
  merely to make them visible. Verify an empty struct, partial input, and later
  output publication.

- [ ] Fix whole-record inspection of a connected model after a reply. The hosted
  session reports `Compound projection found ambiguous slot parents` for `m`,
  while `(model:output m)` is ready and contains the successful Blazux reply.
  Reproduce with `model-refined.lain` and the `"hi"` source extension; preserve
  the independently supported slot connections when projecting the record.
  The guard in `compiler_2/runtime/one_time_network.clj:sole-parent-id` rejects
  more than one present parent without comparing their values. Whether the
  model's parent values differ remains unverified. `prim-slot` reads plain
  reply fields directly; it does not fix this whole-record projection guard.

- [ ] Report conflicting top-level definitions clearly in the hosted editor.
  Defining a user network named `focus` conflicts with the editor's existing
  visualization primitive and leaves calls waiting on a contradictory operator.
  The same network works under `model-view`; nested slot/struct composition is
  not the cause. Include the conflicting name in the diagnostic.

- [ ] Make replacing the display through a session extension explicit. A second
  `(display ...)` currently adds a connection to the same sink and can produce
  a contradiction. Reloading source with one display works.
