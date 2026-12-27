;; Query both outcomes of a single offer without access to target tests.
;; No admission, dispatch, solver or provider calls.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(defn rejection [board role]
  (-> board (update :turn inc) (update :remaining dec) (update :refutations inc)
      (update-in [:clock :elapsed-ms] inc) (update-in [:clock :remaining-ms] dec)
      (update :timeline conj {:id (inc (:id (peek (:timeline board))))
                              :source role :kind "refutation"
                              :ms (inc (get-in board [:clock :elapsed-ms]))})))

(let [[package inputs output] *command-line-args*
      read-json #(json/read-str (slurp %) :key-fn keyword)
      {:keys [library]} (read-json package)
      cases (read-json inputs)
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      ask (fn [code origin board]
            (let [answer (a/propose! prepared pool
                           {:version (:turn board) :allow-restart true
                            :source [library code] :origin origin :observations board})]
              (assert (:continuation answer) (select-keys answer [:error :plan]))
              answer))
      credits #(get-in % [:plan :credits])
      pair (fn [board code]
             (let [initial (credits (ask code nil board))]
               (assert (= 1 (count initial)))
               {:open initial
                :reject (credits (ask code [board] (rejection board (first initial))))}))]
  (try
    (let [outcomes
          (mapv (fn [{:keys [donor direct wrapped board]}]
                  (println :donor donor)
                  (flush)
                  (let [solo (pair board direct)
                        both (pair board wrapped)]
                    (println :direct solo :wrapped both)
                    (flush)
                    (assert (= (:open solo) (:open both)))
                    {:donor donor :direct solo :wrapped both}))
                cases)]
      (spit output (json/write-str outcomes)))
    (finally (iso/shutdown! pool) (shutdown-agents))))
