"""Replay old verifier evidence against the new submission adapter. No Docker or agents."""
import argparse
import json
from pathlib import Path
import tempfile

from submission import digest, grade, materialize, payload, pinned, receive, require, verifier_inputs


def audit(root, prompts):
    cache = root/"grading"
    controls = json.loads((cache/"audit.json").read_bytes())["controls"]
    data = []
    for number in range(1,11):
        task = materialize(root,prompts,number)
        tests = verifier_inputs(cache,task)
        original = controls[number-1]
        require(task.name==original["task"],"Wrong task order")
        for mode in ("base","reference"):
            folder = cache/"results"/f"{number:02d}-{mode}"
            terminal = json.loads((folder/"end.json").read_bytes())
            proof = json.loads((folder/"verify.json").read_bytes())
            patch = pinned(folder/"model.patch",terminal["committed"])
            require(proof["image"]==task.image and proof["base"]==task.base and proof["exit"]==0
                    and proof["mode"]==mode and proof["input_sha256"]==digest(payload(tests,patch))
                    and terminal["received"]==terminal["committed"], "Different verifier material")
            if number==1:
                # The two original SCC controls predate preservation of the raw tar.
                score = grade(json.loads(tests["config.json"]),folder/"verifier",raw_go=True)
            else:
                raw = pinned(folder/"verify.bin",proof["output_sha256"])
                with tempfile.TemporaryDirectory() as temp:
                    judgement = receive(task,terminal["producer"],terminal["committed"],
                                        folder,Path(temp),tests,raw)
                    require(judgement["verifier"]==terminal["verifier"], "Changed verifier identity")
                    score = judgement["score"]
            require(score["reward"]==int(mode=="reference") and
                    all(original[mode][k]==v for k,v in score.items()), "Grade differs from archive")
            data.append(dict(pair=number,mode=mode,source="raw" if number>1 else "reports",**score))
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path)
    parser.add_argument("prompts",type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.cache,args.prompts),indent=2))
