#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
export LAIN_HARNESS_ROOT="$root"
export LAIN_OFFLINE_UUID="${LAIN_OFFLINE_UUID:-1}"
cd "${LAIN_RUNTIME_ROOT:-$root/../lain-harness-runtime}"
exec clojure -J-Xmx1500m -J-XX:ActiveProcessorCount=2 \
  -Sdeps "{ :deps {com.datomic/local {:mvn/version \"1.0.301\"}} :aliases {:self-compaction {:extra-paths [\"$root/src\"]}}}" \
  -M:self-compaction "$root/experiments/self-compaction/probe.clj" "$@"
