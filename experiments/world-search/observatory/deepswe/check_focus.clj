;; Exercise the installed plan with arbitrary role names and busy slots.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[search.adapter :as search])

(defn check [prepared pool library names active draining expected]
  (let [authors ["red" "green" "blue"]
        ready (vec (remove (set (concat active draining)) authors))
        facts {:timeline [{:source "session" :kind "open" :ms 0 :id 1}]
               :capacity 2 :busy (+ (count active) (count draining))
               :draining (count draining) :remaining 12
               :roster {:authors authors :running active :ready ready :done [] :repair [] :withdrawn [] :goals authors}}
        source (str library "\n(define plan (plan:focus (plan:always (data:vector "
                    (str/join " " (map pr-str names)) "))))")
        result (a/propose! prepared pool {:version 1 :source source :observations facts})
        plan (:plan result)]
    (if expected
      (assert (and (:continuation result)
                   (= {:team (first expected) :credits (second expected)
                       :wake-ms 30000 :feedback-first true} plan))
              [names active draining result])
      (assert (and (nil? plan) (:error result)) [names active draining result]))
    (println names active draining (or plan :rejected))
    (flush)))

(let [library (:library (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      verify (partial check prepared pool library)]
  (try
    (verify ["blue" "red" "green"] [] [] [["blue" "red" "green"] ["blue" "red"]])
    (verify ["green" "blue"] ["red" "green"] [] [["green" "blue"] []])
    (verify ["green" "blue"] ["green"] ["red"] [["green" "blue"] []])
    (verify ["green" "blue"] ["green"] [] [["green" "blue"] ["blue"]])
    (verify ["blue"] ["review-red"] [] [["review-red" "blue"] ["blue"]])
    (verify [] ["green"] [] [[] []])
    (verify ["blue" "blue"] ["green"] [] nil)
    (verify ["typo"] ["green"] [] nil)
    (println "PASS eight ordered replacement and validation checks")
    (finally (iso/shutdown! pool) (shutdown-agents))))
