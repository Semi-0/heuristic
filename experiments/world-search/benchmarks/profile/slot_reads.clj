(ns benchmarks.profile.slot-reads
  "Diagnostic only, in a dedicated single-thread JVM. Bypass materializing
   ordinary collections when looking up missing keyword slots. Keep every
   actual slot read and every record, network and cell on the original path."
  (:require [benchmarks.first-answer :as first-answer]
            [propagators.datastructures.compound-object :as obj]))

(defn -main [& args]
  (let [read-slot obj/slot-value
        lookup (fn [x k]
                 (if (and (keyword? k)
                          (or (and (vector? x) (not= k :count))
                              (and (or (instance? clojure.lang.PersistentArrayMap x)
                                       (instance? clojure.lang.PersistentHashMap x))
                                   (not (contains? x k)))))
                   nil
                   (read-slot x k)))]
    (with-redefs [obj/slot-value lookup]
      (apply first-answer/-main args))))
