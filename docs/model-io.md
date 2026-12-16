# Model IO experiment

The direct Flash worker defaults to temperature 1.0 with thinking enabled.
Pass `:temperature` and `:enable-thinking` to override either setting for a run.
The default completion limit is 512 tokens, shared by reasoning and the visible reply.

Current import behavior: `model-refined.lain` defines the existing model without
instantiating or displaying it. The runnable demonstration moved to
`examples/lain/model-refined-demo.lain`. The worker also accepts explicit
role/content vectors in `:messages` and forwards them without adding instructions
or history. Outputs include a per-worker `:response-sequence`. The environment-only
conversation experiment is documented in `environment-conversation.md`; the notes
below retain the earlier experiment's observations.

`model-refined.lain` now owns the model definition and the shared worker wiring.
The native implementation is `src/lain_harness/model_io.clj`; its effect
interpreter uses Meander to match `:open`, `:enqueue`, and `:subscribe`.

Each worker has bounded core.async request and result channels (capacity 8 by
default). Blocking IO and delivery use `core.async/thread`, with `alts!!` for
waiting and shutdown. The bridge introduces no explicit locks. The existing
session host still synchronizes immutable-session admission. A private native
resource catalog owns the channels; only an immutable session/run/call handle
enters Lain. Compilation and strongest reads do not allocate workers or send HTTP.

`io-model:input` accepts a string or a supported record containing `:text` and
optional `:id`. The input effect enqueues a request. Its result is `:completed`
when the worker has queued the response, or `:backpressured` if the request
channel is full. There is no automatic resend. Exact replay of unchanged evidence
does not enqueue again. Distinct supported publications can request the same text.

`io-model:output` declares its second argument as an output cell. It installs one
subscription per worker, including when that cell is unknown. Replies enter the
existing host callback ingress as versioned TTMS source publications. A full
host ingress is retried without losing the response. Session close/rerun retires
workers and subscriptions; late callbacks cannot publish into the retired run.

The first transport uses completed HTTP responses, not token streaming. Blazux
reply records contain `:kind`, `:text`, `:thinking`, `:finish-reason`, and
`:truncated?`. The default endpoint is `http://127.0.0.1:18320/v1` and the model is
`qwen3.8-flash-next`; native factory options can override these, the timeout,
maximum tokens, and optional API key. No credentials are embedded in Lain.
HTTP/1.1 is explicit: Java's default h2c upgrade caused this proxy to report a
missing request body (HTTP 400).

The worker returns errors as output records, without copying provider bodies or
credentials. The next request can still succeed. Thinking is read directly from
the reply's `:thinking` field. The current sketch's `:actions` slot exposes the
reply's `:text` field; it is text, not an executable action. The separate
`generated:action?` predicate recognizes explicitly tagged `:code` records.
Ordinary Blazux prose is not classified as code or executed.
This version sends each prompt independently, without conversation memory.
`prim-slot` reads a field from a supported plain record:

```clojure
:thinking (prim-slot :thinking output)
```

It is a generic pure primitive, separate from the worker. It uses ordinary TTMS
primitive support propagation, including withdrawal and recovery. The result
is unknown before the record arrives or when the key is absent; an explicit
empty string remains an empty string. `model:thinking` now exposes that field
value directly, rather than the entire reply selected by a Boolean condition.
The two-argument `io-model:output` API is unchanged. The file imports
`tracers.lain`, constructs `model-struct-view`, and displays
`((tracer:semantic modifier:with-values) model-struct-view)` through the named
`model-struct-trace` cell. The example prompt is commented out in the saved
source so importing the definition does not enqueue a model request; submit
the prompt through the session extender when ready.

Do not name this projection `focus`: the hosted editor already binds that name
to a visualization operator. Defining another callable in that cell produces a
contradiction rather than replacing the existing binding. Renaming the user
network to `model-view` resolved the apparent nested-struct failure. The separate
whole-record projection guard described in TODO still needs correction.

Input-to-output causal provenance remains deferred. Queue bounds do not imply a
retention bound on the host's TTMS evidence or effect receipts.

## Verification

```sh
LAIN_OFFLINE_UUID=1 tools/test_module.sh model-io
tools/check_model_io_quality.sh
tools/probe_model_io.sh --live
```

On 2026-11-04, the initial deterministic module passed 6 tests / 40 assertions: actual
compiled model source, two independent instances, duplicate replay, replacement
replies, thinking selection, errors and recovery, session rerun, cancellation,
bounded queues, Meander dispatch validation, a loopback HTTP contract, and
supported primitive field reads including withdrawal, recovery, and missing keys.
Pinned clj-kondo 2026.08.04 and cljfmt 0.16.6 reported zero errors and warnings.
The source imports are snapshotted from their respective project/runtime roots
by `model_io_session.clj`, retaining the explicit dependency edges for rerun.
The local compiler installs the editor's display and tracer capabilities so the
same saved source, including its semantic graph, compiles in the offline tests.

