;; Import historical Datomic events using the dependency archive's classpath.
;; Arguments are the dependency archive root, identity revision root and destination.
(require '[clojure.edn :as edn] '[clojure.java.io :as io] '[datomic.client.api :as d])
(load-file (str (io/file (.getParentFile (io/file *file*)) "journal_store.clj")))
(let [[archive identities destination] *command-line-args* root (io/file destination)]
  (doseq [dir (.listFiles (io/file archive))
          :let [db-dir (io/file dir "database")]
          :when (.isDirectory (io/file db-dir "soul/journal"))]
    (let [client (d/client {:server-type :datomic-local :storage-dir (.getAbsolutePath db-dir) :system "soul"})
          db (d/db (d/connect client {:db-name "journal"}))
          rows (d/q '[:find ?entity ?chunk :where [?entity :journal/payload ?chunk]] db)
          events (for [[_ chunks] (group-by first rows)]
                   (edn/read-string (apply str (map #(subs % 9) (sort (map second chunks))))))]
      (doseq [[_ journal] (group-by :run events)]
        (lain-harness.journal-store/retain! root journal))))
  (doseq [file (.listFiles (io/file identities)) :when (re-matches #"[0-9]+\.edn" (.getName file))]
    (lain-harness.journal-store/retain! root (:events (lain-harness.journal-store/read-event file)))))
(shutdown-agents)
