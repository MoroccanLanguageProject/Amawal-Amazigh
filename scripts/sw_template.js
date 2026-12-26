// Made by scripts/build_app.py from scripts/sw_template.js: edit the template, not docs/sw.js.
// Keeps the dictionary on the phone. Each file is stored with its fingerprint, so an update downloads only what changed.
const FILES = /*FILES*/{};
const SHELL = /*SHELL*/[];
const CACHE = "agaraw", FULL = "is-full";
const here = p => new URL(p, self.registration.scope).href, key = p => here(p) + "?h=" + FILES[p];

async function good(buf, p) {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", buf));
  return [...d].map(x => x.toString(16).padStart(2, "0")).join("").startsWith(FILES[p]);
}
// From the phone if it is there, otherwise from the site; stored only when it is exactly this version of the file
async function file(p, must) {
  const c = await caches.open(CACHE), old = await c.match(key(p));
  if (old) return old;
  const r = await fetch(key(p), {cache: "no-store"});
  if (!r.ok) { if (must) throw Error(p); return r }
  const buf = await r.arrayBuffer(), res = () => new Response(buf, {headers: {"Content-Type": r.headers.get("Content-Type") || ""}});
  if (await good(buf, p)) await c.put(key(p), res()).catch(e => { if (must) throw e });
  else if (must) throw Error("another version of " + p);
  return res();
}
async function saveAll(tell) {
  const c = await caches.open(CACHE), all = Object.keys(FILES);
  await c.put(here(FULL), new Response("1"));
  let n = 0; tell?.(n, all.length);
  for (const p of all) { if (!await c.match(key(p))) await file(p, true); tell?.(++n, all.length) }
}
self.addEventListener("install", e => e.waitUntil((async () => {
  for (const p of SHELL) await file(p, true);
  if (await (await caches.open(CACHE)).match(here(FULL))) await saveAll();      // an installed app is complete before it changes version
})()));
self.addEventListener("activate", e => e.waitUntil((async () => {
  const c = await caches.open(CACHE), keep = new Set([here(FULL), ...Object.keys(FILES).map(key)]);
  for (const r of await c.keys()) if (!keep.has(r.url)) await c.delete(r);
  await self.clients.claim();
})()));
self.addEventListener("message", e => {
  if (e.data === "use new version") self.skipWaiting();
  if (e.data === "save all") e.waitUntil(saveAll((n, of) => e.source?.postMessage({n, of})).catch(() => e.source?.postMessage({failed: true})));
});
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url), scope = new URL(self.registration.scope);
  if (e.request.method !== "GET" || u.origin !== scope.origin || !u.pathname.startsWith(scope.pathname)) return;
  const p = decodeURIComponent(u.pathname.slice(scope.pathname.length)) || "index.html";
  if (p in FILES) e.respondWith(file(p));
});
