;; Evaluate one new admission using observations from the trusted owner.
;; Also exercise rejection on a stale image, an unsealed input, an undersized
;; disk and a caller that wants to initialize its own workspace.
(require '[clojure.java.io :as io] '[observatory.controller :as controller]
         '[observatory.trace :as trace] '[search.live :as live] '[world.primitives :as world])
(let [[image wanted required smallest] *command-line-args*
      lib (world/library (live/install (controller/compiler)) "observatory/scratch.lain")
      size (parse-long smallest)
      observation (fn [id sealed capacity]
                    (str "(data:record :source " (pr-str image)
                         " :requested " (pr-str id) " :sealed " sealed
                         " :required " (parse-long required) " :smallest " capacity ")"))
      source (str "(define available " (observation wanted true size) ")\n"
                  "(define decline (storage:reuse-when (network [obs] false)))\n"
                  "(data:record :selected (storage:reuse available)\n"
                  " :wrong (storage:reuse " (observation "unrelated" true size) ")\n"
                  " :open (storage:reuse " (observation wanted false size) ")\n"
                  " :small (storage:reuse " (observation wanted true 0) ")\n"
                  " :declined (decline available))")
      result (world/base (world/result (world/start (world/source lib "admission" source)) "admission"))]
  (assert (and (map? result) (every? #(= {:method "copy"} (get result %)) [:wrong :open :small :declined])))
  (println (trace/encode result)))
(shutdown-agents)
