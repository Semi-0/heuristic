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
