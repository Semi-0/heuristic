# When the model stops before handing off

On January 2 we checked where a long solve can lose its result. Three completed Qwen responses ended without an answer or a tool call. A separate Mistral Nano run failed during a proposed tool call. Both failures surfaced as Autolith error `-32603`. The client error alone cannot tell us which recovery would be safe.

## Evidence from actual model calls

We counted terminal provider responses with a finish reason, no stream error, and a complete stream. A response is empty if it contains neither non-whitespace answer text nor a tool call. A tool call without prose counts as an action. Counts come from the archived provider streams, checked against their request ledgers. No timed solve ran again.

| Autolith 0.84.0 assignment | Responses with tool calls | Text only | Empty stop | Other |
| --- | ---: | ---: | ---: | --- |
| A · direct Go | 116 | 1 | 0 | — |
| B · fixed team | 185 | 2 | 0 | Two local slot refusals before inference |
| C · solo Lain to Go | 48 | 0 | 1 | — |
| D · Lain-guided team | 166 | 2 | 1 | — |
| E · Clojure application | 116 | 0 | 0 | One outstanding request at the deadline |
| F · Lain application | 86 | 0 | 1 | — |
| Separate Nano self-repair attempt | 16 | 0 | 0 | One in-stream provider error |

The first six used Qwen3.8 Flash Next. Across 725 completed responses, three ended empty. In C, D's replay worker and F the provider reported respectively 193 of 195, 21 of 22 and 2,051 of 2,054 generated tokens as reasoning. All ended with a normal stop. No output limit was reached. The streams do not identify whether the model stopped early or the serving stack failed to extract an action. D's parent still submitted. C and F stopped without exporting an application. E timed out separately. The [Go results](2027-01-02-model-first.md#final-january-results) and [JVM results](2027-01-02-jvm-follow-up.md#final-jvm-results) retain their original grades.

The independent repair attempt used local Mistral Nano via Ollama, temperature 1 and requested xhigh effort. Autolith loaded the Lain modeling skill and received source inspection results. At 303 seconds the provider returned an in-stream API error during a tool call. It supplied no terminal usage. The proposed read never ran. Sixteen receipts account for 606,838 tokens. The session produced no Lain model or Lisp patch. All 132 targeted regression cases passed on the unchanged release. The source and installation stayed intact.

## Scripted controls

These were offline client tests. A scripted provider offered a valid answer on the next request. We counted actual requests, process results and marker writes independently. OpenCode and Autolith used Chat Completions fixtures with their respective tool schemas. Codex used equivalent Responses API events in the two empty cases. The CLI and ACP interfaces differ. No production service or private prompt was replayed.

| Condition | Autolith 0.84.0 | OpenCode 1.19.6 | Codex CLI 0.180.0 |
| --- | --- | --- | --- |
| Ordinary visible answer | Delivered | Delivered | Delivered |
| Reasoning only, normal completion | Error, one request | Exit 0 without answer, one request | Exit 0 without answer, one request |
| Write succeeds before next empty turn | One write, error | One write, exit 0 without answer | Untested |
| Complete tool arguments followed by an in-stream error | Zero writes, error | One write in each of three trials, error | Untested |
| Disconnect before completion | Untested here | Untested here | Retried and delivered the answer |

OpenCode also loaded the skill and passed an actual Lain result of 15 and the supporting hypothesis back to the fixture. The command required ripgrep and a resolvable local hostname. In a separate control, OpenCode retried HTTP 429 and 503. Changing the interrupted stream's error message to indicate unavailability triggered a retry. When the scripted provider emitted the same write again, the file contained two markers. A partial argument alone produced no write. These outcomes apply to the tested versions and event sequences.

Autolith's [turn handler](https://github.com/lambda-symbolics/autolith/blob/051753b50dcab67508f616c9572e5e54aa3d4f22/src/agent/runtime.lisp#L2170-L2177) checks whether pending work can wake an empty turn. Its [transport retries](https://github.com/lambda-symbolics/cl-llm-provider-api/blob/1db055f66c668c2737584473b463d21564f3994f/src/engine.lisp#L261-L302) apply to eligible failures. A normal stop can bypass them.

## Research question

Can a bounded continuation recover an empty turn without repeating a committed effect? A necessary negative control is a write that succeeds before an error hides its completion. Check the effect independently, account for every attempt, respect cancellation and limits, and require a verified handoff. Preserve a pending job's opportunity to wake its owner. No retry change was installed.

Sixteen complete Nano responses on a different task cannot establish a reliability advantage. The next comparison holds the client, tasks and graders fixed across fresh A, C and F conditions. Changing the model and serving backend together limits attribution to the combined setup.

Private evidence is under the operator's reports directory in the January SCC, Autolith empty-turn, OpenCode preflight and Codex empty-preflight folders. The public record excludes prompts, model output, candidate patches, private journals and machine configuration.
