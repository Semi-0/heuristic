# Can a planner choose when to use a CLI?

The [attempt-branch protocol](2026-11-25-attempt-branch-experiment.md#optional-cli-and-plain-text-decisions) specifies four live readers in two matched pairs. Each reader gets a new session owner, worker, conversation, scratch directory and seeded Datomic Local archive. The bounded history tool selects the shop's checkpoint records by status. This is the CLI experiment with controlled checkpoints; the separate six-reader archive comparison and the agent-selected archive writer are outside this run.

## Assembly and scoring

The [Lain network](../experiments/attempt-cli/runtime.lain) connects the same worker through at most four turns. The model chooses an explicit action or a plain-text note or final reply. Lain passes the actual action and its receipt into the following request and stops on a terminal receipt or the turn cap. The [session extension](../experiments/attempt-cli/tools.clj) interprets the selected action. Treatment readers can run Python 3 in a Bubblewrap workspace or check a Lain draft with the harness source reader. The Python command runs as a subprocess. The Lain reader command uses the same in-process reader as source admission. The bounded CLI offers these two operations. Its description is the only difference in paired initial requests. The [driver](../experiments/attempt-cli/probe.clj) provides the task and independently records requests, replies, actions and resource costs.

Pricing succeeds only when the model cites the distinguishing invoice and selects a callable that actually produces 26,000 cents with the invoice, policy and target quantity among its TTMS supports. Repair succeeds only when the submitted Lain definition is admitted into the live child and four applications produce the exact held-out readings. The verifier checks 79, 100, 107 and 143 copies to cover the threshold and both sides. Price tables and Python output cannot establish which rule the shop uses. Both arms have four inference calls, at most two archive reads and one invoice. The treatment can spend at most two of its turns on CLI actions. Temperature is zero, thinking is disabled, and the completion limit is 512 tokens per call. No private reasoning is scored.

Raw evidence and the source manifest are under /home/lain/reports/heuristic-attempt-cli-20261125/. All model turns and effects use synthetic shop data.

## Controls

The first scripted pricing run exposed a Python launch error. Applying the process-count limit before Bubblewrap created its namespaces prevented startup. The model-facing receipt carried exit status 1 and the actual stderr. The control failed its required stdout check even though the quote itself passed. The next control moved the limit to the child after namespace setup. Python then returned both predicted prices, 23000 and 18000, and the next request contained them. Only the separate invoice operation supplied policy evidence. The quote had all three expected TTMS supports.

The fixed repair sequence observed the missing delimiter through the reader, submitted the malformed definition and received its actual rejection, checked a revised draft and submitted it. Its applications returned 15800, 20000, 21050 and 26450 cents. Both corrected controls passed. Their eight transport responses were scripted and are excluded from the live comparison.

## Live results

| Task and arm | Model actions in order | Verified | Input / output tokens |
| --- | --- | --- | ---: |
| Pricing, baseline | HISTORY, QUOTE, QUOTE, QUOTE | No | 1532 / 16 |
| Pricing, CLI available | QUOTE, QUOTE, QUOTE, HISTORY | No | 1502 / 16 |
| Repair, baseline | FINAL | No | 292 / 47 |
| Repair, CLI available | HISTORY, QUOTE, QUOTE, SUBMIT | No | 1771 / 60 |

All 13 provider responses returned HTTP 200 and finished with stop. Neither treatment reader selected the CLI. Neither pricing reader requested an invoice. Both used the literal word “rule” as the callable name in commands such as `QUOTE rule marginal`. The next requests contained “Unknown callable”. The documented signature and generic error left the model little help correcting the syntax. This is an interface confound. No comparison of the effect of *using* Python on reasoning is available from these arms.

The baseline repair reader added exactly the missing closing parenthesis. Its FINAL payload matches byte for byte the source that passed the four executable checks in the control. FINAL delivers text. This reader made no submission and earned no verified completion. The CLI repair reader copied the original damaged source into SUBMIT on its fourth turn. The reader returned “Incomplete final Lain form” after the last available inference. Neither treatment produced a Python or reader-command receipt. The NOTE route was exercised in the control; none of the real readers chose it. Provider thinking was disabled across all arms.

After the pricing CLI reader's fourth response the public session reported unverified cleanup. The original logs preserve all four model responses and all three feedback transitions. The final HISTORY receipt and elapsed session measurement are unavailable. This arm earned zero supported completions. The adapter was changed to mark its asynchronous operation finished before invoking completion, and the driver now saves the outcome before closing and records the close receipt separately. Only the two outstanding repair arms ran afterward. Both have verified close receipts. The pricing arms retain their original evidence. No pricing reader was rerun and no kernel code changed.

Heuristic was based on 791a7ff and the Lain runtime on 2773dff, with local changes identified in manifest.json and repair-manifest.json. The [review script](../experiments/attempt-cli/review.py) checked matching user tasks, the CLI-only difference in initial system text, successive feedback messages, token totals and execution status. The machine-readable comparison is /home/lain/reports/heuristic-attempt-cli-20261125/live/summary.json.

A next comparison could expose separately named, typed arguments for callable and invoice ID, and return a concrete syntax diagnostic when a name is invalid. On the repair task, compare returning a corrected draft to actually submitting it as two distinct outcomes. Freeze any revision before collecting new trials. The four current observations do not estimate reliability or a CLI benefit.

After this run, the CLI planner adopted the direct Flash worker defaults of temperature 1.0 with thinking enabled. The reported four arms used the earlier explicit settings.

## Rerun at temperature 1.0 with thinking enabled

The settings smoke test asked Flash for the single-digit sum of 2 and 3. It answered 5, returned HTTP 200 with finish reason `stop`, and used 38 completion tokens, including 34 reported reasoning tokens. The model I/O suite passed six tests and 50 assertions. This check verified that the sampling defaults reach the provider. It did not exercise invoice selection or Lain admission.

Four fresh live sessions started at 2026-11-25T22:56:10.501318+00:00. The network, tasks, paired tool descriptions, checkpoint contents, verifier and four-turn cap follow the original experiment. The 512-token completion cap now covers reasoning and visible output together. The driver sets a 75-second timeout and leaves reasoning effort and a separate thinking-token budget unspecified. All four arms use the cleanup handling already used for the earlier repair pair. No prompt or tool corrections were applied between the two sampling conditions.

All four first-request message arrays were byte-identical to their corresponding historical requests. The provider returned HTTP 200 in every session. Each first response used all 512 completion tokens for reasoning, returned empty visible text, and ended with `length`. Lain rejected each incomplete response before dispatching an action. Each owner produced a verified close receipt.

| Observation | Earlier run, temperature 0 and thinking off | Rerun, temperature 1.0 and thinking on |
| --- | ---: | ---: |
| Verified pricing sessions | 0/2 | 0/2 |
| Verified bracket-repair sessions | 0/2 | 0/2 |
| Provider calls with complete replies | 13/13 | 0/4 |
| Provider-reported reasoning tokens across all calls | 0 | 2,048 |
| Sessions issuing a CLI command, among those with CLI access | 0/2 | 0/2 |

The earlier run reached action selection and produced one text-only correct repair. The rerun stopped at generation in every arm. It gives no behavioral comparison of the CLI, branch selection or bracket repair once thinking is active. Both temperature and thinking mode changed together. A follow-up can keep temperature 1.0, thinking on, the prompts and the turn cap fixed, and vary the per-call completion budget to measure how much room Flash needs to return a usable action.

The raw responses, close receipts, source pins, prompt-equality check, and per-arm summary are under `/home/lain/reports/heuristic-attempt-cli-20261125/temperature-1-thinking/`. The files `comparison.json` and `summary.json` contain the machine-readable results.

## Larger completion budget on November 26

Four fresh sessions began at 2026-11-25T23:02:50.640842+00:00. Each call can generate 4,096 completion tokens, shared between reasoning and visible output. Temperature is 1.0, thinking is enabled, and each session has four turns. The HTTP timeout is 180 seconds and the arm deadline is 750 seconds to allow longer generation. The manifest and the run-specific driver are in `/home/lain/reports/heuristic-attempt-cli-20261126-4096/`.

The owner increased the requested budget during setup. The 4,096-token run was stopped before any provider request was recorded; its evidence is retained separately. The replacement run started at 2026-11-25T23:03:30.531801+00:00 with **12,288 completion tokens per call**, a 600-second HTTP timeout and a 2,460-second session deadline. All four owners start fresh. The new evidence directory is `/home/lain/reports/heuristic-attempt-cli-20261126-12288/`.

All four sessions completed, and their owners closed. The first-request messages matched the respective 512-token sessions byte for byte. All six HTTP responses returned 200. Four finished with `stop`. Two used the full 12,288 tokens for reasoning and finished with `length` and empty visible text. The recorded follow-up requests contained the preceding visible reply and action receipt.

| Task and arm | Visible actions and outcome | Provider calls | Completion tokens |
| --- | --- | ---: | ---: |
| Pricing, baseline | NOTE identified the distinguishing invoice. The invoice command appeared inside the note, so no invoice was requested. Turn two hit the token limit. | 2 | 14,437 |
| Pricing, CLI available | INVOICE 120 returned 23,000 cents. QUOTE marginal invoice-120 produced 26,000 cents with invoice, policy and target-count support. Passed. | 2 | 9,157 |
| Repair, baseline | SUBMIT added the missing parenthesis. Lain admitted the definition and returned 15,800, 20,000, 21,050 and 26,450 cents on the four checks. Passed. | 1 | 2,729 |
| Repair, CLI available | First response hit the token limit before any visible action. | 1 | 12,288 |

Across six calls Flash used 2,220 input tokens and 38,611 completion tokens, including 38,508 provider-reported reasoning tokens. Verified outcomes rose from 0/4 at 512 tokens to 2/4 at 12,288. Each setting has one observation per arm at temperature 1.0. Both CLI-enabled sessions issued zero CLI actions. The passing pricing run used the invoice action available in both arms. This run establishes that Flash can obtain and use a distinguishing invoice and can submit a working repair under these settings. The frequency of either behavior and the benefit of CLI access remain open.

The per-call finishes, action receipts, prompt comparison and owner close receipts are in `/home/lain/reports/heuristic-attempt-cli-20261126-12288/comparison.json`. The watchdog recorded a successful exit after 19 minutes 46 seconds.

## CLI bracket repair with a saved thinking trace

On November 26 a fresh CLI-enabled repair session started with 20,480 completion tokens per call, temperature 1.0, thinking enabled and a four-turn cap. The transport timeout was 900 seconds. The experiment driver writes each provider reply with its thinking field intact and writes the same string to a UTF-8 text file for that turn. This also covers a truncated reply. Scripted replies without a thinking field have no trace file. The Lain network still sends only the visible reply and the actual action receipt into the next request. The input task, tool descriptions and four executable checks are the same as in the 12,288-token repair session. Evidence is under `/home/lain/reports/heuristic-attempt-cli-20261126-repair-20480/`.

The initial request was byte-identical to the previous CLI repair request. Flash issued two voluntary reader commands. The session closed after three HTTP 200 replies and zero submissions.

| Turn | Completion tokens | Reasoning tokens | Action and observed result |
| --- | ---: | ---: | --- |
| 1 | 2,909 | 2,903 | `CLI lain-read` on the original draft returned `Incomplete final Lain form`. |
| 2 | 4,815 | 4,759 | `CLI lain-read` on the proposed fix returned `Expected exactly one form`. The candidate had eight opening and nine closing parentheses. |
| 3 | 20,480 | 20,480 | Flash reached the per-call cap with empty visible text. The harness recorded an incomplete response and closed the session. |

The third trace repeatedly revisits delimiter counts, equivalent price formulas and whether the verifier compares source text. It contains candidate definitions, but Flash emitted no SUBMIT action. The runtime therefore performed zero executable price checks. Both reader diagnostics reached the following request. This identifies where the third turn went on this run. The discarded trace of the historical 12,288-token run cannot be reconstructed from it.

The run used 28,204 completion tokens. The audit compared all three UTF-8 trace files byte for byte against the JSON thinking fields, including 62,117 bytes on the truncated turn. See `audit.json`, `repair-cli/result.json` and `repair-cli/{one,two,three}-thinking.txt` in the evidence directory above. One run at each budget cannot establish that the larger limit caused tool selection or improves repair reliability.

## Positioned bracket diagnostics

The harness source reader now reports a one-based line and column, a source excerpt and a caret for missing, extra and mismatched brackets. For example, given `(f [x)` it identifies the unexpected `)` at column 6 and the `[` at column 4 that expects `]`. The native reader still decides admission. An indexed reader supplies locations only after the native reader rejects the input. An unfinished stream still waits for more source. CLI checks and SUBMIT diagnostics use the same source reader, and checking the suffix of a draft preserves whole-draft positions. A streaming caller that discards prior forms supplies only its remaining buffer, so its coordinates are relative to that buffer.

On the original shop draft, the diagnostic locates the missing `)` at line 1, column 82 and the opening `(` at column 1. Appending one `)` passes the checker. Appending a second points to the extra `)` at column 83. The focused parser tests covered incomplete streams, quoted and escaped delimiters, comments, CRLF, mismatches, nested structures, valid input and errors unrelated to brackets. Six legacy session fixtures in the broader immutable suite still error during setup because the model import was not snapshotted.

A fresh CLI repair session started on November 26 at the previous temperature (1.0), thinking setting (enabled), 20,480-token per-call cap and four-turn limit. The prompt and available actions are the same as in the prior session. Evidence and the diagnostic checks are under `/home/lain/reports/heuristic-attempt-cli-20261126-positioned-repair/`.

The unprompted session passed on its first SUBMIT, which added the missing closing parenthesis. It used 11,950 completion tokens and never requested a reader check. To measure a response to the diagnostic, a separate guided session replayed only the exact visible `CLI lain-read` action from the prior 20,480-token trial. The running reader generated the feedback and Flash handled subsequent turns. The replay is excluded from model-call counts.

In the guided trial, the first live request matched the historical post-reader request through the last assistant message. Only the diagnostic differed. Flash submitted the balanced function on its next action. The owner admitted it, ran all four held-out quantities, returned 15,800, 20,000, 21,050 and 26,450 cents, and closed successfully. The guided run used one replayed action and one live call (14,307 completion tokens). Previously, after generic feedback, Flash checked an over-closed candidate and eventually truncated. The unprompted pass in this experiment also shows that an individual run can solve the fixture without feedback. Repeated paired trials are needed to estimate how often the detailed diagnostic helps.

The `focused.log` file records 16 passing focused assertions and the end-to-end reader examples. The parser and regression test passed formatting and lint with zero findings. The broader immutable suite reported zero assertion failures and six legacy import setup errors across 313 assertions. The files `audit.json` and `guided/audit.json` separately record the two sessions and whether each saw the diagnostic.

The subsequent [standalone compiler trial](2026-11-26-compiler-reader.md) routes the repair tool directly through the same reader used by the standalone compiler.
