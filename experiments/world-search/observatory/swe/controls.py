"""Generate a standalone graph viewer exclusively from scripted offline tests."""
import argparse
import json
from pathlib import Path
import unittest

from projection import project_graph
from test_explore import ExploreTest, provider_plan

HERE = Path(__file__).resolve().parent
CASES = {
    "test_parallel_repair": ("Selective repair", "A bad edit is refuted. Its check runs once even when the edit is proposed again."),
    "test_first_verified_trial_wins": ("Early winner", "The fast trial supplies the edit. The slow sibling is still working when verification finishes."),
    "test_one_actor_can_discharge_both_goals": ("One solver", "One actor corrects a bad probe and then supplies a patch. Both proof goals must pass."),
    "test_isolated_priority_controls_dispatch": ("Agent priorities", "The planner declares the probe last. Its opening priority puts it first in the two free model slots."),
    "test_isolated_strategy_revises_the_team": ("Strategy revision", "A child planner reuses its parent’s selected Lain definitions after a refutation. Its helper supplies the edit."),
    "test_learned_order_changes_later_checks": ("Check order", "Lain weighs a proposed ranking against the measured planning time. The replay uses scripted check durations. The winner passes all four checks."),
    "test_revision_and_edit_share_a_turn": ("Parallel revision", "One solver submits a strategy and an edit together. The simulated edit waits for the strategy comparison so the new order can be seen on the same patch."),
    "test_late_plan_preserves_the_next_turn": ("Late plan", "An edit returns while its team plan is pending. The planner reply is held until the next turn starts. A helper then verifies a repair."),
    "test_trial_winner_cancels_the_plan": ("Cancelled plan", "The first trial supplies a verified fix. The search stops the outstanding planner and a slow sibling without waiting for either reply."),
    "test_new_guard_invalidates_pending_ranking_without_blocking_repair": ("Stale ranking", "A new guard changes the evidence required while a ranking is being compiled. Recovery continues and the old proposal cannot reorder the expanded set."),
    "test_check_and_trials_in_separate_turns": ("Separate turns", "A solo solver submits a probe and then requests two trials. Compare One turn for the same checks, hypotheses and tool budget."),
    "test_check_and_trials_in_one_turn": ("One turn", "One reply launches the regression probe and two competing trials. The winner passes the check while the other trial is still running."),
    "test_bad_paired_probe_preserves_the_edit": ("Probe repair", "The check is rejected before the edit returns. The solver keeps the edit, repairs only the probe and verifies the original patch."),
    "test_check_and_edit_in_one_turn": ("Delayed probe", "The probe is held until the patch is ready. The solver waits for its result without requesting another model turn."),
    "test_paired_guard_is_mandatory_and_duplicates_do_not_edit": ("Guard and edit", "An invalid pair has no effect. The solver then submits a guard alongside its edit. The winning patch passes both the probe and the new guard."),
    "test_parent_continues_immediately": ("Immediate parent", "A helper solves the goal while the parent’s next request is still in flight. Compare Waiting parent with the same helper and checks."),
    "test_parent_waits_through_verified_winner": ("Waiting parent", "The parent waits for a refutation. The helper’s edit passes verification, saving a request. The rule has a planning cost."),
    "test_parent_rewrites_its_wake_rule": ("Revised wake rule", "A failed edit wakes the parent. It revises its Lain rule in a fresh world and waits for a reviewer’s finding before repairing the edit."),
    "test_start_planner_on_demand": ("On demand", "The model reply is held for 6.5 seconds. The planner starts when that reply proposes a team. Compare Early startup for the same source, checks and helper."),
    "test_reserve_during_model_call": ("Early startup", "During the same scripted 6.5-second delay, Lain allows a sandbox to start after one second. The first team plan uses that process."),
    "test_unused_reservation_does_not_hold_join": ("Unused sandbox", "The scripted reply takes 1.5 seconds. The agent solves the problem directly and the unused process is closed."),
    "test_stalled_probe_releases_author": ("Probe deadline", "The regression agent never replies. Two seconds after the edit, Lain asks the author to supply the missing check. The original patch passes."),
    "test_solo_edit_before_probe": ("Solo edit", "The only solver supplies a patch first. It can immediately propose a regression check because nobody else is preparing one."),
    "test_parent_recovers_stalled_team": ("Helper deadline", "Both model slots are busy. After 1.5 seconds the parent withdraws a stalled helper and its dependent. It keeps an independent guard and revises the wait in a fresh world. One reviewer supplies the finding."),
    "test_patch_result_waits_for_base": ("Early patch check", "The patch passes first. Its result waits until the regression fails on the original code. Both checks run once."),
    "test_unsupported_patch_result_is_discarded": ("Discarded results", "Two checks fail to establish a regression. The solver discards an early pass and an early failure. Only the third attempt supplies evidence."),
    "test_conditional_failure_repairs_only_the_edit": ("Conditional repair", "The first patch fails before the regression is established. Once the original code confirms the bug, only the edit needs repair."),
    "test_reuse_private_command": ("Reuse command", "The first private failure does not reproduce on clean code. The solver submits a different command by reference alongside the fix. Only fresh independent checks support the join."),
    "test_fixed_order_after_shift": ("Fixed order", "A learned order starts with check 4. When check 1 starts failing, the solver still launches it last. Compare Adaptive order for the same actions and delays."),
    "test_adaptive_order_after_shift": ("Adaptive order", "The isolated plan moves the last failed check first. When check 1 fails again, Lain interrupts two checks of the rejected patch."),
    "test_selective_release": ("Selective release", "A rejected patch still occupies a worker. Repairs start on two available slots. A late failure from the interrupted check cannot undo independent progress."),
    "test_require_final_report": ("Wait for report", "A mapper shares a diagnosis. The editor must wait for the full report. Both cases simulate five seconds of remaining work on that report."),
    "test_start_on_finding": ("Start on finding", "The editor uses the mapper’s first finding. Its patch passes the same check while the mapper is still working. Compare Wait for report."),
}


