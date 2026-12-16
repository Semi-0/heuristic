"""Freeze source and line numbers before the planner chooses what to read."""
import hashlib
import json
import sys
from pathlib import Path

projects = Path("/home/lain/projects")
roots = {
    "kernel": projects / "datalog-research",
    "heuristic": projects / "lain-workspace",
    "geometry": projects / "lain-geometry-canvas",
}
patterns = {
    "kernel": ["propagators/**/*.clj", "propagators/compiler_2/runtime/lain/**/*.lain",
               "examples/lain/**/*.lain"],
    "heuristic": ["*.lain", "lib/*.lain", "experiments/**/*.lain", "examples/**/*.lain",
                  "environments/**/*.lain", "src/lain_harness/*.clj"],
    "geometry": ["resources/**/*.lain", "src/**/*.clj", "test/**/*.clj"],
}
files = {}
for name, root in roots.items():
    for pattern in patterns[name]:
        for path in sorted(root.glob(pattern)):
            if path.is_file() and not path.is_symlink() and "guide-audit" not in path.parts:
                files[f"{name}/{path.relative_to(root)}"] = path.read_text()
files["guide"] = (roots["kernel"] / "propagators/doc/how-to-think-in-lain.md").read_text()
out = Path(sys.argv[1])
(out / "corpus.json").write_text(json.dumps(files))
(out / "manifest.json").write_text(json.dumps({
    name: hashlib.sha256(text.encode()).hexdigest() for name, text in files.items()
}, indent=2))
