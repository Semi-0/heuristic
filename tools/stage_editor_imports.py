"""Stage the pinned Heuristic entry point inside one GX10 editor compiler root."""

import argparse
import os
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile


LAIN_FILES = ("lib/compiler.lain", "lib/model-io.lain", "model-refined.lain")
NATIVE_FILES = ("blazux.clj", "model_io.clj", "primitive_slot.clj")


def stage(project, revision, backend):
    backend = backend.resolve(strict=True)
    if not (backend / "propagators/compiler_2/runtime/lain/combinator.lain").is_file():
        raise ValueError(f"Missing Lain runtime library under {backend}")

    def source(path):
        return subprocess.check_output(["git", "-C", project, "show", f"{revision}:{path}"])

    files = {}
    native_files = list(NATIVE_FILES)
    for name in ("completion.clj", "model_worker.clj"):
        if subprocess.run(["git", "-C", project, "cat-file", "-e",
                           f"{revision}:src/lain_harness/{name}"], stderr=subprocess.DEVNULL).returncode == 0:
            native_files.append(name)
    for name in native_files:
        path = f"src/lain_harness/{name}"
        content = source(path)
        files[path] = content
        # The compiler snapshots src/... while Clojure resolves ns names on ".".
        files[f"lain_harness/{name}"] = content
    for path in (*LAIN_FILES, "soul-refined.lain"):
        files[path] = source(path)

    pending = {}
    for path, content in files.items():
        target = backend / path
        if target.resolve() != target:
            raise ValueError(f"Unexpected symlink in compiler import path: {target}")
        if target.exists():
            if target.read_bytes() != content:
                raise ValueError(f"Conflicting editor import at {target}")
        else:
            pending[target] = content
    # Make complete files visible atomically, publishing soul-refined.lain last.
    for target, content in pending.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            scratch = Path(temp.name)
            try:
                temp.write(content)
                temp.flush()
                os.chmod(scratch, 0o644)
                try:
                    os.link(scratch, target)
                except FileExistsError:
                    if target.read_bytes() != content:
                        raise
            finally:
                scratch.unlink(missing_ok=True)
    print(f"Verified {len(files)} import paths in {backend}; staged {len(pending)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("revision")
    parser.add_argument("backend", type=Path)
    args = parser.parse_args()
    stage(args.project, args.revision, args.backend)
