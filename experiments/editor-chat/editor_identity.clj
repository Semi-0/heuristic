(ns lain-harness.editor-identity
  (:require [clojure.edn :as edn] [clojure.java.io :as io] [clojure.string :as str]
            [lain-harness.connected-data :as data]
            [propagators.compiler-2.session.operators :as ops])
  (:import [java.nio.file Files StandardCopyOption]
           [java.io RandomAccessFile]))

(defn- directory []
  (io/file (System/getProperty "user.home") ".local/share/lain-soul-chat/identity"))
(defn- latest [dir]
  (apply max 0 (keep #(when-let [[_ n] (re-matches #"([1-9][0-9]*)\.edn" (.getName %))]
                        (Long/parseLong n)) (.listFiles dir))))
(defn- read-version [dir rev]
  (if (= rev 0)
    {:revision 0 :summary "No self-description saved yet." :bookmarks {}}
    (edn/read-string (slurp (io/file dir (str rev ".edn")) :encoding "UTF-8"))))
(defn- current [] (let [dir (directory)] (read-version dir (latest dir))))

(defn remember [dir base through note journal]
  (if-not (and (nat-int? base) (pos-int? through) (string? note) (not (str/blank? note))
               (<= (count note) 4096) (some #(= through (:seq %)) journal))
    "Expected current revision, journal sequence and a summary of 1–4096 characters."
    (do
      (Files/createDirectories (.toPath dir) (make-array java.nio.file.attribute.FileAttribute 0))
      (locking (.intern (.getCanonicalPath dir))
        (with-open [f (RandomAccessFile. (io/file dir "writer.lock") "rw") lock (.lock (.getChannel f))]
          (let [rev (latest dir) prior (read-version dir rev) run (str (:run (first journal)))
                last-seq (get (:bookmarks prior) run 0)]
            (cond
              (and (= through last-seq) (= note (:summary prior))) (str "Saved identity revision " rev)
              (not= rev base) (str "Identity changed. Read revision " rev " before updating.")
              (<= through last-seq) "Journal bookmark already reviewed."
              :else
              (let [new-rev (inc rev) record {:revision new-rev :summary note :run run :through through
                                              :bookmarks (assoc (:bookmarks prior) run through)
                                              :events (mapv #(select-keys % [:id :run :seq :kind :speaker :channel :observed-at :text :depends-on])
                                                        (filter #(<= (inc last-seq) (:seq %) through) journal))}
                    temp (java.io.File/createTempFile ".identity-" ".tmp" dir)]
                (try
                  (spit temp (pr-str record) :encoding "UTF-8")
                  (Files/move (.toPath temp) (.toPath (io/file dir (str new-rev ".edn")))
                              (into-array StandardCopyOption [StandardCopyOption/ATOMIC_MOVE]))
                  (str "Saved identity revision " new-rev)
                  (finally (Files/deleteIfExists (.toPath temp))))))))))))
(defn primitive-bindings []
  (let [once (fn [sym f] [sym (data/observation-once-operator sym (fn [_ args] (apply f args)) (fn [_ _ _] []))])]
    [(once 'identity:load (fn [] (select-keys (current) [:revision :summary])))
     ['identity:save
      (ops/async-op
       (reify ops/EffectInterpreter
         (interpret-effect! [_ _ context args emit!]
           (let [job (future
                       (try
                         (when-not ((:cancelled? context)) (emit! (apply remember (directory) args)))
                         (catch Exception e (emit! (str "Identity save failed: " (ex-message e))))
                         (finally ((:complete! context)))))]
             (fn [] (future-cancel job) {:status :closed}))))
       (fn [make] (make (fn [& args] (ops/effect-output (mapv data/unpack args))))))]
     (once 'identity:event
           (fn [rev seqno offset]
             (if (and (pos-int? rev) (<= rev (latest (directory))) (nat-int? seqno) (nat-int? offset))
               (let [entry (read-version (directory) rev)
                     text (if (zero? seqno) (:summary entry) (:text (some #(when (= seqno (:seq %)) %) (:events entry))))]
                 (if (string? text) (subs text (min offset (count text)) (min (+ offset 2048) (count text))) "Unknown event."))
               "Unknown revision or offset.")))
     (once 'identity:packet
           (fn [packet journal]
             (if (seq (:messages packet))
               (let [v (current) run (str (:run (first journal))) bookmark (get (:bookmarks v) run 0)
                     due? (>= (count (filter #(and (= :user (:kind %)) (> (:seq %) bookmark)) journal)) 16)
                     msg {:role "user" :content (str "Saved self-description (journal evidence), revision " (:revision v)
                            ", reviewed through event " bookmark " in this run:\n" (:summary v)
                            (when due? "\nReview new journal evidence and update your self-description if needed."))}
                     [role & history] (:messages packet)]
                 (assoc packet :messages (into [role msg] history)))
               packet)))]))
