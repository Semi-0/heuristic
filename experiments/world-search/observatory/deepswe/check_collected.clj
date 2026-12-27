;; These are data returned inside Lain, never operations evaluated by Clojure.
(require '[clojure.data.json :as json]
         '[clojure.java.io :as io]
         '[world.primitives :as world]
         '[search.adapter :as search])

(defn load-source [w text]
  (world/extend w {:op :load :source text}))

(def source
  "(define label
     (network [prefix]
       (network [row i]
         (data:record :label prefix :item (data:get row :item) :index i))))
   (define empty-case (step:collect (data:vector) (label 0)))
   (define entries (network [x]
     (data:vector (data:record :item x) (data:record :item 7) (data:record :item x))))
   (define output (step:collect (entries pending) (label 6)))")

(defn check! [out]
  (let [base (world/start (search/prepare))
        root (world/current base)
        lib (load-source root (slurp (io/resource "observatory/collect_rows.lain")))
        open (load-source lib source)
        project (fn [x]
                  (let [child (load-source open (str "(-> " x " pending)"))
                        {:keys [status value]} (world/observe child "output")]
                    (assert (= :ready status))
                    (assert (= (mapv (fn [i v] {:label 6 :item v :index i}) (range) [x 7 x]) value))
                    value))]
    (assert (= [] (:value (world/observe open "empty-case"))))
    (assert (= :pending (:status (world/observe open "output"))))
    (let [a (project 12) b (project 19)]
      (assert (and (not= a b) (= :pending (:status (world/observe open "output")))))
      (let [late (load-source lib "(define mapped (step:collect (data:vector 4 9 2) mapper))")
            _ (assert (= :pending (:status (world/observe late "mapped"))))
            child (fn [expr]
                    (let [branch (load-source late (str "(-> " expr " mapper)"))]
                      (:value (world/observe branch "mapped"))))
            plus (child "(network [item i] (+ item i))")
            minus (child "(network [item i] (- item i))")]
        (assert (and (= [4 10 4] plus) (= [4 8 0] minus)))
        (assert (= :pending (:status (world/observe late "mapped"))))
        (spit out (json/write-str {:first a :second b :root "pending" :empty []
                                  :plus plus :minus minus}))))))

(try (check! (first *command-line-args*)) (finally (shutdown-agents)))
