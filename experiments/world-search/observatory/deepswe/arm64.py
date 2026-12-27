"""Stage native Dockerfiles in an empty directory. Does not build or run them."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from preflight import ROOT, REVISION, check

IMAGE = "public.ecr.aws/x8v8d7g8/mars-base@sha256:8d4d973c993776850e6249f909431040f0f0e694162768b1ed1409ba64162cb2"
ORIGINAL = "FROM public.ecr.aws/x8v8d7g8/mars-base:latest"
RECIPES = {
    "anko-default-function-arguments": "2aefca1d5b234426d2aac51c599ba10a897f20ace48edb218966362b3252f0ef",
    "csstree-shorthand-expansion-compression": "1855a58bfa42e80d0f8af5ead2f6a66662c618cbd8602121935408b18570bf86",
    "gql-incremental-graphql-delivery": "73e0084d9c40761bae4b983b1628f528343392286a11429dc4cdc44cd64ab989",
    "httpx-deterministic-cookie-store": "aa71466fa6f71fab7fc6df1278377549c57a1d6b74bfd270a70005ce0fede297",
    "httpx-streaming-json-iteration": "aa71466fa6f71fab7fc6df1278377549c57a1d6b74bfd270a70005ce0fede297",
    "obsidian-linter-scoped-ignore-markers": "68e8ade02fbb14a6f0d0ca526c729001eb115acbd94568c51347a38569c2d2b7",
    "optique-conditional-option-dependencies": "b74ffdbe6530014a9b801649b2146a771ae35e165ab12ef5b61e4496e9b9de86",
    "scc-bounded-memory-spilling": "5003fa7a006fb18f4f563edc6f0ca514a0b141497cb2c1c0ae750a2f199c32ef",
    "wasmi-trap-coredumps": "e8669e408ec0fb444e9268f04257c2303d9e04ce53e1285d6446590fe0595cbd",
    "ytt-jsonpath-query-api": "bf24c3bae738eeabe9619d3338a3dff3075cad1b12819a59ba963c0e1d7c3549"
}


def native(pair, source):
    task = pair["task"]
    if sha256(source).hexdigest() != RECIPES[task]:
        raise ValueError(f"Unrecognised recipe: {task}")
    text = source.decode()
    if not text.startswith(ORIGINAL + "\n") or f"ARG BASE_SHA={pair['base']}\n" not in text:
        raise ValueError(f"Unexpected base: {task}")
    text = text.replace(ORIGINAL, "FROM " + IMAGE, 1)
    if task == "wasmi-trap-coredumps":
        archive = "https://get.nexte.st/${NEXTEST_VERSION}/linux"
        if text.count(archive) != 1 or "ARG NEXTEST_VERSION=0.9.97\n" not in text:
            raise ValueError("Check the nextest pin")
        text = text.replace(archive, archive+"-arm")
    return text.encode()


def stage(paths, read, out):
    check(paths, read)
    pairs = json.loads((ROOT/"pairs.json").read_text())["pairs"]
    recipes = {p["task"]: native(p, read(f"tasks/{p['task']}/environment/Dockerfile"))
               for p in pairs}
    out.mkdir(mode=0o700)
    for name, recipe in recipes.items():
        (out/name).mkdir()
        (out/name/"Dockerfile").write_bytes(recipe)
    record = dict(revision=REVISION, platform="linux/arm64", image=IMAGE,
                  files={k:sha256(v).hexdigest() for k,v in recipes.items()})
    (out/"recipes.json").write_text(json.dumps(record,indent=2)+"\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    def git(*args):
        return subprocess.check_output(["git", "-C", args.checkout, *args])
    stage(git("ls-tree", "-r", "--name-only", REVISION, "tasks").decode().splitlines(),
          lambda path: git("cat-file", "blob", f"{REVISION}:{path}"), args.output)
