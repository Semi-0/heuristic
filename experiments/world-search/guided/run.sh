#!/usr/bin/env bash
# Add the Heuristic transport only to this opt-in experiment.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
cd "${LAIN_RUNTIME:-"$here/../../../lain-embedded-cells"}"
init=()
if [[ ${WORLD_OFFLINE:-0} == 1 ]]; then
  init=(-e "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)")
fi
case "${1:-demo}" in
  test) entry=guided.guide-test ;;
  demo|live) entry=guided.guide ;;
  *) echo "Usage: $0 [test|demo|live]" >&2; exit 2 ;;
esac
exec clojure -J-Xmx896m -J-XX:ActiveProcessorCount=2 \
  -Sdeps "{:aliases {:guided {:extra-paths [\"$here\" \"$here/../../src\"]}}}" -M:guided \
  "${init[@]}" -m "$entry" "$@"
