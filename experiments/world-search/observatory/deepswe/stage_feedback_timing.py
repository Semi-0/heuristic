"""Add local receipt timing to a copy of the prepared observer."""
from pathlib import Path
import sys

from stage_guard import OBS, ROOT
from stage_prepared import stage as install


def instrument(page, folder):
    for marker, addition in [
        ("#ds .source{", (folder / "receipt_cost.css").read_text()),
        ("function inspect(i){", (folder / "receipt_cost.js").read_text()),
        (" if(e.pendingTools)$('detail').append", " showReceiptCosts(events,i,$('detail'))")
    ]:
        if page.count(marker) != 1:
            raise ValueError(f"Changed observer anchor {marker}")
        page = page.replace(marker, addition + "\n" + marker)
    return page


def stage(destination):
    root = destination.absolute()
    install(root)
    folder = root / OBS.relative_to(ROOT) / "deepswe"
    template = folder / "pilot_view.html"
    template.write_text(instrument(template.read_text(), folder))
    print("Installed feedback timing in", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
