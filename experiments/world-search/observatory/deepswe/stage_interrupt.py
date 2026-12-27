"""Install the optional review channel and Lain interrupt handler in a fresh tree."""
from pathlib import Path
import subprocess
import sys
import tomllib

from stage_guard import OBS, ROOT, split
from stage_early import stage as install


def stage(destination):
    root = destination.absolute()
    install(root)
    obs = root/OBS.relative_to(ROOT)
    patch = str(OBS/"deepswe"/"review-messages.patch")
    cmd = ["git","-C",str(root),"apply","--whitespace=error"]
    subprocess.run([*cmd,"--check",patch],check=True)
    subprocess.run([*cmd,patch],check=True)

    def read(name):
        return (obs/name).read_text()

    def write(name,body):
        with (obs/name).open("x") as f:
            f.write(body)

    base = read("portfolios/early.toml")
    prior = tomllib.loads(base)
    program, = prior["program"]
    before,rest = split(read(program),":assignments true")
    write("deepswe/addressed.lain",before+":review-peers crew "+rest)
    for field,name in (("offer","interrupt_query.lain"),("initial","deepswe/interrupt_watch.lain")):
        head,question = split(read(prior[field]),"(define supervise:question")
        _,menu = split(question,"(define supervise:menu")
        head += (read("interrupt.lain") if field=="offer" else "")
        if menu.count("(step:read (data:record")!=1:
            raise ValueError("Check signal table")
        write(name,head+read("interrupt_question.lain")+read("interrupt_menu.lain")+
              menu.replace("(step:read (data:record","(supervise:with-interrupts (data:record"))
        base = base.replace(prior[field],name)
    write("interrupt_reference.txt",read("interrupt_review.txt")+"\n"+read(prior["review"]))
    write("interrupt_start.txt",read("interrupt_author.txt")+"\n"+read(prior["author"]))
    base = (base.replace(program,"deepswe/addressed.lain")
                .replace(prior["author"],"interrupt_start.txt")
                .replace(prior["review"],"interrupt_reference.txt")
                .replace('"generation_within.lain"]','"generation_within.lain", "interrupt.lain"]'))
    if tomllib.loads(base)["library"]!=prior["library"]+["interrupt.lain"]:
        raise ValueError("Missing interrupt edit")
    write("portfolios/interrupt.toml",base)
    print("Installed planner messages and Lain interrupt at",root)


if __name__=="__main__":
    stage(Path(sys.argv[1]))
