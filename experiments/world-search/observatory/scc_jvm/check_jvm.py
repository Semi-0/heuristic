"""Harness controls only. None of these probes are exposed to a solver."""
from pathlib import Path
import json
import shutil
import tempfile
from fixtures import REF, ROOT, TASK
from grade import VALID, case
from jvm_sandbox import sandbox,invoke

# The grader gets the exact reference bytes from a dummy emitter. The lifecycle
# varies independently so that a correct output cannot hide excess retention.
CONTROL = r'''
(import 'trial.Feed)
(defn fetch [] (loop [acc []] (if-let [r (Feed/next)] (recur (conj acc r)) acc)))
(defn drain [] (while (when-let [r (Feed/next)] (.close r) true)))
(.mkdirs (java.io.File. "/tmp/fresh-spill"))
(if (= "retain" "__MODE__")
  (run! #(.close %) (fetch))
  (drain))
(spit "/tmp/fresh-spill/rows" (slurp "/tmp/input.tsv"))
(doseq [s (clojure.string/split-lines (slurp "/tmp/input.tsv"))]
  (.close (Feed/replay s)))
(print (slurp "expected"))
(binding [*out* *err*] (println "records=11 peak=1 spilled=11"))
'''

def checks():
    results={}
    for target in ['clj','lain']:
        with sandbox(target,files=TASK/'example') as c:
            code,out,err=invoke(c,['/opt/task/report'])
            want=(TASK/'sample.tsv').read_bytes().splitlines(True)[0] if target=='clj' else b'42\n'
            assert code==0 and out==want and (not err if target=='lain' else b'@lease C 1' in err)
            results[target]='passed'
    for mode in ('valid','retain','lose','duplicate'):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            files=Path(folder)
            expected=(REF/'7.stream').read_bytes().splitlines(True)
            if mode=='lose':expected.pop()
            if mode=='duplicate':expected[-1]=expected[-2]
            (files/'expected').write_bytes(b''.join(expected))
            (files/'main.clj').write_text(CONTROL.replace('__MODE__',mode))
            row=case(files,'clj',(7,1,'stream',False,True))
            failures=sorted(k for k,v in row['checks'].items() if not v)
            assert failures=={'valid':[],'retain':['bound','stats'],'lose':['bytes'],'duplicate':['bytes']}[mode],row
            results[mode]=dict(peak=row['peak'],failures=failures)
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        files=Path(folder)
        (files/'main.clj').write_text('(binding [*out* *err*] (println "bad argument")) (System/exit 2)')
        assert all(case(files,'clj',VALID[3],'omit-max')['checks'].values())
        results['rejected']='passed'
    return results

if __name__=='__main__':
    results=checks()
    (ROOT/'controls.json').write_text(json.dumps(results,indent=2))
    print(results)
