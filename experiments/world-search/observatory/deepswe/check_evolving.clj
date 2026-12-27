;; Same author, no provider. Change a task, revert it, and exercise a
;; repeated window through independent replacement evaluators.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt] '[observatory.isolate :as iso]
         '[search.adapter :as search])

(def src
  "(define a (agenda:task \"a\" \"north\" (data:vector) \"First observation\"))
   (define b (agenda:task \"b\" \"south\" (data:vector) \"Independent\"))
   (define tail (agenda:both
     (agenda:task \"d\" \"east\" (data:vector \"a\") \"Derived\")
     (agenda:task \"join\" \"west\" (data:vector \"d\" \"b\") \"Check\")))
   (define tasks (agenda:both (agenda:both a b) tail))
   (define edited (agenda:both b (agenda:both
     (agenda:task \"a\" \"north\" (data:vector) \"Changed observation\") tail)))
   (define change (network [steps met row board]
     (let-cell [kind edits selected]
       (define kind (data:get row :kind))
       (define edits (data:record
         \"move\" (data:record :tasks (agenda:both (agenda:both b a) tail))
         \"change\" (data:record :tasks edited)
         \"restore\" (data:record :tasks tasks)
         \"duplicate\" (data:record :tasks (agenda:both steps a))
         \"forward\" (data:record :tasks (agenda:both tail (agenda:both a b)))
         \"mixed\" (data:record :tasks edited :reported met)
         \"empty\" (data:record)))
       (define selected (data:get edits kind))
       (data:get (data:record true (data:record :reported (data:add met kind))
                              false selected) (= selected :none)))))
   (define plan (plan:evolve-goals tasks (data:vector \"a\" \"b\" \"d\")
     (network [rows] rows) change goals:in-order))")

(let [cfg (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      roles ["north" "south" "east" "west"]
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 4)
      run (fn [author labels worker met]
            (let [sample (merge (or (:callback author) {:source [(:library cfg) src]})
                                {:observations
                                 {:capacity 4 :busy 0 :remaining 12
                                  :roster {:authors roles :goals roles :running [] :withdrawn []
                                           :done [] :repair [] :ready roles}
                                  :timeline (mapv (fn [i label] {:source "north" :id i :ms i :kind label})
                                                  (range 1 100) labels)}
                                 :version (count labels)})
                  result (a/propose! prepared pool sample)]
              (println labels :warm (:reused result) :agenda (select-keys (:agenda result) [:open :reported])
                       :error (:error result))
              (flush)
              (if worker
                (assert (and (= [worker] (get-in result [:plan :credits]))
                             (= met (get-in result [:agenda :reported]))) result)
                (assert (and (:error result) (nil? (:plan result))) result))
              (when worker (rt/next-author author sample result))))]
  (try
    (let [all ["a" "b" "d"] start (run {} ["open"] "west" all)
          change ["open" "change"]
          revised (run start change "north" ["b"])
          same (run revised change "north" ["b"])]
      (assert (= (:callback revised) (:callback same)))
      (run start ["open" "move"] "west" ["b" "a" "d"])
      (run revised (conj change "a") "east" ["b" "a"])
      (run start ["open" "change" "restore" "d" "a"] "east" ["a" "b"])
      (run start ["open" "change" "restore" "a" "d"] "west" all)
      (doseq [kind ["duplicate" "forward" "mixed" "empty" "unknown"]]
        (run start ["open" kind "restore"] nil nil)))
    (println "PASS graph identity, reorder, change, restoration, cold continuation and invalid edits")
    (finally (iso/shutdown! pool) (shutdown-agents))))
