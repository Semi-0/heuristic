#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
runtime=${LAIN_RUNTIME:-"$here/../../../lain-embedded-cells"}
cd "$runtime"
case "${1:-test}" in
  test) entry=tests.run ;;
  bench) entry=benchmarks.compare ;;
  compare) entry=benchmarks.practical ;;
  example) entry=examples.run ;;
  *) echo "Usage: $0 [test|bench [trials]|compare [trials]|example [name]]" >&2; exit 2 ;;
esac
if (( $# )); then shift; fi
options=()
if [[ ${WORLD_OFFLINE:-0} == 1 ]]; then
  # The sandbox denies NetworkInterface enumeration. Only the unused clj-uuid
  # v1 defonce needs it. Keep compiler-2's v7 implementation unchanged.
  options=(-e "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)")
fi
if [[ $entry == benchmarks.practical ]]; then
  clojure -J-Xmx896m -J-XX:ActiveProcessorCount=2 \
    -Sdeps "{:aliases {:world {:extra-paths [\"$here/reference\" \"$here\"]}}}" -M:world \
    "${options[@]}" -m "$entry" original "$@"
  set -- composed "$@"
fi
exec clojure -J-Xmx896m -J-XX:ActiveProcessorCount=2 \
  -Sdeps "{:aliases {:world {:extra-paths [\"$here\"]}}}" -M:world \
  "${options[@]}" -m "$entry" "$@"
