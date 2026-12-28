"""Observer projections must remain anonymous under untrusted model and shell output."""
import json
from pathlib import Path
import tempfile
import unittest

from observe_pilot import project, records, arm, page, watch, feedback, snapshot


def event(kind, role="left", **data):
    return dict(kind=kind,role=role,seconds=1.5,raw="never-publish",**data)


class ObservationTest(unittest.TestCase):
    def test_planner_delivery_overlap_and_dispatch_follow_journal_links(self):
        events=[]
        def emit(k,r="architect",**fields):
            events.append(dict(t=10*len(events),k=k,r=r,**fields))
            return len(events)-1
        note=emit("evidence","left",peerNote=True,readers=["left","architect"])
        emit("evidence","right",peerNote=True,readers=["right","architect"])
        signal=emit("intent","left",action="signal",noteIndex=note)
        jump=emit("backjump","right")
        failed=emit("evidence","right",refutedBy=jump)
        prior=emit("order","goal",signalActions=[signal])
        a=emit("request","left",grant=prior)
        request=emit("request",grant=prior,consult=True)
        b=emit("request","right",grant=prior)
        emit("context",request=request,evidence=[note,failed])
        emit("model_reply","left",request=a)
        emit("model_reply","right",request=b)
        emit("model_reply",request=request)
        change=emit("intent",action="revise")
        emit("order","goal",status="scheduled")
        order=emit("order",intent=change,status="scheduled")
        emit("request","late",grant=prior)
        tool=emit("request","tool",grant=order)
        worker=emit("request","left",grant=order)
        facts=feedback(events)
        self.assertEqual((facts["addressed"],facts["delivered"]),(2,1))
        review,=facts["consultations"]
        self.assertEqual(review["signals"],[signal])
        self.assertEqual(review["notes"],[note])
        self.assertEqual(review["deliveryMs"],[90])
        self.assertEqual(review["backjumpMs"],[60])
        self.assertEqual(review["overlapMs"],40)
        self.assertEqual(review["dispatched"],[tool,worker])
        self.assertEqual(review["newWorkers"],["tool"])
        self.assertEqual(feedback(events[:tool])["consultations"][0]["dispatched"],[])
        self.assertEqual(feedback(events[:9])["delivered"],0)
        events[order]["status"]="invalid"
        self.assertEqual(feedback(events)["consultations"][0]["dispatched"],[])

    def test_retired_consultation_cannot_claim_a_later_revision(self):
        rows=[dict(t=0,k="request",r="architect",consult=True),
              dict(t=1,k="retired",r="architect",request=0),
              dict(t=2,k="request",r="architect"),
              dict(t=3,k="model_reply",r="architect",request=2),
              dict(t=4,k="intent",r="architect",action="revise")]
        review,=feedback(rows)["consultations"]
        self.assertEqual(review["result"],"retired")
        self.assertNotIn("action",review)

    def test_review_separates_spent_grants_from_requested_credits(self):
        def replay(**fields):
            decision = dict(status="scheduled", observations=dict(remaining=0), remaining=0,
                            offer=dict(credits=["never-publish"]*2), issued=[])
            decision.update(fields)
            return project([event("order", "goal", elapsed=.01, decision=decision)], 0)[0]
        self.assertEqual(replay()["atLimit"], 2)
        self.assertNotIn("never-publish", json.dumps(replay()))
        self.assertEqual(replay(offer=dict(credits=[]))["atLimit"], 0)
        self.assertNotIn("atLimit", replay(observations=dict(remaining=1), issued=[dict(role="tool")]))
        self.assertNotIn("atLimit", replay(status="exhausted"))
        for bad in (dict(issued=[dict(role="tool")]), dict(remaining=1), dict(remaining=False),
                    dict(observations=dict(remaining=False)), dict(offer=dict(credits="private"))):
            with self.assertRaises(ValueError):
                replay(**bad)

    def test_citation_requires_visible_support_on_delivery(self):
        source = event("evidence",category="shell",ref="source-id",readers=["left","tool"])
        note = event("evidence",category="citation",ref="note-id",readers=["left","tool"],
                     cites=["source-id"])
        def replay(refs):
            return project([source,note,event("model_request","tool",id="request"),
                            event("context","tool",request="request",
                                  projection=dict(ids=refs,version=1,tokens=123))],0)
        view = replay(["source-id","note-id"])
        self.assertEqual(view[1]["supports"],[0])
        self.assertEqual(view[-1]["evidence"],[0,1])
        self.assertNotRegex(json.dumps(view),"source-id|note-id|never-publish")
        for refs in (["note-id"],["note-id","source-id"]):
            with self.assertRaises(ValueError):
                replay(refs)
        for refs in ([],["absent"],["note-id"],["source-id","source-id"]):
            with self.assertRaises(ValueError):
                project([source,dict(note,cites=refs)],0)
        with self.assertRaises(ValueError):
            project([dict(source,readers=["left"]),note],0)

    def test_private_diagnosis_shows_only_its_observed_category(self):
        item = event("evidence",category="diagnostic",ref="hidden",readers=["left"],
                     fault="invalid-action",observation=2)
        entry = dict(id=2,source="left",kind="invalid-action",ms=1)
        def order(row):
            return event("order","goal",elapsed=.001,decision=dict(status="scheduled",
                         observations=dict(timeline=[dict(id=1,source="session",kind="open",ms=0),row])))
        result = project([item,order(entry),order(entry)],0)
        self.assertEqual(result[0]["fault"],"invalid-action")
        self.assertEqual([x.get("diagnostics") for x in result],[None,[0],[0]])
        self.assertNotIn("hidden",str(result))
        self.assertNotIn("never-publish",str(result))
        for bad in (dict(item,fault="private-value"),dict(item,readers=["right"]),
                    dict(item,category="shell"),dict(item,observation=1)):
            with self.assertRaises(ValueError):
                project([bad,order(entry)],0)
        for bad in (dict(entry,source="right"),dict(entry,kind="cut-action"),dict(entry,exit=0)):
            with self.assertRaises(ValueError):
                project([item,order(bad)],0)
        with self.assertRaises(ValueError):
            project([item,item],0)
        with self.assertRaises(ValueError):
            project([order(entry)],0)

    def test_wrapped_is_a_flag_only_on_admitted_actions(self):
        item = event("intent",action="inspect",wrapped=True)
        self.assertIs(project([item],0)[0]["wrapped"],True)
        for change in (dict(action="invalid"),dict(wrapped="private")):
            with self.assertRaises(ValueError):
                project([dict(item,**change)],0)

    def test_receipt_cost_is_scoped_to_the_next_visible_event(self):
        def receipt(op,duration):
            return event("receipt","inference",op=op,elapsed=duration,value="private")
        rows = [event("opened"),receipt("shell",.120001),receipt("shell",.1),
                event("effect"),receipt("never-publish",.07),event("launched"),
                receipt("arrival",.125),event("released")]
        view = project(rows,4)
        self.assertNotIn("resumes",view[0])
        self.assertEqual(view[1]["resumes"],dict(shell=[2,220001,120001],other=[1,70000,70000]))
        self.assertEqual(view[2]["resumes"],dict(arrival=[1,125000,125000]))
        self.assertNotRegex(json.dumps(view),"private|never-publish|value")
        for n in range(len(rows)+1):
            before = project(rows[:n],4)
            self.assertEqual(before,view[:len(before)])
        for cost in [False,-1.,float("nan"),float("inf"),2]:
            with self.assertRaises(ValueError):
                project([receipt("shell",cost)],4)

    def test_dispatch_timing_tracks_one_team_without_revealing_selection_keys(self):
        prefix = [event("model_request","architect",id="a"),
                  event("model_reply","architect",request="a"),
                  event("direct","architect",workers=["tool","left"])]
        for n in (1,3):
            replies = [event("receipt","architect",op="opening",value="hidden",elapsed=.125)
                       for _ in range(n)]
            launches = [dict(event("launched",r),seconds=2.0) for r in ("tool","left")]
            rows = prefix+replies+launches
            view = project(rows,0)
            self.assertEqual(view[3]["dispatch"],dict(author=1,delay=500,receipts=n,processing=n*125))
            self.assertNotIn("dispatch",view[4])
            self.assertNotRegex(json.dumps(view),"hidden|never-publish|value")
            for i in range(len(rows)):
                seen = project(rows[:i],0)
                self.assertEqual(view[:len(seen)],seen)
        with self.assertRaises(ValueError):
            project(prefix+[dict(replies[0],elapsed=1)]+launches,0)

    def test_withdrawal_does_not_spend_the_workspace_grant(self):
        private = "private-container"
        opening = event("opened",containers={"left":private})
        waiting = [opening,event("launched"),event("withdraw",op="shell")]
        close = event("release-requested",busy=True,container=private)
        discard = event("arrived",exit=137,output="private-result")
        release = event("released",containers={},grants={})
        rows = waiting+[event("launched","right"),close,discard,release]
        for i,e in enumerate(rows):
            e["seconds"] = i*.125
        view = project(rows,0)
        self.assertEqual([x["k"] for x in view],
                         ["opened","launched","withdraw","launched","closing","discard","released"])
        self.assertEqual(view[4]["withdrawal"],2)
        self.assertEqual((view[5]["closeStart"],view[5]["exit"]),(4,137))
        self.assertEqual(view[-1],dict(t=750,k="released",r="left",previous=5,withdrawal=2,
                                       closeStart=4,discard=5,releaseMs=250,afterWithdrawalMs=500))
        for n in range(len(rows)):
            self.assertEqual(project(rows[:n],0),view[:n])
        self.assertNotRegex(json.dumps(view),"private|never-publish|container|grants")
        for extra in [[dict(close,container="other")],[dict(close,busy=False)],[close,release],
                      [close,discard,discard],[close,discard,dict(release,grants={"left":1})],
                      [close,discard,dict(release,containers={"right":private})],[event("launched")]]:
            with self.assertRaises(ValueError):
                project(waiting+extra,0)

    def test_idle_cleanup_and_ordinary_arrival_are_distinct(self):
        rows = [event("launched"),event("arrived",exit=0),event("evidence",ref="x",readers=["left"]),
                event("output",ref="x",exit=0,stdout=1,stderr=0),event("release-requested",busy=False),
                event("released")]
        view = project(rows,0)
        self.assertEqual([x["k"] for x in view],["launched","evidence","output","closing","released"])
        self.assertEqual(view[-1]["closeStart"],3)
        self.assertNotIn("discard",view[-1])
        self.assertNotIn("withdrawal",view[-1])
        with self.assertRaises(ValueError):
            project([rows[-2],rows[1]],0)

    def test_author_instruction_is_private_even_with_other_launches(self):
        direct = event("direct","architect",workers=["left","tool"],assigned=["left"],notes="private")
        rows = [event("model_request","architect",id="a"),event("model_reply","architect",request="a"),
                direct,event("launched"),event("launched","tool"),
                event("evidence",category="shell",ref="x",readers=["left"],assignment=True),
                event("output",ref="x",exit=0,stdout=1,stderr=0),
                event("model_request",id="worker"),
                event("context",request="worker",projection=dict(tokens=9,version=1,ids=["x"]))]
        view = project(rows,0)
        self.assertEqual(view[5]["assignedBy"],2)
        self.assertEqual(view[-1]["evidence"],[5])
        self.assertNotRegex(json.dumps(view),"private|never-publish|notes")
        for targets in ["left",[],["left","left"],["right"],[{}]]:
            with self.assertRaises(ValueError):
                project(rows[:2]+[dict(direct,assigned=targets)],0)
        for change in (dict(assignment=False),dict(readers=["left","tool"]),dict(category="peer"),
                       dict(role="tool",readers=["tool"])):
            with self.assertRaises(ValueError):
                project(rows[:5]+[dict(rows[5],**change)],0)
        with self.assertRaises(ValueError):
            project(rows[:-2]+[dict(e,role="tool") for e in rows[-2:]],0)

    def test_opening_proposal_needs_the_actual_tool_tickets(self):
        prefix = [event("model_request","architect",id="a"),
                  event("model_reply","architect",request="a"),
                  event("direct","architect",workers=["left"],proposal=True,source="secret")]
        order = event("order","architect",elapsed=.1,
                      decision=dict(status="scheduled",issued=[dict(role="right")]))
        rows = prefix+[event("launched"),order,event("model_request","right",id="r"),
                       event("evidence",ref="x",readers=["left"],category="shell"),
                       event("output",ref="x",exit=0,stdout=1,stderr=0),
                       event("model_reply","right",request="r")]
        view = project(rows,0)
        self.assertEqual(view[4]["intent"],2)
        self.assertEqual(view[5]["pendingTools"],[3])
        self.assertEqual(view[7]["pendingModels"],[5])
        self.assertNotRegex(json.dumps(view),"secret|never-publish")
        with self.assertRaises(ValueError):
            project(prefix+[order],0)
        with self.assertRaises(ValueError):
            project(prefix+[event("launched"),dict(order,decision=dict(status="scheduled",
                    issued=[dict(role="left")]))],0)
        with self.assertRaises(ValueError):
            project(prefix[:2]+[dict(prefix[2],proposal="secret")],0)

    def test_direct_opening_links_only_named_tools(self):
        prefix = [event("model_request","architect",id="a"),
                  event("model_reply","architect",request="a")]
        direct = event("direct","architect",workers=["left","tool"],command="hidden")
        launches = [event("launched",r) for r in ("tool","right","left")]
        projected = project(prefix+[direct]+launches,0)
        self.assertEqual(projected[2]["workers"],["left","tool"])
        self.assertEqual([r.get("intent") for r in projected[3:]],[2,None,2])
        self.assertNotRegex(json.dumps(projected),"hidden|never-publish|command")
        for invalid in [[], ["left","left"], ["tool","architect"], ["other"], "tool"]:
            with self.assertRaises(ValueError):
                project(prefix+[dict(direct,workers=invalid)],0)
        for invalid in [[direct],prefix+[dict(direct,role="left")],prefix+[direct,direct]]:
            with self.assertRaises(ValueError):
                project(invalid,0)

    def test_addressed_signal_is_separate_from_delivery(self):
        note = event("evidence",category="peer",readers=["left","tool"],ref="private-ref")
        action = event("intent",action="signal",note="private-ref",after="signal-ref")
        sent = [note,event("signal",id="signal-ref",name="secret-label"),action]
        def delivered(role):
            return [event("model_request",role,id="request"),
                    event("context",role,request="request",projection=dict(
                        ids=["private-ref"],version=1,tokens=90))]
        view = project(sent+delivered("tool"),0)
        self.assertEqual(view[0],dict(k="evidence",t=1500,r="left",item=1,
                                      peerNote=True,readers=["left","tool"]))
        self.assertEqual(view[1]["noteIndex"],0)
        self.assertEqual(view[-1]["evidence"],[0])
        self.assertNotRegex(json.dumps(view),"private-ref|secret-label|never-publish|signal-ref")
        for broken in (sent+delivered("late"), [note,dict(action,action="submit")],
                       [note,dict(action,role="tool")],[dict(note,category="shell"),action],
                       [note,action,action],[dict(note,readers=["tool","left"])],
                       [dict(note,readers=["left","tool","tool"])]):
            with self.assertRaises(ValueError):
                project(broken,0)

    def test_signal_with_action_has_independent_links(self):
        note = event("evidence",category="peer",readers=["left","tool"],ref="private-ref")
        signal = event("signal",id="private-id",name="secret-label")
        action = event("intent",action="inspect+revise",attached=True,note="private-ref",after="private-id")
        board = [dict(id=1,source="left",kind="signal-secret-label",ms=1)]
        order = event("order",elapsed=.1,decision=dict(status="scheduled",issued=[],
                      observations=dict(timeline=board)))
        rows = [note,signal,action,event("launched"),order]
        view = project(rows,0)
        self.assertEqual(view[1]["noteIndex"],0)
        self.assertIs(view[1]["attached"],True)
        self.assertEqual(view[2]["intent"],1)
        self.assertEqual(view[3]["intent"],1)
        self.assertEqual(view[3]["signalActions"],[1])
        self.assertNotRegex(json.dumps(view),"private|secret|never-publish")
        for bad in [dict(action,after="other"),dict(action,attached="yes"),dict(action,action="invalid"),
                    dict(action,action="signal"),dict(action,note="bad")]:
            with self.assertRaises(ValueError):
                project([note,signal,bad],0)

    def test_turn_setup_uses_only_opening_times(self):
        begin = event("opening","goal",timing=dict(configure=1000000,prepare=2000000,sample=3000000))
        def boot(**times):
            return event("preparation","goal",timing={"open-ns":3000000,"text":"secret",**times})
        def order(**extra):
            return event("order","goal",decision=dict(status="scheduled",**extra),elapsed=0.25)
        serial = boot(**{"turns-ns":3456000})
        prepare = boot(**{"preparing-turns":True})
        actual = {"turns-ns":399000000,"turn-wait-ns":10001000,"path":"secret"}
        first = order(**{"turn-setup":actual})
        feed = [event("runtime","architect",elapsed=1.5),begin,prepare,first,order()]
        view = project(feed,0)
        self.assertEqual(len(view),3)
        self.assertEqual(view[1]["turnSetup"],dict(duration=399, wait=10, port=3, runtime=1500,
                                                   program=6, **{"from":0}))
        self.assertNotIn("secret",json.dumps(view))
        self.assertNotIn("turnSetup",view[2])
        self.assertEqual(view[:1],project(feed[:3],0))
        self.assertEqual(project([serial,order()],0)[0]["turnSetup"],dict(duration=3,port=3))
        combined = order(**{"turn-setup":actual,
                            "phases-ns":{"extend":4000000,"connect":2000000}})
        row, = project([prepare,combined],0)
        self.assertEqual(row["turnSetup"],dict(duration=399,wait=10,port=3))
        self.assertEqual(row["connectMs"],2)
        self.assertEqual(row["wakeMs"],4)
        for invalid in ([serial,first], [first], [prepare,first,first],
                        [prepare,order(**{"turn-setup":{"turns-ns":100}})],
                        [prepare,order(**{"turn-setup":{**actual,"turn-wait-ns":250000001}})],
                        [prepare,order(**{"turn-setup":{**actual,"turns-ns":True}})]):
            with self.assertRaises(ValueError):
                project(invalid,0)

    def test_signal_links_use_receipts_and_expire_with_window(self):
        def board(rows):
            return event("order","goal",elapsed=0.1,decision=dict(status="scheduled",
                         observations={"timeline":rows[-8:]}))
        def message(ref):
            return [event("signal",id=ref,name="secret-hypothesis"),
                    event("intent",after=ref,action="signal")]
        opened = dict(id=1,source="session",kind="open")
        first = dict(id=2,source="left",kind="signal-secret-hypothesis",ms=1)
        second = dict(first,id=3)
        rows = [opened,first,second]
        events = [board([opened]), *message("one"), *message("two"), board(rows), board(rows)]
        for i in range(4,12):
            rows.append(dict(id=i,source="session",kind="timer",ms=i))
            events.append(board(rows))
        shown = project(events,0)
        self.assertEqual(shown[3]["signalActions"],[1,2])
        self.assertEqual(shown[4]["signalActions"],[1,2])
        self.assertEqual(shown[-2]["signalActions"],[2])
        self.assertNotIn("signalActions",shown[-1])
        self.assertNotIn("secret-hypothesis",json.dumps(shown))
        self.assertEqual(shown[:2],project(events[:3],0))
        with self.assertRaises(ValueError):
            project(events[:6]+[board([opened,dict(first,source="right"),second])],0)

    def test_signal_links_require_the_matching_board(self):
        receipt = event("signal",id="private",name="refutation")
        intent = event("intent",action="signal",after="private")
        def order(role="left",kind="signal-refutation",index=2):
            timeline = [dict(id=index-1,source="session",kind="open"),
                        dict(id=index,source=role,kind=kind)]
            return event("order","goal",elapsed=0.1,decision=dict(status="scheduled",
                         observations={"timeline":timeline}))
        for trace in ([intent,order()], [receipt,dict(intent,after="other"),order()],
                      [receipt,intent,order("right")], [receipt,intent,order(kind="refutation")],
                      [receipt,intent,order(index=7)]):
            self.assertNotIn("signalActions",project(trace,0)[-1])
        trace = [receipt,event("intent","right",action="yield"),intent,order()]
        shown = project(trace,0)
        self.assertEqual(shown[-1]["signalActions"],[1])
        self.assertNotIn("private",json.dumps(shown))

    def test_callback_connection_lifetime(self):
        def wake(setup, again=True, reused=True):
            phases = {"extend":4000000, "private":"secret"}
            if setup is not None:
                phases["connect"] = setup
            d = {"status":"scheduled", "phases-ns":phases, "resample":again, "reused":reused}
            return event("order","goal",elapsed=0.01,decision=d)
        rows = project([wake(None), wake(1400000), wake(0), wake(0,False),
                        wake(1200000,reused=False), wake(0)], 0)
        self.assertNotIn("secret", json.dumps(rows))
        self.assertNotIn("connected", rows[0])
        self.assertEqual(rows[1]["connectMs"], 1)
        self.assertEqual([e.get("connectedAt") for e in rows], [None,None,1,1,None,4])
        self.assertTrue(all(r["wakeMs"]==4 for r in rows))
        for bad in [wake(0,reused=False), wake(-1), wake(4000001), wake(False)]:
            with self.assertRaises(ValueError):
                project([bad], 0)

    def test_strategy_links_and_private_briefs(self):
        def order(status="scheduled", **fields):
            return event("order","goal",elapsed=0.1,decision=dict(status=status,**fields))
        first = [dict(op="load", source="hidden rule")]
        rows = project([order(retained=first, brief={"private":"hidden"}, trials=[["hidden"],[]]),
                        order("invalid", retained=[], brief={"private":True}),
                        order(retained=first), order(retained=first+[dict(op="rewrite",source="hidden")]),
                        order(retained=[]), order()], 0)
        self.assertNotIn("hidden", json.dumps(rows))
        self.assertNotIn("private", json.dumps(rows))
        self.assertEqual([r.get("priorStrategy") for r in rows], [None,None,0,0,3,4])
        self.assertEqual([r.get("strategySize") for r in rows], [1,None,None,2,0,None])
        self.assertEqual([r.get("briefed") for r in rows], [True,None,None,None,None,None])
        self.assertEqual(rows[0]["trialCount"], 2)
        for bad in [dict(brief="hidden"),dict(brief={}),dict(trials=[[]]*13),dict(retained=[{}]*17)]:
            with self.assertRaises(ValueError):
                project([order(**bad)], 0)

    def test_only_bounded_worker_durations_are_public(self):
        clock = {"elapsed-ms":1200,"remaining-ms":300,"workers":{"left":{"model-ms":0},"tool":{}}}
        decision = dict(status="scheduled", observations={})
        order = event("order","goal",decision=decision,elapsed=0.1)
        self.assertNotIn("clock",project([order],0)[0])
        decision["observations"]["clock"] = clock
        self.assertEqual(project([order],0)[0]["clock"],
                         dict(elapsed=1200,remaining=300,workers=[{"r":"left","model-ms":0}]))
        planner={"model-ms":300,"last-model-ms":700}
        decision["observations"]["clock"] = dict(clock,workers={"architect":planner})
        self.assertEqual(project([order],0)[0]["clock"]["workers"],[dict(r="architect",**planner)])
        decision["observations"]["clock"] = dict(clock,workers={"architect":{"tool-ms":0}})
        with self.assertRaises(ValueError):
            project([order],0)
        for workers in ({"private":{}},{"left":{"private":1}},{"tool":{"last-model-ms":1201}},
                        {"left":{"model-ms":-1}},{"left":{"tool-ms":True}}):
            decision["observations"]["clock"] = dict(clock,workers=workers)
            with self.assertRaises(ValueError):
                project([order],0)

    def test_release_links_are_bound_to_one_live_lease(self):
        job = event("model_request", id="private", lease=[5071,"left"])
        decision = dict(status="scheduled", cancel=[[5071,"left"]], idle=0, observations=dict(capacity=1))
        stop = event("order","goal",decision=decision,elapsed=0.1)
        done = event("retired", request="private", lease=[5071,"left"])
        fresh = event("model_request", id="other", lease=[5080,"left"])
        view = project([job,stop,done,fresh],0)
        self.assertEqual((view[1]["stops"],view[2]["stop"],view[2]["request"]), ([0],1,0))
        self.assertEqual((view[1]["capacity"],view[1]["idle"]), (1,0))
        self.assertNotIn("5071",json.dumps(view))
        self.assertNotIn("private",json.dumps(view))
        for rows in ([stop], [job,stop,stop], [job,stop,done,fresh,stop],
                     [job,stop,dict(done,kind="model_reply")], [job,stop,dict(done,lease=[5080,"left"])],
                     [job,stop,done,done], [job,dict(stop,decision=dict(decision,idle=2))]):
            with self.assertRaises(ValueError):
                project(rows,0)

    def test_sample_timer_includes_decision_and_ignores_replay_offset(self):
        order = event("order","goal",elapsed=.125,decision={"alarm":True,"from-sample":True,
            "wake-ms":200,"status":"scheduled","observations":{"turn":7,
            "clock":{"elapsed-ms":1375,"remaining-ms":3000,"workers":{}}}})
        timer = dict(event("timer","goal",delay=200,turn=7),seconds=1.580)
        armed,fired = project([order,timer],500)
        self.assertTrue(armed["fromSample"])
        self.assertNotIn("awaitIdle",armed)
        wait = dict(order,decision={**order["decision"],"await-idle":True})
        self.assertTrue(project([wait,timer],500)[0]["awaitIdle"])
        self.assertEqual(fired["lagMs"],5)
        self.assertEqual(fired["origin"],0)
        for change in ({"from-sample":1},{"alarm":False},{"from-sample":"secret"},
                       {"await-idle":1},{"await-idle":False},{"await-idle":"secret"}):
            with self.assertRaises(ValueError):
                project([dict(order,decision={**order["decision"],**change})],0)

    def test_one_timer_per_accepted_order(self):
        order = event("order", "goal", decision={"alarm": True, "wake-ms": 200,
                      "observations": {"turn": 7}, "status": "scheduled"}, elapsed=0.1)
        fired = event("timer", "goal", delay=200, turn=7)
        plain = event("order", "goal", decision={"status": "scheduled"}, elapsed=0.2)
        armed, wake = project([order, fired], 0)
        self.assertEqual(armed["alarm"], 200)
        self.assertEqual(wake, dict(k="timer", r="goal", delay=200, t=1500, previous=0,
                                    origin=0, outstanding=[]))
        pending = event("model_request", id="private")
        self.assertEqual(project([order,pending,fired],0)[-1]["outstanding"], [1])
        done = event("model_reply", request="private")
        self.assertEqual(project([order,pending,done,fired],0)[-1]["outstanding"], [])
        start = event("launched", command="never-publish")
        stop = event("withdraw", op="shell")
        mixed = project([order,pending,start,event("launched","right"),stop,fired],0)
        self.assertEqual(mixed[-1]["tools"], [3])
        self.assertEqual(mixed[-1]["outstanding"], [1])
        self.assertNotIn("never-publish", json.dumps(mixed))
        self.assertNotIn("tools", project([order,start,stop,fired],0)[-1])
        for rows in ([fired], [order, fired, fired], [order, plain, fired],
                     [order, dict(fired, turn=8)], [order, dict(fired, delay=1)],
                     [order, dict(fired, role="left")]):
            with self.assertRaises(ValueError):
                project(rows, 0)

    def test_private_backjump_links(self):
        events = [event("checked", passed=False, digest="secret"),
                  event("backjump", supports=1, digest="secret"),
                  event("pruned", "right", digest="secret"),
                  event("pruned", "tool", digest="unrelated")]
        rows = project(events, 0)
        self.assertNotIn("secret", json.dumps(rows))
        self.assertEqual((rows[1]["rejected"],rows[1]["supports"],rows[2]["learned"]), (0,1,1))
        self.assertNotIn("learned", rows[3])
        self.assertNotIn("rejected", project([events[1]],0)[0])

    def test_preparation_reports_only_timing_and_reservation(self):
        prep = {"startup-ns": 1234567, "prepared-ns": 987654321, "reserved": True,
                "private": "never-publish"}
        d = dict(status="scheduled", renewed=False, preparation=prep)
        journal = [event("order", "goal", decision=d, elapsed=0.1)]
        row, = project(journal, 0)
        self.assertIs(row["renewed"], False)
        self.assertEqual(row["startup"], dict(wait=1, library=988, reserved=True))
        self.assertNotIn("never-publish", json.dumps(row))
        for field, value in [("reserved", 1), ("startup-ns", -1), ("prepared-ns", "private")]:
            d["preparation"] = {**prep, field:value}
            with self.assertRaises(ValueError):
                project(journal, 0)
        d.update(preparation=prep, renewed="private")
        with self.assertRaises(ValueError):
            project(journal, 0)

    def test_reconstruction_timing_is_scoped_to_its_next_startup(self):
        def order(**fields):
            return event("order","goal",elapsed=1.5,decision=dict(status="scheduled",**fields))
        renew = order(renewed=True,restoring=True)
        timing = {"reserved":True,"startup-ns":0,"prepared-ns":300000,
                  "restore-ns":11234567890,"restore-wait-ns":0,"source":"private"}
        after = order(preparation=timing)
        view = project([renew,event("backjump"),after,after],0)
        self.assertTrue(view[0]["restoring"])
        self.assertEqual(view[2]["restoredFrom"],0)
        self.assertEqual(view[2]["startup"],dict(wait=0,library=0,reserved=True,restore=11235,restoreWait=0))
        self.assertNotIn("restoredFrom",view[3])
        self.assertNotIn("private",json.dumps(view))
        self.assertNotIn("restoredFrom",project([renew,order(renewed=True),after],0)[2])
        for key,value in [("restore-ns",True),("restore-wait-ns",-1),("reserved",False)]:
            with self.assertRaises(ValueError):
                project([order(preparation={**timing,key:value})],0)
        with self.assertRaises(ValueError):
            project([order(renewed=False,restoring=True)],0)

    def test_cold_restore_has_no_reserved_worker_or_prefetch_link(self):
        renew = event("order", "goal", elapsed=1.5, decision=dict(
            status="scheduled", renewed=True, restoring=True))
        timing = {"startup-ns":1300000000, "prepared-ns":0,
                  "restore-ns":6200000000, "restore-wait-ns":6300000000,
                  "source":"private"}
        cold = event("order", "goal", elapsed=9, decision=dict(
            status="scheduled", preparation=timing))
        cold["seconds"] = 12
        view = project([renew,cold],0)
        self.assertEqual(view[1]["startup"],dict(wait=1300,library=0,reserved=False,
                                                 restore=6200,restoreWait=6300))
        self.assertNotIn("restoredFrom",view[1])
        self.assertNotIn("private",json.dumps(view))
        del timing["restore-wait-ns"]
        with self.assertRaises(ValueError):
            project([cold],0)

    def test_goal_edges_omit_private_descriptions(self):
        steps = [dict(id="secret"+str(i), brief="secret", worker="left", needs=[])
                 for i in range(3)]
        steps[2]["needs"] = ["secret0", "secret1"]
        steps[0]["parent"] = "secret2"
        order = dict(status="scheduled", issued=[], agenda=dict(
            tasks=steps, reported=["secret0"], open=["secret1"]))
        journal = [event("order", "architect", decision=order, elapsed=0.1)]
        row, = project(journal, 0)
        self.assertNotIn("secret", json.dumps(row))
        self.assertEqual([g["state"] for g in row["goals"]], ["reported", "open", "blocked"])
        self.assertEqual(row["goals"][2]["needs"], [0, 1])
        self.assertEqual(row["goals"][0]["parent"], 2)
        self.assertNotIn("parent", row["goals"][1])
        steps[0]["parent"] = "secret1"
        with self.assertRaises(ValueError):
            project(journal, 0)
        steps[0]["parent"] = "secret2"
        steps[0]["needs"] = ["secret2"]
        with self.assertRaises(ValueError):
            project(journal, 0)
        order["status"] = "invalid"
        self.assertNotIn("goals", project(journal, 0)[0])

    def test_withdrawal_links_require_the_same_private_graph(self):
        def order(brief,reported):
            tasks = [dict(id="secret",brief=brief,worker="left",needs=[])]
            agenda = dict(tasks=tasks, reported=["secret"] if reported else [],
                          open=[] if reported else ["secret"])
            return event("order","goal",elapsed=0.1,decision=dict(status="scheduled",agenda=agenda))
        first = order("private",True)
        jump = event("backjump")
        after = order("private",False)
        view = project([first,jump,after],0)
        self.assertEqual(view[2]["withdrawnReports"],[0])
        self.assertEqual((view[2]["recentJump"],view[2]["priorAgenda"]),(1,0))
        self.assertNotIn("private",json.dumps(view))
        self.assertNotIn("secret",json.dumps(view))
        self.assertNotIn("recentJump",project([jump,first,after],0)[2])
        self.assertNotIn("withdrawnReports",project([first,order("changed",False)],0)[1])
        empty = event("order","goal",elapsed=0.1,decision=dict(status="scheduled"))
        self.assertNotIn("withdrawnReports",project([first,empty,after],0)[2])

    def test_graph_edits_match_complete_rows_across_positions(self):
        def order(tasks, reported):
            agenda = dict(tasks=tasks, reported=reported, open=[])
            return event("order","goal",elapsed=0.1,decision=dict(status="scheduled",agenda=agenda))
        def task(key, needs=None):
            return dict(id=key, worker="left", brief="private", needs=needs or [])
        a,b,c,d,e = task("alpha"),task("beta"),task("gamma",["alpha"]),task("delta"),task("epsilon")
        original = order([a,b,c,d],["alpha","beta","gamma","delta"])
        edited = order([b,dict(a,brief="changed"),e,c],["beta"])
        view = project([original,event("backjump"),edited],0)
        self.assertEqual(view[2]["graphEdit"],dict(added=[2],removed=[3],changed=[1],kept=[0],lost=[3]))
        self.assertEqual((view[2]["priorAgenda"],view[2]["recentJump"]),(0,1))
        for secret in ("alpha","beta","gamma","private","epsilon","delta"):
            self.assertNotIn(secret,json.dumps(view))
        same = project([original,order([b,a,c,d],["alpha","beta","gamma","delta"])],0)
        self.assertEqual(same[1]["graphEdit"],dict(added=[],removed=[],changed=[],kept=[0,1,2,3],lost=[]))
        empty = event("order","goal",elapsed=0.1,decision=dict(status="scheduled"))
        self.assertNotIn("graphEdit", project([original,empty,edited],0)[2])

    def test_links_and_redaction(self):
        journal = [event("effect",instruction={"op":"never-publish"}),
                   event("evidence",ref="never-publish",readers=["left"]),
                   event("order","architect",source="never-publish",
                         decision=dict(status="scheduled",issued=[dict(role="left")]),elapsed=0.1),
                   event("model_request",id="never-publish"),
                   event("context",request="never-publish",projection=dict(
                       ids=["never-publish"],tokens=205,version=0,observed=["never-publish"])),
                   event("model_reply",request="never-publish",
                         usage=dict(total_tokens=230,completion_tokens=25,completion_tokens_details=dict(reasoning_tokens=10))),
                   event("output",ref="never-publish",exit=0,stdout=8,stderr=0),
                   event("order","architect",source="never-publish",
                         decision=dict(status="invalid",error="never-publish"),elapsed=0.2),
                   event("acp-tool","autolith",fields=dict(status="never-publish"))]
        rows = project(journal,1.0)
        self.assertNotIn("never-publish",json.dumps(rows))
        self.assertEqual(rows[2]["t"],2500)
        self.assertEqual(rows[2]["grant"],1)
        self.assertEqual(rows[3]["evidence"],[0])
        self.assertEqual(rows[4]["request"],2)
        self.assertEqual(rows[4]["reasoning"],10)
        self.assertEqual(rows[5]["link"],0)
        self.assertEqual(rows[6]["status"],"invalid")

    def test_fail_closed(self):
        for e in [event("intent",action="<script>"),event("evidence",ref="a",readers=["/home/user"]),
                  event("output",exit=0,stdout="private",stderr=0),
                  dict(event("model_request",id="a"),seconds=float("nan"))]:
            with self.assertRaises((ValueError,TypeError)):
                project([e],0)

    def test_partial_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"meter").write_text('{"complete":1}\n{"partial":')
            self.assertEqual(list(records(p/"meter")),[{"complete":1}])
            terminal=p/"terminal.json"
            terminal.write_text('{"status":"graded"')
            self.assertEqual(arm(p,1,"ddb",True)["status"],"running")
            self.assertEqual(arm(p,1,"ddb",False)["status"],"unknown")
            result=dict(pair=1,client="ddb",status="graded",wall=11,submitted=6,through_grade=10,reward=0)
            terminal.write_text(json.dumps(result)+"\n")
            row=arm(p,1,"ddb",True)
            self.assertEqual((row["grade"],row["submitted"],row["graded"],row["wall"]),(0,6000,10000,11000))
            self.assertEqual(row["events"][-1]["k"],"terminal")

    def test_pair_clocks_use_unrounded_terminals_and_keep_missing_arms(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def save(path, **body):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(body)+"\n")
            save(root/"frozen.json", settings=dict(limits=dict(slots=4)),
                 pairs=[dict(order=["ddb","autolith"]), dict(order=["autolith","ddb"])])
            save(root/"01/ddb/terminal.json", pair=1, client="ddb", status="graded",
                 reward=1, submitted=7200.0001, through_grade=7300, wall=7312)
            save(root/"02/autolith/terminal.json", pair=2, client="autolith",
                 status="interrupted", wall=106, reason="never-publish")
            path = root/"01/autolith/terminal.json"
            save(path, pair=1, client="autolith", status="graded",
                 reward=1, submitted=7200, through_grade=7400, wall=7410, extra="never-publish")
            data = snapshot(root)
            self.assertNotIn("never-publish", json.dumps(data))
            early, late = data["comparisons"]
            self.assertEqual(early["passed"], dict(ddb=0, autolith=1))
            self.assertEqual(early["through_grade_within"], dict(ddb=0, autolith=0))
            self.assertIsNone(early["autolith_over_ddb"])
            self.assertEqual(late["planned"], 2)
            self.assertEqual(late["statuses"]["ddb"]["pending"], 1)
            self.assertEqual(late["statuses"]["autolith"]["interrupted"], 1)
            self.assertEqual(late["both_graded"], 1)
            self.assertEqual(late["matched"][0]["through_grade"], 7400/7300)
            self.assertEqual(late["autolith_over_ddb"]["wall"]["ratio_of_sums"], 7410/7312)
            save(path, pair=1, client="autolith", status="graded", reward=1,
                 submitted=7200.0001, through_grade=7200, wall=7410)
            with self.assertRaises(ValueError):
                snapshot(root)

    def test_preserve_archives(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            base=root/"base"
            site=root/"site"
            base.mkdir()
            (root/"01"/"ddb").mkdir(parents=True)
            data={"privateSource":False,**{k:{"status":"complete"} for k in ("flash","session","slots")}}
            (base/"index.json").write_text(json.dumps(data))
            (base/"index.html").write_text('<body><a id="flash-link"></a><a href="#goal">SWE replay</a></body>')
            (root/"frozen.json").write_text(json.dumps(dict(settings=dict(limits=dict(slots=4)),
                                                          pairs=[dict(order=["ddb","autolith"])]))+"\n")
            watch(root,base,site)
            merged=json.loads((site/"index.json").read_bytes())
            self.assertEqual(merged.pop("deepswe")["arms"][0]["status"],"unknown")
            self.assertEqual(data,merged)
            with self.assertRaises(ValueError):
                page((site/"index.html").read_text())
            (site/"index.json").write_text('{"new":true}')
            with self.assertRaises(ValueError):
                watch(root,base,site)
            self.assertEqual((site/"index.json").read_text(),'{"new":true}')
