;; From deepswe run ../swe/interpreter.sh "$PWD/check_context.clj" "$PWD/check_context.lain"
(require '[observatory.isolate :as iso])
(let [pool (iso/pool 1 8)
      code (slurp (first *command-line-args*))]
  (try
    ;; Separate requests give each immutable initial board its own goal graph.
    (doseq [[slots ready first-owner] [[3 ["a" "b"] "b"] [1 ["x"] "y"]]]
      (let [board {:capacity slots :timeline [{:kind "open" :source "session" :id 1 :ms 0}]}
            r (:answer (iso/pooled-query! pool {:plan code :observations board}))]
        (println "capacity" slots (select-keys r [:error :plan])) (flush)
        (assert (= {:locals [3 7 3] :parents [41 41 3] :private :unavailable :pending :pending
                    :stale :stale :leak false :accepted 42 :source "product" :forward "product"
                    :stamped true :allocation {:before ready :after [first-owner]
                                              :retained ["index"] :reopen ["limit"] :resume ready}}
                   (:plan r)))))
    (finally (iso/shutdown! pool) (shutdown-agents))))
