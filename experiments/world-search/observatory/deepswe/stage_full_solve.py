"""Install the SCC profile with solve-wide default deadlines and a JSON opening."""
from pathlib import Path
import sys
import tomllib

from stage_guard import OBS, ROOT, compact, split
from stage_parallel_plans import stage as install


def focus(text, edit):
    head, tail = split(text, "(define supervise:menu")
    for role in ("left", "right", "tool", "late"):
        old = f'(step:redirect "{role}" "Narrow to a reproducer and share one finding" 300000)'
        split(tail, old)
        tail = tail.replace(old, f'(supervise:focus "{role}")')
    # Keep the actual job, the save/restore tables and planner question
    # consistent in the opening source and the installed resample query.
    result = head + compact(edit) + tail
    for old,new in (
        ("Test one hypothesis and share evidence", "Implement, test, git commit, submit"),
        ("Narrow to a reproducer and share one finding", "Focus the fix, test, git commit and submit"),
        ("Share partial evidence and your next check", "Report progress and continue to submission"),
    ):
        if old not in result:
            raise ValueError(f"Missing direct milestone {old}")
        result = result.replace(old,new)
    start, rest = split(result, "(define supervise:question")
    _, rest = split(rest, "(define supervise:interrupts")
    question = ("Use note for guidance. Workers must git commit and submit. VERB-WORKER accepts "
                "hint/focus/pause/resume/interrupt/stop. Stop ends a worker. Or yield or revise.")
    if len(question)>160:
        raise ValueError("Direct review question exceeds the allocation brief")
    return start + f'(define supervise:question "{question}")\n' + rest


def feedback(text):
    # step:attention sees only fresh rows. A failed action still needs a
    # reviewer after the last worker expires. Carry a blocked invitation
    # in the saved review clock until a slot is actually available.
    for before, after in (
        ("active live expired room", "active live expired needs-review room"),
        ("(define live (or (not (data:empty? current)) (or pending expired)))",
         "(define needs-review (or expired (or urgent (= check 0))))\n"
         "(define live (or (not (data:empty? current)) (or pending needs-review)))"),
        ("(review:delivery earlier now expired invite",
         "(review:delivery earlier now needs-review invite"),
        (":check next :end review",
         ":check (data:pick (and needs-review (and (data:empty? current) "
         "(and (not invite) (data:get delivery :listen)))) 0 next) :end review"),
    ):
        split(text, before)
        text = text.replace(before, after)
    return text


