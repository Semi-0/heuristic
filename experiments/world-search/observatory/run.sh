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
if [[ ${1:-} == test-allocation || ${1:-} == test-allocated-team || ${1:-} == test-loss || ${1:-} == test-recovery || ${1:-} == test-outcomes || ${1:-} == test-pending || ${1:-} == test-coverage ]]; then
  export LAIN_MODEL_TRACE_DIR="${LAIN_MODEL_TRACE_DIR:-${OBS_ALLOCATION_DIR:-$HOME/reports/lain-allocation}/fixture-traces}"
fi
exec clojure -J-Xmx896m -J-XX:ActiveProcessorCount=2 \
  -Sdeps "{:aliases {:observatory {:extra-paths [\"$here\" \"$here/../../src\"]}}}" -M:observatory \
  -e "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)" \
  "${entry[@]}"
