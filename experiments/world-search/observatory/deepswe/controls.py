"""Run offline patch-transfer controls, one fresh task per invocation."""
import argparse
import asyncio
import json
from pathlib import Path
import tempfile
import time

from harbor.trial.trial import Trial
from harbor.models.trial.config import TrialConfig
from fixture import write_task, BASE
from handoff import reconcile


async def exercise(root, task, case, agent="fixture:Control", mounts=None):
    config = TrialConfig(task=dict(path=task), trials_dir=root, trial_name=root.name+"-"+case,
                         environment=dict(type="docker", mounts=mounts),
                         agent=dict(import_path=agent, kwargs=dict(case=case)))
    start = time.monotonic()
    trial = await Trial.create(config)
    result = await trial.run()
    if result.exception_info or not result.verifier_result:
        raise RuntimeError(f"Harbor control failed. See {trial.paths.trial_dir}")
    return audit(trial.paths.trial_dir, time.monotonic()-start)


def audit(folder: Path, wall=None):
    result = json.loads((folder/"result.json").read_text())
    if result.get("exception_info") or result.get("verifier_environment_mode") != "separate":
        raise RuntimeError(f"Expected clean, separate verification in {folder}")
    details = result["agent_result"]["metadata"]
    case = details["case"]
    verifier = folder/"verifier"
    ledger = details["receipt"]
    verified = (verifier/"received.sha256").read_text().split()[0]
    manifest = json.loads((folder/"artifacts/manifest.json").read_text())
    if not any(row["source"] == "/logs/artifacts" and row["status"] == "ok"
               and row["destination"] == "artifacts/logs/artifacts" for row in manifest):
        raise ValueError("Artifact directory did not transfer")
    patch = folder/"artifacts/logs/artifacts/model.patch"
    digest = reconcile(ledger, patch, verified)
    passed = case not in ("dirty", "bad")
    tests = json.loads((verifier/"ctrf.json").read_text())["results"]["tests"]
    if (case not in ("good", "bad", "dirty", "autolith", "ddb", "race")
            or ledger["base"] != BASE
            or result["verifier_result"]["rewards"] != {"reward": int(passed)}
            or json.loads((verifier/"reward.json").read_text()) != {"reward": int(passed)}
            or len(tests) != 1 or tests[0]["status"] != ("passed" if passed else "failed")
            or tests[0]["name"] != "committed bytes"
            or (verifier/"container").read_text().strip() == details["container"]
            or ledger["dirty"] != (case != "race") or (ledger["head"] == BASE) != (case == "dirty")
            or (patch.stat().st_size == 0) != (case == "dirty")
            or (passed and b"GIT binary patch" not in patch.read_bytes())):
        raise ValueError("Unexpected patch, environment or grade")
    report = dict(details, digest=digest, bytes=patch.stat().st_size, passed=passed, wall=wall)
    if wall is not None:
        (folder.parent/(case+".json")).write_text(json.dumps(report,indent=2)+"\n")
        print(case, digest, report["bytes"], passed, round(wall, 3), flush=True)
    return report


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--case", choices=["patches", "autolith", "ddb"], default="patches")
    args = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="patch-",dir=args.out.resolve(strict=True)))
    print(root, flush=True)
    task = root/"sample"
    write_task(task)
    if args.case == "autolith":
        from acp_control import channel
        with channel(root) as mounts:
            await exercise(root, task, "autolith", "acp_control:Autolith", mounts)
    elif args.case == "ddb":
        await exercise(root, task, "ddb", "ddb_control:DDB")
    else:
        for case in ("good", "bad", "dirty"):
            await exercise(root, task, case)


if __name__ == "__main__":
    asyncio.run(main())