Final commit verification passed 6 tests / 42 assertions, including the current
text-valued actions slot and the semantic capture. The same module also passed
against a clean detached checkout of runtime `5851bee`, confirming that this
experiment does not require the unrelated runtime worktree edits. The clean
run is recorded in `runtime/model-io-test-clean-runtime.log`. Clojure emitted
external-classpath deprecation notices and Meander's existing reflection warning;
the pinned quality gate still reported zero lint errors and warnings. No live
provider request was made during this final verification.

The authorized live probe used the same compiled file and source-extension path
to send “Hi. Reply with one short greeting.” It received “Hello!”, a nonempty
thinking field, `finish-reason = stop`, and `truncated? = false`. Prompt extension
through observed reply took 1061.867086 ms; compilation/setup is excluded. The
session closed successfully. This is one connectivity observation, not a benchmark.

Environment: Linux 7.0.0-1019-nvidia aarch64; Temurin OpenJDK 21.0.12.1;
Clojure 1.12.4; core.async 1.8.741. Harness base `e91422c`, isolated runtime base
`5851bee`, both with existing worktree changes. Logs are in
`runtime/model-io-{test,quality,live}.log`.

## Hosted editor boundary

On the user's instruction, the two native files were subsequently copied into
the running backend's existing classpath root as `lain_harness/model_io.clj` and
`lain_harness/blazux.clj`. A `lib/model-io.lain` import file was added there with
its native path adjusted to `lain_harness/model_io.clj`. No existing backend
files were replaced and no service restart was needed. These additions belong
to the current release directory and must be included in a future release if
they are to survive replacement of that directory.

The hosted editor successfully imported the primitives, ran the saved
`model-refined.lain`, and accepted `(-> "hi" (model:input m))` through `extend`.
Blazux replied “Hi! How can I help you today?” with `finish-reason = stop` and
`truncated? = false`. At that check, the extension also
defined `model-reply` as `(model:output m)`, which the inspection API read as
ready. Inspecting the entire `m` record currently raises “Compound projection
found ambiguous slot parents”; this separate display issue is recorded in TODO.
Hosted verification details are in `runtime/model-io-hosted.edn`.

The generic `lain_harness/primitive_slot.clj` module was later added to the same
classpath root and imported through the active session's extender. Reading
`(prim-slot :thinking (model:output m))` returned the thinking string from the
existing live reply. This check made no new model request and did not rerun the
user's current editor source. The saved model definition uses this primitive;
the running definition changes when that updated source is run.

The final editor reload displayed the semantic trace directly (26 nodes and
28 edges at the recorded inspection). The preceding session-extension trace
was also ready (37 nodes, 44 edges); these observations have different declared
topologies and are not performance comparisons. The current editor run retains
the user's submitted prompt; the saved example leaves prompt submission explicit.

The original `soul.lain` remains unchanged. The unknown-slot display improvement
is recorded in `TODO.md`.

## GX10 editor import verified November 26

The hosted file browser uses the Heuristic workspace. Ordinary Run snapshots
imports under the active backend release. The November 26 release contained the
standard Lain libraries and lacked the Heuristic entry point and its native
model bindings. A saved-file Run and an inline import now both work with
Heuristic revision `9f2ab51`.

In the main editor, run this in a pane to inspect a model reply:

```clojure
(load-lain "soul-refined.lain")
(define m (model))
(display (model:action m))
```

Use **Extend** on that pane with `(-> "Reply with just the word LANTERN." (model:input m))`.
The deployed Run, Extend and Inspect API returned a ready display containing
`LANTERN`. The session was stopped after verification. This proves a
single model exchange. Instantiating the full orchestration needs the lexical
and admission facilities that the standalone harness supplies; probing this
editor session reported no `lexical-child`, `source:admit` or `interact` binding.

The [stager](../tools/stage_editor_imports.py) reads a pinned Git tree and
verifies ten release paths, including the compiler snapshot paths and the
Clojure classpath entries. The GX10 backend has an optional pre-start hook to
reapply this pin as new releases start. The stager passed fresh-directory,
repeat-install and conflicting-file checks. The active editor continued to run
during installation. [Saved-file Run](/home/lain/reports/heuristic-editor-20261126/saved-run.log)
· [Model exchange](/home/lain/reports/heuristic-editor-20261126/reply.log)

### Talk to Flash in the editor

