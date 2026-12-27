"""Build the guarded portfolio offline in a fresh sibling of the frozen workspace.

Use the same installed loader and same three-file child compiler. Split only
known, pinned Lain modules at their existing top-level boundaries. No received
plan is read or rewritten by this builder.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib

OBS = Path(__file__).resolve().parents[1]
ROOT = OBS.parents[2]


def compact(source):
    # Only for the installed modules below, which have single-line strings.
    lines = []
    for line in source.splitlines():
        if line.strip() and not line.lstrip().startswith(";;"):
            if line.count('"') % 2:
                raise ValueError("Check library for a multiline string before packing")
            lines.append(line.strip())
    return "\n".join(lines)+"\n"


def split(source, prefix):
    start, boundary, end = source.partition(prefix)
    if not boundary or prefix in end:
        raise ValueError(f"Expected exactly one module boundary {prefix!r}")
    return start, boundary+end


def install(obs):
    base = (obs/"portfolios/milestones.toml").read_text()
    spec = tomllib.loads(base)
    pieces = []
    for name in spec["library"]:
        content = (obs/name).read_text()
        if name == "incremental.lain":
            content, _ = split(content, "(define accepted ")
        pieces.append(content)
    menu, opening = split((obs/spec["initial"]).read_text(), "(define supervise:create")
    pieces.extend([menu, (obs/"guard.lain").read_text()])
    library = compact("\n".join(pieces))
    size = len(library.encode("utf-16-le")) // 2
    if size > 32768:
        raise ValueError(f"Library requires {size} UTF-16 units")
    files = {"guard_library.lain":library, "deepswe/guard_open.lain":opening,
             "portfolios/guarded.toml":'ports = ["registers", "audience", "deliveries"]\n'
              'program = ["deepswe/open.lain"]\nlibrary = ["guard_library.lain"]\n'
              'initial = "deepswe/guard_open.lain"\nauthor = "guarded.txt"\n'}
    for name, body in files.items():
        with (obs/name).open("x") as f:
            f.write(body)
    print("Installed guarded portfolio", size, "UTF-16 units at", obs)


def stage(destination):
    root = destination.absolute()
    if root.parent.resolve()!=ROOT.parent or root.exists():
        raise ValueError("Supply a new sibling of the workspace")
    root.mkdir(mode=0o700)
    for name in ("src", "experiments/world-search"):
        shutil.copytree(ROOT/name, root/name, ignore=shutil.ignore_patterns("__pycache__"))
    for patch in ("portfolio-session.patch", "guard-registers.patch", "guard-cache.patch"):
        apply = ["git", "-C", str(root), "apply", "--whitespace=error"]
        path = str(OBS/"deepswe"/patch)
        subprocess.run([*apply, "--check", path], check=True)
        subprocess.run([*apply, path], check=True)
    install(root/OBS.relative_to(ROOT))


if __name__=="__main__":
    stage(Path(sys.argv[1]))
