// Deep link into the normal editor. The opened Lain program declares its own UI.
const work = () => window.graph?.lain_editor?.frontend?.workspace;
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
async function waitFor(read, description) {
  const deadline = Date.now() + 75000;
  while (Date.now() < deadline) {
    const value = await read();
    if (value) return value;
    await delay(300);
  }
  throw Error(description);
}
async function api(op, fields = {}) {
  const response = await fetch("./api", {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({op, ...fields})});
  const receipt = await response.json();
  if (!response.ok || !receipt.ok) throw Error(receipt.error || response.statusText);
  return receipt.result;
}
function attachSessionView(pane, sessionId, filePane) {
  const url = new URL(location.href);
  url.searchParams.set("session", sessionId);
  history.replaceState(history.state, "", url);
  const nav = document.createElement("nav");
  nav.className = "soul-mobile-views";
  nav.setAttribute("aria-label", "Session view");
  const root = document.documentElement;
  const separateFile = filePane !== pane;
  nav.classList.toggle("soul-linked-source", separateFile);
  root.toggleAttribute("data-soul-linked-source", separateFile);
  const ownerPane = () => {
    const id = root.dataset.soulView === "saved" ? filePane : pane;
    return document.querySelector(`.pane[data-pane-id="${CSS.escape(id)}"]`);
  };
  function markPane() {
    const current = ownerPane();
    for (const other of document.querySelectorAll(".pane.soul-owner"))
      if (other !== current) other.classList.remove("soul-owner");
    if (current && !current.classList.contains("soul-owner")) current.classList.add("soul-owner");
  }
  markPane();
  new MutationObserver(markPane).observe(document.querySelector("#workspace"), { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });
  function show(view) {
    root.dataset.soulView = view;
    if (separateFile) work().state.select_pane_BANG_(view === "saved" ? filePane : pane);
    markPane();
    for (const button of nav.children) {
      button.setAttribute("aria-pressed", String(button.dataset.view === view));
      if (button.dataset.view === "running")
        button.textContent = view === "saved" ? "Back to running session" : "Running session";
    }
  }
  const views = separateFile
    ? [["running", "Running session"], ["saved", "View saved file"]]
    : [["editor", "Editor"], ["interact", "Interact"]];
  for (const [view, label] of views) {
    const button = document.createElement("button");
    button.dataset.view = view;
    button.textContent = label;
    button.addEventListener("click", () => show(view));
    nav.append(button);
  }
  show(separateFile ? "running" : "interact");
  document.body.prepend(nav);
  const viewport = window.visualViewport;
  if (viewport) {
    const size = () => {
      if (viewport.scale === 1) root.style.setProperty("--soul-height", viewport.height + "px");
    };
    size();
    viewport.addEventListener("resize", size);
  }
}
export async function existingSoul({requested, panes, path, storage, savedKey, status}) {
  const previousIds = [
    storage.getItem(savedKey),
    ...panes.filter(p => p.filename === path).map(p => p.sessionId)
  ].filter(Boolean);
  for (const id of new Set(requested ? [requested] : previousIds)) {
    let session;
    try {
      session = await status(id);
    } catch (error) {
      if (requested || !error.message.includes("Session not found")) throw error;
      if (storage.getItem(savedKey) === id) storage.removeItem(savedKey);
      continue;
    }
    const soulEntry = session.source?.startsWith('(load-lain "soul-refined.lain")') &&
      session.source.includes('(define soul-run');
    if (session.lifecycle !== "active" || !soulEntry) {
      if (requested) throw Error("This link requires an active Soul editor session.");
      continue;
    }
    return id;
  }
  return null;
}
async function open() {
  const editor = await waitFor(() => work()?.remote_files && work(), "Editor did not start");
  const workspace = editor.remote_files.client_id;
  const snapshot = async () => (await api("workspaces")).workspaces.find(w => w.workspace === workspace);
  const view = await waitFor(snapshot, "Editor did not connect");
  const path = "experiments/editor-chat/soul-editor.lain";
  const savedKey = "soul:last-session";
  const requested = new URL(location.href).searchParams.get("session");
  const id = await existingSoul({requested, panes: view.panes, path, storage: localStorage, savedKey,
    status: sessionId => api("session-status", {sessionId})});
  if (id) {
    const localOwner = () => window.cljs.core.clj__GT_js(editor.remote_files.snapshot())
      .panes.find(p => p.sessionId === id);
    let owner = localOwner();
    if (!owner) {
      // The editor ignores operations while busy or disconnected. Claim the idle
      // slot in the same callback that checks it, then read the committed pane.
      owner = await waitFor(() => {
        if (!editor.effects.connected_QMARK_() || window.cljs.core.deref(editor.state.busy_QMARK_)) return false;
        return localOwner() || editor.effects.reopen_session_BANG_(id).then(() => {
          const reopened = localOwner();
          if (!reopened) throw Error(window.cljs.core.deref(editor.state.message) || "Session reopen failed.");
          return reopened;
        });
      }, "Editor did not become ready to reopen the session.");
    }
    localStorage.setItem(savedKey, id);
    const file = await api("files/watch", {path});
    const session = await api("session-status", {sessionId: id});
    if (session.appliedExtensions?.some(ext => ext.source.startsWith(";; Interact view: interact-window\n"))) {
      editor.state.set_display_BANG_(owner.id, window.cljs.core.keyword("cell"), "interact-window");
    }
    if (file.exists && file.source !== session.source) {
      const visible = p => document.querySelector(`.pane[data-pane-id="${CSS.escape(p.id)}"]`);
      const linked = (await snapshot()).panes.find(p =>
        p.filename === path && p.fileVersion && !p.sessionId && visible(p));
      const filePane = linked?.id ?? (await api("load-file", {workspace, path})).pane;
      await waitFor(async () => (await snapshot()).panes.some(p => p.id === filePane && p.fileVersion),
        "The current Soul source file could not be opened");
      return attachSessionView(owner.id, id, filePane);
    }
    return attachSessionView(owner.id, id, owner.id);
  }
  const {pane} = await api("load-file", {workspace, path});
  const current = async () => (await snapshot())?.panes.find(p => p.id === pane);
  await waitFor(async () => (await current())?.fileVersion, "Source file could not be opened");
  await waitFor(() => editor.effects.connected_QMARK_() &&
    !window.cljs.core.deref(editor.state.busy_QMARK_), "Editor did not become ready to run");
  await editor.effects.run_BANG_(pane, "run");
  const sessionId = await waitFor(async () => (await current())?.sessionId, "Soul runtime did not start");
  localStorage.setItem(savedKey, sessionId);
  return attachSessionView(pane, sessionId, pane);
}
if (typeof window !== "undefined") {
  open().catch(showError);
}

function showError(error) {
  const status = document.createElement("p");
  status.setAttribute("role", "alert");
  status.textContent = error.message;
  if (new URL(location.href).searchParams.has("session") &&
      (error.message.includes("Session not found") || error.message.includes("requires an active Soul"))) {
    const link = document.createElement("a");
    link.href = "./";
    link.textContent = "Open Soul";
    status.append(" ", link);
  }
  document.body.prepend(status);
}
