(ns observatory.deepswe.meter-replay
  "Recheck the public ledger and vary one input to the isolated allocation policy."
  (:require [clojure.java.io :as io]
            [clojure.data.json :as json]
            [clojure.string :as str]
            [observatory.allocation :as a]
            [observatory.allocation-trace :as public]
            [observatory.isolate :as isolate]
            [observatory.site :as site]
            [observatory.trace :as trace]
            [search.adapter :as search]))

(defn- check [truth message]
  (when-not truth (throw (ex-info message {}))))

(defn- contrast [prepared root]
  (let [events (with-open [f (io/reader (io/file root "events.jsonl"))]
                 (mapv #(json/read-str % :key-fn keyword) (line-seq f)))
        orders (filterv #(= "order" (:kind %)) events)
        text #(slurp (io/resource (str "observatory/" % ".lain")))
        source (str/join "\n" (map text ["flash/width" "flash/portfolio" "allowance" "deepswe/metered"]))
        sample (get-in orders [2 :decision :observations])
        pool (isolate/pool 1 8)
        run (fn [n]
              (let [proposal (a/propose! prepared pool
                               {:version 1 :source source :observations (assoc sample :tokens-free n)})]
                (check (:continuation proposal) "Missing continuation")
                (:plan proposal)))]
    (try
      (check (and (= 3 (count orders)) (= (text "deepswe/metered") (:source (second orders)))
                  (nil? (:source (last orders))) (= 3 (:calls-free sample))
                  (= ["confirm" "other"] (get-in sample [:roster :ready]))
                  (= ["hedge"] (get-in sample [:roster :running])))
             "Wrong observation or fixture")
      (let [levels [0 27647 27648 (:tokens-free sample) 55295 55296]
            choices (mapv run levels)]
        (check (= (nth choices 3) (get-in orders [2 :decision :offer])) "Observed offer changed")
        (check (= [[] [] ["confirm"] ["confirm"] ["confirm"] ["confirm" "other"]]
                  (mapv :credits choices)) "Budget response changed")
        (check (= ["hedge"] (:team (first choices))) "A wait abandoned active work")
        (println (json/write-str {:free levels :grants (mapv :credits choices)})))
      (finally (isolate/shutdown! pool)))))

(defn -main [root output]
  (try
    (let [events (trace/read-events (io/file root "leases.jsonl"))
          prepared (a/prepare (search/prepare))
          board (public/replay prepared events)]
      (check (and (:sealed board) (empty? (:busy board)) (= 2 (:remaining board))
                  (= ["verified" "retired"] (mapv :action (take-last 2 events))))
             "Missing proof or delayed retirement")
      (contrast prepared root)
      (site/export! output [{:name "1-allocation.jsonl" :events events}]))
    (finally (shutdown-agents))))
