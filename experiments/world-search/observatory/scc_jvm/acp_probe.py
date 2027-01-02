"""Rehearse the full owner and both isolated clients with scripted feedback only."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
import json
import os
from pathlib import Path
import tempfile
import time
from trial import ROOT, run_solver, Supply, settled, read
import acp_control as ac

class Script(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['content-length'])))
        self.server.calls+=1
        if self.server.calls==1:
            cmd=('set -eu; cp /opt/task/example/* solution/; /opt/task/report; '
                 'cp solution/main.lain solution/model.lain; SCC_TARGET=model /opt/task/report; '
                 'git add solution; git commit -qm probe; echo JVM_PROBE_OK')
            chunks=ac.message(tools=[('use',{'name':'shell.run','arguments':{'command':cmd}})])
        else:
            assert self.server.calls==2
            assert any(m['role']=='tool' and 'JVM_PROBE_OK' in m['content'] and '42' in m['content']
                       and self.server.expected in m['content'].replace('\\t','\t') for m in body['messages'])
            chunks=ac.message('TASK_FINISHED')
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.end_headers()
        for row in chunks:
            if row.get('usage'):
                row['usage']=dict(prompt_tokens=64,completion_tokens=25,total_tokens=89)
            self.wfile.write(b'data: '+json.dumps(row).encode()+b'\n\n')
        self.wfile.write(b'data: [DONE]\n\n')

def probe(arm):
    os.environ['SCC_ARM']=arm
    path=Path(tempfile.mkdtemp(dir=ROOT,prefix='scripted-'+arm+'-'))
    print('scripted',arm,path,flush=True)
    store=Supply.create(path/'supply',4)
    with HTTPServer(('127.0.0.1',0),Script) as server:
        server.expected='0\tGo\td0/z.go' if arm=='E' else '42'
        server.calls=0
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            result=run_solver(arm,path,store,time.monotonic(),upstream=server.server_port,
                              measure=lambda body,timeout:64)
        finally:
            server.shutdown()
            worker.join()
    assert server.calls==2 and 'model.lain' in result['files']
    assert read(path/'attempt/balance.json')['used']==178
    assert (path/'attempt/task/acp.tools.jsonl').is_file()
    assert (path/'attempt/task/removed.json').is_file()
    settled(store)
    print('verified submission and settlement',arm,flush=True)

if __name__=='__main__':
    os.umask(0o077)
    for arm in 'EF': probe(arm)
