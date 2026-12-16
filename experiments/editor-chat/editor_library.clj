(ns lain-harness.editor-library
  (:require [clojure.edn :as edn]
            [propagators.compiler-2.session.connected :as connected]))

(defn primitive-bindings []
  (let [files (:files (edn/read-string (slurp "lain-documents/index.edn" :encoding "UTF-8")))]
    [['docs:read
      (connected/primitive 'docs:read
        (fn [id offset limit]
          (let [id (connected/payload id) offset (connected/payload offset) limit (connected/payload limit)
                {:keys [text] :as file} (get files id)]
            {:document-page
             (if (and file (nat-int? offset) (pos-int? limit) (<= limit 2048)
                      (<= offset (.codePointCount ^String text 0 (count text))))
               (let [n (.codePointCount ^String text 0 (count text))
                     end (min n (+ offset limit))]
                 {:id id :path (:catalog/file-path file) :sha256 (:catalog/file-sha256 file)
                  :offset offset :next (when (< end n) end)
                  :text (subs text (.offsetByCodePoints ^String text 0 offset)
                                   (.offsetByCodePoints ^String text 0 end))})
               {:id id :error "Use a listed document ID, valid codepoint offset, and limit 1..2048."})})))]]))
