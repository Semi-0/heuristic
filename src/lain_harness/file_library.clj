(ns lain-harness.file-library
  (:require [clojure.java.io :as io]
            [datomic.client.api :as d]
            [lain-harness.catalog :as catalog])
  (:import [java.nio.charset StandardCharsets]
           [java.security MessageDigest]
           [java.util HexFormat]))

(def documents
  {:docs/archive [:example "lib/references/archive-examples.lain"]
   :docs/session [:example "lib/references/session-examples.lain"]
   :docs/guide [:guide "lib/references/how-to-think-in-lain.md"]
   :docs/editor [:example "experiments/editor-chat/prompts/editor-role.txt"]
   :docs/language [:example "experiments/editor-chat/prompts/lain-language.txt"]
   :docs/workspace [:example "experiments/editor-chat/prompts/workspace-tools.txt"]})

(def schema
  (mapv (fn [[id type]] {:db/ident id :db/valueType type :db/cardinality :db.cardinality/one})
        [[:catalog/file-path :db.type/string] [:catalog/file-type :db.type/keyword]
         [:catalog/file-sha256 :db.type/string] [:catalog/evidence-kind :db.type/keyword]
         [:catalog/author :db.type/keyword]]))

(defn snapshot [project]
  (into {} (for [[id [type path]] documents
                 :let [bytes (java.nio.file.Files/readAllBytes (.toPath (io/file project path)))]]
             [id {:catalog/id id :catalog/file-type type :catalog/file-path path
                  :catalog/file-sha256 (.formatHex (HexFormat/of) (.digest (MessageDigest/getInstance "SHA-256") bytes))
                  :text (String. bytes StandardCharsets/UTF_8)}])))

(defn install! [store files]
  (let [conn (:connection store)]
    (d/transact conn {:tx-data (conj schema {:db/ident :catalog/evidence-chunk :db/valueType :db.type/string
                                             :db/cardinality :db.cardinality/many})})
    (locking (:references store)
      (let [facts (for [[id {:keys [text] :as file}] files
                        :let [old (d/pull (d/db conn) '[*] [:catalog/id id])]
                        :when (if (:catalog/id old)
                                (do (when-not (= (dissoc file :text) (select-keys old (keys (dissoc file :text))))
                                      (throw (ex-info "File reference changed in this snapshot" {:id id})))
                                    false)
                                true)]
                    (assoc (dissoc file :text) :catalog/author :observation :catalog/evidence-kind :file
                           :catalog/evidence-chunk (catalog/archive-chunks text)))]
        (when-let [tx (seq (vec facts))] (d/transact conn {:tx-data (vec tx)}))))
    store))

(defn -main
  "Publish a read-only projection of the typed Datomic catalog for the editor JVM."
  [project destination]
  (let [dir (io/file destination)
        _ (.mkdirs dir)
        files (snapshot project)
        key (.formatHex (HexFormat/of)
                        (.digest (MessageDigest/getInstance "SHA-256")
                                 (.getBytes (pr-str (into (sorted-map) (map (fn [[k v]] [k (:catalog/file-sha256 v)]) files)))
                                            StandardCharsets/UTF_8)))
        database (io/file dir "catalogs" key)
        _ (.mkdirs database)
        store (install! (catalog/open! (.getAbsolutePath database)) files)
        db (d/db (:connection store))
        facts (into {} (for [id (keys files)
                             :let [fact (d/pull db '[:catalog/file-type :catalog/file-path :catalog/file-sha256
                                                     :catalog/evidence-chunk] [:catalog/id id])]]
                         [id (-> fact (dissoc :catalog/evidence-chunk)
                                 (assoc :text (apply str (map #(subs % 9) (sort (:catalog/evidence-chunk fact))))))]))
        tmp (java.io.File/createTempFile "index-" ".edn" dir)]
    (try
      (spit tmp (pr-str {:catalog key :files facts}) :encoding "UTF-8")
      (java.nio.file.Files/move (.toPath tmp) (.toPath (io/file dir "index.edn"))
                                (into-array java.nio.file.CopyOption
                                 [java.nio.file.StandardCopyOption/ATOMIC_MOVE java.nio.file.StandardCopyOption/REPLACE_EXISTING]))
      (println "Published file catalog" key)
      (finally (java.nio.file.Files/deleteIfExists (.toPath tmp))))
    (shutdown-agents)))
