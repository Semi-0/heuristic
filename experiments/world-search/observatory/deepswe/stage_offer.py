"""Install the offline offer query into a fresh, separate OpenSession tree.

Only installed Lain modules are assembled. Never read or rewrite an agent's
declaration. The monitored profile leaves the normal author library intact.
"""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS, ROOT, split, stage as stage_guard


def install(obs):
    def body(path):
        return (obs/path).read_text()

    def definitions(path, first, stop=None):
        _, block = split(body(path), "(define "+first+"\n")
        return split(block, "(define "+stop+"\n")[0] if stop else block

    # These are installed lexical dependencies, in declaration order. The
    # query receives the current observation window through one input port.
    # The supervisor's accepted cursor in step:poll excludes consumed events.
    guard, _ = split(body("guard.lain"), "(define guard:opening ")
    watches = definitions("guard.lain", "guard:first", "guard:policy")
    before, after = split(watches, "(scan:through strategy:events)")
    watches = before + "(scan:through rows)" + after[len("(scan:through strategy:events)"):]
    before, after = split(watches, "(data:concat strategy:events rows)")
    watches = before + "rows" + after[len("(data:concat strategy:events rows)"):]
    _, limits = split(body("supervision.lain"), "(define step:limit ")
    limit = limits.splitlines()[0]
    modules = [
        definitions("orders.lain", "allocation:among", "allocation:one-per-goal"),
        definitions("orders.lain", "allocation:resample"),
        definitions("flash/portfolio.lain", "portfolio:ready", "portfolio:authors"),
        definitions("history.lain", "plan:time", "plan:within-time"),
        definitions("history.lain", "scan:through", "scan:resume"),
        limit+"\n"+definitions("supervision.lain", "step:table", "step:watch"),
        definitions("deepswe/supervised.lain", "supervise:question", "supervise:create"),
        guard, watches, body("offer_query.lain"),
    ]
    with (obs/"offer_watch.lain").open("x") as target:
        target.write("\n".join(modules))


def stage(destination):
    root = destination.absolute()
    stage_guard(root)
    patch = str(OBS/"deepswe/offer-session.patch")
    apply = ["git", "-C", str(root), "apply", "--whitespace=error"]
    subprocess.run([*apply, "--check", patch], check=True)
    subprocess.run([*apply, patch], check=True)
    install(root/OBS.relative_to(ROOT))


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
