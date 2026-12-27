;; Test the public plan combinators against the real isolated evaluator.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.isolate :as iso] '[search.adapter :as search])

(let [package (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      roles ["north" "west" "east" "south"]
      start {:kind "open" :source "session" :id 1 :ms 0}
      probe (fn [id role exit] {:kind "trial" :source role :exit exit :id id :ms id})
      board (fn [& rows]
              {:remaining 14 :busy 0 :capacity 4 :refutations 0
               :roster {:authors roles :goals roles :ready roles :running [] :repair [] :done [] :withdrawn []}
               :timeline (into [start] rows)})
      base (board)
      choose (fn [expr facts & [origin prior]]
               (a/propose! prepared pool
                 {:source (str (:library package) "\n(define plan " expr ")")
                  :observations facts :origin origin :prior prior :version 1}))
      grants #(get-in % [:plan :credits])
      pair "(plan:team (data:vector \"east\" \"north\"))"
      nested "(plan:race \"north\" \"west\" (plan:race \"west\" \"east\" (plan:team (data:vector \"south\"))))"
      stale (probe 2 "north" 0)
      previous (board stale)
      a (probe 3 "west" 1)
      b (probe 4 "north" 1)
      cold (board stale a b)]
  (try
    (assert (= ["east" "north"] (grants (choose pair base))))
    (assert (= ["east"] (grants (choose pair (assoc base :capacity 1) [base]))))
    (assert (= [] (grants (choose "(plan:team (data:vector))" base))))
    (assert (= [] (grants (choose pair (-> base (assoc :capacity 1 :busy 1)
                                                  (assoc-in [:roster :running] ["south"])) [base]))))
    (doseq [bad ["(plan:team (data:vector \"absent\"))" "(plan:team (data:vector \"north\" \"north\"))"
                 "(plan:reuse \"north\" \"west\")" "(plan:race \"north\" \"north\" (plan:team (data:vector)))"]]
      (assert (:error (choose bad base)) bad))
    (println "Priority, limits, idle, occupied and four invalid plans passed")
    (flush)
    (assert (= ["north" "west"] (grants (choose nested previous))))
    (let [pending (choose nested (board stale a) [previous])
          switched (choose nested cold [previous])
          waiting (choose nested (board stale a b (probe 5 "east" 1)) [previous cold])]
      (assert (and (:resample pending) (= ["north"] (grants pending)) (nil? (:trials pending))))
      (assert (and (= ["west" "east"] (grants switched)) (nil? (:retained switched))))
      (assert (and (= ["west"] (grants waiting)) (:resample waiting) (nil? (:retained waiting))))
      (assert (= ["south"] (grants (choose nested (board stale a b (probe 5 "east" 1)
                                                         (probe 6 "west" 1)) [previous cold])))))
    (println "Pre-existing evidence excluded. Nested races consume each result once")
    (flush)
    (let [facts (board stale (probe 3 "west" 0) (probe 4 "north" 0))
          decision (choose nested facts [previous])
          later (choose nested (board (probe 5 "east" 0)) [previous facts])
          moved (choose "(plan:reuse \"east\" \"south\")" base nil (:retained decision))]
      (assert (and (= [["west"] ["north"]] (:trials decision))
                   (= ["west"] (grants decision) (grants later)) (:resample later)
                   (= ["south"] (grants moved))))
      (println "First success, wake and reuse on another pair passed"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
