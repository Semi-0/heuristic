#!/usr/bin/env bash
# Keep the original benchmark launcher and measured source pin intact.
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd)
cd "${LAIN_RUNTIME:-"$here/../../../lain-embedded-cells"}"
init=()
if [[ ${WORLD_OFFLINE:-0} == 1 ]]; then
  init=(-e "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)")
fi
case "${1:-costs}" in
  stacks|costs|control) entry=benchmarks.profile.${1:-costs} ;;
  *) echo "Usage: $0 [stacks|costs|control]" >&2; exit 2 ;;
esac
exec clojure -J-Xmx896m -J-XX:ActiveProcessorCount=2 \
  -Sdeps "{:aliases {:world {:extra-paths [\"$here/reference\" \"$here\"]}}}" -M:world \
  "${init[@]}" -m "$entry"
