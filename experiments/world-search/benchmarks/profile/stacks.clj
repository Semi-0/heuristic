(ns benchmarks.profile.stacks
  "Separate Java Flight Recorder pass over Pythagorean search. Only execution
   samples on the solving thread are counted. No sampled allocation estimates."
  (:require [benchmarks.cases :as cases]
            [benchmarks.profile.common :as common]
            [search.adapter :as search])
  (:import [java.nio.file Files]
           [java.time Duration]
           [jdk.jfr Recording]
           [jdk.jfr.consumer RecordingFile RecordedEvent RecordedFrame RecordedThread]))

(defn- stack-classes [^RecordedEvent event]
  (for [^RecordedFrame frame (.getFrames (.getStackTrace event))
        :let [m (.getMethod frame)]
        :when m]
    (.getName (.getType m))))

(defn- category [names]
  ;; Exclusive categories. Match compound creation before scheduling or TTMS.
  (let [stack (apply str (interpose "\n" names))]
    (cond
      (re-find #"compound_object\.core\$(map|vector)_compound_object" stack)
      (cond
        (not (re-find #"cells\.cell_protocol\$" stack)) :compound-other
        (re-find #"compound_object\.core\$map_compound_object" stack) :protocol-map
        :else :protocol-vector)
      (re-find #"task_queue\$enqueue_all" stack) :enqueue
      (re-find #"experimental\.amb\.(learning|policy)\$" stack) :native-policy
      (re-find #"datastructures\.(support|membership)|stdlib\.premise" stack) :evidence
      (re-find #"cells\.(cell_protocol|merge)\$" stack) :other-merge
      :else :other)))

(defn- totals [path thread-id]
  (with-open [r (RecordingFile. path)]
    (loop [stats {}]
      (if (.hasMoreEvents r)
        (let [e (.readEvent r)
              ^RecordedThread thread (when (= "jdk.ExecutionSample" (.getName (.getEventType e)))
                                       (.getThread e "sampledThread"))]
          (if (and thread (= thread-id (.getJavaThreadId thread)) (.getStackTrace e))
            (recur (update stats (category (stack-classes e)) (fnil inc 0)))
            (recur stats)))
        stats))))

(defn record [fixture arm check]
  (let [file (Files/createTempFile "world-search-" ".jfr"
                                   (make-array java.nio.file.attribute.FileAttribute 0))]
    (try
      (with-open [r (Recording.)]
        (.withPeriod (.enable r "jdk.ExecutionSample") (Duration/ofMillis 4))
        (.start r)
        (let [result ((:run arm))]
          (.stop r)
          (check fixture arm (:result result))
          (.dump r file)))
      (totals file (.getId (Thread/currentThread)))
      (finally (Files/deleteIfExists file)))))

(defn -main [& _]
  (let [f (first cases/cases)
        arms (common/arms (search/prepare) f)]
    (doseq [[_ arm] arms] (common/timed f arm false))
    (doseq [trial (range 2)
            [name arm] (if (zero? trial) arms (reverse arms))]
      (prn {:arm name :trial trial :samples (record f arm common/check)})
      (flush)))
  (shutdown-agents))
