# Situation calculus

Run `./run.sh example situation` for the [branch and replay example](../examples/situation.lain), then `./run.sh example join` for the [checked join](../examples/join.lain). The [Lain definitions](../world/situation.lain) and [history checks](../world/situations.clj) are exercised by the [world tests](../tests/world_test.clj) and [join tests](../tests/flow_test.clj).

| Signature | Meaning and preconditions |
|---|---|
| `(initial-situation w)` | Makes an empty history at live world `w`. Root parent is `:none`, action is `:initial`. |
| `(world-of s)` | Reads the retained checkpoint of a situation. |
| `(extend s a)` | Publishes a valid [world action](world.md) in a child. Parent and siblings retain all previous evidence. Invalid or occupied inputs fail. |
| `(parent s)`, `(action s)` | For a child, return the actual prior situation and its incoming action respectively. |
| `(observe s target)` | Reads the world observation, including versions and support. A [goal descriptor](goal-graphs.md) refers to its target cell. Unknown IDs fail. |
| `(possible? s a)` | True for a valid spawn or shadow, or a valid tell to a fresh input. Consequences can still conflict. |
| `(actions s)` | Returns a chronological vector excluding the initial marker. |
| `(replay s path)` | Folds extend over an action vector. Empty replay returns `s`. Replaying an impossible action fails. Use the same cell identities. |
| `(situation:join base l r checks)` | The [search extension](../search/adapter.clj) exposes this checked replay. Supply two descendants of the same situation and a vector of observations to retain. Returns a fresh joined history or `:incompatible`. |
| `(situation:root-id s)`, `(situation:facts s)` | Search helpers for a valid tell history. Return the initial world ID and the map of told cell IDs to scalars. [Proof example](../examples/proofs.lain) and [tests](../tests/ddb_test.clj). |

```text
          base ──a──→ l       retain l, r and their checks
            └────b──→ r       replay [a b] at base
                        ├── compatible → reobserve → joined situation
                        └── incompatible → discard proposal
```

For valid actions, `parent(extend(s,a)) = s` and `actions(extend(s,a)) = actions(s) ++ [a]`. Replay preserves the observations of a pure tell history, including TTMS versions. Fresh lineage IDs can differ. The join uses the fork point as the common ancestor. It takes only the suffixes, left first. Equal repeated tells coalesce. Independent tells can commute observationally while their ordered histories differ.

Replay rejects divergent roots, lexical shadows in a suffix, competing tells, newly contradictory cells and changed observations. Spawns can be replayed. Each tell's own observation and all supplied checks must still match exactly. Joining does not overwrite either branch. A history reference retains all its parent checkpoints, unlike a compact world lineage.
