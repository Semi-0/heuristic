"""Install the editor's compiler imports into its dedicated runtime root."""
from pathlib import Path
from shutil import copyfile
import argparse
import json
import os
import subprocess


def stage(root):
    here = Path(__file__).resolve().parent
    project = here.parents[1]
    deps = json.dumps(str(project / "src"))
    subprocess.run(["clojure", "-J-Xmx768m", "-J-XX:ActiveProcessorCount=2",
                    "-Sdeps", '{:deps {com.datomic/local {:mvn/version "1.0.301"}} '
                    ':aliases {:docs {:extra-paths [' + deps + ']}}}',
                    "-M:docs", "-i", str(project / "tools/offline_uuid.clj"),
                    "-m", "lain-harness.file-library", str(project), str(root.resolve() / "lain-documents")],
                   cwd=os.environ.get("LAIN_RUNTIME_ROOT", str(project.parent / "lain-harness-runtime")),
                   env={**os.environ, "LAIN_OFFLINE_UUID": "1"}, check=True)
    modules = root / "lain_harness"
    modules.mkdir(parents=True, exist_ok=True)
    for name in ("session_exports", "session_context", "session_mailbox", "binding_struct", "blazux", "completion", "model_trace", "model_worker", "admission", "connected_data", "dependency_model", "conversation_journal", "environment", "lexical_observation",
                 "model_io_session", "runtime", "soul_session", "source_parser",
                 "source_reader", "stream", "value_metadata"):
        copyfile(project / "src/lain_harness" / f"{name}.clj", modules / f"{name}.clj")
    for name in ("journal_store", "journal_pages", "journal_writer", "interact_views", "editor_dispatch_world", "editor_graph_inspection", "editor_api_catalog", "editor_api_reference", "subworld_editor", "editor_response_labels", "editor_context_tools", "editor_cell_results", "editor_live_history", "editor_stream_history", "editor_stream_worker", "editor_conversation", "editor_soul", "editor_model_io", "editor_dependency_worker", "editor_dependency_request", "editor_chronological_request", "editor_dependency_archive", "editor_prompts", "editor_library", "editor_chat_history", "editor_time", "editor_turns", "editor_compaction", "conversation_history", "identity_receipt", "editor_identity", "editor_workspace", "tool_observation", "dated_transcript"):
        copyfile(here / f"{name}.clj", modules / f"{name}.clj")
    copyfile(project / "model-refined.lain", root / "model-refined.lain")
    archive_cp = subprocess.check_output(
        ["clojure", "-Srepro", "-Sdeps", '{:deps {com.datomic/local {:mvn/version "1.0.301"}}}', "-Spath"],
        cwd=root, text=True)
    (root / "lain-documents/dependency-classpath").write_text(archive_cp)
    subprocess.run(["java", "-Xmx512m", "-XX:ActiveProcessorCount=2", "-cp", archive_cp.strip(),
                    "clojure.main", str(here / "publish_api_catalog.clj"), str(here / "api-docs.tsv"),
                    str(root.resolve() / "lain-documents/api")], check=True)
    native = root / "src/lain_harness"
    native.mkdir(parents=True, exist_ok=True)
    copyfile(project / "src/lain_harness/session_mailbox.clj", native / "session_mailbox.clj")
    for library in ("lib/session-effects.lain", "lib/conversation-session.lain", "lib/past-journal.lain", "lib/editor-inbox.lain", "lib/editor-results.lain", "lib/editor-session.lain"):
        copyfile(project / library, root / library)
    library = (project / "lib/model-io.lain").read_text()
    entry = ('(load-primitive-environment "src/lain_harness/model_io.clj"\n'
             '  :lain-harness.model-io/primitive-bindings 1)')
    if library.count(entry) != 1:
        raise ValueError("Expected the standard model I/O import")
    (root / "lib/model-io.lain").write_text(library.replace(
        entry, '(load-primitive-environment "lain_harness/editor_stream_worker.clj"\n'
               '  :lain-harness.editor-stream-worker/primitive-bindings 1)'))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime_root", type=Path)
    stage(parser.parse_args().runtime_root)
