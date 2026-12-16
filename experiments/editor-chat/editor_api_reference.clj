(ns lain-harness.editor-api-reference
  (:require [clojure.edn :as edn]
            [clojure.string :as str]
            [lain-harness.connected-data :as data]
            [lain-harness.editor-api-catalog :as catalog]))

(defn primitive-bindings []
  (let [{:keys [entries basis]} (edn/read-string (slurp "lain-documents/api/snapshot.edn"))
        once (fn [sym f] [sym (data/observation-once-operator sym f (fn [_ _ _] []))])]
    [(once 'api:lookup
           (fn [n [e name]]
             {:document-page (assoc (catalog/help n e entries name) :basis basis)}))
     (once 'api:documentation-check
           (fn [n [e]]
             (let [scope (catalog/scope n e)
                   records (map #(catalog/help n e entries (str %)) (keys scope))]
               {:checked (count records)
                :missing (vec (for [r records :when (some #(str/blank? (get r %))
                                                          [:api/name :api/signature :api/description :api/example])]
                                (:api/name r)))
                :kinds (frequencies (map :kind records))})))
     (once 'api:reference-packet
           (fn [n [packet e]]
             (let [names (sort (map str (keys (catalog/scope n e))))
                   note (str "\nYour reply environment currently resolves " (count names)
                             " names including inherited compiler operators. The names are "
                             (str/join ", " names)
                             ". For any name, execute (api:lookup api:env \"premise-input\") with its name to receive its documentation, usage and example. The earlier six-tool answer is superseded by this live scope. Examples with placeholder cells or worlds require those inputs first.")]
               (if (seq (:messages packet))
                 (update-in packet [:messages 0 :content] str note)
                 packet))))]))