ROUTES={
    "test_learn_earlier_route": ("East first", "The initial rule waits for west. East publishes the first diagnosis. Compare arrivals shows the two observations used to revise the rule. A descendant tests the revision again while west is still checking."),
    "test_keep_earlier_route": ("West first", "The identical plan sees the opposite order. It retains west. Both cases verify the same scripted edit without waiting for the second confirmation."),
}
ROUTE_SOURCES=("observe-routes.lain","learn-route.lain","refine-route.lain")


def collect_routes():
    return scripted_cases(ROUTES,ROUTE_SOURCES)


REPAIRS={
    "test_rival_also_fails": ("Both fail","When the second check fails, the same author gets both refutations and repairs the edit."),
    "test_rival_stalls": ("Check stalls","The second check stays active. The author resumes after the deadline and supplies a verified correction."),
}


def repair_cases(first,second,examples):
    pair=[
        dict(title="Immediate repair",description="The first patch fails. The previous policy requests a repair while another patch is under verification.",graph=first),
        dict(title="Bounded repair",description="The same two patches race. Lain defers the repair, then accepts the second patch while the author is still waiting.",graph=second)]
    return dict(cases=pair+examples,examples={},mixed=True)


ASSIGNMENTS={
    "test_learn_tool_job":("Tool first","The inspection tool reports first. A revised Lain rule selects a tool for the correction. The patch still has to pass verification."),
    "test_keep_model_job":("Analyst first","The analyst reports first. The same comparison keeps the original rule and requests a correction from an agent."),
}
ASSIGNMENT_SOURCES=("observe-work.lain","choose-work.lain")

CONTINUATIONS={
    "test_continuation_before_join":("Early result","The tool reports while the analyst is still working. The saved network starts a correction immediately. Verification ends the search."),
    "test_continuation_tool_first":("Tool first","The saved network waits for both reports. The tool finished first, so Lain selects the tool for the correction."),
    "test_continuation_analyst_first":("Analyst first","The same network sees the opposite order and asks an agent to write the correction."),
    "test_learn_tool_job":("Model follow-up","The parent makes a second model request to choose a correction after both reports arrive."),
}
CONTINUATION_SOURCES=("continue-first.lain","continue-work.lain",*ASSIGNMENT_SOURCES)

PREPARATION={
    "test_reserved_runtime":("Runtime only","The first model reply takes 6.5 seconds. After one second the earlier policy starts a sandbox. Its Lain library loads when the plan arrives."),
    "test_reserved_library":("Prepared library","The same delay gives the reserved worker time to load the trusted library. It receives the plan and observations only after submission."),
    "test_continuation_tool_first":("Immediate reply","The agent submits the same plan before the reservation timer fires. The first request pays for startup."),
    "test_unused_reservation_does_not_hold_join":("Unused worker","The agent solves the task directly. The search ends without waiting for the reserved process to finish starting."),
}


