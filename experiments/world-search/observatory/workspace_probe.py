"""Temporary resource transfers for checking one immutable workspace snapshot."""
from contextlib import contextmanager

from workspaces import HOME, TOTAL, args, require


@contextmanager
def grant(work,plan,candidate):
    """Use only the shares supplied by the policy. Restore both on normal return."""
    role = plan["id"]
    primary,units = plan["primary"],plan["units"]
    args(primary)
    args(units)
    require(plan["effect"]=="check" and role!=HOME and role==candidate.role
            and work.ids.get(role)==candidate.container and role not in work.jobs
            and HOME not in work.jobs and not work.closed,"Invalid check target")
    prior = dict(work.units)
    require(primary<=prior[HOME] and units>=prior[role] and
            sum(prior.values())-prior[HOME]-prior[role]+primary+units<=TOTAL,
            "Invalid check grant")
    require(work.snapshot(role)==candidate,"Stale check input")
    try:
        if prior[HOME]!=primary:
            work.resize(HOME,primary)
        if prior[role]!=units:
            work.resize(role,units)
        yield
        require(work.snapshot(role)==candidate,"Candidate changed during check")
    finally:
        # Never release a grant for an outstanding operation. On timeout
        # the owning workspace must retire it, including its whole cgroup.
        if role not in work.jobs and not work.closed:
            if work.units[role]!=prior[role]:
                work.resize(role,prior[role])
            if work.units[HOME]!=prior[HOME]:
                work.resize(HOME,prior[HOME])
