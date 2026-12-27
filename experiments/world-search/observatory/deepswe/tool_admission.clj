;; One cold World admits the complete list. Each decision still depends on
;; the individual image identity and disk observation.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.controller :as controller] '[observatory.trace :as trace]
         '[search.live :as live] '[world.primitives :as world])
(let [[input] *command-line-args*
      observations (json/read-str (slurp input) :key-fn keyword)
      lib (world/library (live/install (controller/compiler)) "observatory/scratch.lain")
      sample (fn [{:keys [source requested sealed required smallest]}]
               (assert (and (every? #(re-matches #"sha256:[0-9a-f]{64}" %) [source requested])
                            (boolean? sealed) (pos-int? required) (pos-int? smallest)))
               (str "(storage:reuse (data:record :source " (pr-str source)
                    " :requested " (pr-str requested) " :sealed " sealed
                    " :required " required " :smallest " smallest "))"))
      src (str "(data:vector " (str/join " " (map sample observations)) ")")
      result (world/base (world/result (world/start (world/source lib "admissions" src)) "admissions"))]
  (assert (and (seq observations) (= (count observations) (count result))))
  (println (trace/encode result)))
(shutdown-agents)
