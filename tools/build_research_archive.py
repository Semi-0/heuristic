"""Rebuild the study entries in the static research site from the dated ledger."""
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "docs"
REPO = "https://github.com/Semi-0/heuristic/blob/research/heuristic-atlas-20261216/"
SITE = ROOT / "site/index.html"


def build():
    entries = []
    identifiers = set()
    for line in (REPORTS / "experiment-ledger.md").read_text().splitlines():
        if not re.match(r"^\| [HW]\d{3} \|", line):
            continue
        identifier, date, title, scope, sources = [part.strip() for part in line.strip("|").split("|")]
        if identifier in identifiers:
            raise ValueError(f"Duplicate study {identifier}")
        identifiers.add(identifier)
        links = []
        for source in re.findall(r"\]\(([^)]+)\)", sources):
            path = Path(source)
            if path.is_absolute() and "reports" in path.parts:
                continue
            if (REPORTS / path.name).is_file() and path.suffix == ".md":
                link = f'<a href="{REPO}docs/{escape(path.name)}">Study notes ↗</a>'
                if link not in links:
                    links.append(link)
        if identifier == "W026":
            scope = "Two planned pairs per project on Almanac, Aplenty and Snailfish. See Current directions for the dated snapshot."
        entries.append(f'<article class="study" id="{identifier}"><a class="id" href="#{identifier}">{identifier}</a> '
                       f'<time datetime="{date}">{date}</time><div><h3>{escape(title)}</h3>'
                       f'<p>{escape(scope)}</p>{" ".join(links)}</div></article>')
    start, end = "<!-- archive begins -->", "<!-- archive ends -->"
    before, remainder = SITE.read_text().split(start)
    _, after = remainder.split(end)
    SITE.write_text("\n".join([before + start, *entries, end + after]))


if __name__ == "__main__":
    build()
