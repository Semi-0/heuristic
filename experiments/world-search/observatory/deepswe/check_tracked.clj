;; Withdraw one premise and reintroduce it within a single wake.
;; A dependent report must be observed again. The other root is untouched.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt] '[observatory.isolate :as iso]
         '[search.adapter :as search])

(def src
  "(define roots (agenda:both
     (agenda:task \"a\" \"north\" (data:vector) \"First observation\")
     (agenda:task \"b\" \"south\" (data:vector) \"Independent\")))
   (define tasks (agenda:both roots (agenda:both
     (agenda:task \"d\" \"east\" (data:vector \"a\") \"Derived\")
     (agenda:task \"join\" \"west\" (data:vector \"d\" \"b\") \"Check\"))))
   (define change (network [met row b]
     (let-cell [kind]
       (define kind (data:get row :kind))
       (if (= kind \"refutation\") (data:exclude met (data:vector \"a\"))
         (data:add met kind)))))
   (define plan (plan:track-goals tasks (data:vector \"a\" \"b\" \"d\")
     (network [rows] rows) change goals:in-order))")

(let [cfg (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      roles ["north" "south" "east" "west"]
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 4)
      full (str (:library cfg) "\n" src)
      facts (fn [labels]
              {:capacity 4 :busy 0 :remaining 12
               :roster {:authors roles :goals roles :running [] :withdrawn [] :done [] :repair [] :ready roles}
               :timeline (mapv (fn [i label] {:source "north" :id i :ms i :kind label})
                               (range 1 100) labels)})
      run (fn [author labels worker met]
            (let [sample (merge (or (:callback author) {:source full})
                                {:observations (facts labels) :version (count labels)})
                  result (a/propose! prepared pool sample)]
              (if worker
                (assert (and (= [worker] (get-in result [:plan :credits]))
                             (= met (get-in result [:agenda :reported]))) result)
                (assert (and (:error result) (nil? (:plan result))) result))
              (println labels :warm (:reused result) :worker worker :met met)
              (flush)
              (when worker (rt/next-author author sample result))))]
  (try
    (let [met ["a" "b" "d"] reduced ["a" "b"]
          start (run {} ["open"] "west" met)
          batch ["open" "refutation" "a"]
          lost (run start batch "east" reduced)
          same (run lost batch "east" reduced)]
      (assert (= (:callback lost) (:callback same)))
      (run start ["open" "refutation" "d" "a"] "east" reduced)
      (run lost (conj batch "d") "west" met)
      (run start ["open" "unknown" "refutation"] nil nil))
    (println "PASS ordered withdrawal, blocked claim, stale batch, restoration and invalid ID")
    (finally (iso/shutdown! pool) (shutdown-agents))))
