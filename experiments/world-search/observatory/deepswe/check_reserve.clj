;; Synthetic callback inputs. No grants leave the isolated evaluator.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.isolate :as iso] '[search.adapter :as search])
(let [config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      roles ["north" "west" "east"]
      start {:kind "open" :source "session" :id 1 :ms 0}
      probe (fn [id role exit] {:kind "trial" :source role :exit exit :id id :ms id})
      conflict (fn [id role kind] {:kind kind :source role :id id :ms id})
      board (fn [& events]
              {:remaining 14 :busy 0 :capacity 4 :refutations 0
               :roster {:authors roles :goals roles :ready roles :running [] :repair [] :done [] :withdrawn []}
               :timeline (into [start] events)})
      pool (iso/pool 1 8)
      prepared (a/prepare (search/prepare))
      sample (fn [plan facts origin]
               (a/propose! prepared pool {:source (str (:library config) "\n(define plan " plan ")")
                 :observations facts :origin origin :version 1}))
      policy "(plan:reserve \"north\" \"west\" (plan:team (data:vector \"east\")))"
      base (board)
      north (probe 2 "north" 0)
      west (probe 3 "west" 0)
      first-win (board north)
      lose (conflict 4 "north" "refutation")
      lost (board north west lose)
      both (board north west lose (conflict 5 "west" "pruned"))]
  (try
    (let [grants #(get-in % [:plan :credits])
          initial (sample policy base nil)
          selected (sample policy first-win [base])
          unrelated (sample policy (board north (conflict 3 "west" "refutation")
                                           (probe 4 "north" 1)) [base first-win])
          redirected (sample policy lost [base first-win])
          exhausted (sample policy both [base first-win lost])
          after (sample policy both [base first-win lost both])]
      (assert (= ["north" "west"] (grants initial)) initial)
      (assert (= ["north"] (grants selected) (grants unrelated)) [selected unrelated])
      (assert (and (:resample unrelated) (not (:retained unrelated))))
      (assert (and (= ["west"] (grants redirected)) (= [["west"] ["north"]] (:trials redirected))
                   (= [:load :rewrite] (mapv :op (:retained redirected)))) redirected)
      (assert (and (= [] (:retained exhausted)) (= ["east"] (grants exhausted) (grants after))
                   (:resample after) (not (:trials after))) [exhausted after])
      (println "Unrelated failures ignored. Refutation redirected. Duplicate cleared retention.")
      (flush)
      (let [before (board (conflict 2 "north" "refutation"))
            missing (probe 3 "west" 1)
            picked (board north missing)
            failed (board north missing lose)
            reverse (sample policy (board west (conflict 4 "west" "pruned")) [base (board west)])
            already (sample policy failed [base picked])
            later (sample policy failed [base first-win])
            stale-hit (board (conflict 2 "north" "refutation") (probe 3 "north" 0))
            stale (sample policy stale-hit [before stale-hit])]
        (assert (and (= ["north"] (grants reverse)) (= [["north"] ["west"]] (:trials reverse))) reverse)
        (assert (and (= ["east"] (grants already) (grants later))
                     (= [] (:retained already) (:retained later))) [already later])
        (assert (and (= ["north"] (grants stale)) (nil? (:trials stale))) stale)
        (println "Symmetry, probe miss before or after selection and stale refutation passed"))
      (flush)
      (let [late (probe 3 "west" 1)
            back (board north lose)
            absent (board north lose (assoc late :id 5 :ms 5))
            stop (sample policy absent [base first-win back])
            repeated (sample policy (board north (conflict 4 "north" "pruned")) [base first-win])
            reuse (a/propose! prepared pool
                    {:source (str (:library config) "\n(define plan (plan:reuse \"north\" \"west\"))")
                     :observations base :version 1 :prior (:retained redirected)})]
        (assert (and (= ["east"] (grants stop)) (= [] (:retained stop))) stop)
        (assert (= ["west"] (grants repeated) (grants reuse)) [repeated reuse])
        (println "Late miss, immediate duplicate and separate author reuse passed")))
    (finally (iso/shutdown! pool)(shutdown-agents))))
