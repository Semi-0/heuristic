"""Exercise the paired timeout boundary with real child processes and fake engine effects."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from dataclasses import replace
from functools import partial
from hashlib import sha256
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch
import uuid

import invoke
import pilot
import pilot_metrics
import task_owner as owner
import test_task_owner as fixture
from inference import Gateway, PATH, encode
from provider_trace import Archive
from test_meter import request, usage
from test_supervision import UnixConnection


class WaitingClient(fixture.Worker):
    def run(self, task, log, attempt, cid, retire):
        address = attempt.meter.address

        def ask(n):
            conn = (HTTPConnection(*address, timeout=10) if self.name == "ddb"
                    else UnixConnection(address, timeout=10))
            body = dict(request(), max_completion_tokens=32768, messages=[dict(role="user", content=n)])
            try:
                conn.request("POST", PATH, encode(body), {"X-Request-Id": str(uuid.uuid4())})
                conn.getresponse().read()
            finally:
                conn.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(ask, ["streaming", "waiting"]))
        raise AssertionError("Owner must fence the child before terminal receipts")


class Cutoff(unittest.TestCase):
    def setUp(self):
        self.fx = fixture.Ownership()
        self.addCleanup(self.fx.doCleanups)
        self.fx.setUp()
        self.options = dict(assembly="paced", grants="objects", output=32768)
        self.limits = pilot.allowance(32768, "objects")

    def selection(self, arm, complete):
        # Only reach the launcher admission boundary. No real task or provider.
        folder = self.fx.root
        other = "autolith" if arm == "ddb" else "ddb"
        prior = folder/"01"/arm
        prior.mkdir(parents=True)
        (folder/"provider").rename(folder/"supply")
        pilot.write(prior/"terminal.json", dict(owner.read(self.fx.run_dir/"terminal.json"), pair=1))
        spec = pilot.settings(**self.options)
        self.assertEqual(spec["settlement"], 1800)
        config = dict(settings=spec, pairs=[dict(order=[arm,other], task=dict(pair=1,task="tiny"))])
        pilot.write(folder/"frozen.json", config)
        files = [Path(invoke.__file__).resolve(), folder/"frozen.json"]
        (folder/"frozen.sha256").write_text("".join(
            f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in files))
        with (patch.object(invoke, "watchdog_unit", return_value="fixture"),
              patch.object(invoke, "health", return_value={}) as health,
              patch.object(invoke, "one") as launch, redirect_stdout(StringIO())):
            if complete:
                invoke.invoke(folder, 1, other)
                launch.assert_called_once()
                self.assertEqual(launch.call_args.args[4], other)
                self.assertEqual(launch.call_args.kwargs, self.options)
            else:
                with self.assertRaisesRegex(ValueError, "Unresolved prior reservation"):
                    invoke.invoke(folder, 1, other)
                health.assert_not_called()
                launch.assert_not_called()

    def exercise(self, arm, complete=True):
        fx, release = self.fx, threading.Event()
        path = fx.run_dir
        stream = Archive(fx.root/"streams")
        seen, pending = {}, []

        class Provider(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def begin(self):
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.end_headers()

            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                name = request["messages"][0]["content"]
                seen[name] = self.headers["X-Request-Id"]
                if name == "streaming":
                    self.begin()
                    self.wfile.write(b'data: {"choices":[{"delta":{"content":"partial"}}]}\n\n')
                if not release.wait(8):
                    return
                if name == "waiting":
                    self.begin()
                body = dict(choices=[dict(finish_reason="stop")], usage=usage())
                self.wfile.write(b"data: "+encode(body)+b"\n\n")
                if complete or name == "streaming":
                    self.wfile.write(b"data: [DONE]\n\n")

        recover = fx.store.recover
        def detached(token, retire):
            count = recover(token, retire)
            if fx.store.outstanding(token):
                pending.append(fx.store.charges(token))
                release.set()
            return count

        with (ThreadingHTTPServer(("127.0.0.1",0), Provider) as server,
              patch.object(fx.store, "recover", side_effect=detached),
              patch("supervision.Gateway", partial(Gateway, archive=stream)),
              patch.object(owner, "Supervisor", partial(owner.Supervisor, measure=lambda *_: 8))):
            thread = threading.Thread(target=server.serve_forever,args=(.01,))
            thread.start()
            try:
                with self.assertRaises(TimeoutError):
                    owner.once(path, replace(fixture.LAUNCH, seconds=2), WaitingClient(arm,"wait"),
                               fx.store, self.limits, server.server_port, fx.grade,
                               launch=partial(owner.spawn, program=__file__))
            finally:
                release.set()
                server.shutdown()
                thread.join()

        fx.interrupted("timeout")
        self.assertEqual(fx.engine.meta, {})
        self.assertFalse((path/"handoff.json").exists())
        self.assertEqual(set(seen), {"streaming","waiting"})
        self.assertEqual(pending, [dict(calls=2,used=0,held=65552,busy=2)])
        life = pilot_metrics.journal(path/"lifecycle.jsonl")
        meter = pilot_metrics.journal(path/"meter.jsonl")
        balance = owner.read(path/"balance.json")
        terminal = owner.read(path/"terminal.json")
        self.assertTrue(2 <= life[-1]["seconds"] <= terminal["wall"])
        self.assertEqual(life[-1]["balance"], balance)
        self.assertEqual(life[-1]["kind"], "settled" if complete else "outstanding")
        traces = {r["id"]:r for r in meter if r["event"]=="trace"}
        self.assertEqual(set(traces),set(seen.values()))
        self.assertTrue(traces[seen["streaming"]]["terminal"])
        self.assertEqual(traces[seen["waiting"]]["terminal"], complete)
        self.assertEqual(sum(r["event"]=="cancel" for r in meter),2)
        closed, = [r["seconds"] for r in meter if r["event"]=="close"]
        settled = [r for r in meter if r["event"]=="settle"]
        self.assertTrue(all(r["cancelled"] and r["seconds"]>=closed for r in settled))
        self.assertEqual(balance["used"], 20 if complete else 10)
        self.assertEqual(balance["held"], 0 if complete else 32776)
        if complete:
            owner.reconcile(balance, life[-1]["charges"], path/"meter.jsonl")
            summary, _ = pilot_metrics.reservations(meter, self.limits, balance)
            self.assertEqual((summary["peak"],summary["cancelled"]),(2,2))
        else:
            with self.assertRaises(ValueError):
                owner.reconcile(balance, life[-1]["charges"], path/"meter.jsonl")
        self.selection(arm, complete)
        print(json.dumps(dict(route=owner.ROUTES[arm], status=terminal["status"], wall=terminal["wall"],
                              closed=closed, settled=[r["seconds"] for r in settled],
                              held=balance["held"], used=balance["used"], admitted=complete)), flush=True)

    def test_ddb_timeout(self):
        self.exercise("ddb")

    def test_autolith_timeout(self):
        self.exercise("autolith")

    def test_missing_end_blocks_peer(self):
        self.exercise("ddb", complete=False)


if __name__ == "__main__":
    owner.child(Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]),
                clients=dict(ddb=WaitingClient, autolith=WaitingClient))
