"""Stage the optional thinking-grant port alongside the archived session."""
from pathlib import Path
import subprocess
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_watch_query import stage as stage_watch


def stage(destination):
    root = destination.absolute()
    stage_watch(root)
    obs = root/OBS.relative_to(ROOT)
    patch = str(OBS/"deepswe/thinking-grants.patch")
    cmd = ["git", "-C", str(root), "apply", "--whitespace=error"]
    subprocess.run([*cmd, "--check", patch], check=True)
    subprocess.run([*cmd, patch], check=True)
    base = (obs/"portfolios/resampled.toml").read_text()
    spec = tomllib.loads(base)
    query, _ = split((obs/spec["offer"]).read_text(), "(flow:machine ")
    def text(name):
        return (obs/name).read_text()
    program = "\n".join([query, text("deliberation.lain"), text("review_budget.lain")])
    profile = (base.replace(spec["offer"], "review_query.lain")
                   .replace('"overlap.lain"]', '"overlap.lain", "deliberation.lain"]'))
    files = {"review_query.lain":program}
    for key in ("author", "review"):
        ref = key+"_budget.txt"
        files[ref] = text(spec[key])+"\n"+text("deliberation.txt")
        profile = profile.replace(spec[key], ref)
    files["portfolios/deliberation.toml"] = profile
    if tomllib.loads(profile)["library"] != spec["library"]+["deliberation.lain"]:
        raise ValueError("Check the author library")
    for name, body in files.items():
        with (obs/name).open("x") as f:
            f.write(body)
    print("Installed deliberation at",obs)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
