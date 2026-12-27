;; Closed declarations running in the ordinary isolated author. The expected
;; tuples below are a test oracle only. No planner, provider or shell runs.
(require '[clojure.data.json :as json]
         '[clojure.java.io :as io]
         '[clojure.string :as str]
         '[observatory.isolate :as iso])
(defn source [file] (slurp (io/resource (str "observatory/" file ".lain"))))
;; In installed mode no definition from the module is sent with the plan.
(def library
  (case (second *command-line-args*)
    nil (source "revisit")
    "installed" (do (assert (str/includes? (source "study") (source "revisit"))) "")))
(def example (source "fixtures/packing"))
(def out (io/file (first *command-line-args*)))
(defn inspect! [pool label code]
  (let [start (System/nanoTime)
        answer (:answer (iso/pooled-query! pool {:plan (str library "\n" code)}))
        ms (/ (- (System/nanoTime) start) 1e6)]
    (println label ms (:error answer))
    (flush)
    (spit (io/file out (str label ".json")) (json/write-str (assoc answer :ms ms)))
    (assert (contains? answer :plan) (select-keys answer [:error :reason]))
    (:plan answer)))

(defn answers! [r expected]
  (assert (= (:status r) (if (seq expected) :completed :unsatisfiable)) r)
  (assert (= (count expected) (count (:answers r))) r)
  (assert (= (set expected) (set (:answers r))) r))

(defn restore! [pool]
  (let [src (str (str/replace example "study:explore" "study:revisit")
                 "\n(define accepted (data:vector (describe a) (describe b) (describe c)
                       (describe sibling) (describe narrow) (describe empty-width)
                       (describe reopened) (describe unchanged)))")
        results (inspect! pool "restore" src)
        widths [[2 2] [3 2] [3 3] [2 3] [2 3] [0 3] [3 3] [3 3]]]
    (assert (= 8 (count results)))
    (doseq [[r [x y]] (map vector results widths)]
      (answers! r (for [i (range 1 (inc x)) j (range 1 (inc y)) :when (= 6 (* i j))] [i j])))
    (assert (= [6 4 6 4 0 0 0 0] (mapv :tells results)) results)
    (assert (= [1 1 1 1 0 0 0 0] (mapv :slices results)))
    (assert (= [0 0 1 0 1 0 2 2] (mapv :retained results)))
    (assert (= [4 5 7 5 7 7 7 7] (mapv :conflicts results)))
    (println "Restored both witnesses with no tells. Seven direct conflicts preserved.")))

(defn overlap! [pool]
  (let [src (str (-> (first (str/split example #"\(define a "))
                     (str/replace "(= (* width height) capacity)" "(< height width)"))
                 "\n(define a (study:revisit sample original))
                  (define edit (network [state i values] ((data:get state :replace) i values reverse-order)))
                  (define b (edit a 0 (data:vector 1)))
                  (define c (edit b 1 (data:vector 0 1 2)))
                  (define d (edit c 0 (data:vector 1 2)))
                  (define e (edit d 1 (data:vector)))
                  (define f (edit e 1 (data:vector 2 0 1)))
                  (define g (edit a 1 (data:vector 0)))
                  (define accepted (data:vector (describe a) (describe b) (describe c)
                    (describe d) (describe e) (describe f) (describe g)
                    (edit a 1 (data:vector 0 0)) (edit f 2 (data:vector 1))
                    ((data:get b :replace) 0 (data:vector 1) (data:vector 1 1))))")
        result (inspect! pool "overlap" src)
        shapes [[[1 2] [1 2]] [[1] [1 2]] [[1] [0 1 2]] [[1 2] [0 1 2]]
                [[1 2] []] [[1 2] [2 0 1]] [[1 2] [0]]]]
    (assert (= 10 (count result)))
    (doseq [[r [xs ys]] (map vector result shapes)]
      (answers! r (for [x xs y ys :when (< y x)] [x y])))
    (assert (= [1 0 1 1 0 0 1] (mapv :slices (take 7 result))))
    (assert (= 2 (get-in result [3 :retained])))
    (assert (= 2 (get-in result [3 :tells])))
    (assert (= 0 (get-in result [5 :tells])))
    (assert (= 3 (get-in result [5 :retained])))
    (assert (every? #(= {:status :invalid} %) (drop 7 result)))
    (println "One uncovered pair checked. Sibling unchanged. Invalid domain, axis and order refused.")))

;; The algorithm partitions products. Only this oracle enumerates points.
(defn points [box]
  (reduce (fn [tuples xs] (for [t tuples x xs] (conj t x))) [[]] box))

(defn partition! [pool]
  (let [full [[1 2 3] [1 2] [1 2]]
        masks [[[1 2] [1] [1 2]] [[2 3] [1 2] [1]]]
        excluded (set (mapcat points masks))
        expected (remove excluded (points full))
        result (inspect! pool "partition"
                 "(define strategy:search true)
                  (define box (network [x y z] (data:vector (domain 0 x) (domain 1 y) (domain 2 z))))
                  (define both-values (data:vector 1 2))
                  (define whole (box (data:vector 1 2 3) both-values both-values))
                  (define first-mask (box both-values (data:vector 1) both-values))
                  (define next-mask (box (data:vector 2 3) both-values (data:vector 1)))
                  (define accepted (revisit:missing (data:vector whole) (data:vector first-mask next-mask)
                                                   (data:vector 2 0 1)))")
        boxes (mapv #(mapv :values %) result)
        actual (mapcat points boxes)]
    (assert (every? #(= [0 1 2] (mapv :cell %)) result))
    (assert (every? seq (mapcat identity boxes)))
    (assert (= (count actual) (count expected)) boxes)
    (assert (= (set actual) (set expected)) boxes)
    (println "Two overlapping masks, three axes. Exact disjoint cover of" (count actual) "points.")))

(let [pool (iso/pool 1 1)]
  (try
    (restore! pool)
    (overlap! pool)
    (partition! pool)
    (finally (iso/shutdown! pool) (shutdown-agents))))
