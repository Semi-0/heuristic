(require '[clojure.java.io :as io] '[clojure.string :as str] '[datomic.client.api :as d])
(let [[source destination] *command-line-args*
      dir (.getCanonicalFile (io/file destination))
      _ (.mkdirs dir)
      rows (mapv (fn [line]
                   (let [[signature description example :as fields] (str/split line #"\t")
                         name (first (str/split signature #" "))]
                     (assert (and (= 3 (count fields)) (every? (complement str/blank?) fields)
                                  (seq? (clojure.edn/read-string example))))
                     {:api/name name :api/signature signature :api/description description :api/example example}))
                 (str/split-lines (slurp source)))
      names (mapv :api/name rows)
      _ (assert (= (count rows) (count (distinct names))))
      client (d/client {:server-type :datomic-local :system "soul-apis" :storage-dir (.getPath dir)})
      _ (d/create-database client {:db-name "api"})
      conn (d/connect client {:db-name "api"})]
  (d/transact conn {:tx-data (mapv (fn [k] (cond-> {:db/ident k :db/valueType :db.type/string
                                                    :db/cardinality :db.cardinality/one}
                                             (= k :api/name) (assoc :db/unique :db.unique/identity)))
                                   (keys (first rows)))})
  (d/transact conn {:tx-data rows})
  (let [db (d/db conn)
        facts (mapv #(d/pull db [:api/name :api/signature :api/description :api/example] [:api/name %]) names)
        out (io/file dir "snapshot.edn")
        tmp (java.io.File/createTempFile "api-" ".edn" dir)]
    (assert (= rows facts))
    (spit tmp (pr-str {:basis (:t db) :entries (into (sorted-map) (map (juxt :api/name identity) facts))}))
    (java.nio.file.Files/move (.toPath tmp) (.toPath out)
                              (into-array java.nio.file.CopyOption [java.nio.file.StandardCopyOption/ATOMIC_MOVE
                                                                    java.nio.file.StandardCopyOption/REPLACE_EXISTING]))
    (println (count facts) "descriptions and examples verified at Datomic basis" (:t db))))
(shutdown-agents)
