;; The same author declaration runs with and without extra provider limits.
;; Use the normal isolated evaluator and the same installed offer query.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.isolate :as iso] '[search.adapter :as search])
(let [{:keys [library offer cases]} (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      board (assoc-in (:board (first cases)) [:roster :ready] ["tool" "late"])
      fixed (-> board (dissoc :thinking-min :output-min :output-max) (assoc :output-fixed 12288))
      author "(define sample:pair (plan:team (data:vector \"tool\" \"late\")))
              (define sample:left (network [rows b o] (data:record :tokens 1024 :thinking 512)))
              (define sample:right (network [rows b o] (data:record :tokens 768 :thinking 384)))
              (define sample:both (network [f p] (plan:map-offers (generation:split \"tool\" f) p)))
              (define sample:peer (plan:map-offers (generation:split \"late\" sample:left) (sample:both sample:left sample:pair)))
              (define plan (sample:both sample:right sample:peer))"
      compiler (search/prepare)
      prep (a/with-offer (a/prepare compiler) compiler offer)
      pool (iso/pool 1 8)
      run (fn [b]
            (let [r (a/propose! prep pool {:source [library author] :observations b :version (:turn b)})]
              (println (select-keys r [:error :outputs :plan]))
              (flush)
              r))]
  (try
    (let [r (run board) plain (run fixed)]
      (assert (and (:continuation r) (:continuation plain)
                   (= ["tool" "late"] (get-in r [:plan :credits]))
                   (= (:plan r) (:plan plain)) (not (contains? plain :outputs))
                   (= [{:role "late" :tokens 1024 :thinking 512}
                       {:role "tool" :tokens 768 :thinking 384}] (:outputs r))))
      (assert (:error (run (assoc board :thinking-min 400))))
      (println "PASS peer limit, replacement, fixed port and invalid limit"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
