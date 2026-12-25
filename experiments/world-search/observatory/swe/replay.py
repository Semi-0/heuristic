"""Check historical patches in throwaway Git indexes. No grading or agent calls."""
import json
import os
import subprocess as sp
import sys
import tempfile
from pathlib import Path
from score import ARCHIVE, historical, load, manifest, pinned, require


def verify(iid):
    task = next(t for t in manifest()["tasks"][:3] if t["instance_id"] == iid)
    repo = ARCHIVE / "agent-sources" / iid
    row = next(r for r in load(pinned("scorecard.json"))["runs"]
               if r["instance"] == iid and r["arm"] == "heuristic")
    receipt = historical(row)
    require(type(receipt["resolved"]) is bool, "No grade")
    patch = ARCHIVE / "runs" / (iid + "-heuristic") / "submission.patch"
    with tempfile.TemporaryDirectory() as tmp:
        objects = Path(tmp) / "objects"
        objects.mkdir()
        env = dict(os.environ, GIT_INDEX_FILE=tmp + "/index", GIT_OBJECT_DIRECTORY=str(objects),
                   GIT_ALTERNATE_OBJECT_DIRECTORIES=str(repo / ".git/objects"))
        def git(*args):
            return sp.check_output(["git", "-C", repo, *args], env=env, timeout=30, text=True).strip()
        require(git("rev-parse", "HEAD") == task["base_commit"], "Wrong source")
        git("read-tree", task["base_commit"])
        git("apply", "--cached", "--whitespace=nowarn", patch)
        return receipt["resolved"]


if __name__ == "__main__":
    print(json.dumps(verify(sys.argv[1])))
