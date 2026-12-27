"""Compose a different Lain review policy at the existing direct opening port."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_pair_view import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    profile = (obs / "portfolios/interrupt.toml").read_text()
    original = tomllib.loads(profile)["offer"]
    program = (obs / original).read_text()
    head, tail = split(program, "(define step:poll")
    # Parameterize the common resume operation. Keep the existing guard
    # for author-declared offers and apply the new poll only to direct work.
    for old, new in [
        ("(network [read control goals notes interval limit question rows b]",
         "(network [poll read control goals notes interval limit question rows b]"),
        ("(review:poll prior changed", "(poll prior changed"),
        ("(step:poll supervise:read edit", "(step:poll review:poll supervise:read edit"),
        ("(step:poll read control", "(step:poll review:direct read control")]:
        if tail.count(old) != 1:
            raise ValueError(f"Check resampling port {old}")
        tail = tail.replace(old, new)
    query = "first_receipt_query.lain"
    with (obs / query).open("x") as f:
        f.write(head + (obs / "first_receipt.lain").read_text() + "\n"
                '(define review:direct (review:advance review:poll (review:spare-on-return "architect")))\n'
                + tail)
    with (obs / "portfolios/arrival.toml").open("x") as f:
        f.write(profile.replace(original, query))
    print("Installed first receipt review at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
