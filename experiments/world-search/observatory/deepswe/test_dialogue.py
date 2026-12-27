"""Exercise the transport without Docker, JVM, or model calls."""
from itertools import permutations
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dialogue import Dialogue, parse, excerpt, worker_turn, CONSULT, QUESTION
from effect_port import Effects

CHOICES = ["inspect","share","submit","leave","revise","invalid"]


class DialogueTest(unittest.TestCase):
    def setUp(self):
        self.solve = Mock(active={},pending={},memory=None)
        self.work = Mock(jobs={})
        self.meter = Mock()
        self.meter.observe.side_effect = lambda board:board
        self.emit = Mock()
        self.port = Dialogue(self.solve,self.work,self.meter,self.emit,
            base=None,initialize=None,start=None,check=None,feedback=None,
            authorize=lambda role,command:command=="pwd")
        self.port.roles = ["a","b"]

    def intent(self, raw):
        self.port.replies["a"] = {"text":json.dumps(raw),"truncated?":False}
        return self.port.intent("a",dict(choices=CHOICES))

    def test_public_failure_audience_requires_a_declared_consultant(self):
        self.port.snapshot=Mock(return_value=Mock(digest="digest"))
        self.port.feedback=Mock()
        def audience(**plan):
            self.port.split(dict(roles=["a","b"],**plan),None)
            self.port.reject("a",dict(supports=1))
            return self.port.feedback.call_args.args[-1]
        self.assertEqual(audience(),["a","b"])
        extra=["a","b","architect"]
        with self.assertRaises(ValueError):
            audience(**{"refutation-readers":extra})
        self.assertEqual(audience(reconsider=True),["a","b"])
        self.assertEqual(audience(reconsider=True,**{"refutation-readers":extra}),extra)
        for bad in (["a"],extra+["a"],extra+["other"],[["a"]],None):
            with self.assertRaises(ValueError):
                audience(reconsider=True,**{"refutation-readers":bad})

    def test_consultation_manuals_are_optional_per_grant(self):
        self.solve.configure_mock(remaining=2,revisions=1,incumbent="current")
        def ask(purpose="consult",**brief):
            board=dict(roster=dict(authors=["a","b"]),
                       guide="actions",clock=dict(elapsed=100),experiment=dict(brief=brief),
                       **{"tokens-free":100,"tokens-held":0})
            worker_turn(self.solve,"architect","turn",1000,goal="work",board=board,
                        purpose=purpose,limit=131072,contract="manual",pins=["verdict"])
            sent=self.solve.start_turn.call_args.kwargs
            self.assertEqual(sent["pins"],["verdict"])
            header=json.loads(sent["updates"][0]["content"])
            self.assertEqual((header["policy"],header["clock"],header["remaining"]),
                             ("current",board["clock"],2))
            return sent["protocol"],header.get("guide"),header.get("plan_reference")
        self.assertEqual(ask(manuals=[]),(CONSULT,None,None))
        self.assertEqual(ask(manuals=["worker"]),(CONSULT,"actions",None))
        self.assertEqual(ask(manuals=["planner"]),(CONSULT,None,"manual"))
        self.assertEqual(ask(manuals=["planner","worker"]),ask())
        self.assertEqual(ask(manuals=["bogus"]),ask())
        self.assertEqual(ask(),(CONSULT,"actions","manual"))
        self.assertEqual(ask(question="Ready?",manuals=["worker"]),(QUESTION,None,None))
        self.assertEqual(ask("work",manuals=[])[1:],("actions",None))

    def test_returning_author_is_bound_to_the_granted_revision(self):
        self.port.consultants = ["architect"]
        self.solve.revisions = 3
        def consult(version, **fields):
            self.port.review_basis["architect"] = (version,False)
            self.port.replies["architect"] = {"text":json.dumps(fields),"truncated?":False}
            return self.port.intent("architect",dict(choices=["yield","revise","invalid"]))
        self.assertEqual(consult(2,action="revise",source="old"),"invalid")
        self.assertNotIn("architect",self.port.replies)
        self.assertEqual(consult(3,action="inspect",command="pwd"),"invalid")
        self.assertFalse(self.port.commands)
        self.assertEqual(consult(3,action="yield"),"yield")
        self.assertEqual(consult(3,action="revise",source="updated"),"revise")
        self.assertEqual(self.port.replies["architect"]["text"],"updated")
        self.assertFalse(self.port.review_basis)

    def test_scoped_question_allows_only_a_fresh_public_label(self):
        self.port.split(dict(roles=["a","b"],reconsider=True,timeline=True),None)
        self.solve.revisions = 3
        def consult(version=3,asked=True,cut=False,**fields):
            self.port.review_basis["architect"] = (version,asked)
            reply = dict(action="signal",name="expand",**fields)
            self.port.replies["architect"] = {"text":json.dumps(reply),"truncated?":cut}
            return self.port.intent("architect",dict(choices=["yield","signal","revise","invalid"]))
        self.assertEqual(consult(version=2),"invalid")
        self.assertEqual(consult(asked=False),"invalid")
        self.assertEqual(consult(cut=True),"invalid")
        self.assertEqual(consult(to=["a"],message="private"),"invalid")
        self.assertEqual(consult(command="pwd"),"invalid")
        self.assertEqual(len(self.port.window.rows),1)
        self.assertEqual(consult(),"signal")
        row = self.port.window.rows[-1]
        self.assertEqual((row["source"],row["kind"]),("architect","signal-expand"))
        self.assertFalse(self.port.review_basis)
        self.assertFalse(self.port.commands)

    def test_action_envelopes_require_opt_in_and_complete_reply(self):
        body = '{"action":"inspect","command":"pwd"}'
        tag = "<tool_call>"+body+"</tool_call>"
        def send(value, stop="stop", cut=False):
            self.port.replies["a"] = {"text":value,"truncated?":cut,"finish-reason":stop}
            return self.port.intent("a",dict(choices=CHOICES))
        self.assertEqual(send(tag),"invalid")
        self.port.split(dict(roles=["a","b"],envelopes=True,timeline=True),None)
        for reason in ("length","content_filter","tool_calls",None):
            self.assertEqual(send(tag,reason),"invalid")
        self.assertEqual(send(tag,cut=True),"invalid")
        for raw in (tag+tag,"prefix "+tag,tag+" trailing",tag[:-1],tag[1:],
                    "<tool_call>"+body,"<tool_call>"+tag+"</tool_call>",
                    tag.replace('"pwd"','"x","command":"pwd"'),
                    tag.replace('"pwd"','"pwd","unexpected":true'),
                    tag.replace('"pwd"','"pwd","signal":{"name":"x"}'),
                    "<tool_call>(define accepted true)</tool_call>"):
            self.assertEqual(send(raw),"invalid",raw)
            self.assertFalse(self.port.commands)
        self.assertEqual(len(self.port.window.rows),1)
        self.assertEqual(send(" \n"+tag+"\n"),"inspect")
        self.assertEqual(self.port.commands,{"a":"pwd"})
        self.emit.assert_called_with("a","intent",action="inspect",wrapped=True)
        self.work.launch.assert_not_called()

    def test_wrapped_opening_is_atomic_and_does_not_wrap_the_plan(self):
        self.port.split(dict(roles=["a","b"],envelopes=True),None)
        request = dict(type="selection",choices=["a","b","architect"],codes="123")
        def send(body,cut=False):
            self.port.replies["architect"] = {"text":"<tool_call>"+body+"</tool_call>",
                                               "finish-reason":"stop","truncated?":cut}
            return self.port.opening("architect",request)
        plan = '(define example 1)'
        source = json.dumps(dict(action="start",workers={"b":"pwd"},source=plan))
        for value in (plan,source+source,source.replace('"b":','"b":"echo","b":'),
                      source.replace('"b":','"a":"pwd","unknown":')):
            self.assertEqual(send(value),"")
        self.assertEqual(send(source,True),"")
        self.assertFalse(self.port.commands)
        self.assertEqual(send(source),"23")
        self.assertEqual(self.port.replies["architect"]["text"],plan)
        self.assertEqual(self.port.commands,{"b":"pwd"})
        self.emit.assert_called_with("architect","direct",workers=["b"],wrapped=True,proposal=True)

    def test_diagnostics_are_private_and_public_facts_have_no_payload(self):
        self.port.split({"roles":["a","b"],"timeline":True,"action-feedback":True},None)
        for i,(value,cut,kind,reason) in enumerate((
                ('<tool_call>{"action":"inspect","command":"SECRET"}',False,"invalid-action","unclosed"),
                ('{"action":"SECRET"}',True,"cut-action","cut off"),
                ('{"action":"SECRET"}',False,"invalid-action","fields"),
                ('{"action":"SECRET"',False,"invalid-action","column"),
                ('{"action":"SECRET","action":"yield"}',False,"invalid-action","distinct")),2):
            self.port.replies["a"] = {"text":value,"truncated?":cut}
            self.assertEqual(self.port.intent("a",dict(choices=CHOICES)),"invalid")
            args = self.solve.remember.call_args.args
            self.assertEqual((args[1],args[4]),("diagnostic",["a"]))
            self.assertIn(reason,args[3])
            row = self.port.window.rows[-1]
            self.assertEqual(row,dict(source="a",kind=kind,id=i,ms=row["ms"]))
            self.assertEqual(self.emit.call_args_list[-2].kwargs["observation"],i)
        self.assertNotIn("SECRET",str(self.solve.remember.call_args_list))
        self.assertNotIn("SECRET",str(self.emit.call_args_list))
        self.assertFalse(self.port.commands)

    def test_peer_note_requires_the_lain_audience(self):
        self.port.split(dict(roles=["a","b","c"],timeline=True,signals=True),None)
        def send(**fields):
            self.port.replies["a"] = dict(text=json.dumps(dict(action="signal",name="trial",**fields)),
                                           **{"truncated?":False})
            return self.port.intent("a",dict(choices=["signal"], peers=["b"]))
        for readers in ([],["c"],["a"],["a","b"],["b","c"],["b","b"],"b",[["b"]],[2]):
            self.assertEqual(send(to=readers,message="never send"),"invalid")
        for value in (False,{},None,""," ","a\0b","\ud800","Δ"*513):
            self.assertEqual(send(to=["b"],message=value),"invalid")
        self.assertEqual(send(to=["b"],message="text",exit=0),"invalid")
        self.assertEqual(send(to=["b"]),"invalid")
        self.assertEqual(send(message="never send"),"invalid")
        self.assertEqual(len(self.port.window.rows),1)
        for call in self.solve.remember.call_args_list:
            self.assertEqual((call.args[1],call.args[4]),("diagnostic",["a"]))
            self.assertNotIn("never send",call.args[3])
        self.assertEqual(send(to=["b"],message="Δ"*512),"signal")
        key,kind,_,body,readers = self.solve.remember.call_args.args
        self.assertEqual((kind,readers),("peer",["a","b"]))
        self.assertEqual(json.loads(body),dict(worker="a",label="trial",unverified_message="Δ"*512))
        self.assertEqual(self.solve.remember.call_args.kwargs,dict(needs=(),origin="a",label=None))
        self.emit.assert_called_with("a","intent",action="signal",note=key)
        self.assertEqual(self.port.window.rows[-1]["kind"],"signal-trial")
        self.assertEqual(set(self.port.window.rows[-1]),{"kind","id","source","ms"})
        self.assertNotIn("Δ",str(self.emit.call_args_list))
        self.work.launch.assert_not_called()
        self.solve.order.assert_not_called()

    def test_peer_note_requires_a_complete_authorized_signal(self):
        payload = dict(action="signal",name="ready",to=["c","b"],message="send to both")
        reply = {"text":json.dumps(payload),"truncated?":False}
        self.assertEqual(parse(reply,["signal"],peers=["b","c"]),payload)
        for supplied,choices,peers in [(reply,["signal"],[]),(reply,["signal"],["c"]),
                                       (reply,["inspect"],["b","c"]),
                                       ({**reply,"truncated?":True},["signal"],["b","c"])]:
            self.assertEqual(parse(supplied,choices,peers=peers),{"action":"invalid"})

    def test_attached_signal_uses_only_lain_routes(self):
        routes = {"inspect":"notify","share":"other","revise":"revise","submit":"submit",
                  "leave":"leave","inspect+revise":"inspect+revise","share+revise":"share+revise"}
        request = dict(choices=list(routes)+["notify","other","signal","invalid"],peers=["b"],reports=routes)
        self.port.split(dict(roles=["a","b","c"],timeline=True,signals=True),None)
        for i,(name,receipt) in enumerate(routes.items()):
            signal = dict(name="refutation")
            value = dict(action=name,signal=signal)
            if name.startswith(("inspect","share")):
                value.update(command="pwd",retain=7)
            if name.endswith("revise"):
                value["source"] = "(define plan my-plan)"
            if i%2==0:
                signal.update(to=["b"],message="private Δ")
            self.port.replies["a"] = {"text":json.dumps(value),"truncated?":False}
            self.assertEqual(self.port.intent("a",request),receipt)
            self.assertEqual(self.port.window.rows[-1]["kind"],"signal-refutation")
            self.assertEqual(self.emit.call_args.args,("a","intent"))
            self.assertEqual(self.emit.call_args.kwargs["action"],name)
            self.assertIs(self.emit.call_args.kwargs["attached"],True)
            self.assertEqual("note" in self.emit.call_args.kwargs,i%2==0)
            if i%2==0:
                self.assertEqual(self.solve.remember.call_args.args[-1],["a","b"])
            if "command" in value:
                self.assertEqual(self.port.commands.pop("a"),"pwd")
                self.assertEqual(self.port.retention.pop("a"),7)
            if "source" in value:
                self.assertEqual(self.port.replies.pop("a")["text"],value["source"])
        self.assertNotIn("private",str(self.emit.mock_calls))
        self.assertEqual(self.solve.remember.call_count,4)
        self.work.launch.assert_not_called()
        self.solve.order.assert_not_called()

    def test_invalid_attachment_never_starts_either_action(self):
        signal = dict(name="ready",to=["b"],message="private")
        base = dict(action="inspect",command="pwd",signal=signal)
        request = dict(choices=["inspect","signal","invalid","@tool"],reports={"inspect":"@tool"},peers=["b"])
        def invalid(value,request=request,cut=False):
            payload = value if isinstance(value,str) else json.dumps(value)
            self.port.replies["a"] = {"text":payload,"truncated?":cut}
            self.assertEqual(self.port.intent("a",request),"invalid")
            self.assertFalse(self.port.commands or self.port.replies or self.port.retention)
            self.assertEqual(self.solve.remember.call_args.args[1],"diagnostic")
        invalid(base)
        self.port.split(dict(roles=["a","b","c"],timeline=True,signals=True),None)
        invalid(base,cut=True)
        invalid(base,dict(request,reports={}))
        invalid(base,dict(request,choices=["inspect","@tool","invalid"]))
        invalid(dict(action="@tool"))
        invalid(dict(action="inspect",output="turn-1",stream="stdout",offset=0,signal=signal))
        invalid(dict(base,command="\ud800"))
        invalid(dict(base,extra=1))
        invalid('{"action":"inspect","command":"pwd","signal":{"name":"x","name":"y"}}')
        for value in (False,None,[],{},dict(signal,to=["c"]),dict(signal,to=["b","b"]),
                      dict(signal,name="bad!"),dict(signal,message="Δ"*513),dict(signal,exit=0)):
            invalid(dict(base,signal=value))
        self.assertEqual([x["kind"] for x in self.port.window.rows],["open"])
        self.assertFalse(any(c.args[1]=="signal" for c in self.emit.call_args_list))
        self.work.launch.assert_not_called()

    def test_direct_opening_is_atomic_and_uses_permitted_roles(self):
        instruction = dict(type="selection",choices=["a","b"],codes="xy")
        def direct(payload, truncated=False):
            raw = payload if isinstance(payload,str) else json.dumps(dict(action="start",workers=payload))
            self.port.replies["architect"] = dict(text=raw, **{"truncated?":truncated})
            return self.port.opening("architect",instruction)
        for invalid in [{},[],{"a":"pwd","unknown":"pwd"},{"b":"id","a":False},
                        {"b":"id","a":"\0"},{"b":"pwd","a":"  "},{"b":"\ud800"},
                        '{"action":"start","workers":{"a":"echo","a":"id"}}',
                        '{"action":"start","workers":{"a":"pwd"},"extra":false}',
                        '{"action":"start","workers":{"a":"pwd"}} trailing',
                        '(define plan (plan:team (data:vector "a")))']:
            self.assertEqual(direct(invalid),"")
            self.assertIn("architect", self.port.replies)
            self.assertFalse(self.port.commands)
            if isinstance(invalid,str):
                self.assertEqual(self.port.replies["architect"]["text"],invalid)
        self.assertEqual(direct({"a":"pwd"},True),"")
        self.assertTrue(self.port.replies["architect"]["truncated?"])
        self.emit.assert_not_called()
        self.assertEqual(direct({"b":"pwd","a":"pwd"}),"yx")
        self.emit.assert_called_once_with("architect","direct",workers=["b","a"])
        self.assertEqual(self.port.commands,{"a":"pwd","b":"pwd"})
        self.assertFalse(self.port.replies)
        self.work.launch.assert_not_called()
        self.port.shell("a",dict(readers=["a"]))
        self.work.launch.assert_called_once_with("a","pwd")

    def test_assignments_are_optional_private_and_bound_to_one_result(self):
        instruction = dict(type="selection",choices=["a","b"],codes="xy")
        note = "Δ"*512
        raw = json.dumps(dict(action="start",workers={"b":"pwd","a":"pwd"},notes={"a":note}))
        self.port.replies["architect"] = dict(text=raw, **{"truncated?":False})
        self.assertEqual(self.port.opening("architect",instruction),"")
        self.assertEqual(self.port.commands,{})
        self.port.split(dict(roles=["a","b"],assignments=True),None)
        self.assertEqual(self.port.opening("architect",instruction),"yx")
        self.emit.assert_called_once_with("architect","direct",workers=["b","a"],assigned=["a"])
        with self.assertRaises(ValueError):
            self.port.shell("a",dict(readers=["a","b"]))
        self.work.launch.assert_not_called()
        for r in ("b","a","a"):
            request = dict(op="shell",readers=[r])
            if not self.port.commands:
                self.intent(dict(action="inspect",command="pwd"))
            self.port.shell(r,request)
            self.work.launch.assert_called_with(r,"pwd")
            self.assertEqual(self.port.tool_result(r,request,1,b"out",b"err"),1)
        rows = [json.loads(call.args[3]) for call in self.solve.remember.call_args_list]
        self.assertEqual([row.get("unverified_assignment") for row in rows],[None,note,None])
        self.assertEqual([row["worker"] for row in rows],["b","a","a"])
        self.assertFalse(self.port.assignments)
        self.assertNotIn(note,str(self.emit.mock_calls))

    def test_invalid_assignments_admit_no_command_prefix(self):
        self.port.split(dict(roles=["a","b"],assignments=True),None)
        request = dict(type="selection",choices=["b","a"],codes="12")
        def direct(notes, *, truncated=False):
            raw = '{"action":"start","workers":{"b":"pwd"},"notes":'+notes+'}'
            self.port.replies["architect"] = dict(text=raw, **{"truncated?":truncated})
            self.assertEqual(self.port.opening("architect",request),"")
            self.assertEqual(self.port.replies["architect"]["text"],raw)
            self.assertFalse(self.port.assignments or self.port.commands)
        for bad in (False,[],None,{"a":"idle"},{"b":"ok","unknown":"other"},
                    {"b":"Δ"*513},{"b":"\0"},{"b":" "},{"b":"\ud800"},{"b":42}):
            direct(json.dumps(bad))
        direct('{"b":"first","b":"second"}')
        direct('{"b":"valid"}',truncated=True)
        self.emit.assert_not_called()

    def test_extra_author_ticket_is_optional_and_never_a_workspace(self):
        instruction = dict(type="selection",choices=["a","b","architect"],codes="xyz")
        self.port.split(dict(roles=["a","b"],assignments=True),None)
        plan = '(define plan (plan:team (data:vector "a")))'
        start = dict(action="start",workers={"b":"pwd"},notes={"b":"private"},source=plan)
        def send(value,*,request=instruction,cut=False):
            raw = value if isinstance(value,str) else json.dumps(value)
            self.port.replies["architect"] = dict(text=raw, **{"truncated?":cut})
            selected = self.port.opening("architect",request)
            if not selected:
                self.assertEqual(self.port.replies["architect"]["text"],raw)
                self.assertFalse(self.port.commands or self.port.assignments)
            return selected
        self.assertEqual(send(start,request=dict(instruction,choices=["a","b"])),"")
        self.assertEqual(send(start,cut=True),"")
        for bad in (None,False,{},[],1,"\ud800","", "  ", "x\0"):
            self.assertEqual(send(dict(start,source=bad)),"")
        self.assertEqual(send(dict(start,workers={"b":"pwd","architect":"pwd"})),"")
        self.assertEqual(send(dict(start,notes={"a":"private"})),"")
        self.assertEqual(send('{"action":"start","workers":{"b":"pwd"},"source":"a","source":"b"}'),"")
        self.emit.assert_not_called()
        self.assertEqual(send(start),"yz")
        self.emit.assert_called_once_with("architect","direct",workers=["b"],assigned=["b"],proposal=True)
        self.assertEqual(self.port.replies["architect"]["text"],plan)
        self.assertEqual(self.port.commands,{"b":"pwd"})
        self.assertEqual(self.port.assignments,{"b":"private"})
        self.work.launch.assert_not_called()

    def test_one_receipt_preserves_every_ordered_subset(self):
        names = self.port.roles = ["read","draft","check","edit"]
        request = dict(type="selection",choices=names,codes="91X!yz")
        for n in range(1,len(names)+1):
            for team in permutations(names,n):
                workers = {r:"command "+str(i) for i,r in enumerate(team)}
                self.port.replies["architect"] = {"truncated?":False,
                    "text":json.dumps(dict(action="start",workers=workers))}
                value = self.port.opening("architect",request)
                self.assertEqual(tuple(names[request["codes"].index(c)] for c in value),team)
                self.assertEqual(self.port.commands,workers)
                self.port.commands.clear()
        self.assertEqual(self.emit.call_count,64)
        self.work.launch.assert_not_called()

    def test_invalid_key_map_and_busy_peer_preserve_the_entire_reply(self):
        request = dict(type="selection",choices=["b","a"],codes="12")
        answer = {"text":json.dumps(dict(action="start",workers={"b":"pwd","a":"ls"})),"truncated?":False}
        self.port.replies["architect"] = answer
        for change in (dict(choices=["a","a"]),dict(choices=["a","other"]),dict(codes="11"),
                       dict(codes=""),dict(codes="1"),dict(codes="1 "),dict(codes="1Ω"),dict(type="choice")):
            with self.assertRaises(ValueError):
                self.port.opening("architect",dict(request,**change))
            self.assertFalse(self.port.commands)
        self.port.commands["a"] = "busy"
        with self.assertRaises(ValueError):
            self.port.opening("architect",request)
        self.assertEqual(self.port.replies,{"architect":answer})
        self.assertEqual(self.port.commands,{"a":"busy"})
        self.emit.assert_not_called()

    def test_strict_actions(self):
        for text in ['{"action":"submit","command":"pwd"}','{"action":"revise","source":false}',
                     '{"action":"inspect","command":"pwd","action":"share"}',
                     '{"action":"share","command":"  "}','{"action":"new"}','[]','{"action":']:
            self.assertEqual(parse({"text":text,"truncated?":False},CHOICES),{"action":"invalid"})
        self.assertEqual(parse({"text":'{"action":"submit"}',"truncated?":True},CHOICES),
                         {"action":"invalid"})
        self.assertEqual(self.intent({"action":"leave"}),"leave")
        self.assertEqual(self.intent({"action":"submit"}),"submit")
        self.work.launch.assert_not_called()

    def test_readers(self):
        self.assertEqual(self.intent(dict(action="inspect",command="pwd")),"inspect")
        with self.assertRaisesRegex(ValueError,"Unknown reader"):
            self.port.shell("a",dict(readers=["b"]))
        self.work.launch.assert_not_called()
        self.port.shell("a",dict(readers=["a"]))
        self.work.launch.assert_called_once_with("a","pwd")
        self.assertEqual(self.port.tool_result("a",dict(op="shell",readers=["a"]),3,b"",b"\xff"),3)
        args = self.solve.remember.call_args.args
        self.assertEqual(self.solve.remember.call_args.kwargs["exit_code"],3)
        self.assertEqual(args[-1],["a"])
        self.assertEqual(json.loads(args[-2])["stderr"],"\ufffd")
        self.assertEqual(self.port.latest,{"a":"turn-1"})
        self.work.snapshot.assert_not_called()

    def test_author_reply_cannot_also_execute(self):
        body = {"text":json.dumps({"action":"submit"}),"usage":{}}
        self.port.completions.append(dict(id="new",lease=[1,"a"],status="accepted",
                                          author=True,result=body))
        self.assertEqual(("inference","arm","reviewed"),
                         self.port.receive({"inference":dict(ticket="arm")},time.monotonic()+3))
        self.assertFalse(self.port.replies)
        self.work.snapshot.assert_not_called()
        self.assertEqual(self.intent(dict(action="reviewed")),"invalid")

    def test_unknown_command(self):
        self.intent(dict(action="share",command="id"))
        with self.assertRaisesRegex(ValueError,"outside fixture"):
            self.port.shell("a",dict(readers=["a","b"]))
        self.work.launch.assert_not_called()

    def test_uncommitted(self):
        self.work.snapshot.return_value = Mock(head="head",patch=b"",digest="digest")
        self.assertEqual(self.port.submit("a",{}),"empty")
        self.assertEqual(self.solve.remember.call_args.args[1],"diagnostic")
        self.assertFalse(self.port.accepted)

    def test_revise_is_data(self):
        self.assertEqual(self.intent(dict(action="revise",source="(define example 1)")),"revise")
        self.solve.order.return_value = dict(status="invalid")
        result = self.port.order("order",dict(ready=["a","b"],purpose="revision",author="a"))
        self.assertEqual(result,-1)
        self.assertEqual(self.solve.order.call_args.kwargs,
                         dict(source="(define example 1)",author="a",truncated=False))
        self.work.launch.assert_not_called()

    def test_batch_waiting(self):
        self.port.completions.append(dict(lease=[1,"a"]))
        self.solve.order.return_value = dict(status="consume")
        order = dict(ready=["a","b"],purpose="followup")
        self.assertEqual(self.port.order("order",order),-2)
        self.assertEqual(self.solve.order.call_args.args[0],["b"])
        self.port.completions.clear()
        with self.assertRaisesRegex(ValueError,"Missing requested feedback"):
            self.port.order("order",order)

    def test_excerpt(self):
        self.assertEqual(excerpt(b"first...last",6),"fir\n[... 6 bytes omitted ...]\nast")

    def test_exhaustion(self):
        pump = Effects(None,self.emit,{},None,time.monotonic()+1)
        state = dict(status="failed",pending=[],support=0)
        self.assertIs(pump.run(state),state)
        self.emit.assert_called_once_with("goal","unverified")
        with self.assertRaisesRegex(ValueError,"Failure with proof"):
            pump.run(dict(state,verification={"status":"verified"}))
