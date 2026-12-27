"""Direct and search-based assignments using the same scripted workers."""
import argparse
import os
from pathlib import Path

import agenda_control as control
import goal_tree_control as goal

SOURCES = {"direct":goal.PROGRAM, "search":(control.HERE.parent/"fixtures/reader-search.lain").read_text()}


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=SOURCES)
    args = parser.parse_args()
    source = SOURCES[args.case]
    control.exercise(args.folder.resolve(),assembly="open",responses=lambda:goal.replies(source),revisions=1)
    print(goal.verify(args.folder,source)[1])
