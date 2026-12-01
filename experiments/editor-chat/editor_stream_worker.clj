(ns lain-harness.editor-stream-worker
  (:require [lain-harness.completion :as completion]
            [lain-harness.dependency-model :as profile]
            [lain-harness.editor-dependency-worker :as dependencies]
            [lain-harness.model-worker :as model]))

(defn primitive-bindings []
  (let [send! (completion/completion-transport (assoc profile/settings :stream? true))]
    (model/primitive-bindings
     {:transport
      (fn [{:keys [id on-text on-thinking] :as request}]
        (let [selected? (volatile! false)
              dispatch (fn [packet]
                         (let [answer? (= id (:id packet))
                               started? (volatile! false)
                               thinking! (when on-thinking
                                           (fn [chunk]
                                             (when-not @started?
                                               (vreset! started? true)
                                               (when (or (not answer?) @selected?)
                                                 (on-thinking (if answer? "\n\nAnswer\n" "Dependency selection\n"))))
                                             (on-thinking chunk)))]
                           (when-not answer? (vreset! selected? true))
                           (send! (cond-> (assoc packet :on-thinking thinking!)
                                    answer? (assoc :on-text on-text)))))]
          ((dependencies/dependency-transport dispatch #'dependencies/archive!) request)))})))
