import assert from "node:assert/strict";
import test from "node:test";
import {existingSoul} from "./open.mjs";

const path = "experiments/editor-chat/soul-editor.lain";
const active = {lifecycle: "active", source: '(load-lain "soul-refined.lain")\n(define soul-run 1)'};
function options(values = {}) {
  return {path, panes: [{filename: path, sessionId: "first"}], savedKey: "main",
    storage: {getItem: () => "remembered", removeItem() {}},
    status: async () => active, ...values};
}
test("the open file can change while the current session stays active", async () => {
  assert.equal(await existingSoul(options({storage: {getItem: () => null}})), "first");
});
test("a detached main session can be reopened from its remembered ID", async () => {
  assert.equal(await existingSoul(options({panes: []})), "remembered");
});
test("an explicit link takes precedence, including a stopped session", async () => {
  assert.equal(await existingSoul(options({requested: "experiment"})), "experiment");
  await assert.rejects(existingSoul(options({requested: "stopped",
    status: async () => { throw Error("Session not found; Run explicitly"); }})), /Session not found/);
});
test("a transient status error does not start another worker", async () => {
  await assert.rejects(existingSoul(options({status: async () => { throw Error("Gateway timeout"); }})), /timeout/);
});
test("a stopped remembered session falls back to a live file pane", async () => {
  assert.equal(await existingSoul(options({status: async id => {
    if (id === "remembered") throw Error("Session not found; Run explicitly");
    return active;
  }})), "first");
});
