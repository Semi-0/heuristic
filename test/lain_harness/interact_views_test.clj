(ns lain-harness.interact-views-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [lain-harness.model-io-session :as setup]
            [lain-harness.model-io-test :refer [observed]]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]))

(load-file (str (io/file (System/getenv "LAIN_HARNESS_ROOT")
                         "experiments/editor-chat/interact_views.clj")))

(deftest optional-progress-does-not-gate-other-views
  (let [owner (host/open! (setup/compiler))
        admit #(host/extend-source! owner %)
        widget #(get (observed owner 'window) :graph.lain-editor.runtime.display/textbox)]
    (try
      (host/extend! owner (session/session-extension
                           {:id :view-test :primitives (lain-harness.interact-views/primitive-bindings)}))
      (admit "(define a (let-cell [port] port)) (define b (let-cell [port] port))
              (define progress (view:progress \"First\" a \"Second\" b))
              (define window (v-view (view:when (loading? progress) (progress-bar progress))
                                     (v-view (textlist a))))")
      (doseq [[completed label form] [[0 "First" "(-> 1 a)"] [1 "Second" "(-> 2 b)"]]]
        (let [[bar column] (:children (widget))]
          (is (= [completed 2 label] ((juxt :value :max :label) bar)))
          (is (= "textlist" (get-in column [:children 0 :type]))))
        (admit form))
      (is (= ["empty" "v-view"] (mapv :type (:children (widget)))))
      (finally (host/close! owner)))))