def outcome_cases(routes):
    from test_outcomes import source_for
    return plan_cases(routes,source_for,(
        ("any","First report","The sign check passes first. The saved network sees no endpoint failure yet and asks an agent to repair the code."),
        ("filtered","Wait for exit","The same sign check passes first. The parent stays asleep until the endpoint assertion exits 1. Its saved network can now apply the proposed fix."),
        ("early","Match first","The endpoint failure arrives first. The independent clean check verifies the edit while the sign check is still running."),
        ("miss","No match","Both commands pass. Settlement releases the parent. Its saved network sends the unsolved problem to an agent."),
        ("sibling","Sibling condition","The repair agent starts on a matching exit from either inspection. Its briefing puts that observation first.")),
        {"any":"First report rule","sibling":"Sibling rule"})


def guide_cases(routes):
    from test_outcomes import SOURCE,ROUTE
    return plan_cases(routes,lambda mode: SOURCE if mode=="original" else ROUTE,(
        ("filtered","Composed route","Two checks run concurrently. Lain selects the agent instructions and applies a prepared edit when the endpoint check fails."),
        ("original","Original plan","The previous controller reaches the same verified edit with an explicit conditional. Its journal predates section counts."),
        ("early","Early match","The endpoint fails first. The saved route acts while the sign check is still running."),
        ("miss","Agent fallback","Neither command finds the expected failure. Compare the first instructions with those sent to the repair agent.")),
        {"original":"diagnose.lain"},default="route-trials.lain")


def plan_cases(routes,source_for,descriptions,names,default="diagnose.lain",owner="implement"):
    examples={}
    cases=[]
    for mode,title,description in descriptions:
        name=names.get(mode,default)
        examples[name]=source_for(mode)
        graph=routes[mode]
        for flow in graph["flows"]:
            if flow["owner"]==owner:
                flow["fixture"]=name
        cases.append(dict(title=title,description=description,graph=graph))
    return dict(cases=cases,examples=examples,git=True)


def collect_outcomes(guides=False):
    from test_outcomes import OutcomeTest
    test=OutcomeTest("test_composed_routes" if guides else "test_outcome_routes")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The outcome controls must pass before export")
    return guide_cases(test.guides) if guides else outcome_cases(test.routes)


def capacity_cases(graphs):
    from test_chain import BUSY
    return plan_cases(graphs,lambda _:BUSY,(
        ("blocked","Shared queue","Two reviewers occupy both model slots. The earlier scheduler waits for a reply before starting the saved Lain callback. Compare the time since evidence."),
        ("free","Independent callback","Both reviewers are still working. The same saved networks can respond to the endpoint result and the failed check without a model slot.")),
        {},default="busy.lain")


def collect_capacity():
    from test_chain import ChainTest
    test=ChainTest("test_full_team")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The full team controls must pass before export")
    return capacity_cases(test.graphs)


def solo_cases(graphs):
    from test_solo import SOLO, ASK, RETURN
    sources={"saved":SOLO,"ask":ASK,"return":RETURN}
    return plan_cases(graphs,sources.__getitem__,(
        ("saved","One reply","One solver submits a clean check and a Lain plan together. A failed edit wakes a saved repair while the rival still runs."),
        ("ask","Second reply","The same failed edit goes back to the solver. The extra request supplies the same correction."),
        ("return","Missing evidence","The saved network expects a different refutation. It gives the turn back to the solver without using the remaining command.")),
        {"ask":"ask.lain","return":"yield.lain"},default="solo.lain",owner="solver")


def collect_solo():
    from test_solo import SoloTest
    test=SoloTest("test_solo")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The one-author controls must pass before export")
    return solo_cases(test.graphs)


