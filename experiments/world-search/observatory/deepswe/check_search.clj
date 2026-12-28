;; Run through the installed full_solve portfolio and isolated planner.
;; Input is the JSON projection of library, initial and offer from pilot.client.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.isolate :as iso] '[observatory.allocation-runtime :as rt]
         '[search.adapter :as search])
(let [{:keys [library initial offer]} (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      compiler (search/prepare)
      prepared (a/with-offer (a/prepare compiler) compiler offer)
      pool (iso/pool 1 8)
      authors ["left" "right" "tool" "late"]
      roster {:authors authors :goals (vec (repeat 4 "candidate")) :done [] :repair []
              :clock-roles (conj authors "architect") :ready ["architect"] :withdrawn [] :running []}
      opening {:calls-free 512 :registers 1 :capacity 4 :remaining 512 :busy 0 :draining 0
               :object-version 1 :roster roster :turn 2 :thinking-min 1 :output-max 32768 :output-min 256
               :timeline [{:kind "open" :source "session" :id 1 :ms 0}]
               :clock {:elapsed-ms 0 :remaining-ms 10800000
                       :workers (zipmap (map keyword (:clock-roles roster)) (repeat {}))}}
      sample (fn [ctx b] (assoc ctx :observations b :version (dec (:turn b)) :allow-restart true))
      start (sample {:source [library initial]} opening)
      submit (fn [ctx b] (a/propose! prepared pool (sample ctx b)))
      due [10797898 10797888 0 0]
      saved {:save-state [0 0 4 4] :save-due-ms due :save-task [0 0 2 2]
             :save-note [0 0 0 0] :save-clock [6 350000 387068 420884]}
      board (-> opening
                (assoc :capacity 2 :turn 50 :measurements saved)
                (assoc-in [:clock :elapsed-ms] 351576)
                (assoc-in [:clock :remaining-ms] 10448424)
                (assoc-in [:roster :ready] ["left" "right"])
                (assoc-in [:roster :consultants] ["architect"]))
      probe (fn [id role exit] {:id id :ms 351575 :kind "probe" :source role :exit exit})]
  (try
    (let [out (submit start opening)
          ctx (:callback (rt/next-author {} start out))
          run (fn [b]
                (let [result (submit ctx b)]
                  (println "offer" (get-in result [:plan :credits]) (:trials result)
                           (get-in result [:brief :save-note]) (:error result))
                  (flush)
                  (assert (nil? (:error result)))
                  (assert (= due (get-in result [:brief :save-due-ms])))
                  (assert (= ["active" "active"] (take 2 (get-in result [:brief :states]))))
                  result))
          left (probe 7 "left" 1)
          right (probe 8 "right" 0)
          mixed (assoc board :timeline [left right])]
      (assert (= ["architect"] (get-in out [:plan :credits])) (:error out))
      (let [r (run mixed)
            columns (select-keys (:brief r) (keys saved))
            repeated (run (assoc mixed :measurements columns))
            changed (run (assoc mixed :measurements columns
                              :timeline [left right (probe 9 "left" 0)]))]
        (assert (= [["right"] ["left"]] (:trials r)))
        (assert (= ["architect" "right"] (get-in r [:plan :credits])))
        (assert (= [3 2 0 0] (:save-note columns)))
        (assert (nil? (:trials repeated)))
        (assert (= (:save-note columns) (get-in repeated [:brief :save-note])))
        (assert (= [["left"] []] (:trials changed)))
        (assert (= [2 2 0 0] (get-in changed [:brief :save-note])))
        (println "PASS selective recovery, one free worker grant, repeated and fresh receipts"))
      (let [busy (-> board (assoc :capacity 3 :busy 1 :timeline [left])
                     (assoc-in [:roster :ready] ["left"]) (assoc-in [:roster :running] ["right"])
                     (assoc-in [:measurements :save-note] [0 2 0 0]))
            r (run busy)]
        (assert (= [[] ["left"]] (:trials r)))
        (assert (some #{"right"} (get-in r [:plan :team])))
        (assert (= [3 2 0 0] (get-in r [:brief :save-note])))
        (println "PASS failed check preserves independent in-flight work"))
      (doseq [[row classification] [[(probe 7 "left" 127) 4]
                                    [(assoc left :kind "trial") 0]
                                    [(-> left (dissoc :exit) (assoc :kind "signal-probe")) 0]]]
        (let [r (run (assoc board :timeline [row]))]
          (assert (nil? (:trials r)))
          (assert (= classification (get-in r [:brief :save-note 0])))))
      (println "PASS inconclusive exit, ordinary shared command, untrusted signal"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
