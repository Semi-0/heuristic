"""Install an optional evidence controller and keep archived profiles intact."""
from pathlib import Path
import subprocess
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_assignment_links import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    cmd = ["git","-C",str(root),"apply","--whitespace=error"]
    patch = str(OBS/"deepswe/review-session.patch")
    subprocess.run([*cmd,"--check",patch],check=True)
    subprocess.run([*cmd,patch],check=True)
    obs = root/OBS.relative_to(ROOT)
    def read(name):
        return (obs/name).read_text()
    def write(name,body):
        with (obs/name).open("x") as f:
            f.write(body)
    base = read("portfolios/actions.toml")
    spec = tomllib.loads(base)
    ctrl = read("pause_refuted.lain")
    # Keep both the initial declaration seen by the planner and the
    # installed observation query consistent. Revisions retain their own
    # controller. The adapter can only link trusted, installed sources.
    prefix, end = split(read(spec["initial"]),"(define supervise:goals ")
    write("deepswe/evidence_watch.lain",prefix+ctrl+"\n"+end)
    prefix, end = split(read(spec["offer"]),"(define supervise:watch")
    binding = "supervise:create supervise:read supervise:menu"
    if end.count(binding)!=1:
        raise ValueError("Check opening composition")
    write("evidence_query.lain",prefix+read("evidence_edits.lain")+"\n"+ctrl+"\n"+
          end.replace(binding,"supervise:create supervise:read supervise:reaction"))
    write("evidence_reference.txt",read("review_evidence.txt")+"\n"+read(spec["review"]))
    manifest = (base.replace(spec["offer"],"evidence_query.lain")
                    .replace(spec["initial"],"deepswe/evidence_watch.lain")
                    .replace(spec["review"],"evidence_reference.txt")
                    .replace('"object_library.lain"]','"object_library.lain", "evidence_edits.lain"]'))
    if tomllib.loads(manifest)["library"] != spec["library"]+["evidence_edits.lain"]:
        raise ValueError("Missing evidence transformer")
    write("portfolios/refutation.toml",manifest)
    print("Installed evidence controller at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
