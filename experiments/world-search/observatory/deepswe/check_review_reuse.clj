;; Replay the same accepted observations in independent evaluator processes.
;; Only the author program and the retained child differ between variants.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search]
         '[clojure.string :as str])

(let [[package inputs journal output] *command-line-args*
      decode #(json/read-str % :key-fn keyword)
      {:keys [library]} (decode (slurp package))
      {:keys [source reuse measurements]} (decode (slurp inputs))
      orders (->> (str/split-lines (slurp journal)) (map decode)
                  (filter #(= "order" (:kind %))) vec)
      [_ opening first-work failure] orders
      decisions (mapv :decision (rest orders))
      prior (get-in failure [:decision :retained])
      prepared (a/prepare (search/prepare))
      trial (fn [mode]
              (let [pool (iso/pool 1 8)
                    restore (= mode :reuse)
                    step (fn [[history results] expected]
                           (let [board (:observations expected)
                                 request {:version (:turn board)
                                          :source [library (if restore reuse source)]
                                          :prior (when restore prior) :origin (not-empty history)
                                          :observations board}
                                 t (System/nanoTime)
                                 ans (a/propose! prepared pool request)
                                 seconds (/ (- (System/nanoTime) t) 1e9)
                                 result (assoc (select-keys ans [:plan :resample :trials :retained
                                                                  :reused :phases-ns])
                                               :seconds seconds)]
                             (println mode (:turn board) (get-in ans [:plan :credits])
                                      (:trials ans) (:reused ans) seconds (:error ans))
                             (flush)
                             (assert (and (:continuation ans) (= (:offer expected) (:plan ans))
                                          (= (boolean (:resample expected)) (boolean (:resample ans)))
                                          (= (boolean (:reused expected)) (boolean (:reused ans)))) result)
                             (if (:trials expected)
                               (assert (and (= (if restore [[]] (:trials expected)) (:trials ans))
                                            (= prior (decode (json/write-str (:retained ans))))) result)
                               (assert (and (nil? (:trials ans)) (nil? (:retained ans))) result))
                             [(if (:resample ans) history (conj history board)) (conj results result)]))]
                (try
                  (let [[_ rows] (reduce step [[] []] decisions)]
                    {:mode mode :rows rows :seconds (reduce + (map :seconds rows))})
                  (finally (iso/shutdown! pool)))))]
  (assert (and (= 4 (count orders)) (= source (:source opening))
               (get-in first-work [:decision :resample])
               (= [["architect"] [] ["right"] ["late"]]
                  (mapv #(get-in % [:decision :offer :credits]) orders))
               (= [[] ["architect"]] (get-in failure [:decision :trials]))
               (= ["load"] (mapv :op prior))
               (every? #(= measurements (get-in % [:observations :measurements])) decisions)))
  (try
    (spit output (json/write-str (mapv trial [:compare :reuse :reuse :compare])))
    (println "PASS same offers, same retained source, one trial on reuse")
    (finally (shutdown-agents))))
