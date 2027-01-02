(import 'trial.Feed)
(with-open [record (Feed/next)]
  (println (.line record)))