Open the Soul editor. Its native editor pane opens [soul-editor.lain](../experiments/editor-chat/soul-editor.lain), which imports [soul-refined.lain](../soul-refined.lain). Type a message in **Message** and press Enter. Ask for a named network and then use its name on a later turn. The reply contains the evaluated final form followed by the submitted source. Definitions live in this editor session. Saving the original source file is a separate editor action.

The textbox publishes through the editor’s run-identified user ingress. The parent context describes the Lain reply convention. One model and one Soul runtime handle the conversation. Its compiler admits completed forms into a persistent lexical child. The [receipt adapter](../experiments/editor-chat/editor_soul.clj) correlates each reply with that turn’s admission and reads its last admitted form’s result cell. On rejection it reports the diagnostic and admitted prefix length. Later requests receive the prior generated source with execution observations as Lain comments. The [GX10 model profile](../experiments/editor-chat/editor_model_io.clj) configures the existing worker for up to 12,288 generated tokens, thinking on at medium effort with a 2,048-token thinking budget, and a 480-second HTTP timeout.

The URL runs a dedicated instance of the protected editor. Existing plain-chat sessions keep their original workers. Reopening the URL starts the executable entry or reconnects to a matching open session. The earlier [plain-conversation network](../experiments/editor-chat/chat.lain) and [two-turn browser check](/home/lain/reports/heuristic-editor-native-20261126/browser.log) remain historical evidence.

New editor sessions start with the short editor role and a list of reference IDs. A final expression such as `(docs:read :docs/workspace 0 2048)` delivers a document page to the same worker. Rebuild the staged catalog after editing a reference file. Each session captures its catalog snapshot when it starts. [Editor role](../experiments/editor-chat/prompts/editor-system.txt) · [Catalog builder](../src/lain_harness/file_library.clj) · [Stager](../experiments/editor-chat/stage_execution.py)

Model requests carry dated editor event headers. In the saved program, inspect the `chronology` cell to see each original event, its sequence number, UTC observation time and origin. A user's message ID also appears on the generated source and the compiler observation that answer it. The textbox identifies the ingress within the session. The editor does not supply an authenticated human name. [Session journal and request projection](../experiments/editor-chat/conversation_history.clj)

The native textbox appears below its `interact` form. Scroll over the message history, or focus it and use the keyboard. New replies follow the bottom while you are there and preserve your reading position when you scroll up. The short UTC time beside each message reveals the full journal date and time on hover.

Lain can read and write UTF-8 files in a per-run working directory, read project text through the `project/` prefix, run a saved shell or Python script, and compile a saved Lain file into the active lexical child. The CLI mounts the run's folder read-only at `/work` and provides temporary space at `/tmp`. The exit code and combined output wake the same worker within the current textbox turn. A subsequent CLI call can wake it again. The full examples used by the model are in the [workspace tools prompt](../experiments/editor-chat/prompts/workspace-tools.txt).

Direct model experiments default to temperature 1.0, thinking enabled and 12,288 completion tokens per call, shared by reasoning and visible output. The default HTTP timeout is 600 seconds. Both HTTP transports use the shared settings, and explicit comparison options can override them. [Default settings](../src/lain_harness/blazux.clj)

Pass `{:stream? true}` to the model extension to request streaming completions. Read `(model:preview m)` for a snapshot with `:phase :streaming`, `:request-id`, and accumulated `:thinking` and `:text`. The port starts and settles at `{:phase :idle}`. The native Soul editor enables streaming for new sessions and displays provider reasoning under **Lain · thinking** and generated source under **Lain · writing**. The final reply carries usage, finish reason and the assembled text. [HTTP adapter](../src/lain_harness/completion.clj) · [Session wiring](../experiments/editor-chat/editor_stream_worker.clj)

New editor sessions show a dependency footer on completed replies. Its numbers are local to that run. Direct parents come from the journal. Selected events come from the recognizer, and read events include ancestors actually returned from Datomic. A fallback is labeled separately. Each model dispatch that contributed to the reply has its own line.

Lain can finish a response with `(context:index 4 :derived-from 2 "Paper swatch came from Semi")` to record a directed, Lain-authored claim from event 4 to event 2. Both numbers must be visible in this turn. An identical call returns the same claim ID. `(context:query "paper swatch")` searches descriptions, `(context:query :derived-from)` searches a relation, and `(context:query 4)` returns incoming and outgoing recorded journal links and matching authored claims. Query pages contain up to eight results. Pass the returned `:next` offset as the second argument. The environment returns a database receipt to the same worker. [Tool bindings](../experiments/editor-chat/editor_context_tools.clj) · [Database operations](../experiments/editor-chat/editor_dependency_archive.clj)
