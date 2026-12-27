;; Record only the effective VM settings needed to compare two fresh hosts.
;; The routine scripted transport still supplies every response and token count.
(require '[clojure.java.io :as io] '[clojure.data.json :as json])
(import '[java.lang.management ManagementFactory]
        '[com.sun.management HotSpotDiagnosticMXBean])

(let [root (io/file (first *command-line-args*))
      compiler (io/file (System/getProperty "observatory.compiler"))
      bean (ManagementFactory/getPlatformMXBean HotSpotDiagnosticMXBean)
      value (fn [key] (.getValue (.getVMOption bean key)))
      fields ["TieredCompilation" "TieredStopAtLevel" "UseG1GC" "MaxHeapSize" "ActiveProcessorCount"]
      flags (zipmap fields (map value fields))
      compiled (io/file compiler "propagators/compiler_2/session__init.class")]
  (assert (and (.isFile compiled) (not (.exists (io/file compiler "observatory")))))
  (spit (io/file root "host.json")
        (json/write-str {:flags flags :java (System/getProperty "java.runtime.version")
                         :compiler-bytes (.length compiled)}))
  (load-file (str (io/file (System/getenv "OBS_ROOT") "observatory/deepswe/agenda_transport.clj"))))
