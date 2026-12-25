(ns benchmarks.profile.common
  (:require [benchmarks.cases :as cases]
            [benchmarks.compare :as compare]
            [benchmarks.measure :as measure]
            [examples.lain.amb.learning-checkpoint-benchmark :as bench]
            [search.adapter :as search])
  (:import [java.lang.management ManagementFactory]))

(def ^com.sun.management.ThreadMXBean thread-bean (ManagementFactory/getThreadMXBean))
(defn allocated [] (.getThreadAllocatedBytes thread-bean (.getId (Thread/currentThread))))

(defn arms [library fixture]
  {:stock (compare/stock fixture)
   :lain (measure/additive (search/question library (cases/source fixture)))})

(defn check [fixture arm result]
  (let [expected (cases/oracle fixture)]
    (assert (= expected (vec (sort (:answers result)))))
    (if-let [q (:question arm)]
      (do (assert (= :completed (:status result)))
          (assert (bench/sound-nogoods? q (:logical-nogoods result) expected)))
      (do (assert (= (if (seq expected) :completed :unsatisfiable) (:status result)))
          (assert (cases/sound? result expected))))
    result))

(defn timed [fixture arm instrumented?]
  (let [t (System/nanoTime) b (allocated)
        {:keys [result metrics]} (if instrumented? (measure/sample arm) ((:run arm)))
        bytes (- (allocated) b) ms (/ (- (System/nanoTime) t) 1e6)]
    (check fixture arm result)
    (merge {:ms ms :bytes bytes} (select-keys metrics [:activations :withdrawals]))))
