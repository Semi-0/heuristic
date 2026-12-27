;; Reconstruct only the installed, scripted replies. Nothing here issues
;; grants. Each comparison happens at the first use of a fresh evaluator.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[observatory.trace :as t] '[observatory.allocation-trace :as trace]
         '[search.adapter :as search])

(defn parsed [line] (json/read-str line :key-fn keyword))
(defn wire [value] (parsed (json/write-str value)))

(defn replay [prepared config folder]
  (let [events (mapv parsed (str/split-lines (slurp (io/file folder "events.jsonl"))))
        ledger (t/read-events (io/file folder "leases.jsonl"))
        final (trace/replay prepared ledger)
        orders (filterv #(= "order" (:kind %)) events)
        pool (iso/pool 1 4)
        cold (atom [])]
    (assert (and (:sealed final) (empty? (:busy final)) (= 12 (:remaining final))
                 (= (:initial config) (:source (first orders))) (= 11 (count orders))))
    (try
      (reduce
        (fn [{:keys [prior callback]} [i {:keys [source decision role] :as event}]]
          (let [{:keys [observations offer]} decision
                supplied (some? source)
                sample (assoc (if supplied {:source (a/recorded-source (:library config) event) :prior prior}
                                           callback)
                              :version (:turn observations) :observations observations)
                use (volatile! 0)
                query (fn [request]
                        (let [response (iso/pooled-query! pool request)]
                          (vreset! use (:use response)) (:answer response)))
                reply (a/proposal! prepared query sample)
                keys [:resample :trials :retained]]
            (assert (and (= "scheduled" (:status decision)) (= offer (:plan reply))
                         (:continuation reply)
                         (= (select-keys decision keys) (wire (select-keys reply keys))))
                    [role i reply decision])
            (when (:trials reply)
              (assert (and (= 1 @use) (false? (:reused reply))))
              (swap! cold conj i))
            (println (.getName folder) i role (:turn observations) @use
                     (get-in reply [:plan :credits]) (:trials reply) (mapv :op (:retained reply)))
            (flush)
            {:prior (or (:retained reply) prior)
             :callback (assoc (select-keys sample [:source :prior])
                              :origin (cond-> (vec (:origin sample))
                                        (not (:resample reply)) (conj observations)))}))
        {} (map-indexed vector orders))
      (assert (= [4 8] @cold))
      (finally (iso/shutdown! pool)))))

;; Execute the exact prompt example and reapply its captured closure
;; with a new board before the next author has had a chance to revise.
(defn example [prepared config]
  (let [text (:author config)
        source (str (:library config) "\n" (subs text (str/index-of text ";; left and right")))
        pool (iso/pool 1 8)
        pair ["left" "right"]
        roster {:authors pair :goals ["input" "input"] :running [] :ready pair
                :withdrawn [] :done [] :repair []}
        board {:capacity 2 :remaining 12 :refutations 0 :roster roster}
        row (fn [id role exit] {:id id :source role :ms (* 5 id) :exit exit :kind "trial"})
        start [(row 1 "left" 1)]
        both (conj start (row 2 "right" 0))
        ask (fn [history facts]
              (let [reply (a/propose! prepared pool
                            {:source source :origin history :version 1 :observations facts})]
                (assert (:continuation reply) reply)
                reply))]
    (try
      (let [first (ask nil board)
            partial (ask [board] (assoc board :timeline start))
            picked (ask [board] (assoc board :timeline both))
            next (ask [board (assoc board :timeline both)] (assoc board :timeline start))]
        (assert (and (= pair (get-in first [:plan :credits])) (:resample partial)
                     (empty? (get-in partial [:plan :credits])) (nil? (:retained partial))
                     (= [["right"] ["left"]] (:trials picked))
                     (= ["right"] (get-in picked [:plan :credits]) (get-in next [:plan :credits]))
                     (:resample next) (:reused next)))
        (println "prompt, partial evidence, sibling comparison and captured winner passed"))
      (finally (iso/shutdown! pool)))))

(try
  (let [[folder] *command-line-args*
        prepared (a/prepare (search/prepare))
        config (parsed (slurp (io/file folder "installed.json")))]
    (doseq [arm ["right" "left"]] (replay prepared config (io/file folder arm)))
    (example prepared config))
  (finally (shutdown-agents)))
