(ns lain-harness.editor-prompts
  "Snapshot the editor's UTF-8 prompt resources when preparing a session extension."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [propagators.compiler-2.session.connected :as connected])
  (:import [java.nio.file Files LinkOption]))

(defn primitive-bindings []
  (let [project (or (System/getenv "LAIN_RUNTIME_PROJECT_ROOT") ".")
        directory (io/file project "experiments/editor-chat/prompts")
        files (or (.listFiles directory)
                  (throw (ex-info "Cannot open editor prompt directory" {:directory (str directory)})))
        resources (into {} (for [file files
                                 :when (and (str/ends-with? (.getName file) ".txt")
                                            (Files/isRegularFile (.toPath file)
                                                                 (into-array LinkOption [LinkOption/NOFOLLOW_LINKS])))]
                             [(.getName file) (slurp file :encoding "UTF-8")]))]
    [['prompt:text
      (connected/primitive 'prompt:text
                           (fn [path]
                             (or (get resources (connected/payload path))
                                 (throw (ex-info "Unknown editor prompt file" {:file path})))))]]))
