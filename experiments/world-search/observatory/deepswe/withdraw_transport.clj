;; Loopback protocol test only. The stub and this counter both use eight prompt tokens.
(require '[clojure.java.io :as io] '[lain-harness.context-transport :as control]
         '[clojure.data.json :as json])
(let [scripts (json/read-str (slurp (io/file (first *command-line-args*) "replies.json")))
      transport (if (contains? scripts "tool") "review_transport.clj" "arrival_transport.clj")]
  (with-redefs [control/token-count (fn [_ _] 8)]
    (load-file (str (io/file (.getParentFile (io/file *file*)) transport)))))
