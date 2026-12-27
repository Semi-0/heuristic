;; Recompose recorded observations. Only the serving tokenizer and isolated
;; World interpreter are used. A projection does not prove a solver answer.
(require '[clojure.java.io :as io] '[clojure.data.json :as json]
         '[observatory.isolate :as isolate] '[observatory.controller :as controller]
         '[observatory.turn :as turn] '[clojure.string :as str])

(defn compose-three [policy query out goal observations label source]
  (let [session (turn/session! policy ["writer" "peer"]
                  {:max-tokens 12288 :enable-thinking true :reasoning-effort "xhigh"
                   :trace-root (str out)} query)
        input {:subject "diagnostic" :protocol "Return only the code word."
               :before [{:role "user" :content goal}] :after [] :pins []
               :limit 13888 :feedback "observed"}
        ask (fn [n]
              ((:compose session) "writer" (assoc input :remaining n
                :updates [{:role "user" :content (str "Turns left " n)}])))
        record (fn [{:keys [ref text exit]}]
                 ((:remember session) {:id ref :subject "diagnostic" :kind "shell" :exit exit
                   :text (str text (apply str (repeat 950 " x"))) :role "user" :needs []
                   :readers ["writer" "peer"]}))]
    (try
      (doseq [row (take 2 observations)] (record row))
      (let [author (ask 2)
            receipt {:subject "diagnostic" :id "offer" :version 0 :challenge (:challenge author)}]
        (assert (and (:challenge author) (not (str/includes? (pr-str (:messages author)) goal))))
        (assert (= :proposed ((:offer session) "writer" receipt {:finish-reason "stop" :text source})))
        (doseq [row (take 2 (drop 2 observations))] (record row))
        (let [next (ask 1)
              _ ((:withdraw session) ["second"])
              _ (record (peek observations))
              last (ask 0)
              project (fn [r]
                        (let [ctx (:context r)]
                          (assoc (select-keys ctx [:observed :ids :review :version :tokens :rescue])
                            :trials (mapv #(select-keys % [:phase :status :error :version])
                                          (:trials ctx)))))
              rows (mapv project [author next last])]
          (doseq [[response row] [[next (nth observations 2)] [last (first observations)]]]
            (let [messages (:messages response)]
              (assert (= goal (:content (second messages))))
              (assert (= (= [(keyword (:ref row))] (:ids (:context response)))
                         (str/starts-with? (:content (peek messages)) (:text row))))))
          (println (json/write-str {:variant label :rows rows}))
          (flush)))
      (finally ((:closed session))))))

(let [[file path] *command-line-args*
      {:keys [observations goal rules]} (json/read-str (slurp file) :key-fn keyword)
      out (io/file path)
      _ (assert (.mkdir out))
      policy (turn/prepare (controller/compiler))
      pool (isolate/pool 1 8)]
  (try
    (doseq [label [:generated :syntax :general]]
      (compose-three policy #(:answer (isolate/pooled-query! pool %))
                     out goal observations label (get rules label)))
    (finally (isolate/shutdown! pool) (shutdown-agents))))
