;; Only names and presence bits reach Lain. Do not copy file paths, task
;; content, commands, timing, agent messages or verifier data into the policy.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.controller :as controller] '[observatory.trace :as trace]
         '[search.live :as live] '[world.primitives :as world])
(let [[input] *command-line-args*
      rows (get (json/read-str (slurp input)) "rows")
      lib (world/library (live/install (controller/compiler)) "observatory/capabilities.lain")
      names (fn [xs]
              (assert (and (<= (count xs) 24) (every? #(re-matches #"[a-z][a-z0-9-]{0,20}" %) xs)))
              (str "(data:vector " (str/join " " (map pr-str (sort xs))) ")"))
      tools (fn [facts]
              (str "(data:record :available " (names (keys (filter val facts)))
                   " :missing " (names (keys (remove val facts))) ")"))
      brief (fn [a b]
              (str "((capability:brief " (names (keys a)) ") " (tools a) " " (tools b) ")"))
      samples (map #(brief (get-in % ["branch" "tools"]) (get-in % ["native" "tools"])) rows)
      control (brief {"same" true "only" true "none" nil "unknown" nil}
                     {"same" true "only" nil "none" nil})
      src (str "(data:vector " control " " (str/join " " samples) ")")
      result (world/base (world/result (world/start (world/source lib "capabilities" src)) "capabilities"))]
  (assert (and (seq rows) (= (inc (count rows)) (count result))
               (= {:available ["same"] :missing ["none"]} (first result))))
  (println (trace/encode (vec (rest result)))))
(shutdown-agents)
