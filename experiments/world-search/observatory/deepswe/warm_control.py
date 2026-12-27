"""Two reversed orders of a hidden-value fixture. Only the trusted interpreter can persist."""
import argparse
import asyncio
import json
from pathlib import Path
import secrets
import tempfile
import time
from unittest.mock import patch

from retained_control import Agents, BUDGET, GOAL, exercise, verifier, write_task
from metered_bridge import Interpreter


async def check(root):
    values = {key:"00"+secrets.token_hex(8) for key in ("first","second")}
    if len(set(values.values()))!=2:
        raise ValueError("Expected distinct synthetic inputs")
    start = time.monotonic()
    def event(action, **fields):
        with (root/"run.jsonl").open("a") as out:
            out.write(json.dumps(dict(action=action,seconds=time.monotonic()-start,**fields))+"\n")
    for group,order in enumerate((("first","second"),("second","first"))):
        home = root/f"group-{group}"
        home.mkdir(mode=0o700)
        event("open",group=group)
        with (Interpreter(home/"owner",BUDGET.slots) as owner,
              patch.object(Agents,"interpreter",owner)):
            for name in order:
                path = home/name
                path.mkdir(mode=0o700)
                (path/"target").write_text(values[name])
                task = path/"sample"
                write_task(task)
                (task/"instruction.md").write_text(GOAL)
                (task/"tests/test.sh").write_text(verifier(values[name]))
                event("begin",group=group,name=name)
                await exercise(path,task,"race","retained_control:Agents")
                event("end",group=group,name=name)
                if not (path/"combined/model-traces").is_symlink():
                    raise ValueError("Expected scoped transport")
        event("close",group=group)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="timing-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    asyncio.run(check(root))
