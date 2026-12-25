# Historical source overlay

The [December 23 baseline](../../../docs/2026-12-23-world-search.md) measured the original [Lain policy](search/ddb.lain) and [iteration adapter](search/adapter.clj). The [manifest](manifest.sha256) lists every file in that measurement. This directory holds the old copies of changed paths. Unchanged paths such as the [fixtures](../benchmarks/cases.clj), [World networks](../world/world.lain) and [tests](../tests/search_test.clj) are shared with the parent directory.

Run `./run.sh compare 3` **from the parent directory**. The first JVM places this overlay first on the classpath. The second uses only the current implementation. The [profiling launcher](../benchmarks/profile/run.sh) selects the original overlay because its probes expect the original tail steps. The [archived launcher](run.sh) is retained byte for byte for source verification.

Verify or reproduce the old suite from the parent directory with these commands.

```bash
original=$(mktemp -d)
while read -r hash file; do
  source="$file"
  if [[ -f reference/$file ]]; then source="reference/$file"; fi
  mkdir -p "$original/$(dirname "$file")"
  cp "$source" "$original/$file"
done < reference/manifest.sha256
(cd "$original" && sha256sum --check -) < reference/manifest.sha256
sha256sum reference/manifest.sha256
LAIN_RUNTIME="${LAIN_RUNTIME:-$PWD/../../../lain-embedded-cells}" "$original/run.sh" test
```

The manifest digest is `9e0d2bf992b41aa585fba00761943e99191c1ecd269ab0189f27e85232a61149`. The [original results](../benchmarks/results.edn), [profiling results](../benchmarks/profile/results.edn) and [profiling report](../../../docs/2026-12-23-world-search-profile.md) remain historical evidence. The cancelled opaque collection variant is excluded.
