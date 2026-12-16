(ns lain-harness.past-journal-test
  (:require [clojure.java.io :as io] [clojure.test :refer [deftest is]]))

(load-file (str (io/file (System/getenv "LAIN_HARNESS_ROOT") "experiments/editor-chat/journal_store.clj")))
(alias 'store 'lain-harness.journal-store)

(deftest archived-events-survive-replays-and-page-boundaries
  (let [dir (.toFile (java.nio.file.Files/createTempDirectory "past-journal" (make-array java.nio.file.attribute.FileAttribute 0)))
        run (str (random-uuid)) text (apply str (repeat 2050 "a"))
        journal (mapv #(hash-map :run run :seq % :text text :kind :user :observed-at "test") (range 1 11))]
    (try
      (dorun (pmap #(store/retain! dir %) [journal (subvec journal 0 3) journal]))
      (is (empty? (:items (store/runs dir run 0))))
      (is (= 10 (-> (store/runs dir "another" 0) :items first :count)))
      (is (= 8 (:next (store/events dir run 0))))
      (is (= [9 10] (mapv :seq (:items (store/events dir run 8)))))
      (let [a (store/event dir run 2 0) b (store/event dir run 2 (:next a))]
        (is (= text (str (:text a) (:text b))))
        (is (nil? (:next b))))
      (is (:error (store/event dir "../outside" 3 0)))
      (finally (doseq [f (reverse (file-seq dir))] (.delete f))))))
