"""Install the optional worker-plan combinator in a new private workspace."""
from pathlib import Path
import sys
import tomllib

from stage_collected import stage as install
from stage_guard import OBS, ROOT, compact


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    profile = (obs / "portfolios/collected.toml").read_text()
    spec = tomllib.loads(profile)
    module = "parallel_compact.lain"
    sources = [(obs / name).read_text() for name in spec["library"]]
    addition = compact((obs / "parallel_plans.lain").read_text())
    size = len("\n".join([*sources, addition]).encode("utf-16-le")) // 2
    if size > 32768:
        raise ValueError(f"Worker plan library requires {size} UTF-16 units")
    last = '"' + spec["library"][-1] + '"'
    if profile.count(last) != 1:
        raise ValueError("Check installed library boundary")
    profile = profile.replace(last, f'{last}, "{module}"')
    with (obs / module).open("x") as f:
        f.write(addition)
    hint = (obs / "parallel_plans.txt").read_text()
    for key in ("author", "review"):
        base = spec[key]
        target = f"parallel_{key}.txt"
        text = (obs / base).read_text().rstrip() + "\n\n" + hint
        if profile.count(base) != 1 or len(text.encode()) > 4096:
            raise ValueError(f"Check {key} instructions")
        with (obs / target).open("x") as f:
            f.write(text)
        profile = profile.replace(base, target)
    with (obs / "portfolios/parallel.toml").open("x") as f:
        f.write(profile)
    print("Installed parallel worker plans", size, "UTF-16 units at", obs)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
