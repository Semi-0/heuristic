const assert = require("node:assert/strict");
const http = require("node:http");
const { once } = require("node:events");
const { firefox } = require(process.env.PLAYWRIGHT_PATH || "../../../../lain-editor/node_modules/playwright");

async function connectionWithInterrupt(origin) {
  const feeds = new Set();
  let blocked = false;
  const server = http.createServer((request, response) => {
    const stream = request.url === "/live/events";
    if (stream && blocked) {
      response.destroy();
      return;
    }
    if (stream) feeds.add(response);
    const upstream = http.get(new URL(request.url, origin), incoming => {
      response.writeHead(incoming.statusCode, incoming.headers);
      incoming.pipe(response);
    });
    upstream.on("error", () => response.destroy());
    response.on("close", () => {
      feeds.delete(response);
      upstream.destroy();
    });
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return {
    url: 'http://127.0.0.1:' + server.address().port,
    disconnect() {
      blocked = true;
      for (const feed of feeds) feed.destroy();
    },
    reconnect() { blocked = false; },
    close() { server.close(); }
  };
}

async function main() {
  const url = process.argv[2] || "http://127.0.0.1:8742";
  const compound = process.argv[3] === "--compound";
  const browser = await firefox.launch();
  const connection = await connectionWithInterrupt(url);
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.addInitScript(() => {
      const measurements = [];
      window.liveMeasurements = measurements;
      new MutationObserver(changes => {
        for (const {target, attributeName} of changes) {
          if (target.id === "live" && attributeName === "data-revision") {
            measurements.push({
              revision: Number(target.dataset.revision),
              age: Date.now() - Number(target.dataset.observedAt)
            });
          }
        }
      }).observe(document, {subtree: true, attributes: true, attributeFilter: ["data-revision"]});
    });
    await page.goto(connection.url);
    await page.waitForFunction(() => window.liveMeasurements.length >= 31, undefined, {timeout: 60000});
    const measurements = await page.evaluate(() => window.liveMeasurements.slice(1, 31));
    assert.ok(measurements.every(({revision}, i) => !i || revision === measurements[i - 1].revision + 1));
    assert.match(await page.locator("#live-status").innerText(), /Connected/);
    assert.ok(await page.locator('svg [data-selected="true"]').count() >= 1);
    assert.match(await page.locator("#workspace").innerText(), /clock-1-enabled/);
    assert.deepEqual(await page.locator("#workspace h2").allTextContents(), compound ? [
      "Observed value", "Value chart", "Cell timeline", "Time stream", "Recorded dependencies", "Network topology", "Upstream tree"
    ] : [
      "Value chart", "Time stream", "Cell timeline", "Recorded dependencies", "Network topology", "Upstream tree", "Observed value"
    ]);
    const observed = page.getByRole("region", {name: "Observed value"});
    if (compound) {
      assert.match(await observed.innerText(), /Demo sensor/);
      assert.match(await observed.innerText(), /online/);
      assert.deepEqual(await page.locator(".cell-timeline tbody th").allTextContents(), ["reading", "adjusted", "beat"]);
      const simultaneous = await page.locator(".cell-timeline tbody tr").evaluateAll(rows => {
        const latest = rows.map(row => Array.from(row.cells).findLastIndex(cell => cell.querySelector("button")));
        return latest.every(index => index > 0) && new Set(latest).size === 1;
      });
      assert.ok(simultaneous, "cells observed together share a timeline column");
    }
    await page.locator('section[aria-labelledby="live-chart"] svg .mark-symbol').first().waitFor();
    const blocks = page.locator('section[aria-labelledby="live-timeline"] button');
    await blocks.nth(2).waitFor();
    await blocks.and(page.locator('[aria-pressed="false"]')).last().click();
    const pinned = blocks.and(page.locator('[aria-pressed="true"]'));
    const pinnedId = await pinned.getAttribute("data-sample-id");
    const pinnedValue = await observed.innerText();
    const revision = Number(await page.locator("#live").getAttribute("data-revision"));
    await page.waitForFunction(previous => Number(document.querySelector("#live").dataset.revision) > previous, revision);
    assert.equal(await pinned.getAttribute("data-sample-id"), pinnedId);
    assert.equal(await observed.innerText(), pinnedValue);
    await page.getByRole("button", {name: "Follow live"}).click();
    assert.notEqual(await pinned.getAttribute("data-sample-id"), pinnedId);
    assert.notEqual(await observed.innerText(), pinnedValue);
    assert.equal(await page.evaluate(() => performance.getEntriesByType("navigation").length), 1);
    assert.deepEqual(errors, []);

    connection.disconnect();
    await page.waitForFunction(() => document.getElementById("live-status").textContent.includes("Reconnecting"));
    const heldRevision = Number(await page.locator("#live").getAttribute("data-revision"));
    connection.reconnect();
    await page.waitForFunction(revision => Number(document.getElementById("live").dataset.revision) > revision, heldRevision);
    assert.match(await page.locator("#live-status").innerText(), /Connected/);
    assert.match(await page.locator("#workspace").innerText(), /clock-1-enabled/);
    assert.deepEqual(errors, []);

    await page.setViewportSize({width: 390, height: 844});
    const point = page.locator('.chart-surface .mark-symbol path').nth(3);
    await point.waitFor();
    await page.waitForFunction(() => document.querySelector('.chart-surface svg').clientWidth < 390);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390);
    await point.scrollIntoViewIfNeeded();
    const {x, y, width, height} = await point.boundingBox();
    await page.mouse.click(x + width / 2, y + height / 2);
    await page.getByRole("button", {name: "Follow live"}).waitFor();

    const sorted = measurements.map(({age}) => age).sort((a, b) => a - b);
    const p50 = sorted[Math.ceil(sorted.length * 0.5) - 1];
    const p95 = sorted[Math.ceil(sorted.length * 0.95) - 1];
    console.log(JSON.stringify({samples: sorted.length, p50Ms: p50, p95Ms: p95, missedRevisions: 0}));
    assert.ok(p95 < 1000, "local publication-to-display p95 should be below one second");
  } finally {
    await browser.close();
    connection.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
