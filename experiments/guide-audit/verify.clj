(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/tools/offline_uuid.clj"))
(require '[clojure.java.io :as io] '[clojure.string :as str]
         '[propagators.compiler-2.session :as s] '[propagators.compiler-2.session.files :as files]
         '[propagators.compiler-2.session.connected :as c] '[propagators.cells.value :as v])
(let [dir (first *command-line-args*) source (slurp (io/file dir "example.lain"))
      remove-line (fn [text line] (str/replace text (str line "\n") ""))
      pending (-> source (remove-line "(-> true flag)") (remove-line "(-> false flag)"))
      inspect (fn [session] (into {} (for [n '[flag answer]
                           :let [base (c/payload (s/binding-value session n))]]
                    [n {:base base :nothing? (v/nothing? base) :contradiction? (v/contradiction? base)}])))
      extend-source (fn [session id text]
                      (s/extend-session session
                        (files/prepare-extension! {:id id :files {(str (name id) ".lain") text}})))
      result (into {} (for [[label program] [[:as-written source] [:pending pending]
                               [:only-true (remove-line source "(-> false flag)")]
                               [:only-false (remove-line source "(-> true flag)")]]]
                         [label (inspect (extend-source (s/create-session) label program))]))
      earlier (extend-source (s/create-session) :earlier (remove-line source "(-> false flag)"))
      late (extend-source earlier :later "(-> false flag)")]
  (spit (io/file dir "verification.edn") (pr-str (assoc result :sequential-before (inspect earlier)
                                                        :sequential-after (inspect late)))))
