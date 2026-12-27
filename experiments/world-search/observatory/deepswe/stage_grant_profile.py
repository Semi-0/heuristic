"""Stage the paired endpoint and its observer without changing frozen workspaces."""
from pathlib import Path
import subprocess
import sys

from stage_guard import OBS, ROOT, split
from stage_object_review import stage as install


def action_review(obs):
    """Reuse the direct command policy and its query with a different Lain question."""
    question = (obs/"review_actions.lain").read_text().rstrip()
    manifest = (obs/"portfolios/structured.toml").read_text()
    for before, after in (("deepswe/request_watch.lain","deepswe/action_watch.lain"),
                          ("object_query.lain","action_query.lain")):
        head, rest = split((obs/before).read_text(),"(define supervise:question")
        _, menu = split(rest,"(define supervise:menu")
        if manifest.count('"'+before+'"') != 1:
            raise ValueError("Check installed review source")
        manifest = manifest.replace('"'+before+'"','"'+after+'"')
        with (obs/after).open("x") as f:
            f.write(head+question+"\n"+menu)
    with (obs/"portfolios/actions.toml").open("x") as f:
        f.write(manifest)


def stage(destination):
    root = destination.absolute()
    install(root)
    cmd = ["git","-C",str(root),"apply","--whitespace=error"]
    patches = [str(OBS/"deepswe"/name) for name in ("grant-profile.patch","grant-view.patch")]
    subprocess.run([*cmd,"--check",*patches],check=True)
    subprocess.run([*cmd,*patches],check=True)
    action_review(root/OBS.relative_to(ROOT))
    print("Installed paired grant profiles at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
