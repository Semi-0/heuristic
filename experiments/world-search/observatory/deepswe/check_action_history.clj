;; Input contains the private before, assistant text and a sample result.
;; Exercise the same tokenizer and journal as the solver, without generation.
(require '[clojure.data.json :as json]
         '[observatory.turn :as turn] '[search.adapter :as search]
         '[lain-harness.context-transport :as transport])
(let [[input db] *command-line-args*
      examples (json/read-str (slurp input) :key-fn keyword)
      select (turn/prepare (search/prepare))
      template {:enable_thinking true :reasoning_effort "xhigh"}
      measure #(transport/token-count {:messages %} template)]
  (try
    (doseq [[i {:keys [before text kind result]}] (map-indexed vector examples)]
      (let [ctx (turn/open! select ["worker" "other"] 32768 measure (str db "-" i))
            own (fn [id role kind value]
                  (turn/remember! ctx {:id id :kind kind :subject "candidate" :needs []
                                       :text value :readers ["worker"] :role role}))
            base {:subject "candidate" :limit 131072 :before before :after [] :pins []}
            action {:role :assistant :content text}
            response {:role :user :content result}
            expected (into (mapv #(update % :role keyword) before) [action response])]
        (own "prior" "assistant" kind text)
        (own "receipt" "user" "diagnostic" result)
        (let [packet (turn/compose! ctx "worker" (assoc base :pins ["prior" "receipt"]))
              hidden (turn/compose! ctx "other" base)]
          (assert (= :ready (get-in packet [:context :status])))
          (assert (= expected (:messages packet)))
          (assert (= (measure expected) (get-in packet [:context :tokens])))
          (assert (= (mapv #(update % :role keyword) before) (:messages hidden)))
          (println "PASS" kind "private history, exact complete template count"
                   (get-in packet [:context :tokens]) "and isolated sibling")
          (flush))))
    (finally (shutdown-agents))))
