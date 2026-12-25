(ns observatory.swe.replay
  (:require [clojure.java.io :as io]
            [clojure.java.shell :as shell]
            [clojure.string :as str]
            [observatory.controller :as ctrl]
            [observatory.trace :as trace]
            [search.adapter :as search]))

(def fixtures [["django__django-12155" true] ["sympy__sympy-13480" true]
               ["sphinx-doc__sphinx-9230" false]])

(defn drain [cursor]
  (ctrl/drain cursor (fn [_ _]) (volatile! {:peak-checkpoints 0 :peak-futures 0})))

(defn check [lib source [iid expected]]
  (let [start (System/nanoTime)
        cursor (drain (search/open-flow lib source))
        [request & extra] (search/requests cursor)
        _ (when (or (nil? request) (seq extra)) (throw (ex-info "Unexpected wait set" {})))
        {:keys [exit out]} (shell/sh "python3" "-B" (str (System/getenv "OBS_ROOT") "/observatory/swe/replay.py") iid)
        _ (when-not (and (zero? exit) (#{"true" "false"} (str/trim out)))
            (throw (ex-info "Patch or evidence mismatch" {:id iid})))
        grade (= "true" (str/trim out))
        result (:machine (drain (search/resume cursor (assoc request :value grade))))
        checked (if grade (-> result :answers first :observations first) (first (:failures result)))]
    (when-not (and (= expected grade (:value checked)) (= :ready (:status checked))
                   (= 1 (count (:evidence checked))) (= (if grade :completed :failed) (:status result)))
      (throw (ex-info "Lain did not preserve the grade" {:id iid})))
    {:id iid :resolved grade :ms (quot (- (System/nanoTime) start) 1000000)}))

(defn -main [& _]
  (try
    (let [lib (:library (ctrl/prepare))
          source (slurp (io/resource "observatory/swe/replay.lain"))
          run (partial check lib source)]
      (doseq [trial (range -1 3) mode (if (odd? trial) [:parallel :serial] [:serial :parallel])]
        (let [start (System/nanoTime)
              results (if (= mode :serial) (mapv run fixtures)
                          (mapv deref (mapv #(future (run %)) fixtures)))]
          (println (trace/encode {:trial trial :mode mode :results results
                                  :ms (quot (- (System/nanoTime) start) 1000000)}))
          (flush))))
    (finally (shutdown-agents))))
