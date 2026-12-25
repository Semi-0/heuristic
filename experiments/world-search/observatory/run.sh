#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")/.." && pwd)
cd "${LAIN_RUNTIME:-"$here/../../../lain-embedded-cells"}"
export OBS_ROOT="$here"
entry=(-m observatory.main "$@")
if [[ ${1:-} == repl ]]; then
  entry=(-r)
fi
exec clojure -J-Xmx896m -J-XX:ActiveProcessorCount=2 \
  -Sdeps "{:aliases {:observatory {:extra-paths [\"$here\" \"$here/../../src\"]}}}" -M:observatory \
  -e "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)" \
  "${entry[@]}"
