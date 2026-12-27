;; Validate the generic one-receipt interface in Lain. An optional earlier
;; source directory enables a paired comparison on identical live cursors.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[observatory.swe.bridge :as bridge] '[observatory.controller :as controller]
         '[world.primitives :as world] '[search.live :as live] '[search.adapter :as search]
         '[propagators.compiler-2.session.host :as host])

(defn selections [items]
  (cons [] (for [x items
                 tail (selections (remove #{x} items))]
             (into [x] tail))))

(defn check-codec [program]
  (let [source "(define read-selection
                  (network [s]
                    (data:record :done (effect:selected (data:get s :instruction) (data:get s :value)))))
                (flow:machine (data:record :next read-selection))"
        query (search/prepare-query (search/open-flow program source) :next)
        choices ["writer" "reader" "critic" "publisher"]
        instruction {:type "selection" :codes "91X!yz" :choices choices}
        positions (zipmap choices (:codes instruction))
        groups (selections choices)]
    (assert (= 65 (count groups) (count (set groups))))
    (doseq [team groups]
      (let [v (apply str (map positions team))]
        (assert (#'bridge/selection? instruction v))
        (assert (= team (query {:instruction instruction :value v})) [team v])))
    (doseq [v [0 false nil ["9"] {} "99" "yz" " " "91X!9" "1?" "Ω"]]
      (assert (not (#'bridge/selection? instruction v))))
    (doseq [bad [{:codes "91X"} {:codes "91X1"} {:codes "9 X!"} {:codes "Ω1X!"}
                 {:choices ["a" "a"]} {:choices [nil]} {:choices {}}]]
      (assert (not (#'bridge/selection? (merge instruction bad) ""))))
    (println "65 ordered selections, 11 invalid receipts and 7 invalid instructions checked")
    (flush)))

(defn exercise [program variant names round ordinal]
  (let [owner (live/open! program)
        run 'portfolio:active
        state #(live/state owner run)
        post (fn [actor op value]
               (let [cursor (state)
                     [r & more] (search/requests cursor)
                     target (get-in cursor [:machine :waiting (:ticket r) :state :request :target])]
                 (assert (and (empty? more) (= actor (:id target))
                              (= op (get-in target [:instruction :op]))
                              (#'bridge/effect-value? cursor r value)) [actor op value target])
                 (live/submit! owner run (assoc r :value value))))
        team ["left" "right" "tool" "late"]
        values (if (= variant :serial) (conj names 0) [(apply str (map (zipmap team "abcd") names))])]
    (try
      (post "collector" "base" true)
      (post "collector" "split" "dialogue")
      (post "order" "order" 1)
      (let [start (System/nanoTime)
            _ (post "inference" "arrival" "architect")
            read-at (System/nanoTime)
            first-ticket (first (search/requests (state)))
            _ (doseq [v values] (post "architect" "opening" v))
            finish (System/nanoTime)
            cursor (state)
            pending (#'bridge/pending cursor)]
        (assert (= (count pending) (count (distinct (map :ticket pending)))))
        (assert (not-any? #{first-ticket} (search/requests cursor)))
        (if (seq names)
          (assert (= (mapv (fn [r] [r {:type "exit" :op "shell" :readers [r]}]) names)
                     (mapv (juxt :role :instruction) pending)) [names pending])
          (assert (and (= ["order"] (mapv :role pending))
                       (= "revision" (get-in pending [0 :instruction :purpose])))))
        (println (json/write-str {:variant variant :names names :round round :ordinal ordinal
                                  :receipts (count values) :selection-ns (- finish read-at)
                                  :dispatch-ns (- finish start) :pending (mapv :role pending)}))
        (flush))
      (finally (host/close! owner)))))

(let [[file previous] *command-line-args*
      modules (json/write-str (get-in (json/read-str (slurp file) :key-fn keyword) [:assembly :program]))
      shared (reduce world/library (live/install (controller/compiler))
               ["search/receive.lain" "search/runner.lain"])
      load-lib (fn [mode file]
                 (let [path (str "observatory/" file)]
                   (if (= mode :serial)
                     (slurp (io/file previous file))
                     (slurp (io/resource path)))))
      build (fn [mode]
              (reduce (fn [s file] (world/source s (str "observatory/" file) (load-lib mode file)))
                      shared ["effects.lain" "workspaces.lain" "portfolio_runner.lain"]))
      current (build :single)]
  (try
    (check-codec current)
    (when previous
      (let [programs {:single (#'bridge/application current modules)
                      :serial (#'bridge/application (build :serial) modules)}
            arms [[] ["late"] ["tool" "left"] ["late" "right" "left" "tool"]]]
        (doseq [mode [:serial :single]]
          (exercise (programs mode) mode (last arms) -1 0))
        (doseq [i (range 4)
                names (take 4 (drop i (cycle arms)))
                [j mode] (map-indexed vector (if (odd? i) [:single :serial] [:serial :single]))]
          (exercise (programs mode) mode names i j))))
    (finally (shutdown-agents))))
