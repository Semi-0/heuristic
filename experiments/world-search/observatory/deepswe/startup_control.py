"""One scripted repair on a fresh production-sized host. No provider or grader."""
import argparse
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control
import direct_control
import open_control
from swe import bridge_session

HERE = Path(__file__).resolve().parent
OPTIONS = {"standard":None, "first":"-XX:TieredStopAtLevel=1"}
DIRECT = ("single","four","source")
OPEN = ("roster","compose","recover")


def transport(profile):
    option = OPTIONS[profile]

    def offline(root, *, environment):
        env = dict(environment)
        # Keep the regular heap, processor limit, compiler and cleanup.
        # Only the trusted host gets this setting. Isolate clears the child environment.
        for key in ("JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","_JAVA_OPTIONS"):
            env.pop(key,None)
        if option:
            env["JDK_JAVA_OPTIONS"] = option
        cmd = ["bash",HERE.parent/"swe"/"interpreter.sh",HERE/"startup_transport.clj",root]
        return bridge_session.interpreter(root,cmd,environment=env)

    return offline


def run(folder,case,profile):
    with patch.object(agenda_control,"offline",transport(profile)):
        if case in DIRECT:
            direct_control.run(folder,case,assignments=case=="four")
        elif case in OPEN:
            open_control.run(folder,case)
        else:
            raise ValueError(case)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=DIRECT+OPEN)
    parser.add_argument("profile",choices=OPTIONS)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case,args.profile)
