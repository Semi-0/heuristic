"""Bind a frozen GX10 task without exposing any verifier inputs to a solver."""
from dataclasses import dataclass
from hashlib import sha1
import json
from pathlib import Path
import tomllib

from check_grader import BUILDS, PLAN, ROOT, REVISION, digest, pinned, require
from preflight import assignment
from probe import IMAGE, inspect, verify_image
from tool_facts import ToolFacts

TREE = "9b0d4beb61ab1c65bbb21334e6910a20aa689ba0ea10e7c1986a77366d250359"
CONTRACT = ("Work offline in /app. Commit your changes to Git. Only the binary diff from "
            "the initial commit to HEAD is submitted. Run relevant local checks before "
            "finishing. A separate verifier grades the submitted patch after the session.")


@dataclass(frozen=True)
class Task:
    number: int
    name: str
    image: str
    base: str
    instruction: str
    collect: str
    seconds: int
    collect_seconds: int

    @property
    def goal(self):
        return CONTRACT+"\n\n"+self.instruction

    def identity(self):
        return dict(pair=self.number,task=self.name,image=self.image,base=self.base,
                    goal_sha256=digest(self.goal.encode()),seconds=self.seconds,
                    collect_sha256=digest(self.collect.encode()),collect_seconds=self.collect_seconds)


def materialize(root, prompts, number, *, tools=None, layer=None):
    """The cache and agent text are separate. Do not mount either directory."""
    require(type(number) is int and 1<=number<=10,"Unknown pair")
    root, prompts = Path(root), Path(prompts)
    plan = json.loads(pinned(ROOT/"pairs.json",PLAN))
    builds = json.loads(pinned(root/"builds/inventory.json",BUILDS))
    index = json.loads(pinned(root/"tree.json",TREE))
    require(plan["revision"]==builds["revision"]==index["sha"]==REVISION and not index["truncated"]
            and builds["platform"]=="linux/arm64" and builds["parent"]==IMAGE, "Wrong release")
    pair = plan["pairs"][number-1]
    name = pair["task"]
    config = pinned(root/(name+".toml"),pair["config_sha256"])
    require(assignment(number-1,name,config,pair["manifest"])==pair, "Pair information changed")
    settings = tomllib.loads(config.decode())
    image, = [b for b in builds["images"] if name in b["tasks"]]
    require(image["base"]==pair["base"] and image["official_manifest"]==pair["manifest"],
            "Image mapping changed")
    hook, = settings["verifier"]["collect"]
    require(hook["timeout_sec"]==300 and settings["environment"]["storage_mb"]==20480,
            "Unsupported task limits")
    entry, = [r for r in index["tree"] if r["path"]==f"tasks/{name}/instruction.md"]
    text = (prompts/name/"instruction.md").read_bytes()
    require(entry["type"]=="blob" and len(text)==entry["size"] and
            sha1(f"blob {len(text)}\0".encode()+text).hexdigest()==entry["sha"],
            "Unexpected task instruction")
    task = Task(number,name,image["iid"],pair["base"],text.decode(),hook["command"],
                int(settings["agent"]["timeout_sec"]),int(hook["timeout_sec"]))
    if tools is None:
        return task
    require(type(tools) is ToolFacts, "Expected a checked tool profile")
    return tools.attach(task,layer)


def inventory(root, prompts, *, local_images=False):
    """Read-only readiness inventory. No containers, grader input, or inference."""
    tasks = [materialize(root,prompts,n) for n in range(1,11)]
    if local_images:
        parent = inspect(IMAGE)
        for iid in sorted({task.image for task in tasks}):
            verify_image(iid,parent,inspect(iid))
    return dict(revision=REVISION,platform="linux/arm64",inspected=local_images,
                tasks=[task.identity() for task in tasks])


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path)
    parser.add_argument("prompts",type=Path)
    parser.add_argument("--inspect-local-images",action="store_true")
    args = parser.parse_args()
    print(json.dumps(inventory(args.cache,args.prompts,local_images=args.inspect_local_images),indent=2))
