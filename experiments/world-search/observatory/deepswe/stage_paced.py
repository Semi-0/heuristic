"""Stage a Lain opening budget and a paced implicit reviewer alongside refutation."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_refutation_review import stage as install


def stage(destination):
    root=destination.absolute()
    install(root)
    obs=root/OBS.relative_to(ROOT)
    def read(name):
        return (obs/name).read_text()
    def write(name,body):
        with (obs/name).open("x") as f:
            f.write(body)
    base=read("portfolios/refutation.toml")
    spec=tomllib.loads(base)
    before,author=split(read(spec["initial"]),"(define supervise:author")
    author,after=split(author,"(define supervise:close")
    write("deepswe/paced_watch.lain",before+author.replace("supervise:author","opening:offer")+
          read("opening_window.lain")+"\n"+after)
    # Bind the wrapper only at the installed monitor's resampling point.
    # An authored milestone policy still owns its own review cadence.
    head,poll=split(read(spec["offer"]),"(define step:poll")
    old="(step:tick prior changed fresh b"
    if poll.count(old)!=1:
        raise ValueError("Check monitor binding")
    write("paced_query.lain",head+read("review_pace.lain")+
          '\n(define review:poll (review:pace step:tick "architect" 180000 1))\n'+
          poll.replace(old,"(review:poll prior changed fresh b"))
    manifest=(base.replace(spec["initial"],"deepswe/paced_watch.lain")
                  .replace(spec["offer"],"paced_query.lain")
                  .replace('"evidence_edits.lain"]','"evidence_edits.lain", "generation_window.lain"]'))
    if tomllib.loads(manifest)["library"]!=spec["library"]+["generation_window.lain"]:
        raise ValueError("Missing forecast")
    write("portfolios/paced.toml",manifest)
    print("Installed paced profile at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
