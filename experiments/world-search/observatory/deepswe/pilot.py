"""Freeze paired inputs offline. The library entry point accepts exactly one arm."""
from dataclasses import asdict, replace
import argparse
import json
from pathlib import Path
import time

from task_owner import assignment, read
from task_adapter import DEFAULT_ASSEMBLY, LEGACY_DIALOGUE, Native, portfolio
from check_grader import PLAN, ROOT, digest, pinned, require, write
from meter import MODEL, TEMPLATE, Limits
from pristine import Seed, admitted
from task_input import materialize
from tool_facts import profiles
from tool_sources import folder, inputs
from volumes import provision

LIMITS = Limits(calls=512, slots=4, context=131072, output=12288, tokens=512*131072)
LOG_BYTES = 1048576
HERE = Path(__file__).resolve().parent


def client(arm, scratch=None, *, assembly=None):
    require(arm in ("ddb", "autolith"), "Unknown client")
    return (portfolio(log_bytes=LOG_BYTES, scratch=scratch, assembly=assembly) if arm == "ddb"
            else Native(scratch=scratch))


def settings(ddb=None, *, assembly=None, output=LIMITS.output):
    if ddb is None:
        ddb = client("ddb", assembly=assembly)
    result = dict(model=MODEL, temperature=1.0, template=dict(TEMPLATE),
                limits=asdict(replace(LIMITS, output=output)),
                checkpoint=7200, grader=1800, log_bytes=LOG_BYTES,
                policy={key: digest(getattr(ddb, key).encode()) for key in ("initial", "library", "author")},
                runner=digest((HERE.parent/"portfolio_runner.lain").read_bytes()))
    if hasattr(ddb,"assembly"):
        result["assembly"] = ddb.assembly
        result["topology"] = digest(json.dumps(ddb.assembly["program"],separators=(",",":")).encode())
    else:
        result["topology"] = digest((HERE/"combined.lain").read_bytes())
    return result


def frozen_profile(frozen):
    """Resolve a named installed portfolio and its shared generation budget."""
    spec = frozen["settings"]
    name = spec.get("assembly", {}).get("name")
    require(isinstance(name, str) and name, "Expected a named Lain portfolio")
    options = dict(assembly=name, output=spec["limits"]["output"])
    require(spec == settings(**options), "Changed frozen policy or budget")
    return options


def catalog(root, *, assembly=None, output=LIMITS.output):
    """No client process, model request, disk mount or grading call."""
    kit = root/"toolchains"
    facts = profiles(kit)
    choices = read(kit/"choices.json")
    disks = {}
    for i, _, layer in inputs(root):
        disk = admitted(choices[i-1], layer["image"], Seed.load(folder(kit, i)))
        require(disk is not None, "Missing prepared disk")
        disks[layer["image"]] = disk
    policy = read(root/"storage/policy.json")
    plan = json.loads(pinned(ROOT/"pairs.json", PLAN))
    pairs = []
    for number, item in enumerate(plan["pairs"], 1):
        layer, brief = facts[item["task"]]
        disk = disks[layer["image"]]
        task = materialize(root, root/"adapter/prompts", number, tools=brief, layer=layer)
        require(task.name == item["task"] and task.seconds == 10800, "Changed task")
        pairs.append(dict(task=task.identity(), order=item["order"], solver=disk.image, disk=disk.digest))
    return dict(revision=plan["revision"], settings=settings(assembly=assembly, output=output),
                storage=policy, pairs=pairs), facts, disks


def one(path, root, frozen, number, arm, store, upstream, *, assembly=None, output=LIMITS.output):
    """Perform one explicitly selected assignment. Never select, retry or advance a pair."""
    require(type(number) is int and 1 <= number <= 10 and arm in ("ddb", "autolith"),
            "Invalid assignment")
    path.mkdir(mode=0o700)
    started = time.monotonic()
    record = dict(pair=number, client=arm, start=started, status="interrupted")

    def event(action, **fields):
        with (path/"disks.jsonl").open("a") as out:
            print(json.dumps(dict(action=action, seconds=time.monotonic()-started, **fields)), file=out)

    try:
        limits = replace(LIMITS, output=output)
        current, facts, disks = catalog(root, assembly=assembly, output=output)
        require(frozen == current and store.slots == limits.slots and
                current["settings"]["limits"] == asdict(limits), "Changed pilot inputs")
        pair = current["pairs"][number-1]
        layer, brief = facts[pair["task"]["task"]]
        seed = disks[pair["solver"]]
        policy = current["storage"]
        layout = "branch" if arm == "ddb" else "native"
        roles = policy["plan"]["roles"] if layout == "branch" else []
        record["admission"] = time.monotonic()-started
        event("opening", image=seed.image, digest=seed.digest)
        with provision(path, root/"volume/tools", policy[layout], roles, event, seed=seed) as scratch:
            agent = client(arm, scratch, assembly=assembly)
            require(settings(agent if arm == "ddb" else None, assembly=assembly, output=output) == current["settings"],
                    "Policy changed during provisioning")
            record["setup"] = time.monotonic()-started
            event("ready")
            result = assignment(path/"attempt", root, root/"adapter/prompts", number, agent,
                                store, limits, upstream, layer=layer, tools=brief, started=started)
            require(result["task"] == pair["task"] and result["status"] == "graded"
                    and result["start"] == started, "Mismatched attempt")
            event("retired")
        event("closed")
        record.update(status="graded", reward=result["reward"], submitted=result["submitted"],
                      through_grade=result["wall"])
    except BaseException as exc:
        record["reason"] = type(exc).__name__
        inner = path/"attempt/terminal.json"
        if inner.is_file():
            status = read(inner)["status"]
            if status in ("timeout", "unverified"):
                record["status"] = status
        raise
    finally:
        record["wall"] = time.monotonic()-started
        write(path/"terminal.json", record)
    return record


def selection(parser):
    parser.add_argument("--output", type=int, default=LIMITS.output,
                        help="Shared per-call completion allowance for both clients, including reasoning")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--assembly", help=f"Installed portfolio name (default {DEFAULT_ASSEMBLY})")
    options.add_argument("--legacy-dialogue", dest="assembly", action="store_const", const=LEGACY_DIALOGUE,
                         help="Use the original unnamed dialogue contract")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Print the offline pilot configuration only.")
    parser.add_argument("root", type=Path)
    selection(parser)
    args = parser.parse_args()
    print(json.dumps(catalog(args.root.resolve(), assembly=args.assembly, output=args.output)[0],
                     indent=2, sort_keys=True))
