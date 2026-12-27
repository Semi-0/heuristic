;; Compare Lain's batched resolver with the ordered fold, before the
;; allocator or a verifier can mask a mistake. Supply installed("open") JSON.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[search.adapter :as search])

(def declarations
  "(define x (agenda:task \"x\" \"left\" (data:vector) \"Locate\"))
   (define y (agenda:task \"y\" \"right\" (data:vector) \"Independent\"))
   (define z (agenda:task \"z\" \"tool\" (data:vector \"x\") \"Repair\"))
   (define w (agenda:task \"w\" \"left\" (data:vector \"z\" \"y\") \"Join\"))
   (define graph (agenda:both (agenda:both x y) (agenda:both z w)))")

(defn compare-goals [pool library graph reports]
  (let [source (str library "\n" declarations "\n"
                  "(define steps " graph ")\n"
                  "(define claims (data:vector " (str/join " " (map pr-str reports)) "))\n"
                  "(define resolve (goals:resolve steps goals:check))\n"
                  "(define plan (plan:repeat (network [b]
                     (data:vector (agenda:resolve steps claims) (resolve claims)))))")
        query {:plan source :observations {:timeline [{:source "session" :kind "open" :ms 0 :id 1}]}}
        result (:answer (iso/pooled-query! pool query))
        [serial batch] (:plan result)]
    (assert (and (nil? (:error result)) (= 2 (count (:plan result))) (some? serial)
                 (= (if (= :invalid serial) serial (select-keys serial [:met :open])) batch))
            [graph reports result])
    (println graph reports (if (map? batch) [(:met batch) (mapv :id (:open batch))] batch))
    (flush)
    batch))

(let [config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      library (str (:author (a/prepare (search/prepare))) "\n" (:library config))
      pool (iso/pool 1 8)
      check #(compare-goals pool library %1 %2)]
  (try
    ;; Every report subset, including an unsupported report whose
    ;; withdrawal also invalidates a second claim. Reverse declaration order.
    (doseq [mask (range 16)]
      (let [claims (vec (keep-indexed (fn [i k] (when (bit-test mask i) k)) ["w" "z" "y" "x"]))
            answer (check "graph" claims)]
        (assert (map? answer))
        (when (= 7 mask)
          (assert (= ["y"] (:met answer)))
          (assert (= ["x"] (mapv :id (:open answer)))))))
    (assert (= ["x" "y"] (:met (check "graph" ["y" "x" "x"]))))
    (doseq [[steps claims] [["graph" ["absent"]]
                            ["(agenda:both x x)" []]
                            ["(agenda:both z x)" ["x"]]
                            ["(agenda:task \"x\" \"left\" (data:vector \"x\") \"Loop\")" ["x"]]]]
      (assert (= :invalid (check steps claims))))
    (println "Matched 16 subsets, one duplicate report and four invalid inputs")
    (finally (iso/shutdown! pool) (shutdown-agents))))
