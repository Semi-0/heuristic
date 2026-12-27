;; Offline timing at the normal offer boundary. Only the installed query
;; runs. The isolated author's input is a recorded or controlled offer.
(require '[clojure.data.json :as json]
         '[clojure.java.io :as io]
         '[observatory.allocation :as a]
         '[search.adapter :as search])

(defn elapsed [t] (/ (- (System/nanoTime) t) 1e6))
(defn read-data [f] (json/read-str (slurp f) :key-fn keyword))
(defn save! [out row]
  (spit out (str (json/write-str row) "\n") :append true)
  (println (:case row) (:ms row) (get-in row [:decision :plan :credits]))
  (flush))

(defn check! [config inputs output]
  (let [resource (get-in (read-data config) [:assembly :offer])
        cases (read-data inputs)
        t (System/nanoTime)
        compiler (search/prepare)
        base (a/prepare compiler)
        common (elapsed t)
        open (System/nanoTime)
        prepared (a/with-offer base compiler resource)]
    (save! output {:case "prepare" :resource resource :common-ms common :ms (elapsed open)})
    (doseq [{:keys [label input]} cases]
      (let [{:keys [board origin offer]} input
            sample {:version (:turn board) :observations board :origin [origin]
                    :source "(define accepted (data:vector))"}
            ;; A stub response to the author port cannot itself issue work.
            offer! (constantly {:plan offer :continuation true :resample true})
            start (System/nanoTime)
            result (a/proposal! prepared offer! sample)
            total (elapsed start)
            ns (get-in result [:phases-ns :transform])]
        (assert (and (:plan result) (pos-int? ns)) [label (:error result)])
        (save! output {:case label :ms (/ ns 1e6) :through-validation-ms total
                       :decision (dissoc result :phases-ns)})))))

(try
  (apply check! *command-line-args*)
  (finally (shutdown-agents)))