def evidence_routes(text, routes):
    head, tail = split(text, "(define observe:with-opening")
    _, tail = split(tail, "(define observe:sample")
    # Reserve the established numeric reply codes when extending the table.
    messages, guide = split(compact(routes), "(define evidence:guide")
    code = head + guide + tail
    for before, after in (
        ('"signal-review" "signal-progress"', '"signal-review" "signal-progress" "probe"'),
        ('(define supervise:notes (step:table (data:vector "" "Report progress and continue to submission")))',
         messages + '(define supervise:notes (step:table (data:concat '
         '(data:vector "" "Report progress and continue to submission") evidence:messages)))'),
        ('(define eligible (allocation:among active (portfolio:ready board)))',
         '(define eligible (allocation:among (data:distinct (data:concat '
         '(allocation:among active (data:get (data:merge (data:record :confirmed (data:vector)) board) :confirmed)) '
         'active)) (portfolio:ready board)))'),
    ):
        split(code, before)
        code = code.replace(before, after)
    return code


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root / OBS.relative_to(ROOT)
    profile = (obs / "portfolios/parallel.toml").read_text()
    spec = tomllib.loads(profile)

    def read(name):
        return (obs / name).read_text()

    def replace(name, target, body):
        nonlocal profile
        if profile.count(f'"{name}"') != 1:
            raise ValueError(f"Expected a single reference to {name}")
        with (obs / target).open("x") as out:
            out.write(body)
        profile = profile.replace(f'"{name}"', f'"{target}"')

    head, _ = split(read(spec["initial"]), ";; The opening request")
    program, = spec["program"]
    instructions = read(program)
    split(instructions, ":assignments true")
    instructions = instructions.replace(":assignments true",
        ':assignments true :probes true :context-parent "architect" :action-history true')
    split(instructions, "Optional inspect+submit")
    instructions = instructions.replace("Optional inspect+submit",
        'Test the important assumption, then implement, verify, git commit and submit. '
        'To report a test attach a signal to share. Example '
        r'{\"action\":\"share\",\"command\":\"PREDICATE\",\"signal\":{\"name\":\"probe\",'
        r'\"to\":[\"architect\"],\"message\":\"Prediction, what it tests, alternative if false\"}}. '
        'Use 0 for true, 1 for false, another exit for uncertainty. '
        'Test the behavior in question. A file search alone cannot validate a fix. '
        'Use goal_context for your opening and latest question. '
        'Ask your parent by attaching a private signal to an action '
        r'{\"name\":\"review\",\"to\":[\"architect\"],\"message\":\"What constraint applies?\"}. '
        'Continue independent work while pending. A new review replaces the active query. '
        'Check answers against actual evidence. Use progress to report findings. '
        'Prefer a working change early. Extend it in your workspace instead of repeating inspections. '
        'Optional inspect+submit')
    instructions = instructions.replace("up to 1024 chars", "up to 32768 chars")
    replace(program, "deepswe/full_solve_program.lain", instructions)
    edit = read("deepswe/full_solve_focus.lain")
    head, _ = split(head, "(define observe:request")
    replace(spec["initial"], "deepswe/full_solve_watch.lain",
            focus(head, edit) + read("deepswe/full_solve_search.lain") +
            read("deepswe/full_solve_opening.lain"))
    # step:due intersects the duration with the actual remaining solve time.
    # Bind the same maximum in the planner library and the direct monitor.
    for name, target in ((spec["library"][0], "full_solve_milestones.lain"),
                         (spec["offer"], "full_solve_query.lain")):
        before, after = split(read(name), "(define step:limit 900000)")
        body = before + after.replace("(define step:limit 900000)", "(define step:limit 10800000)")
        if name == spec["library"][0]:
            # The review interface promises step:keep as a controller. An
            # edit gets (tasks, board), a controller also gets fresh events.
            head, tail = split(body, "(define step:keep (network [tasks b] tasks))")
            body = head + "(define step:keep (network [tasks rows b] tasks))\n" + tail.replace(
                "step:keep", "step:noop")
        else:
            body = focus(body, edit)
            body = evidence_routes(body, read("deepswe/full_solve_routing.lain"))
            entry = "(flow:machine (data:record :next generation:structured"
            split(body, entry)
            body = body.replace(entry, entry + " :json-actions true")
        replace(name, target, feedback(body))

    overlap = "overlap.lain"
    head, tail = split(read(overlap), "(data:pick eligible assign step:keep)")
    replace(overlap, "full_solve_overlap.lain", compact(head + tail.replace("step:keep", "step:noop")))
    library = "\n".join(read(name) for name in tomllib.loads(profile)["library"])
    if len(library.encode("utf-16-le")) // 2 > 32768:
        raise ValueError("Full solve library is too long")

    for key in ("author", "review"):
        text = read(spec[key])
        # Keep the search contract visible when a review hides the worker guide.
        start, _ = split(text, "An optional plan can start another hypothesis")
        _, end = split(text, "For a grant with thinking-min")
        text = start + """Direct DDB checks appear as probe events. experiment.trials lists
supported then contradicted workers for this batch. Reconsider the failed
prediction. Preserve independent results. Other exits are inconclusive.
Ask for a new check when unsure. A signal is never proof. Check the actual
evidence before changing direction. Useful Lain tools in a custom revision
include (define strategy:search true), strategy:fork, strategy:trial and
(study:run ddb trial indices) over :choices, :test and :outputs.

""" + end
        if key == "author":
            _, reference = split(text, "The ordinary plan interface")
            reference = reference.replace("and starts a five-minute deadline", "and preserves the worker deadline")
            reference = reference.replace("redirects to a small\nreproducer", "narrows the fix")
            text = read("deepswe/full_solve_author.txt") + "\n" + reference
        else:
            text += ("\nFocus preserves the deadline. Correct errors using the diagnostic. "
                     'Answer goal_context.queries by sending note to the asker with '
                     '"cite":["turn-N"] using the query ref.\n')
        text += ("\nUse step:keep as the three-argument control to keep all tasks. "
                 "Use step:noop for a two-argument edit inside step:read or step:then.\n")
        text = text.replace("the 15-minute and solve limits", "the solve deadline")
        text = text.replace("limits each assignment to 15 minutes", "uses the solve deadline")
        if ("15 minute" in text or "15-minute" in text or "five-minute deadline" in text
                or len(text.encode()) > 4096):
            raise ValueError(f"Check {key} instructions")
        replace(spec[key], f"full_solve_{key}.txt", text)
    with (obs / "portfolios/full_solve.toml").open("x") as out:
        out.write(profile)
    print("Installed adaptive opening and solve-wide worker deadlines at", root)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
