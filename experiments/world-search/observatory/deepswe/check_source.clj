;; Exercise the same isolated proposal boundary as a solve. No lease,
;; provider or task sandbox is required.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.isolate :as iso] '[search.adapter :as search])

(def roles ["left" "right" "tool" "late"])
(def board {:capacity 4 :busy 0 :remaining 12
            :timeline [{:source "session" :kind "open" :ms 0 :id 1}]
            :roster {:authors roles :goals roles :running [] :withdrawn [] :done [] :repair [] :ready roles}})

(defn padded [text n] (str text (apply str (repeat (- n (count text)) " "))))

(let [cfg (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      lib (:library cfg)
      pool (iso/pool 1 4)
      src (slurp (io/resource "observatory/fixtures/reader-search.lain"))
      p (a/prepare (search/prepare))
      limit (- 32766 (count (:author p)) (count lib))
      body (padded "(define plan (plan:team (data:vector \"right\"))) ;; 🌲" 32768)
      propose #(a/propose! p pool {:version 1 :observations board :source %})]
  (try
    (println "Base" (count (:author p)) "library" (count lib) "joined space" limit "fixture" (count src))
    (assert (< limit (count src) 32768))
    (assert (= ["right"] (get-in (propose [lib body]) [:plan :credits])))
    (doseq [invalid [(str lib "\n" src) [lib (str body " ")] [(str body " ") body]
                     [lib] [lib body body] [lib nil] [lib ""]]]
      (let [answer (a/proposal! p (fn [_] (throw (AssertionError. "Sent invalid text")))
                               {:version 1 :source invalid})]
        (assert (= "Invalid allocation source" (:error answer)))))
    (doseq [file [["(load-lain \"example.lain\")" body] [lib "(load-primitive-environment foo)"]]]
      (assert (str/includes? (:error (propose file)) "Imports require")))
    (assert (try (a/recorded-source lib {:source src :library_sha256 "stale"}) false
                 (catch clojure.lang.ExceptionInfo _ true)))
    (assert (= (str lib "\n" src) (a/recorded-source lib {:source src})))
    (println "Accepted 32768, rejected 32769, malformed files, imports and stale digest")
    (flush)
    ;; Observe the author's two trials independently of the grants.
    (let [probe (str (first (str/split src #";; Translate"))
                     "(define accepted (data:vector (data:get baseline :answers)
                        (data:get alternative :answers) (data:get baseline :tells)
                        (data:get alternative :tells) promote))")
          answer (:answer (iso/pooled-query! pool {:plan probe :observations board}))
          pairs [[0 2] [1 2]]]
      (assert (= [pairs pairs 5 4 true] (:plan answer)) answer)
      (assert (= [:load :rewrite] (mapv :op (:retained answer))))
      (assert (= "priority" (:name (second (:retained answer)))))
      (println "Equivalent answers, tells, adoption" (:plan answer)))
    (finally (iso/shutdown! pool) (shutdown-agents))))
