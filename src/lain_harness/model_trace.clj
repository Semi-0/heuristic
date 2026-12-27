(ns lain-harness.model-trace
  (:require [clojure.java.io :as io]
            [graph.json :as json])
  (:import [java.nio.file Files StandardCopyOption]
           [java.nio.file.attribute PosixFilePermissions]
           [java.util.zip GZIPOutputStream]))

(defonce ^:private process-id (str (random-uuid)))

;; A trusted caller may bind one request to its owner's trace directory.
;; Do not change a process property while other completions are in flight.
(def ^:dynamic *directory* nil)

(defn- write-record! [dir name record]
  (let [tmp (Files/createTempFile dir ".call-" ".tmp" (make-array java.nio.file.attribute.FileAttribute 0))]
    (try
      (with-open [writer (io/writer (GZIPOutputStream. (io/output-stream (.toFile tmp))) :encoding "UTF-8")]
        (.write writer (json/write-json record)))
      (Files/move tmp (.resolve dir name) (into-array StandardCopyOption [StandardCopyOption/ATOMIC_MOVE]))
      (finally (Files/deleteIfExists tmp)))))

(defn observe! [request-id body timeout-ms send!]
  (let [root (or *directory* (System/getProperty "lain.trace.dir") (System/getenv "LAIN_MODEL_TRACE_DIR")
                 (str (System/getProperty "user.home") "/.local/share/lain-soul-chat/model-traces"))
        dir (.toPath (io/file root process-id))
        perms (PosixFilePermissions/asFileAttribute (PosixFilePermissions/fromString "rwx------"))
        _ (Files/createDirectories dir (into-array java.nio.file.attribute.FileAttribute [perms]))
        call (str (random-uuid))
        base {:call call :requestId (some-> request-id str)}
        stamp #(assoc % :atMs (System/currentTimeMillis))]
    (write-record! dir (str call ".request.json.gz")
                   (stamp (assoc base :timeoutMs timeout-ms :request body)))
    (let [result (try (send!)
                      (catch Exception e
                        (write-record! dir (str call ".failure.json.gz")
                                       (stamp (assoc base :error (.getName (class e))
                                                     :status (:status (ex-data e)))))
                        (throw e)))]
      (write-record! dir (str call ".response.json.gz")
                     (stamp (assoc base :response (select-keys result [:kind :text :tool-calls :http-status :usage :finish-reason :truncated?]))))
      result)))
