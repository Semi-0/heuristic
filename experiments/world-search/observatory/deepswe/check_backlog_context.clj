;; Offline only. Exercise the normal Lain selection, authorization and
;; retrieval path, substituting a local serialized byte count for tokenization.
(require '[clojure.data.json :as json]
         '[clojure.java.io :as io]
         '[clojure.string :as str]
         '[observatory.controller :as controller]
         '[observatory.turn :as turn])

(defn byte-size [messages]
  (alength (.getBytes ^String (json/write-str messages) "UTF-8")))

(defn project [session {:keys [label turn]} expected private]
  (let [{:keys [context messages]} (turn/compose! session "architect" turn)
        packet (mapv :content messages)
        header (json/read-str (nth packet 2) :key-fn keyword)
        ids (mapv :id expected)]
    (assert (= :ready (:status context)))
    (assert (= ids (mapv name (:ids context)) (mapv :id (get-in header [:history :recent]))))
    (assert (= (mapv :text expected) (subvec packet 3 (dec (count packet)))))
    (assert (= (get-in turn [:after 0 :content]) (peek packet)))
    (assert (= (:remaining turn) (:remaining header)))
    (assert (= (:output turn) (:reserve context) (get-in header [:generation_budget :this_turn])))
    (assert (not-any? #(or (str/includes? % (:id private))
                           (str/includes? % (:text private))) packet))
    (println label ids (:reserve context))
    {:case label :clock-ms (get-in header [:clock :elapsed-ms]) :ids ids
     :remaining (:remaining turn) :reserve (:reserve context) :bytes (byte-size messages)
     :path (:path context) :observed (:observed context) :status (:status context)
     :question-last true :private-excluded true :verbatim true}))

(defn check! [input out directory]
  (let [{:keys [roles entries frames]} (json/read-str (slurp input) :key-fn keyword)
        [dispatch private failure] entries
        [first-call next-call] frames
        _ (assert (= ["dispatch" "shell" "refutation"] (mapv :kind entries)))
        _ (assert (.mkdirs (io/file directory)))
        select (turn/prepare (controller/compiler))
        session (turn/open! select roles 12288 byte-size directory)]
    (doseq [row [dispatch private]] (turn/remember! session row))
    (let [early (project session first-call [dispatch] private)]
      (turn/remember! session failure)
      (let [later (project session next-call [dispatch failure] private)]
        (spit out (json/write-str [early later]))))))

(try (apply check! *command-line-args*) (finally (shutdown-agents)))
