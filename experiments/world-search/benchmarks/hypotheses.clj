(ns benchmarks.hypotheses
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [search.adapter :as search]))

(defn -main [& [n model-file]]
  (let [n (if n (parse-long n) 5)
        _ (when-not (pos-int? n) (throw (ex-info "Expected positive trial count" {})))
        library (search/prepare)
        chain (if model-file
                (str (slurp model-file) "\n(ddb:solve goal)")
                (slurp (io/resource "examples/hypotheses.lain")))
        full-check (if model-file "(= result 41)" "(= (c (b (a 5))) 41)")
        cases [["chain" chain '[[plus-ten triple minus-four]]]
               ["unreachable" (str/replace chain "41" "99") []]
               ["upstream" (str/replace chain full-check "(= (a 5) 6)")
                '[[plus-one double minus-one] [plus-one double minus-four]
                  [plus-one triple minus-one] [plus-one triple minus-four]]]]]
    (doseq [[label text expected] cases]
      (let [trial (fn []
                    (let [start (System/nanoTime)
                          r (search/run (search/question library text))
                          ms (/ (- (System/nanoTime) start) 1e6)]
                      (when-not (= expected (:answers r))
                        (throw (ex-info "Benchmark answer mismatch" {:case label :result r})))
                      {:ms ms :search (select-keys r [:status :tells :recoveries :pruned :jumps :resolutions])}))]
        (trial)
        (let [samples (vec (repeatedly n trial))]
          (prn {:case label :samples-ms (mapv :ms samples) :search (:search (first samples))})))))
  (shutdown-agents))
