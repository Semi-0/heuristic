(ns benchmarks.profile.trace
  "Chronological first-answer trace. Single JVM, single solver thread.
   Invocation rows include any nested world row. No session objects are saved."
  (:require [benchmarks.cases :as cases]
            [benchmarks.first-answer :as first-answer]
            [benchmarks.measure :as measure]
            [benchmarks.profile.common :as common]
            [benchmarks.profile.costs :as costs]
            [clojure.java.io :as io]
            [clojure.string :as str]
            [propagators.compiler-2.session :as session]
            [propagators.datastructures.compound-object.core :as compound]
            [search.adapter :as search]
            [world.primitives :as world])
  (:import [java.time Duration]
           [jdk.jfr Recording]
           [jdk.jfr.consumer RecordingFile]))

(defn- sample-stacks [jfr out id]
  (with-open [r (RecordingFile. (.toPath jfr)) w (io/writer out)]
    (.write w "time_utc\tstack_leaf_first\n")
    (while (.hasMoreEvents r)
      (let [e (.readEvent r)]
        (when (and (= "jdk.ExecutionSample" (.getName (.getEventType e)))
                   (= id (.getJavaThreadId (.getThread e "sampledThread")))
                   (.getStackTrace e))
          (let [frames (for [f (.getFrames (.getStackTrace e)) :let [m (.getMethod f)] :when m]
                         (str (.getName (.getType m)) "." (.getName m) ":" (.getLineNumber f)))]
            (.write w (str (.getStartTime e) "\t" (str/join ";" frames) "\n"))))))))

(defn -main [dir]
  (let [lib (search/prepare)
        fixture (first cases/cases)
        arm (measure/additive (search/question lib (first-answer/source fixture)))
        steps (concat (remove #{'propose} costs/steps) '[search:satisfied search:continue])
        names (into {} (for [sym steps] [(:compiler-2/declaration-id (session/binding-value lib sym)) sym]))
        label #(get names (:compiler-2/declaration-id %) 'local-proposal)
        build @#'search/application invoke @#'search/invoke extend world/extend
        maps (volatile! 0) vectors (volatile! 0)
        map-net compound/map-compound-object vector-net compound/vector-compound-object
        events (volatile! []) origin (volatile! 0)
        timed (fn [kind name f x y]
                (let [m @maps v @vectors t (System/nanoTime) b (common/allocated)
                      result (f x y) end (System/nanoTime) bytes (- (common/allocated) b)]
                  (vswap! events conj [(- t @origin) (- end t) bytes kind name (- @maps m) (- @vectors v)])
                  result))
        jfr (java.io.File/createTempFile "world-" ".jfr")]
    (.mkdirs (io/file dir))
    (try
      (first-answer/check fixture arm (:result ((:run arm))))
      (with-open [r (Recording.)]
        (.withPeriod (.enable r "jdk.ExecutionSample") (Duration/ofMillis 4))
        (.start r)
        (let [output (with-redefs-fn
                       {#'compound/map-compound-object #(do (vswap! maps inc) (map-net %))
                        #'compound/vector-compound-object #(do (vswap! vectors inc) (vector-net %))
                        #'search/application #(timed "setup" (label %2) build %1 %2)
                        #'search/invoke #(timed "invoke" (label (:next %2)) invoke %1 %2)
                        #'world/extend #(timed "child" "world:extend" extend %1 %2)}
                       (fn [] (vreset! origin (System/nanoTime)) ((:run arm))))
              result (:result output)]
          (.stop r)
          (first-answer/check fixture arm result)
          (assert (= (:tells result) (count (filter #(= "child" (nth % 3)) @events))))
          (spit (io/file dir "decisions.edn")
                (pr-str (select-keys result [:status :answers :tells :recoveries :jumps :pruned :tree])))
          (spit (io/file dir "steps.tsv")
                (str "start_ns\tduration_ns\tallocated_bytes\tkind\tstep\tmap_networks\tvector_networks\n"
                     (apply str (map #(str (str/join "\t" %) "\n") (sort-by first @events)))))
          (prn (select-keys result [:status :answers :tells :recoveries])))
        (.dump r (.toPath jfr)))
      (sample-stacks jfr (io/file dir "stacks.tsv") (.getId (Thread/currentThread)))
      (finally (.delete jfr))))
  (shutdown-agents))
