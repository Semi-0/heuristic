"""Exec a bounded, credential-free Lain JVM with only its pinned classpath."""
import ctypes as c
import os
from pathlib import Path
import resource
import sys

# Linux user, PID and mount namespaces plus an inherited socket prohibition.
# Avoid depending on the ability to configure a network interface.
sec = c.CDLL("libseccomp.so.2")
sec.seccomp_init.restype = c.c_void_p
ctx = c.c_void_p(sec.seccomp_init(0x7fff0000))
if not ctx:
    raise RuntimeError("Cannot create worker filter")
for name in (b"socket", b"socketpair", b"connect", b"bind", b"listen", b"ptrace",
             b"unshare", b"setns", b"mount", b"bpf", b"keyctl", b"io_uring_setup"):
    nr = sec.seccomp_syscall_resolve_name(name)
    if nr < 0 or sec.seccomp_rule_add(ctx, 0x50001, nr, 0):
        raise RuntimeError("Cannot restrict " + name.decode())
fd = os.memfd_create("worker-filter")
if sec.seccomp_export_bpf(ctx, fd):
    raise RuntimeError("Cannot export worker filter")
os.lseek(fd, 0, 0)
os.set_inheritable(fd, True)
root = Path(__file__).resolve().parents[1]
runtime = Path.cwd()
jdk = Path(sys.argv[1]).resolve()
args = ["bwrap", "--unshare-user", "--unshare-pid", "--unshare-ipc", "--unshare-uts",
        "--die-with-parent", "--new-session", "--cap-drop", "ALL",
        "--clearenv", "--setenv", "LANG", "C.UTF-8", "--setenv", "HOME", "/tmp",
        "--proc", "/proc", "--dev", "/dev", "--size", "33554432", "--tmpfs", "/tmp",
        "--ro-bind", "/usr/lib", "/usr/lib", "--symlink", "usr/lib", "/lib",
        "--ro-bind", str(jdk), "/java", "--chdir", "/tmp", "--seccomp", str(fd)]
if Path("/lib64").exists():
    args += ["--ro-bind", "/lib64", "/lib64"]
for folder in ("propagators", "graph"):
    args += ["--ro-bind", str(runtime / folder), "/runtime/" + folder]
args += ["--ro-bind", str(root / "world"), "/libsrc/world",
         "--ro-bind", str(root / "observatory/scene.clj"), "/libsrc/observatory/scene.clj",
         "--ro-bind", str(root / "observatory/strategies.lain"), "/libsrc/observatory/strategies.lain",
         "--ro-bind", str(root / "observatory/contexts.lain"), "/libsrc/observatory/contexts.lain",
         "--ro-bind", str(root / "observatory/study.lain"), "/libsrc/observatory/study.lain",
         "--ro-bind", str(root / "observatory/history.lain"), "/libsrc/observatory/history.lain",
         "--ro-bind", str(root / "observatory/feedback.lain"), "/libsrc/observatory/feedback.lain",
         "--ro-bind", str(root / "observatory/worker.clj"), "/libsrc/observatory/worker.clj"]
# The isolated planner can opt into the same pure finite-search library as
# the parent. Never mount the live session, task, verifier or a supplied path.
for name in ("adapter.clj", "flow.clj", "goals.clj", "proof.clj", "continuations.lain",
             "choice.lain", "contradiction.lain", "knowledge.lain", "resolution.lain", "ddb.lain"):
    args += ["--ro-bind", str(root / "search" / name), "/libsrc/search/" + name]
for src in runtime.glob("*.clj"):
    args += ["--ro-bind", str(src), "/runtime/" + src.name]
cp = ["/runtime", "/libsrc"]
if "OBS_COMPILER_DIR" in os.environ:
    # Only the trusted session compiler and its dependencies. The parent
    # finished emitting these classes before it read the first request.
    args += ["--ro-bind", os.environ["OBS_COMPILER_DIR"], "/compiler"]
    cp.insert(0, "/compiler")
for folder in ("leapfrog", "differential_leapfrog", "L-2/src", "reference", "deprecated"):
    if not (runtime / folder).is_dir():
        continue
    args += ["--ro-bind", str(runtime / folder), "/runtime/" + folder]
    cp.append("/runtime/" + folder)
for item in sys.argv[2].split(os.pathsep):
    if "/.gitlibs/libs/lain-editor/" in item:
        continue
    if item.endswith(".jar") or "/.gitlibs/libs/" in item:
        path = "/deps/" + str(len(cp)) + (".jar" if item.endswith(".jar") else "")
        args += ["--ro-bind", str(Path(item).resolve(strict=True)), path]
        cp.append(path)
args += ["/java/bin/java", "-Xmx480m", "-XX:ActiveProcessorCount=2", "-XX:+UseSerialGC",
         "-XX:MaxMetaspaceSize=192m", "-XX:CompressedClassSpaceSize=96m",
         "-XX:ReservedCodeCacheSize=64m", "-XX:MaxDirectMemorySize=48m",
         "-XX:+ExitOnOutOfMemoryError", "-XX:-UsePerfData", "-cp", ":".join(cp),
         "clojure.main", "-e", "(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ 0) nil)",
         "-m", "observatory.worker"]
if sys.argv[3:] in (["strategies"],["history"]):
    args.append(sys.argv[3])
for res, limit in [(resource.RLIMIT_CPU, 100), (resource.RLIMIT_AS, 2304*1024**2),
                   (resource.RLIMIT_FSIZE, 8*1024**2), (resource.RLIMIT_NOFILE, 384)]:
    resource.setrlimit(res, (limit, limit))
os.execvp("bwrap", args)
