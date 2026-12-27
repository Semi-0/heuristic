"""Descriptive comparisons for independently graded task pairs. No solver imports."""
from collections import Counter
from math import fsum, isfinite
from statistics import geometric_mean


DEEPSWE_HORIZONS = (7200, 10800)


def deepswe_comparison(pairs, horizon):
    """Keep live terminal summaries and the independent DeepSWE audit on the same clocks."""
    return compare(pairs, horizon, baseline="autolith", clocks=("submitted", "through_grade", "wall"))


def occupancy(spans):
    """Integrate concurrent intervals exactly once per span of wall time."""
    edges = Counter()
    for start, end in spans:
        if not (0 <= start <= end and isfinite(end)):
            raise ValueError("Invalid interval")
        edges[start] += 1
        edges[end] -= 1
    busy = peak = 0
    union = overlap = total = prior = 0.0
    for t, change in sorted(edges.items()):
        dt = t-prior
        if busy:
            union += dt
            total += busy*dt
            if busy > 1:
                overlap += dt
        busy += change
        peak = max(peak,busy)
        prior = t
    return dict(count=len(spans), peak=peak, union=union, overlap=overlap, total=total)


def positive(value):
    return type(value) in (float, int) and isfinite(value) and value > 0


def validate(row, clocks):
    if row["status"] != "graded":
        if row["status"] not in ("pending", "incomplete", "timeout", "unverified", "interrupted"):
            raise ValueError("Unknown attempt status")
        return
    if type(row["reward"]) not in (int, float) or row["reward"] not in (0, 1):
        raise ValueError("Expected binary grade")
    previous = 0
    for clock in clocks:
        seconds = row[clock]
        if not positive(seconds) or seconds < previous:
            raise ValueError("Invalid elapsed time for " + clock)
        previous = seconds


def compare(pairs, horizon, *, baseline, clocks):
    """Match on submission by the horizon and eventual pass. Keep original pair numbers."""
    if not positive(horizon) or len(clocks) < 2 or clocks[0] != "submitted":
        raise ValueError("Expected a submission cutoff and verification clock")
    arms = ("ddb", baseline)
    numbered = list(enumerate(pairs, 1))
    groups = {}
    for number, pair in numbered:
        for arm in arms:
            validate(pair[arm], clocks)
        if "repo" in pair:
            groups.setdefault(pair["repo"], []).append(number)
    if groups and sum(map(len, groups.values())) != len(numbered):
        raise ValueError("Missing repository")

    def summarize(rows):
        statuses = {a: Counter(p[a]["status"] for _, p in rows) for a in arms}

        def count(clock):
            return {a: sum(p[a]["status"] == "graded" and p[a]["reward"] == 1
                           and p[a][clock] <= horizon for _, p in rows) for a in arms}

        graded = [(n, p) for n, p in rows if all(p[a]["status"] == "graded" for a in arms)]
        shared = [(n, p) for n, p in graded if all(
            p[a]["reward"] == 1 and p[a]["submitted"] <= horizon for a in arms)]
        ratios = [dict(pair=n, **{c: p[baseline][c] / p["ddb"][c] for c in clocks})
                  for n, p in shared]
        timings = {}
        if shared:
            for c in clocks:
                seconds = {a: fsum(p[a][c] for _, p in shared) for a in arms}
                values = [r[c] for r in ratios]
                timings[c] = {
                    "seconds": seconds, "ratio_of_sums": seconds[baseline] / seconds["ddb"],
                    "geomean": geometric_mean(values), "ties": values.count(1),
                    "ddb_faster": sum(v > 1 for v in values),
                    baseline + "_faster": sum(v < 1 for v in values),
                }
        return {
            "planned": len(rows), "both_graded": len(graded), "statuses": statuses,
            "passed": count("submitted"), clocks[1] + "_within": count(clocks[1]),
            "matched": ratios, baseline + "_over_ddb": timings or None,
        }

    result = summarize(numbered)
    result["horizon"] = horizon
    result["leave_one_repository_out"] = [
        dict(excluded=repo, omitted_pairs=ids,
             **summarize([(n, p) for n, p in numbered if p["repo"] != repo]))
        for repo, ids in groups.items()]
    return result
