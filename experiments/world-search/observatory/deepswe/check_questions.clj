;; Test one proposal at a time on the prefix up to the first changed decision.
;; No worker, inference, tool, or verification request can follow a proposal.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.isolate :as iso] '[search.adapter :as search])

(defn orders [root task]
  (->> (slurp (io/file root task "early" "events.jsonl"))
       str/split-lines
       (map #(json/read-str % :key-fn keyword))
       (filter #(= "order" (:kind %)))
       rest vec))

(let [[config root] *command-line-args*
      library (:library (json/read-str (slurp config) :key-fn keyword))
      missed (orders root "4")
      recovered (orders root "3")
      [lib script] (a/recorded-source library (first missed))
      variants (slurp (io/resource "observatory/deepswe/question_alternatives.lain"))
      edit (fn [selector]
             (-> script
                 (str/replace "(define plan " (str variants "\n(define plan "))
                 (str/replace "(plan:select rank)" (str "(plan:select " selector ")"))))
      report (edit "after-report")
      cut (edit "after-cut")
      pool (iso/pool 1 8)
      prepared (a/prepare (search/prepare))
      compare-offer
      (fn [label events index program transform changes]
        (let [;; As in allocation-runtime/next-author, a resample reuses the callback.
              prefix (->> (take index events) (map :decision) (remove :resample)
                          (mapv :observations))
              {recorded :offer b :observations alarm :alarm} (:decision (events index))
              result (a/propose! prepared pool {:version (:turn b) :source [lib program]
                                                :origin prefix :observations (transform b)})
              offer (:plan result)]
          (println label (select-keys result [:plan :error]))
          (flush)
          (assert (and (:resample result) (= alarm (:alarm result))
                       (= (merge recorded changes) offer)) label)))
      all ["right" "tool" "late"]
      tamper (fn [b] (update b :timeline
                        #(mapv (fn [e] (if (= "signal-full" (:kind e))
                                         (assoc e :source "tool") e)) %)))]
  (try
    (assert (= [lib script] (a/recorded-source library (first recovered))))
    (assert (= ["left"] (get-in missed [4 :decision :offer :credits])))
    (assert (= [] (get-in missed [6 :decision :offer :credits])))
    (assert (= ["tool" "late"] (get-in recovered [5 :decision :offer :credits])))
    (compare-offer :original missed 4 script identity {})
    (compare-offer :while-reviewing missed 4 report identity
                   {:team (into ["architect"] all) :credits all})
    (compare-offer :one-free missed 4 report #(assoc % :capacity 2)
                   {:team ["architect" "right"] :credits ["right"]})
    (compare-offer :wrong-source missed 4 report tamper {})
    (compare-offer :after-cut missed 6 cut identity {:team all :credits all})
    (compare-offer :after-refutation recovered 5 report identity {})
    (finally (iso/shutdown! pool) (shutdown-agents))))
