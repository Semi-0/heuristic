;; Run via swe/interpreter.sh in the installed deepswe directory.
;; Arguments are full_solve_search.lain and check_search_cross.lain.
(require '[observatory.isolate :as iso])
(let [pool (iso/pool 1 8)
      code (slurp (first *command-line-args*))
      tests [{:id 7 :ms 7 :source "left" :kind "probe" :exit 1}
             {:id 8 :ms 8 :source "right" :kind "probe" :exit 0}]
      source (str (subs code 0 (.indexOf code "(define evidence:decide")) (slurp (second *command-line-args*)))]
 (try
   (let [r (:answer (iso/pooled-query! pool {:plan source :observations {:timeline tests}}))]
      (println "result" (select-keys r [:error :plan])) (flush)
      (assert (get-in r [:plan :same]))
      (doseq [order [:forward :reverse]]
        (assert (= :completed (get-in r [:plan order :status])))
        (assert (= 1 (get-in r [:plan order :recoveries]))))
      (assert (= [[1 0] [1 1]] (get-in r [:plan :forward :answers])))
      (assert (= 1 (get-in r [:plan :forward :jumps])))
      (assert (= 1 (get-in r [:plan :reverse :pruned]))))
   (finally (iso/shutdown! pool) (shutdown-agents))))