def combine_cases(graphs):
    from test_combine import SOURCE, SERIAL
    return plan_cases(graphs,lambda mode:SERIAL if mode=="serial" else SOURCE,(
        ("both","Two failures","Both checks fail before the scheduler decides again. The saved handler revises one policy with both observations and tries the combined edit."),
        ("pending","Pending rival","The endpoint edit fails while the other verdict is delayed. The combined edit starts immediately after replanning and wins before the pending check returns."),
        ("endpoint","Endpoint wins","The order edit fails first. The endpoint check succeeds after the combined edit reaches verification. The pending check is cancelled."),
        ("order","Order wins","The endpoint edit fails first. The order check succeeds while the combined edit is under verification."),
        ("early","Early success","The first passing check closes the proof. The other check stops and the solver never submits the combined edit."),
        ("serial","Serial control","The same operations run one at a time. Compare Two failures to see the effect of replacing two callbacks with one.")),
        {"serial":"serial.lain"},default="combine.lain",owner="solver")


def collect_combine():
    from test_combine import CombineTest
    test=CombineTest("test_concurrent_learning")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The parallel repair controls must pass before export")
    return combine_cases(test.graphs)


def watch_cases(graphs):
    from test_await import WAIT
    return plan_cases(graphs,lambda _:WAIT,(
        ("during","During planning","The second failure arrives while Lain processes the first. The continued watch receives it and combines the two corrections."),
        ("later","After planning","The order check fails first. Lain keeps watching the endpoint patch while its check finishes. Both failures contribute to the next edit."),
        ("wins","Peer succeeds","The order patch passes while the solver waits for its verdict. Verification ends the search before a third edit.")),
        {},default="await.lain",owner="solver")


def collect_watches():
    from test_await import AwaitTest
    test=AwaitTest("test_existing_jobs")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The continued watch controls must pass before export")
    return watch_cases(test.graphs)


def question_cases(graphs,decisions):
    from test_questions import READINGS, SOURCE
    data=plan_cases(graphs,lambda _:SOURCE,(
        ("add","Missing endpoint","Four hypotheses predict three readings. The singleton splits them evenly. The sign test then identifies a missing endpoint."),
        ("flip","Reversed distance","The same first reading leaves two explanations. The sign test now chooses a different agent."),
        ("reverse","Included endpoint","A singleton of one changes the next question. The long interval rules out a doubled distance."),
        ("halve","Doubled distance","The long interval reveals a doubled distance. Only two of three grants were needed.")),
        {},default="questions.lain")
    # This fixture declares the offer order. Only display measurements
    # recorded by its planner. Never infer a decision from the winning job.
    for mode,graph in graphs.items():
        labels=list(READINGS)
        flows=[f for f in graph["flows"] if f["owner"]=="implement"]
        for flow,state in zip(flows,decisions[mode],strict=True):
            if "trials" in state:
                chosen=state["waves"][0][0]["tool"]
                flow["questions"]=[dict(name=k,cost=v,chosen=k==chosen)
                                   for k,v in zip(labels,state["trials"],strict=True)]
                labels.remove(chosen)
    return data


def collect_questions():
    from test_questions import QuestionTest
    test=QuestionTest("test_select_questions")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The question controls must pass before export")
    return question_cases(test.graphs,test.decisions)


def diagnosis_cases(graphs):
    from test_diagnostics import SOURCE
    data=plan_cases(graphs,lambda _:SOURCE,(
        ("later","Two readings","One result leaves two hypotheses. The saved handler waits for the missing measurement and checks only the survivors."),
        ("early","Decisive reading","One measurement rules out both rivals. The granted edit wins with the other measurement still running."),
        ("team","Delegate repair","Two measurements select a different policy. A new agent gets the evidence and inherited revision."),
        ("solo","Return for repair","The same diagnosis with one model slot returns the revision to its author."),
        ("swap","Different delegate","The offset alone distinguishes the third policy. Follow the new agent and its different instructions."),
        ("unknown","No fit","Every prediction conflicts. Return to the author without choosing a policy."),
        ("refuted","Misleading reading","A consistent hypothesis fails independent verification. Follow the backjump before the author repairs it.")),
        {},default="diagnostics.lain",owner="solver")
    for case in data["cases"]:
        for flow in case["graph"]["flows"]:
            if flow["owner"]=="implement":
                flow["fixture"]="diagnostics.lain"
    return data


def collect_diagnoses():
    from test_diagnostics import DiagnosisTest
    test=DiagnosisTest("test_partial_evidence")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The hypothesis controls must pass before export")
    return diagnosis_cases(test.graphs)


