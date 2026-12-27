"""Bind a Lain capability brief to a checked workspace without exposing tool output."""
from dataclasses import dataclass, replace

from check_grader import require

NAMES = "git bash sh python python3 pip pytest rg grep sed awk find diff patch go gofmt node npm pnpm cargo rustc"


@dataclass(frozen=True)
class ToolFacts:
    original: str
    image: str
    base: str
    tasks: tuple
    available: tuple
    missing: tuple

    @classmethod
    def checked(cls, layer, pair, brief):
        paths = pair["branch"]["tools"]
        require(paths == pair["native"]["tools"] and set(paths) == set(NAMES.split())
                and all(v is None or isinstance(v, str) and v.startswith("/") for v in paths.values()),
                "Different or incomplete tool observations")
        require(all(pair[arm]["passed"] is True for arm in ("branch", "native")),
                "Unsuccessful tool control")
        require(brief == {"available": sorted(k for k in paths if paths[k]),
                          "missing": sorted(k for k in paths if not paths[k])},
                "Capability brief disagrees with PATH checks")
        return cls(layer["original"], layer["image"], layer["head"], tuple(layer["tasks"]),
                   tuple(brief["available"]), tuple(brief["missing"]))

    def attach(self, task, layer):
        require(layer and self.original == task.image == layer["original"]
                and self.image == layer["image"] != self.original
                and self.base == task.base == layer["head"]
                and task.name in self.tasks == tuple(layer["tasks"]), "Wrong tool workspace")
        require(sorted(self.available + self.missing) == sorted(NAMES.split()),
                "Unknown or repeated command")
        lines = []
        if self.available:
            lines.append("Commands found on PATH include " + ", ".join(self.available) + ".")
        if self.missing:
            lines.append("The PATH check did not find " + ", ".join(self.missing) + ".")
        return replace(task, instruction=" ".join(lines) + "\n\n" + task.instruction)


def profiles(directory):
    """Check all private evidence once before opening either client."""
    from audit_tools import audit
    from tool_sources import inputs, read

    evidence = audit(directory)
    briefs = read(directory/"briefs.json")
    require(evidence == read(directory/"audit.json"), "Changed tool evidence")
    result = {}
    for (number, _, layer), row, brief in zip(inputs(directory.parent), evidence["rows"], briefs, strict=True):
        require(number == row["number"] and row["tasks"] == layer["tasks"], "Wrong task order")
        pair = row
        if evidence["project_go"] and row["tasks"][0].startswith("ytt-"):
            pair = evidence["project_go"]
            require(all(pair[a]["tools"] == row[a]["tools"] for a in ("branch", "native")),
                    "Compiler changed the command inventory")
        facts = ToolFacts.checked(layer, pair, brief)
        for task in facts.tasks:
            require(task not in result, "Duplicate task")
            result[task] = (layer, facts)
    return result
