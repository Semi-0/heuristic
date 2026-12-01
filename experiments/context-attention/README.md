# Running the context and attention checks

Use a neighboring checkout of [the editor delivery runtime](https://github.com/Semi-0/datalog-research/commit/e6b6891682dbfd6bf63053d314fae2bfe08e0675) at `../lain-harness-runtime`, or set `LAIN_RUNTIME_ROOT`. The launcher pins the compiler and Datomic dependencies. Run these commands from the heuristic root.

```sh
experiments/context-attention/run.sh control 104
experiments/context-attention/run.sh negative 104
experiments/context-attention/run.sh live 103 attention
experiments/context-attention/run.sh repair-check experiments/context-attention/fixtures/original.lain experiments/context-attention/fixtures/control.lain
```

The Python trials use an existing local Soul editor runtime and a working template session. Set `LAIN_EDITOR_API_URL` to its loopback API and `LAIN_EDITOR_CREDENTIAL_FILE` to its configured bearer file. Each driver creates and closes disposable sessions. Supply the runtime's per-run file workspace and a new output directory.

```sh
python3 experiments/context-attention/repair_editor.py --help
python3 experiments/context-attention/display_editor.py --help
python3 experiments/context-attention/loop_trial.py --help
```

[Prompt, repair and display outcomes](../../docs/2026-12-01-context-attention.md) · [Incident intake experiment](../../docs/2026-12-01-intake-policy.md)

For a feedback trial, pass `--prior-trial /path/to/first/trial.json` to the intake runner with a fresh output directory. It recompiles the previous policy, checks that its routing decisions reproduce, and gives the worker that policy as its starting point.

Add `--repair-attempts 2` to allow up to two further edits against the public routing audit. The default is zero. The runner freezes and scores the selected policy before generating either held-out briefing. Each briefing is scored once on its visible answer and the ordered IDs actually delivered.

To test learning from earlier failures, run `experiments/context-attention/run.sh feedback /absolute/new/evidence-directory` with its parent directory already present. The model reviews the saved stock and world receipts, writes one note, and runs two paired three-task fixtures with and without that note. See the [experiment design](../../docs/2026-12-01-context-attention.md#learning-from-the-failed-tasks).

Use the optional final argument `contrast` to show the expected and observed behavior side by side and run a separate fixture pair. To test a direct edit, run `experiments/context-attention/run.sh repair-stock /absolute/new/output /path/to/214-without-note-attention.edn`. The optional last argument `labeled` includes the emitting subscription for each event. `labeled-thinking` uses those same receipts and the original medium-effort model profile. The driver reproduces the stored failure before it requests an edit. It allows two training attempts and runs the frozen programs on both held-out sequences.

For a separate delivery correction after a failed compile, run `experiments/context-attention/run.sh deliver-stock /absolute/new/output /path/to/failed-stock-run/summary.edn`. The worker gets its last submission and the compiler diagnostic. The same runtime scores its one replacement.