def hedge_cases(graphs):
    from test_hedge import SOURCE, NOW, CALLBACK
    return plan_cases(graphs,lambda mode:{"callback":CALLBACK,"now":NOW}.get(mode,SOURCE),(
        ("now","Queued repair","The first failure releases an edit declared in the original plan. Its rival is still being verified."),
        ("callback","Callback repair","The same failure wakes a saved network to issue the same edit. Compare Launch delay with Queued repair."),
        ("after","Both fail","The second failure releases the queued correction. Follow both signals to their failed checks."),
        ("paced","Measured wait","Lain measures the first trial through its refutation. It gives the competing check that much time before releasing the fallback."),
        ("wins","No extra edit","The competing check succeeds before the wait expires. The queued correction is never started.")),
        {"callback":"callback.lain","now":"immediate.lain"},default="hedge.lain",owner="solver")


def collect_hedges():
    from test_hedge import HedgeTest
    test=HedgeTest("test_scheduling")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The conditional tool controls must pass before export")
    return hedge_cases(test.graphs)


def memory_cases(graphs):
    from test_memory import SOURCE, RECURSIVE
    return plan_cases(graphs,lambda mode:RECURSIVE if mode=="recursive" else SOURCE,(
        ("recursive","Recursive repair","One reply supplies all three operations. After each refutation the solver revises its policy and uses the next grant without a new request."),
        ("reversed","Two revisions","The solver offers the same three edits at every turn. After two failed checks, the inherited rule excludes both earlier edits and selects inclusive distance."),
        ("long","One revision","Adding one fails. A new request inherits the restriction and selects subtraction. The clean check verifies the second edit."),
        ("short","First choice","Adding one passes both range checks. Verification ends the search before any revision.")),
        {"recursive":"recursive.lain"},default="remember.lain",owner="solver")


def collect_memory():
    from test_memory import MemoryTest
    test=MemoryTest("test_remember")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The learned policy controls must pass before export")
    return memory_cases(test.graphs)


def contrast_cases(graphs):
    from test_contrast import SOURCE
    return plan_cases(graphs,lambda _:SOURCE,(
        ("short","Missing endpoint","Both policies predict a singleton of one. The solver tries the smaller edit first. A clean check covers two ranges."),
        ("long","Extra endpoint","The singleton measures two. The same policies now select a replacement before editing the file."),
        ("reversed","Reversed bounds","The singleton measures zero again. A wider range refutes the first edit. The saved alternative receives the remaining budget and repairs the original code.")),
        {},default="contrast.lain",owner="solver")


def collect_contrast():
    from test_contrast import ContrastTest
    test=ContrastTest("test_compare")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The policy comparison controls must pass before export")
    return contrast_cases(test.graphs)


def startup_cases(graphs):
    from test_solo import SOLO
    result=plan_cases(graphs,lambda _:SOLO,(
        ("demand","Wait for source","The solver takes four seconds to answer. The planner starts when the reply supplies its first plan."),
        ("ready","Prepare during reply","The same solver takes four seconds. After one second the scheduler starts preparing the library. Compare the remaining worker wait under Plan timing."),
        ("fast","Fast first reply","The answer arrives before the timer. The worker starts when the solver submits the plan.")),
        {},default="solo.lain",owner="solver")
    result["cases"].append(dict(title="Unused worker",graph=graphs["unused"],
        description="The solver takes long enough to start the planner, then chooses direct trials. The unused worker closes when the solution verifies."))
    return result


def collect_startup():
    from test_solo import SoloTest
    test=SoloTest("test_preparation")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The planner startup controls must pass before export")
    return startup_cases(test.graphs)


def adaptive_cases(graphs):
    from test_chain import ADAPTIVE
    return plan_cases(graphs,lambda _:ADAPTIVE,(
        ("fast","Fast reply","Immediate scripted replies. Compare the last request with the first callback and the 250 ms margin. The author sees the failed check and corrects the edit."),
        ("slow","Slow reply","The same author takes 1.5 seconds per scripted reply. Lain uses the saved network after the same failed check. The analyst remains active through verification.")),
        {},default="adaptive.lain")


def collect_adaptive():
    from test_chain import ChainTest
    test=ChainTest("test_adaptive")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The timed continuation controls must pass before export")
    return adaptive_cases(test.graphs)


