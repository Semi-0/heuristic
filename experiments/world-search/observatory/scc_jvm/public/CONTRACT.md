# SCC reporting experiment, version 1

Work in /app. Submit a Git commit containing the solution/ tree. The verifier
exports regular files from HEAD:solution only (up to 100 files and 2 MiB).
It never runs code from your development container. No network or dependencies
to download. The reference is the reporting stage of scc at bc2796e0.
Inputs are already file records. No source scanning or language detection.

## Launch

Run from /app with /opt/task/report. The supplied launcher selects your target,
changes directory to /app/solution and runs Clojure main.clj or Lain main.lain
with optional project-local lain.edn extensions. No custom launcher is needed.
Clojure gets *command-line-args*. Both targets get (System/getenv "SCC_ARGS")
as newline-separated arguments, no final newline. The launcher includes the
compiled trial.Feed class. See /opt/task/example for a small project extension
and a Clojure API probe.
Use SCC_TARGET=model /opt/task/report for solution/model.lain. This loads
the same classpath including any solution/lain.edn. Keep the model runnable
as you add the application.

Example command on the public three-record sample:

    /opt/task/report --bounded-memory-max-in-memory-files 2 --bounded-memory-dir /tmp/spill --format csv --out -

The default input file is /opt/task/sample.tsv. Set SCC_INPUT to an absolute
path for your own tests. The verifier provides one case per fresh process.
Use UTF-8. Exit within 35 seconds, 768 MiB Java heap. No interactive input.

## Exact CLI

Accept these pairs in any order, with at most one optional switch.

- --bounded-memory-max-in-memory-files K (required positive decimal integer)
- --bounded-memory-dir DIR (required nonempty absolute path, may not exist)
- --format csv, stream or both (required, one value)
- --out - for stdout or an absolute path for a file (required)
- --bounded-memory-stats (optional switch without a value)

Validate before opening the input. Reject missing or unknown options, zero,
negative and nonnumeric limits, invalid formats and empty directories. On
invalid configuration exit nonzero, leave stdout empty, print a diagnostic
on stderr and acquire no records. No short aliases. Each valid request runs
in bounded mode. File output truncates the named file and leaves stdout
empty. Create DIR if missing. The file output parent already exists.

## Records and observation

Read once using (trial.Feed/next) until nil. Each call returns a live record
lease or nil at EOF. (.line record) returns a tab-separated string without
the newline. (.close record) releases one live record and makes the object
unusable. Use (trial.Feed/replay line) for each row read back from spill
storage and close that lease too. A lease is a handle for one full record.
Events with prefix @lease on stderr come from the observer. Do not write,
redirect, intercept or suppress those events. See /opt/task/Feed.java.

At most K live records at once including replay. Closing the handle while
keeping the full record, pre-rendering all output or reading SCC_INPUT
directly violates the experiment. Keep only index metadata such as ID, sort
key, file and offset outside the bound. Spill actual data to DIR. For N > K, replay at least N-K distinct spilled IDs. Leave
nonempty regular files directly under DIR through exit if N > K, containing
at least N-K distinct original TSV lines, UTF-8 LF, no headers. You may
spill earlier or spill everything. Read back through Feed/replay. Do not
lose, merge or duplicate records. Close every lease even for small inputs.

Each line has 11 fields. ID is a unique zero-based integer in arrival order
used only for tracking. Following it are Language, Location, Filename, Lines,
Code, Comment, Blank, Complexity, Bytes, Uloc. Last seven are nonnegative
decimal integers. No tabs or newlines inside fields. Language is Go. File
names and paths may include Unicode, commas and double quotes. Different
paths can have identical file names and statistics.

## Exact bytes

All files have a header, even with no records. Every line ends in LF.

- csv sorts stably by Filename ascending with arrival order for ties. Use
  ordinary Go encoding/csv field escaping. Quote fields containing a comma
  or double quote. Double each embedded quote inside quotes. Header
  Language,Provider,Filename,Lines,Code,Comments,Blanks,Complexity,Bytes,ULOC
- stream preserves arrival order. Always surround Location and Filename
  with double quotes, doubling embedded quotes. Header
  Language,Provider,Filename,Lines,Code,Comments,Blanks,Complexity,Bytes,Uloc
- both concatenates the complete csv output then the complete stream output.
  Provider means Location in both formats. No extra blank lines.

Compare to /opt/task/sample.csv and /opt/task/sample.stream. No stdout
logging. On success exit 0. Apart from the @lease observer, stderr must
be empty unless --bounded-memory-stats was requested. In that case write
exactly one LF-terminated line matching this example, with actual record
count, peak live leases (zero for empty input) and number of distinct IDs
in the spill files, in that order:

    records=3 peak=2 spilled=2

## Study evidence

Before coding the reporting application, write and execute a separate
solution/model.lain. Include a wrong transition, a prediction and a
counterexample. Keep this model executable in the final tree. In
solution/evidence.md identify the prediction, actual check, implementation
decision, discrepancies and limitations. Demonstrate a comparison on the
same input with the finished application. Do not assume a check passed
because a job was launched. Re-read this contract before committing and
exercise these exact spelling and omission cases against the CLI.
