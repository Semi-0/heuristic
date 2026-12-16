# Composing Soul tool results

The December 1 editor test used the resident Soul JVM and the session extension API. The compiler allocates an output cell for a primitive call. Managed asynchronous replies enter that cell through the primitive support algebra after invocation identity validation.

The [result operators](../experiments/editor-chat/editor_cell_results.clj) project document, fetch and search receipts as ordinary data. The [startup scope](../lib/editor-session.lain) explicitly captures the chronology cell. Journal pages track that cell. Context operations sample the visible journal at invocation and publish the Datomic answer through a managed callback. An index operation still writes the requested durable claim. An existing query requires an input change or a new call to read later database writes.

    (define items (journal:index 0))
    (define id (result:get items :events 0 :id))
    (define entry (journal:read id 0))
    (reply (result:get entry :speaker))

Controlled compiled forms passed in the model’s lexical child. The journal chain produced the environment speaker. A disposable context-index result supplied the relation for a context-query and the downstream projection returned the indexed description. A file read and formatter installed before their path was available both settled after premise activation and both withdrew to unknown after retraction. The live web reader supplied HTTP 200 to a downstream projection. The old forward-reference startup attempt stayed unknown. Explicitly passing chronology to the scope factory fixed the fresh-session check. The current chat retained its run ID and 14 existing entries during installation.

These checks used controlled source via incremental compilation. They establish the cell interface on these paths. Model reliability, retraction of external side effects, and invalidation after out-of-band database writes remain unverified. Two disposable cleanup requests returned unverified cleanup. Workspace-wide CI was outside the focused run.