def chain_cases(graphs):
    from test_chain import CHAIN, SINGLE, SPENT
    sources={"single":SINGLE,"chain":CHAIN,"spent":SPENT}
    descriptions=[
        ("single","Agent repair","The first callback proposes a patch. When the check fails, the author needs a new request to correct it."),
        ("chain","Saved repair","The first callback saves another network. Follow Continuation 2 back to the refutation and the plan that captured the diagnosis. The analyst is still working."),
        ("spent","Spent grant","The second callback requests a tool already used by the initial plan. The scheduler rejects it. The author repairs the patch directly.")]
    return plan_cases(graphs,sources.get,descriptions,{n:n+".lain" for n in sources})


def collect_chains():
    from test_chain import ChainTest
    test=ChainTest("test_follow_up")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The continuation controls must pass before export")
    return chain_cases(test.graphs)


def inspection_cases(model,direct,learning):
    source=(HERE.parent/"fixtures/inspect.lain").read_text()
    examples={"Model plan":source.replace("(race schedule:using)","(race (network [task label] task))"),
              "Tool plan":source}
    cases=[]
    for graph,title,fixture,description in (
        (model,"Model jobs","Model plan","Two agents inspect the range. The first diagnosis starts the fix while the other investigation is running."),
        (direct,"Direct tools","Tool plan","Lain assigns both inspections to tools. The first result reaches the agent writing the fix while the other tool is still running.")):
        flow,=[f for f in graph["flows"] if f["owner"]=="implement"]
        flow["fixture"]=fixture
        cases.append(dict(title=title,description=description,graph=graph))
    return dict(cases=cases+learning["cases"],examples={**examples,**learning["examples"]},mixed=True)


def collect_inspections():
    from test_promotion import PromotionTest
    test=PromotionTest("test_direct_jobs")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The direct job comparison failed")
    return inspection_cases(*test.inspections,scripted_cases(ASSIGNMENTS,ASSIGNMENT_SOURCES))


def collect_repairs():
    from test_promotion import PromotionTest
    test=PromotionTest("test_repair_while_verifying_a_rival")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The Git comparison failed")
    return repair_cases(*test.repairs,scripted_cases(REPAIRS,())["cases"])


def collect():
    return scripted_cases(CASES,
        ("revise.lain","refine.lain","schedule.lain","check-order.lain","retry-order.lain","restore-order.lain",
         "wake-eager.lain","wake-repair.lain","wake-finding.lain",
         "wake-timeout.lain","wake-reorganize.lain","upon-report.lain","upon-finding.lain"))


def scripted_cases(cases,names):
    results = {}
    fixtures = {(HERE.parent/"fixtures"/name).read_text():name for name in names}

    class Capture(ExploreTest):
        def simulate(self, *args, **kwargs):
            driver, search, events = super().simulate(*args, **kwargs)
            graph, _ = project_graph(search.path/"events.jsonl")
            # Capture only the ordinary sanitized projection. Any code examples
            # displayed come from exact matches with the repository fixtures.
            plans = [row for row in events if row["kind"]=="plan"]
            for flow, plan in zip(graph["flows"],plans,strict=True):
                if "source" in plan:
                    flow["fixture"] = fixtures[plan["source"]]
            results[self._testMethodName] = graph
            return driver, search, events

    suite = unittest.TestSuite(Capture(name) for name in cases)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError("The offline controls must pass before export")
    return dict(cases=[dict(title=title,description=description,graph=results[name])
                       for name,(title,description) in cases.items()],
                examples={name:text for text,name in fixtures.items()})


def collect_opening():
    from test_source_context import OpeningTest
    test=OpeningTest("test_first_request")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The opening context tests must pass before export")
    captions=[("Two readers","Two agents see the same pinned source in different orders. The regression agent sees the test first. The repair agent sees the implementation first."),
              ("Source ready","A scripted solver sees the relevant implementation and test in the first request. It submits a probe and edit together."),
              ("Read unavailable","With source reading unavailable, the same scripted solver first inspects its checkout. It sends the same check and edit in the second request.")]
    return [dict(title=title,description=description,graph=g)
            for (title,description),g in zip(captions,test.graphs,strict=True)]


def collect_sessions():
    return dict(cases=collect_opening(),examples={},git=True)


def competing_case(graph):
    return dict(title="Competing patches",description="One reply proposes a regression and two fixes. Three isolated checkouts run the same assertion. Once the original code fails, the first fully verified fix closes the goal. The other result stays outside the proof.",graph=graph)


