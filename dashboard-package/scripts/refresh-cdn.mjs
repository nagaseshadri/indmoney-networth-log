// Runs automatically after `npm publish` (the "postpublish" script).
// Waits until jsDelivr resolves "@1" to the version just published, then
// clears jsDelivr's cache so every dashboard loads the new code.
import { readFileSync } from "node:fs";

const { name, version } = JSON.parse(readFileSync(new URL("../package.json", import.meta.url)));
const resolveUrl = `https://data.jsdelivr.com/v1/packages/npm/${name}/resolved?specifier=1`;
const purgeUrls = ["dashboard.js", "version.js"].map((f) => `https://purge.jsdelivr.net/npm/${name}@1/dist/${f}`);
const purgeUrl = purgeUrls.join(" ");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function resolved() {
  try { const r = await fetch(resolveUrl, { cache: "no-store" }); return r.ok ? (await r.json()).version : null; }
  catch { return null; }
}

console.log(`Waiting for jsDelivr to see ${name}@${version}…`);
let seen = null;
for (let i = 0; i < 30; i++) {          // up to ~10 minutes
  seen = await resolved();
  if (seen === version) break;
  await sleep(20000);
}
if (seen !== version) {
  console.log(`jsDelivr still shows ${seen ?? "nothing"}. Run this later yourself:\n  curl -s ${purgeUrl}`);
  process.exit(0);
}
for (const u of purgeUrls) {
  try {
    const r = await fetch(u);
    const body = await r.json().catch(() => ({}));
    console.log(r.ok ? `jsDelivr cache refreshed for ${u.split("/").pop()} (${body.status ?? r.status}).` : `Refresh failed (HTTP ${r.status}). Run: curl -s ${u}`);
  } catch (e) {
    console.log(`Refresh failed (${e.message}). Run: curl -s ${u}`);
  }
}
console.log(`Open dashboards switch to ${version} the next time they load.`);
