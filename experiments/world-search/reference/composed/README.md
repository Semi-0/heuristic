# December 23 composable search overlay

The [December 23 report](../../../../docs/2026-12-23-composable-search.md) and [practicality measurements](../../docs/benchmarks.md) predate the observatory. The [manifest](manifest.sha256) identifies the 37 source files used for the composed solver. Most files are shared with the current tree. The original World test is shared with the [earlier DDB overlay](../README.md). This directory holds the remaining historical versions.

Run in the experiment root to reproduce both historical digests on a disposable copy.

```bash
historical=$(mktemp -d)
mkdir -p "$historical/reference"
cp -r reference/{manifest.sha256,benchmarks,search,world} "$historical/reference/"
while read -r hash file; do
  for source in "reference/composed/$file" "$file" "reference/$file"; do
    if [[ -f "$source" && $(sha256sum "$source" | cut -d' ' -f1) == "$hash" ]]; then
      mkdir -p "$historical/$(dirname "$file")"
      cp "$source" "$historical/$file"
      break
    fi
  done
done < reference/composed/manifest.sha256
(cd "$historical" && sha256sum --check -) < reference/composed/manifest.sha256
(
  cd "$historical"
  LC_ALL=C bash -c 'sha256sum run.sh world/*.clj world/*.lain search/*.clj search/*.lain benchmarks/{cases,measure,practical}.clj reference/manifest.sha256 | sha256sum'
  LC_ALL=C bash -c 'sha256sum run.sh {benchmarks,examples,search,tests,world}/*clj {examples,search,world}/*.lain | sha256sum'
)
```

These reproduce `e63944d1cdbc6491cf897e957f6d968ddc8572ee45d96d8baae9e3b4bac0d484` and `136e78c74ef229c1942212ca88726f2e2d83603d735e2af18680196387f24d71`. To use the historical launcher, set `LAIN_RUNTIME` to the absolute pinned compiler checkout.