def collect_competing():
    from test_promotion import PromotionTest
    test=PromotionTest("test_competing_patches")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The competing patch test must pass before export")
    return dict(cases=[competing_case(test.graphs[0])],examples={},git=True)


def handoff_cases(graphs):
    source="upon-finding.lain"
    captions=[("Share and check","The mapper shares its diagnosis and starts a regression in one reply. The editor sees the finding while the check is still running."),
              ("Share then check","The same team sends a finding in one reply and starts the same regression in the next. The editor can act as soon as the finding arrives.")]
    cases=[]
    for (title,description),graph in zip(captions,graphs,strict=True):
        plan,=[flow for flow in graph["flows"] if flow["owner"]=="implement"]
        plan["fixture"]=source
        cases.append(dict(title=title,description=description,graph=graph))
    return dict(cases=cases,examples={source:(HERE.parent/"fixtures"/source).read_text()},git=True)


def collect_handoffs():
    from test_promotion import PromotionTest
    test=PromotionTest("test_share_while_checking")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The paired finding test must pass before export")
    return handoff_cases(test.handoffs)


PROVIDER_CHECKS=("test_withdraw_one_provider","test_withdraw_last_provider","test_providers_settle")


def provider_cases(graphs):
    examples={"One supplier":provider_plan(single=True),"upon-any.lain":provider_plan(),
              "Withdrawal plan":provider_plan(withdraw=True),"Reports plan":provider_plan(settle=True)}
    captions=[
        ("Mapper only","One supplier","The counter publishes a diagnosis right away. The edit still waits for the mapper’s five-second reply."),
        ("Either diagnosis","upon-any.lain","The same five requests start. The counter’s finding releases the edit while the mapper is still working. Select Waiting job and then Start on finding."),
        ("One withdrawn","Withdrawal plan","The parent withdraws the mapper. The counter can still supply the evidence the editor needs."),
        ("Both withdrawn","Withdrawal plan","The second withdrawal closes the editor’s last path. The parent repairs the issue using the existing regression."),
        ("Both reports","Reports plan","Neither helper proposes an edit. The editor receives both reports after both helpers finish.")]
    cases=[]
    for (title,name,description),graph in zip(captions,graphs,strict=True):
        plan,=[flow for flow in graph["flows"] if flow["owner"]=="implement"]
        plan["fixture"]=name
        cases.append(dict(title=title,description=description,graph=graph))
    return dict(cases=cases,examples=examples,providers=True)


def collect_providers():
    from test_promotion import PromotionTest
    test=PromotionTest("test_either_diagnosis")
    graphs={}

    class Capture(ExploreTest):
        def simulate(self,*args,**kwargs):
            driver,search,events=super().simulate(*args,**kwargs)
            graphs[self._testMethodName]=project_graph(search.path/"events.jsonl")[0]
            return driver,search,events

    suite=unittest.TestSuite([test,*(Capture(name) for name in PROVIDER_CHECKS)])
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError("The provider checks must pass before export")
    return provider_cases([*test.providers,*(graphs[name] for name in PROVIDER_CHECKS)])


def collect_git():
    """Only the fixed temporary Git test supplies these public projections."""
    from test_explore import SPLIT
    from test_promotion import PromotionTest

    test=PromotionTest("test_mapper_patch_before_probe")
    if not unittest.TextTestRunner(verbosity=2).run(test).wasSuccessful():
        raise RuntimeError("The Git control must pass before export")
    captions=[("Cold interpreter","The clock includes launch of the trusted interpreter and a private planner."),
              ("Reused interpreter","An idle interpreter opens a new goal world with fresh proof tickets and a new private planner.")]
    cases=[]
    for (title,intro),graph in zip(captions,test.graphs[:2],strict=True):
        # The test checks the exact source before releasing either graph.
        plan,=[flow for flow in graph["flows"] if flow["owner"]=="implement"]
        plan["fixture"]="Mapper plan"
        description=intro+" The mapper edits a local file before the regression arrives. Two new copies test the original tree and the frozen patch."
        cases.append(dict(title=title,description=description,graph=graph))
    cases.append(dict(title="One turn",description="A single solver supplies a probe and an edit together. The check on the original code starts before the edit is frozen. A separate copy tests the patch.",graph=test.graphs[2]))
    cases.append(dict(title="Reuse command",description="A private assertion fails. The solver submits its reference alongside the edit. Two independent copies run the original command again to verify both goals.",graph=test.graphs[3]))
    review=PromotionTest("test_verifier_starts_on_proposal")
    if not unittest.TextTestRunner(verbosity=2).run(review).wasSuccessful():
        raise RuntimeError("The dependent verifier must pass before export")
    graph,=review.graphs
    plan,=[flow for flow in graph["flows"] if flow["owner"]=="implement"]
    plan["fixture"]="upon-proposal.lain"
    source=(HERE.parent/"fixtures"/plan["fixture"]).read_text()
    extra=dict(title="Review on proposal",description="The original regression agent stays busy. A new reviewer sees a frozen patch and submits a check. Two fresh copies test the original code and the edit.",graph=graph)
    return dict(cases=cases+collect_opening()+[extra],examples={"Mapper plan":SPLIT,plan["fixture"]:source},git=True)


