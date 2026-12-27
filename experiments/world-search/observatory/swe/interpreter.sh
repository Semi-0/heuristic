#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")/../.." && pwd)
cd "${LAIN_RUNTIME:-"$here/../../../lain-embedded-cells"}"
export OBS_ROOT="$here"
archive=""
if [[ ${OBS_COUNTED_TURNS:-0} == 1 ]]; then
  archive='com.datomic/local {:mvn/version "1.0.301"}'
fi
exec clojure -J-Xmx896m -J-XX:ActiveProcessorCount=2 -J-XX:-UsePerfData \
  -Sdeps "{:aliases {:observatory {:extra-paths [\"$here\" \"$here/../../src\"]
                                  :extra-deps {org.clojure/data.json {:mvn/version \"2.5.2\"} $archive}}}}" -M:observatory \
  -e "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)" \
  -e '(when-let [dir (System/getenv "OBS_COMPILER_DIR")]
        (binding [*compile-path* dir] (compile (symbol "propagators.compiler-2.session")))
        (System/setProperty "observatory.compiler" dir)
        nil)' \
  "$@"
