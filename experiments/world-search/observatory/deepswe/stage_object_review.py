"""Link a JSON syntax option on top of the installed per-grant limits."""
from pathlib import Path
import subprocess
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_budget_analysis import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root/OBS.relative_to(ROOT)
    with (obs/"object_split.lain").open("xb") as f:
        f.write((obs/"deliberation.lain").read_bytes())
    cmd = ["git","-C",str(root),"apply","--whitespace=error"]
    patch = str(OBS/"deepswe/object-grants.patch")
    subprocess.run([*cmd,"--check",patch],check=True)
    subprocess.run([*cmd,patch],check=True)
    base = (obs/"portfolios/deliberation.toml").read_text()
    spec = tomllib.loads(base)
    def read(name):
        return (obs/name).read_text()
    watch,_ = split(read("opening_query.lain"), "(flow:machine ")
    rules,_ = split(read("review_budget.lain"), "(define generation:review ")
    forecast = read("object_forecast.lain")
    library,_ = split(forecast, "(define generation:structured\n")
    profile = (base.replace(spec["offer"],"object_query.lain")
                   .replace('"deliberation.lain"]','"object_split.lain", "object_library.lain"]'))
    if tomllib.loads(profile)["library"] != spec["library"][:-1]+["object_split.lain","object_library.lain"]:
        raise ValueError("Check object installation")
    for name,value in {
        "object_library.lain":library,
        "object_query.lain":"\n".join([watch,read("object_split.lain"),rules,forecast]),
        "portfolios/structured.toml":profile,
    }.items():
        with (obs/name).open("x") as f:
            f.write(value)
    print("Installed object format at",obs)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
