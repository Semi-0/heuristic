# World API

For opt-in binding, loading, rewriting, evaluation and source joins, see the [source-world API](../observatory/README.md#source-worlds).

When trusted libraries occupy nested scopes, [sample the last declaration scope](execution.md#sampling-a-library) so `world:current` and child worlds can resolve all inherited bindings. The initial history is empty. Source actions on descendants still require normal validation and enter the action history.

The [Lain library](../world/world.lain) wraps [session primitives](../world/primitives.clj). Run [world](../examples/world.lain) and [arithmetic](../examples/arithmetic.lain) through the [tutorial](../README.md) or run `./run.sh test world` for the [executable API examples](../tests/world_test.clj), including private projection, history and shadowing.

A world `w` is a live immutable checkpoint. Install the relationships before sampling. The root port receives the settled session after declarations quiesce. Its own consumers run after that sample, keeping the root free of recursive requests. All operations below preserve earlier worlds. Observation and topology queries do not publish anything.

| Signature | Inputs, result and limits |
|---|---|
| `(world:current)` | Returns the same root for consumers of one sample. Pending until the [host starts the session](execution.md). |
| `(cell:reference x)` | Returns the connected cell ID even for an open input. Use references for lexical cells and string values. A string target by itself names a binding. |
| `(tell x v)`, `(world:tell ref v)` | Build a tell for a connected port or supplied reference. Use a number, string, Boolean or usable keyword. A tell receives support on publication. |
| `(world:action? w a)` | Checks the action vocabulary and target existence. A second tell may be well formed but impossible. |
| `(world:extend w a)` | Applies one tell, spawn or lexical forget. Settles a child with the new active source version. Invalid actions, occupied tells and requests for effects fail. |
| `(world:run w)`, `(world:spawn w)` | Return the settled input unchanged or a fresh child sharing its checkpoint and evidence. Run is idempotent. |
| `(world:alternatives w as)` | Returns one independent extension per action in vector order. Invalid actions fail as for extend. |
| `(world:forget w name)` | Shadows an existing binding in a fresh frame. The old ID still observes the original value. Unknown names fail. |
| `(world:observe w target)`, `(world:inspect w target)` | Read a known cell by reference, direct input or binding name. Inspect also gives snapshot node name, kind and neighboring IDs. Unknown explicit references fail. |
| `(world:valid? w support)` | True for a usable TTMS support set whose sources each have exactly that current state in the checkpoint. An empty set is unconditional. |
| `(world:once w a target)` | Runs one fresh tell privately and returns a supported scalar with its state. Rejects other actions and non-scalar projections. The parent's topology stays unchanged. |
| `(world:lineage w)`, `(world:release w)` | Return ID, action and parent lineage without live checkpoints. Release is functional. Drop other aliases to let a checkpoint be collected. |
| `(world:parent w)`, `(world:action w)` | Return the direct parent lineage and incoming action respectively. The root gives `:none` and `:initial`. |
| `(world:ancestors w)`, `(world:neighbors w)` | Return a nearest-first vector of ancestor lineages or a record of immediate parent and action. No descendant registry is kept. |

Observations carry `:cell`, `:value`, `:status`, `:open?`, `:evidence` and `:versions`. A missing base is `:pending`, invalid support is `:stale`, an inconsistent value is `:contradiction` and a settled current scalar is `:ready`. Only a genuinely empty cell accepts a tell. A ready false value can reject a required Boolean. False in an arbitrary subexpression has no such authority. See [DDB](ddb.md).
