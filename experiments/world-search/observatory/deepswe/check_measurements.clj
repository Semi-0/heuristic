;; Validate independently of the Python client. No model or active provider.
(require '[observatory.worker :as worker])

(let [encode #'worker/observation-record
      good {:tool-ms [0 9007199254740991] :late-ms [4 8]}]
  (assert (= (encode {:measurements good})
             "(data:record :measurements (data:record :late-ms (data:vector 4 8) :tool-ms (data:vector 0 9007199254740991)))"))
  (assert (= "(data:record :capacity 4)" (encode {:capacity 4})))
  (doseq [columns [nil {} {:a []} {"x" [1]} {:x/y [1]} {(keyword "a) (define plan 0)") [1]}
                   {:x [1] :y [1 2]} {:x [nil]} {:x [(list 1)]} {:x [9007199254740992]}
                   {:x [true]} {:x ["1"]} {:x [-1]} {:x [1.0]} {:x (vec (range 17))}
                   (into {} (for [n (range 13)] [(keyword (str "n" n)) [n]]))]]
    (assert (try (encode {:measurements columns}) false
                 (catch clojure.lang.ExceptionInfo e
                   (= "Invalid measurement columns" (.getMessage e))))))
  (println "PASS aligned columns, unchanged legacy board, 16 rejected shapes"))
(shutdown-agents)
