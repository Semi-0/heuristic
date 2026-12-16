(ns lain-harness.journal-store
  (:require [clojure.edn :as edn] [clojure.java.io :as io])
  (:import [java.nio.file Files StandardCopyOption]
           [java.util UUID]))

(defn root [] (io/file (System/getProperty "user.home") ".local/share/lain-soul-chat/journals"))
(defn run-dir [root run]
  (when (and (string? run) (parse-uuid run) (= run (str (UUID/fromString run))))
    (io/file root run)))
(defn event-file [dir n] (io/file dir (str n ".edn")))
(defn read-event [file] (edn/read-string (slurp file :encoding "UTF-8")))
(defn retain! [root events]
  (when-let [event (first events)]
    (let [run (:run event) dir (run-dir root run)]
      (when-not dir (throw (ex-info "Invalid journal run" {})))
      (Files/createDirectories (.toPath dir) (make-array java.nio.file.attribute.FileAttribute 0))
      (doseq [{:keys [seq] :as e} events]
        (when-not (and (= run (:run e)) (pos-int? seq)) (throw (ex-info "Invalid journal sequence" {})))
        (let [file (event-file dir seq)]
          (when-not (.exists file)
            (let [tmp (java.io.File/createTempFile ".event-" ".tmp" dir)]
              (try
                (spit tmp (pr-str e) :encoding "UTF-8")
                (Files/move (.toPath tmp) (.toPath file) (into-array StandardCopyOption [StandardCopyOption/ATOMIC_MOVE]))
                (finally (Files/deleteIfExists (.toPath tmp))))))))
      {:run run :through (:seq (last events))})))
(defn event-numbers [dir]
  (sort (keep #(when-let [[_ n] (re-matches #"([1-9][0-9]*)\.edn" (.getName %))]
                 (Long/parseLong n)) (.listFiles dir))))
(defn page [xs offset]
  (if (nat-int? offset)
    (let [rows (vec (take 9 (drop offset xs)))]
      {:items (vec (take 8 rows)) :next (when (= 9 (count rows)) (+ offset 8))})
    {:error "Expected a nonnegative offset"}))
(defn runs [root current offset]
  (page (->> (.listFiles root)
             (keep (fn [dir]
                     (let [run (.getName dir)]
                       (when (and (not= run current) (run-dir root run))
                         (let [ns (event-numbers dir)]
                           (when (seq ns)
                             {:run run :count (count ns) :latest (:observed-at (read-event (event-file dir (last ns))))}))))))
             (sort-by (juxt :latest :run)) reverse) offset))
(defn events [root run offset]
  (if-let [dir (run-dir root run)]
    (let [p (page (event-numbers dir) offset)]
      (if (:error p) p
        (update p :items #(mapv (fn [n]
                                 (let [e (read-event (event-file dir n)) text (str (:text e))]
                                   (assoc (select-keys e [:seq :kind :speaker :observed-at])
                                          :excerpt (subs text 0 (min 140 (count text)))))) %))))
    {:error "Invalid run"}))
(defn event [root run n offset]
  (let [dir (run-dir root run) f (when (and dir (pos-int? n)) (event-file dir n))]
    (if (and f (.isFile f) (nat-int? offset))
      (let [e (read-event f) text (str (:text e)) end (min (count text) (+ offset 2048))]
        (assoc (select-keys e [:run :id :seq :speaker :kind :observed-at :channel :depends-on])
               :text (subs text (min offset end) end) :next (when (< end (count text)) end)))
      {:error "Unknown event or invalid offset"})))