def render(data):
    web = HERE/"web"
    template = (web/"controls.html").read_text()
    repositories=("a temporary Git repository for the first two cases, then simulated repositories" if data.get("providers") or data.get("mixed")
                  else "a temporary Git repository" if data.get("git") else "simulated repositories")
    template = template.replace("<!--REPOSITORIES-->",repositories)
    for marker, file in [("/*STYLES*/","style.css"),("/*GRAPH*/","graph.js")]:
        template = template.replace(marker,(web/file).read_text())
    payload = json.dumps(data,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    return template.replace("/*DATA*/",payload)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,help="New local HTML file")
    modes=parser.add_mutually_exclusive_group()
    for option,loader,description in (
        ("git",collect_git,"Run the local Git controls with fixed operations"),
        ("sessions",collect_sessions,"Trace interpreter acquisition, proof preparation and fresh goal worlds"),
        ("competing",collect_competing,"Check two real patches alongside one regression in temporary Git trees"),
        ("handoffs",collect_handoffs,"Compare publishing a finding with and before a check in temporary Git trees"),
        ("routes",collect_routes,"Replay two evidence orders through the same Lain routing experiment"),
        ("repairs",collect_repairs,"Compare immediate and bounded repair with another check in progress"),
        ("inspections",collect_inspections,"Compare model and direct tool jobs on the same Git tree"),
        ("outcomes",collect_outcomes,"Follow a command exit into a parent continuation or a sibling job"),
        ("guides",lambda:collect_outcomes(True),"Compare Lain instructions, a saved route and recovery by an agent"),
        ("chains",collect_chains,"Follow a diagnosis and a refutation through successive Lain continuations"),
        ("adaptive",collect_adaptive,"Compare last reply and callback times before choosing who repairs a refuted edit"),
        ("capacity",collect_capacity,"Follow two callbacks while all model slots are busy"),
        ("solo",collect_solo,"Compare one author repairing a failure with a saved network or another reply"),
        ("contrast",collect_contrast,"Compare two isolated Lain policies on one observation and recover after a refutation"),
        ("memory",collect_memory,"Follow two revisions from failed checks into later plans"),
        ("combine",collect_combine,"Follow concurrent checks and revisions supported by multiple observations"),
        ("watch",collect_watches,"Follow a sibling verdict across a planning step"),
        ("hedge",collect_hedges,"Compare a queued repair against waiting for another planning step"),
        ("diagnostics",collect_diagnoses,"Compare hypotheses on independent concurrent measurements"),
        ("questions",collect_questions,"Select the next measurement from competing predictions"),
        ("solo-startup",collect_startup,"Inspect planner startup during an outstanding reply and unused reservations"),
        ("continuations",lambda:scripted_cases(CONTINUATIONS,CONTINUATION_SOURCES),"Trace a saved Lain network from the first report to verification"),
        ("preparation",lambda:scripted_cases(PREPARATION,("continue-work.lain",)),"Inspect the time spent starting a planner, preparing a world and evaluating a plan"),
        ("providers",collect_providers,"Compare alternative providers, withdrawal and settlement")):
        modes.add_argument("--"+option,action="store_const",dest="collect",const=loader,help=description)
    parser.set_defaults(collect=collect)
    args=parser.parse_args()
    path=args.out
    if path.exists():
        parser.error("Choose a new file to keep existing evidence intact")
    page=render(args.collect())
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x",encoding="utf-8") as out:
        out.write(page)
    print(path)
