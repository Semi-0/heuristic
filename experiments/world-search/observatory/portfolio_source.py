"""Bind installed Lain resources to a private interpreter, independently of any task.

The launcher chooses a local package. An agent's source can only be evaluated
by the isolated policy port. No request or model action selects trusted files.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parent
MODULES = "OBS_PORTFOLIO_MODULES"


def installed(name, root=ROOT):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", name):
        raise ValueError("Invalid portfolio name")

    def read(path, ext):
        if not isinstance(path, str) or not re.fullmatch(
                r"(?:[a-z][a-z0-9_-]*/)*[a-z][a-z0-9_-]*\."+ext, path):
            raise ValueError("Invalid portfolio resource")
        file = root/path
        if file.resolve() != file or not file.is_file():
            raise ValueError("Expected installed portfolio resource")
        return file.read_bytes()

    def files(paths):
        if (not isinstance(paths, list) or not 1 <= len(paths) <= 16
                or not all(isinstance(p, str) for p in paths) or len(set(paths)) != len(paths)):
            raise ValueError("Expected distinct installed modules")
        return [(p, read(p, "lain")) for p in paths]

    raw = read("portfolios/"+name+".toml", "toml")
    spec = tomllib.loads(raw.decode())
    if set(spec) != {"program", "library", "initial", "author"}:
        raise ValueError("Incomplete portfolio")
    program = [["observatory/"+p, sha256(body).hexdigest()] for p,body in files(spec["program"])]
    return dict(assembly=dict(name=name, manifest=sha256(raw).hexdigest(), program=program),
                initial=read(spec["initial"], "lain").decode(),
                author=read(spec["author"], "txt").decode(),
                library="\n".join(body.decode() for _,body in files(spec["library"])))


def bind(environment, assembly=None):
    """Use process-local settings only. Never inherit another session's selection."""
    env = dict(environment)
    env.pop(MODULES, None)
    if assembly is not None:
        env[MODULES] = json.dumps(assembly["program"], separators=(",",":"))
    return env
