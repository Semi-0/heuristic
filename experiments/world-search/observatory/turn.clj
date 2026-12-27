(ns observatory.turn
  "Trusted IO for a counted turn. Lain selects references. The port sends
   the same immutable vector that passed the final chat-template count."
  (:require [clojure.java.io :as io]
            [graph.json :as json]
            [lain-harness.catalog :as catalog]
            [lain-harness.context-store :as store]
            [lain-harness.context-transport :as transport]
            [observatory.context-io :as boundary]
            [observatory.turn-trace :as observer]
            [observatory.view-trial :as view]
            [search.adapter :as search]
            [world.primitives :as world]))

(defn prepare [library]
  (let [lib (reduce world/library library
                    ["search/receive.lain" "search/runner.lain"
                     "observatory/feedback.lain" "observatory/context.lain"])
        cursor (search/open-flow lib (slurp (io/resource "observatory/turn.lain")))]
    (into {} (for [op [:next :rank :trial :compare :brief :review :monitor :recover :observe :author :deliver :revision]]
               [op (search/prepare-query cursor op)]))))

(defn- check [ok reason]
  (when-not ok (throw (ex-info reason {}))))

(defn- identifier [s]
  (check (and (string? s) (re-matches #"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}" s))
         "Invalid observation identifier")
  (keyword s))

(defn open! [select roles reserve measure directory]
  (check (and (pos-int? reserve) (seq roles)) "Invalid turn limits")
  {:db (store/install! (catalog/open! directory)) :select select :roles (set roles)
   :journal (atom []) :withdrawn (atom #{}) :measure measure :reserve reserve
   :policies (atom {})})

(defn- label? [value]
  (and (string? value) (<= 1 (.codePointCount ^String value 0 (count value)) 80)
       (not (re-find #"[\p{Cc}]" value))))

(defn remember!
  "Append one trusted, immutable observation. Restrict its readers at creation."
  [{:keys [db journal roles measure]} {:keys [id kind subject needs readers role text exit unverified_label]}]
  (let [key (identifier id)
        entry {:id key :kind (identifier kind) :subject (identifier subject)
               :needs (mapv identifier needs) :readers (set readers)
               :role (keyword role) :text text}
        entry (cond-> entry
                (some? exit) (assoc :reported true :exit exit)
                (some? unverified_label) (assoc :journal-label unverified_label))]
    (check (and (string? text) (vector? needs) (vector? readers) (seq readers)
                (every? roles readers) (#{"user" "assistant"} role)
                (or (nil? unverified_label) (label? unverified_label))
                (or (nil? exit) (and (= "user" role) (integer? exit) (<= -255 exit 255))))
           "Invalid private observation")
    (locking journal
      (check (not-any? #(= key (:id %)) @journal) "Observation already recorded")
      (let [row (boundary/archive! db measure entry)]
        (swap! journal conj row)
        (select-keys row [:id :tokens])))))

(defn retract! [{:keys [journal withdrawn]} ids]
  (let [keys (mapv identifier ids)]
    (check (and (vector? ids) (seq keys) (every? (set (map :id @journal)) keys))
           "Unknown observation")
    (swap! withdrawn into keys)
    {:withdrawn keys}))

(defn- messages [xs]
  (check (vector? xs) "Expected a message vector")
  (mapv (fn [{:keys [role content]}]
          (check (and (#{"user" "system" "assistant"} role) (string? content))
                 "Unknown chat role or missing text")
          {:role (keyword role) :content content}) xs))

(defn- envelope!
  [{:keys [journal measure roles withdrawn reserve]} reader
   {:keys [subject before after limit pins updates protocol prefer-labels prefer-kinds kinds-for]
    :or {prefer-labels [] prefer-kinds []}}]
  (check (and (roles reader) (pos-int? limit) (<= limit 131072) (vector? pins)
              (vector? prefer-labels) (<= (count prefer-labels) 12) (every? label? prefer-labels)
              (vector? prefer-kinds) (<= (count prefer-kinds) 12)
              (or (nil? kinds-for)
                  (and (vector? kinds-for) (<= (count kinds-for) 12) (every? string? kinds-for)))
              (seq before)) "Invalid turn scope")
  (let [prefix (messages (into (if protocol [{:role "system" :content protocol}] [])
                                (concat before (or updates []))))
        suffix (messages after)
        render #(into (into prefix %) suffix)
        start (System/nanoTime)
        base (measure (render []))
        frame (boundary/frame @journal reader
                {:subject (identifier subject) :pins (mapv identifier pins) :prefer-labels prefer-labels
                 :prefer-kinds (mapv identifier prefer-kinds) :reader reader :kinds-for (or kinds-for :all)
                 :base base :reserve reserve :limit limit :withdrawn (vec @withdrawn)})
        rows (:rows frame)]
    {:frame (assoc frame :complete (boundary/supported? frame rows)
                         :estimate (reduce + 0 (map :tokens rows)))
     :render render :base-ns (- (System/nanoTime) start)}))

(defn- render!
  [{:keys [db measure]} {:keys [frame render base-ns]} select]
  (let [{:keys [reserve limit base rows]} frame
        t (System/nanoTime)
        packet (select frame)
        selected (System/nanoTime)
        meta (assoc (select-keys packet [:status :ids :path :required :missing :worker-ns :error])
                    :estimate (:tokens packet) :available (count rows)
                    :limit limit :reserve reserve :base-ns base-ns
                    :select-ns (- selected t))]
    (if-not (= :ready (:status packet))
      {:context meta}
      (try
        (let [count-all #(if (empty? %) base (measure (render %)))
              body (boundary/request! db count-all frame packet)]
          {:messages (render (:messages body))
           :context (assoc meta :tokens (:tokens body)
                           :retrieve-and-count-ns (- (System/nanoTime) selected))})
        (catch clojure.lang.ExceptionInfo e
          (let [{:keys [status tokens]} (ex-data e)]
            (if (= :overflow status)
              {:context (assoc meta :status :overflow :required (+ tokens reserve))}
              (throw e))))))))

(defn- policy [ctx key]
  (get @(:policies ctx) key {:source view/initial :version 0 :last :initial}))

(defn- choose! [{:keys [select query]} {:keys [source]} frame]
  (let [choice ((:next select) (assoc frame :custom (not= source view/initial)))]
    (if (= :sample (:status choice))
      (let [result (view/sample! query (:rows choice) (:subject frame) source nil)]
        (merge ((:rank select) (assoc frame :priority (or (:incumbent result) :none)))
               (select-keys result [:worker-ns :error])))
      choice)))

(defn- author-input [ctx current turn diagnostics]
  (let [active (assoc (select-keys current [:version :last]) :active (:source current))
        brief (if (:protocol turn) active ((get-in ctx [:select :brief]) active))
        input (if (:protocol turn)
                (merge turn (select-keys ((get-in ctx [:select :author]) active)
                                         [:protocol :before :after]))
                turn)]
    (update input :after conj {:role "user" :content (json/write-json (merge brief diagnostics))})))

(defn offer!
  "Only the accepted completion of a designated turn may register a proposal.
   The version is the one shown to this reader at dispatch."
  [ctx reader {:keys [subject version id challenge delegated]} {:keys [text finish-reason] :as result}]
  (let [key [reader subject]
        current (policy ctx key)
        complete (and (= finish-reason "stop") (not (:truncated? result))
                      (string? text) (<= 1 (count text) 4096))]
    (if (and (= version (:version current))
             (if delegated (= id (:reviewing current)) (nil? (:reviewing current))))
      (do (swap! (:policies ctx) assoc key
                 (if complete
                   (assoc (dissoc current :reviewing) :offer (cond-> {:id id :source text :seen []}
                                           challenge (assoc :challenge challenge)))
                   (assoc (dissoc current :offer :reviewing) :last :incomplete)))
          (if complete :proposed :incomplete))
      :stale)))

(defn- measure! [{:keys [query select] :as ctx} current envelope rows targets decision]
  (let [{:keys [offer source]} current
        pair (view/sample! query rows (get-in envelope [:frame :subject]) source (:source offer))
        run (fn [order]
              (render! ctx envelope #((:rank select) (assoc % :priority order))))]
    (if (:error pair)
      (assoc pair :status :invalid)
      (let [a (run (:incumbent pair))
            b (run (:candidate pair))
            verdict (decision {:incumbent (:context a) :candidate (:context b)
                               :required targets :seen (:seen offer)})]
        {:status verdict :incumbent (:context a) :candidate (:context b)
         :packets [a b] :worker-ns (:worker-ns pair)}))))

(defn- commit-source [current source rows status]
  (cond-> {:source source :version (inc (:version current)) :last status
           :assessed (mapv :id rows)}
    (= status :retain) (assoc :previous (select-keys current [:source :version]))))

(defn trial!
  "Both isolated worlds see the same anonymized metadata. Both projections
   use the same frozen envelope. Only a source may survive a successful trial."
  [{:keys [policies select] :as ctx} {:keys [reader subject id required] :as input}]
  (let [key [reader subject]
        current (policy ctx key)
        {:keys [offer version]} current
        contract (select-keys input [:limit :pins :before :after])]
    (if-not (and offer (nil? (:challenge offer)) (= id (:id offer)) (vector? required)
                 (= contract (:contract offer contract)))
      {:status :stale :version version}
      (let [envelope (envelope! ctx reader input)
            targets (mapv identifier required)
            trial ((:trial select) (assoc (:frame envelope) :required targets :seen (:seen offer)))
            rows (:rows trial)
            result (if (= :sample (:status trial))
                     (dissoc (measure! ctx current envelope rows targets (:compare select)) :packets)
                     trial)
            status (:status result)
            next-state (case status
                         :retain (commit-source current (:source offer) rows :retain)
                         :validate (assoc current :offer (assoc offer :seen (mapv :id rows)
                                                                      :contract contract)
                                                  :last :validate)
                         (:keep :invalid) (assoc (dissoc current :offer) :last status)
                         current)]
        (swap! policies assoc key next-state)
        (assoc result :version (:version next-state) :parent version
                      :cursor (count (get-in envelope [:frame :rows])))))))

(defn- diagnostic [envelope targets solver]
  (let [frame (:frame envelope)
        ids (set (get-in solver [:context :ids]))
        missing (remove ids targets)
        by-id (into {} (map (juxt :id identity)) (:rows frame))]
    (mapv #(select-keys (by-id %) [:kind :tokens :exit]) missing)))

(defn- feedback-contract [ctx turn]
  ;; A new generation allowance changes how much of the journal fits.
  (assoc (select-keys turn [:before :after :protocol :pins :limit]) :reserve (:reserve ctx)))

(defn- request-revision!
  [ctx key current turn envelope targets solver]
  (let [details {:missed (diagnostic envelope targets solver)
                 :remaining (:remaining turn)}
        input (author-input ctx current turn details)
        author (render! ctx (envelope! ctx (first key) input) (partial choose! ctx current))]
    (if (= :ready (get-in author [:context :status]))
      (do
        (swap! (:policies ctx) assoc key
               (update current :assessed (fnil into []) targets))
        (assoc author :challenge {:envelope envelope :targets targets
                                  :contract (feedback-contract ctx turn)}))
      ;; A failed author count cannot consume the grant or override an
      ;; already measured, affordable solver request.
      (assoc-in solver [:context :author-blocked] (get-in author [:context :status])))))

(defn- invite
  "The frozen challenge stays with the owner. The review packet contains
   only the Lain assignment, active rule and anonymous failure metadata."
  [ctx [reader subject] current turn envelope targets solver]
  (let [details {:missed (diagnostic envelope targets solver)
                 :available-at-invitation (:remaining turn)}
        input (author-input ctx current (dissoc turn :updates) details)
        messages (messages (into [{:role "system" :content (:protocol input)}]
                                 (concat (:before input) (:after input))))
        n ((:measure ctx) messages)
        reserve (:reserve ctx)]
    (if (<= (+ n reserve) (:limit turn))
      (-> solver
          (assoc-in [:context :reviewer] (:reviewer turn))
          (assoc :invitation
                 {:reader reader :reviewer (:reviewer turn) :subject subject :version (:version current)
                  :messages messages
                  :context {:status :ready :author true :review :delegated :version (:version current)
                            :ids [] :available 0 :path :metadata :tokens n :reserve reserve :limit (:limit turn)}
                  :challenge {:envelope envelope :targets targets
                              :contract (feedback-contract ctx turn)}}))
      (assoc-in solver [:context :author-blocked] :overflow))))

(defn delegate!
  [ctx {:keys [reader subject version reviewer challenge messages context output]} id]
  (let [key [reader subject]
        ;; The reviewer owns its own grant. Keep the reader's frozen
        ;; projection for comparison and budget the reviewer separately.
        reserve (or output (:reserve ctx))
        context (when context
                  (check (and (pos-int? reserve) (<= reserve (:reserve ctx))
                              (<= (+ (:tokens context) reserve) (:limit context)))
                         "Review exceeds the granted context")
                  (assoc context :reserve reserve))
        current (policy ctx key)]
    (check (and ((:roles ctx) reviewer) (not= reader reviewer)
                (= version (:version current)) (nil? (:offer current)) (nil? (:reviewing current)))
           "Inactive review invitation")
    (swap! (:policies ctx) assoc key
           (-> current (assoc :reviewing id)
               (update :assessed (fnil into []) (:targets challenge))))
    {:context context :messages messages :challenge challenge}))

(defn retire! [ctx reader {:keys [subject id]}]
  (let [key [reader subject]]
    (when (= id (:reviewing (policy ctx key)))
      (swap! (:policies ctx) update key dissoc :reviewing))))

(defn- compare-previous! [ctx current envelope targets solver remaining]
  ;; The current packet was just rendered on this exact envelope. Only
  ;; the prior source needs another projection. Never credit a fallback.
  (let [a (:context solver)
        prior (render! ctx envelope (partial choose! ctx (:previous current)))
        b (:context prior)
        timing {:worker-ns (get b :worker-ns 0)}]
    (if-let [error (or (:error a) (:error b))]
      (assoc timing :status :invalid :error error)
      (let [decision ((get-in ctx [:select :recover])
                      {:incumbent a :candidate b :required targets
                       :remaining remaining :seen (:assessed current [])})]
        (assoc timing :status decision :incumbent a :candidate b :packets [solver prior])))))

(defn- experiment!
  [{:keys [select policies] :as ctx} key current envelope targets action solver remaining]
  (let [start (System/nanoTime)
        {:keys [previous version offer]} current
        parent? (= action :inspect)
        contestant (if parent? (assoc previous :seen (:assessed current [])) offer)
        frame (:frame envelope)
        trial ((:trial select) (assoc frame :required targets :seen (:seen contestant)))
        rows (:rows trial)
        result (cond
                 (not= :sample (:status trial)) trial
                 parent? (compare-previous! ctx current envelope targets @solver remaining)
                 :else (measure! ctx current envelope rows targets (:compare select)))
        status (:status result)
        after (case status
                (:retain :restore) (commit-source current (:source contestant) rows status)
                :validate (assoc current :last status :offer (assoc offer :seen (mapv :id rows)))
                (:keep :invalid) (cond-> (assoc (dissoc current :offer) :last status)
                                   parent? (update :assessed into targets))
                current)
        receipt (cond-> (assoc (dissoc result :packets) :phase action :targets targets
                               :version (:version after) :parent version
                               :cursor (count (:rows frame)) :elapsed-ns (- (System/nanoTime) start))
                  parent? (assoc :ancestor (:version previous)))]
    (swap! policies assoc key after)
    {:receipt receipt :policy after :packets (:packets result)}))

(defn- feedback!
  "Only the first measurement uses the pre-author cursor. The packet
   delivered to a solver always comes from the current reader's frame."
  [{:keys [select policies] :as ctx} key turn envelope targets]
  (let [frame (:frame envelope)
        contract (feedback-contract ctx turn)
        render (fn [policy] (render! ctx envelope (partial choose! ctx policy)))
        finish (fn [packet current status trials]
                 (update packet :context assoc :version (:version current)
                         :author (boolean (:challenge packet)) :review status :trials trials))]
    (loop [current (policy ctx key) trials []]
      (let [{:keys [offer previous assessed]} current
            {:keys [challenge seen]} offer
            training (get-in challenge [:envelope :frame])
            changed (remove (set (:withdrawn training)) (:withdrawn frame))
            intact (not-any? (set changed) (map :id (:rows training)))
            next-step ((:review select)
                       {:pending (boolean offer) :trained (boolean (seq seen)) :intact intact
                        :reviewing (boolean (:reviewing current))
                        :compatible (= contract (:contract challenge))})
            solver (delay (render current))
            action (if (= :observe next-step)
                     ((:monitor select)
                      {:frame (assoc frame :required targets :seen (or assessed []))
                       :packet (:context @solver) :previous (boolean previous)
                       :remaining (:remaining turn)})
                     next-step)
            revise (fn [state receipts]
                     (let [choice ((:revision select)
                                   {:separate (some? (:reviewer turn)) :remaining (:remaining turn)})]
                       (finish (case choice
                                 :invite (invite ctx key state turn envelope targets @solver)
                                 :limited @solver
                                 :revise (request-revision! ctx key state turn envelope targets @solver))
                               state choice receipts)))]
        (case action
          :revise (revise current trials)
          :expired
          (let [clean (assoc (dissoc current :offer) :last :expired)]
            (swap! policies assoc key clean)
            (finish @solver clean action trials))
          (:train :test :inspect)
          (let [old? (= :train action)
                frozen (if old? (:envelope challenge) envelope)
                required (if old? (:targets challenge) targets)
                {:keys [receipt policy packets]} (experiment! ctx key current frozen required action
                                                             solver (:remaining turn))
                history (conj trials receipt)
                status (:status receipt)]
            (cond
              (= :validate status) (recur policy history)
              (= :revise status)
              (revise policy history)
              (#{:retain :restore} status) (finish (second packets) policy status history)
              :else (finish (if old? @solver (or (first packets) @solver)) policy status history)))
          (finish @solver current action trials))))))

(defn- deliver!
  "Measure the Lain delivery projection on the same reader and immutable
   envelope. Never replace a measured packet with an unmeasured one."
  [ctx envelope targets {:keys [context] :as result}]
  (let [choice ((get-in ctx [:select :deliver])
                {:frame (:frame envelope) :required targets
                 :packet (select-keys context [:status :author :ids])})]
    (if (= :unchanged (:status choice))
      result
      (let [replacement (render! ctx envelope (constantly (assoc choice :path :ranked)))
            status (get-in replacement [:context :status])]
        (if (= :ready status)
          (merge (select-keys result [:invitation])
                 (update replacement :context merge
                         (select-keys context [:version :author :author-blocked :trials :review :reviewer])
                         {:rescue :selected}))
          (assoc-in result [:context :rescue] status))))))

(defn compose! [ctx reader {:keys [subject view feedback remaining output] :as turn}]
  (let [_ (when output
            (check (and (pos-int? output) (<= output (:reserve ctx))) "Invalid generation reserve"))
        ctx (cond-> ctx output (assoc :reserve output))
        key [reader subject]
        _ (when-let [peer (:reviewer turn)]
            (check (and (= "observed" feedback) (string? (:protocol turn)) ((:roles ctx) peer)
                        (not= reader peer)) "Invalid review peer"))
        current (policy ctx key)
        input (if view (author-input ctx current turn {}) turn)
        envelope (envelope! ctx reader input)]
    (if (contains? turn :feedback)
      (let [observed (= "observed" feedback)]
        (check (and (not view) (or observed (vector? feedback)) (nat-int? remaining)) "Invalid feedback turn")
        (let [targets (if observed ((get-in ctx [:select :observe]) (:frame envelope))
                                   (mapv identifier (distinct feedback)))
              result (feedback! ctx key turn envelope targets)]
          (if observed
            (assoc-in (if (seq targets) (deliver! ctx envelope targets result) result)
                      [:context :observed] targets)
            result)))
      (assoc-in (render! ctx envelope (partial choose! ctx current))
                [:context :version] (:version current)))))

(defn snapshot
  "Capture on the owner thread. The worker may measure projections in a
   private branch, but only the owner can publish a fresh result. Changes
   private to a peer do not invalidate this reader's work."
  [{:keys [journal withdrawn policies] :as ctx} reader {:keys [subject] :as turn}]
  (let [key [reader subject]
        rows @journal
        retired @withdrawn
        before (get @policies key)
        branch (assoc ctx :journal (atom rows) :withdrawn (atom retired)
                          :policies (atom (if before {key before} {})))
        visible? #(contains? (:readers %) reader)]
    (fn []
      (let [result (compose! branch reader turn)
            after (get @(:policies branch) key)]
        (fn []
          (if (or (not (identical? before (get @policies key)))
                  (some visible? (subvec @journal (count rows)))
                  (and (not= retired @withdrawn)
                       (some #(and (visible? %) (@withdrawn (:id %))
                                   (not (retired (:id %)))) rows)))
            {:context {:status :stale :version (:version (policy ctx key))}}
            (do (when (and after (not (identical? before after)))
                  (swap! policies assoc key after))
                result)))))))

(defn session!
  "The completion transport and its tokenizer share the chat settings.
   Each solve gets a private archive independent of the interpreter lease."
  [select roles {:keys [max-tokens enable-thinking reasoning-effort trace-root]} query]
  (let [path (io/file (or trace-root (System/getenv "LAIN_MODEL_TRACE_DIR")) (str "context-" (random-uuid)))
        template {:enable_thinking enable-thinking :reasoning_effort reasoning-effort}
        measure #(transport/token-count {:messages %} template)]
    (check (.mkdirs path) "Could not create private archive")
    (let [ctx (assoc (open! select roles max-tokens measure (.getAbsolutePath path)) :query query)]
      (observer/attach!
        {:remember (partial remember! ctx)
         :withdraw (partial retract! ctx)
         :offer (partial offer! ctx)
         :delegate (partial delegate! ctx)
         :retire (partial retire! ctx)
         :trial (partial trial! ctx)
         :snapshot (partial snapshot ctx)
         :publish (fn [_ _ commit] (commit))
         :compose (partial compose! ctx)}))))
