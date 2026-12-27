;; Only the trusted mount capability and the final admission record cross here.
(require '[clojure.java.io :as io] '[observatory.controller :as controller]
         '[observatory.trace :as trace] '[search.live :as live] '[world.primitives :as world])
(let [[out limit dev] *command-line-args*
      lib (reduce world/library (live/install (controller/compiler))
            ["observatory/workspaces.lain" "observatory/scratch.lain"])
      source (str "(define storage:port (data:record :limit " (parse-long limit)
                  " :dev " (parse-long dev) "))\n"
                  (slurp (io/resource "observatory/deepswe/scratch_control.lain")))
      result (world/base (world/result (world/start (world/source lib "scratch" source)) "scratch"))]
  (assert (and (map? result) (pos? (get-in result [:branch :worker :app]))
               (pos? (get-in result [:native :collector :app]))))
  (spit out (trace/encode result)))
(shutdown-agents)
