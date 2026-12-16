# Planner memory across session restarts

The writer and reader use the same general planner with different environments. The writer publishes an agent-authored note under a versioned key after admission. The reader supplies the same key, reads a complete page, and includes it in the next request. The missing-key check opens a third session.

Run the public-session probe once per mode, in order, from the pinned Lain runtime with the Heuristic source on the classpath and Datomic Local 1.0.301. Set `LAIN_HARNESS_ROOT` to this repository and `LAIN_OFFLINE_UUID=1`. Create a fresh evidence directory containing empty `write`, `read` and `missing` subdirectories. Launch each JVM through the local resource watchdog.

    clojure.main experiments/planner-memory/probe.clj MODE ABSOLUTE_DATABASE_PATH EVIDENCE_DIRECTORY/MODE

Resolve the probe path relative to Heuristic. Pass the same absolute database path to each invocation. Run `check.clj EVIDENCE_DIRECTORY` through clojure.main to compare the original task, archived note, reader request and reader output. The reader receives a fixed user question. Only the writer sees the randomly generated crate and locker in its task. Each run records its session identity, store operations, admissions, requests, outcome and close receipt.

The compiled pricing control uses the same planner with independent workers and exercises both invoice worlds. Its [evaluation](../delegation/evaluate.clj) checks the branch, invoice and target-quantity supports.
