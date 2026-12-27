#!/usr/bin/env bash
# Focused controls with the optional Heuristic archive dependency.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")/.." && pwd)
cd "${LAIN_RUNTIME:-"$here/../../../lain-embedded-cells"}"
export OBS_ROOT="$here"
exec nice -n 19 clojure -J-Xmx1100m -J-XX:ActiveProcessorCount=2 \
  -Sdeps "{:deps {com.datomic/local {:mvn/version \"1.0.301\"}} :aliases {:observatory {:extra-paths [\"$here\" \"$here/../../src\"]}}}" -M:observatory \
  -e "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)" \
  -e "(require 'tests.context-test)
      (let [{:keys [fail error]} (clojure.test/run-tests 'tests.context-test)]
        (shutdown-agents)
        (when (pos? (+ fail error)) (System/exit 1)))"
