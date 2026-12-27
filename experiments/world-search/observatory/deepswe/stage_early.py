"""Assemble the early opening profile in a new copy of the receipt-enabled runner."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_dispatch_outcome import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root/OBS.relative_to(ROOT)
    base = (obs/"portfolios/receipted.toml").read_text()
    spec = tomllib.loads(base)
    before,opening = split((obs/spec["initial"]).read_text(), "(define opening:budget")
    wrapper,forecast = split(opening, "(generation:window")
    forecast,after = split(forecast, "(define supervise:author")
    # Keep the installed forecast table and the rest of the runner intact.
    if wrapper.strip()!='(define opening:budget\n  (generation:split "architect"' or not forecast.rstrip().endswith("))"):
        raise ValueError("Check opening composition")
    body = (before+"(define opening:forecast\n  "+forecast.rstrip()[:-1]+"\n"+
            (obs/"early_opening.lain").read_text()+"\n"+after)
    initial = "deepswe/early_watch.lain"
    manifest = base.replace(spec["initial"],initial).replace(
        '"generation_window.lain"]','"generation_window.lain", "generation_within.lain"]')
    if tomllib.loads(manifest)!=dict(spec,initial=initial,library=spec["library"]+["generation_within.lain"]):
        raise ValueError("Unexpected manifest change")
    with (obs/initial).open("x") as f:
        f.write(body)
    with (obs/"portfolios/early.toml").open("x") as f:
        f.write(manifest)
    print("Installed early opening at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
