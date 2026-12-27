// Made by scripts/build_app.py from scripts/sw_template.js: edit the template, not docs/sw.js.
// Keeps the dictionary on the phone. Each file is stored with its fingerprint, so an update downloads only what changed.
const FILES = {
"app.js": "8f507deac39430fa",
"data/entries.json": "9d2117bb9ceacd21",
"data/examples.json": "33bc1abc946f6c0a",
"data/lex/ar.json": "934a692bfca1b6ab",
"data/lex/ca.json": "6f9b348276b6da6a",
"data/lex/de.json": "b3e7e874f994cbfd",
"data/lex/en.json": "d67400c2843db5aa",
"data/lex/es.json": "efe921e842e75386",
"data/lex/fa.json": "ad45737a8a3fb182",
"data/lex/fr.json": "56429faf762f4302",
"data/lex/hi.json": "b0e169cbae515abe",
"data/lex/id.json": "bbf78c8e576d2608",
"data/lex/it.json": "d2ec78a9db0802af",
"data/lex/ja.json": "dcf0001ae1914a83",
"data/lex/ko.json": "ac9bd9d014cc5d3d",
"data/lex/ms.json": "e2b50b880c1bfedb",
"data/lex/nl.json": "12bcdc67b6406a7d",
"data/lex/no.json": "a9eba2eadc1c7054",
"data/lex/pl.json": "dafd26b3fd70c798",
"data/lex/pt.json": "0e20c1aec353360b",
"data/lex/ru.json": "635849a73115cc0c",
"data/lex/sv.json": "b1771a92a93dcaa4",
"data/lex/zh.json": "c394163e5bfcff93",
"data/meanings.json": "47422435088f4772",
"data/patterns.json": "3f6deb962ba80e68",
"data/relations.json": "8bf1d9bf26339df9",
"data/sentences.json": "2ed429c9836d4831",
"data/stats.json": "c54d6bd161c6d120",
"data/verbs.json": "de1f1e61b0c107d8",
"fonts/NotoSansTifinagh-Regular.ttf": "35303a158b698028",
"img/backdrop.jpg": "f2b4b6ba6559012d",
"img/banner.webp": "ee1e79befc5cd4e3",
"img/icon-180.png": "305d5f2a5744dfde",
"img/icon-192.png": "7f429e2c578d800c",
"index.html": "64f28085ad4cd627",
"install.js": "bb430e57dd588f55",
"manifest.webmanifest": "230d976fcd032569",
"sources.html": "dc6334676bd97d27",
"style.css": "4d78abc46f6ee085"
};
const SHELL = ["index.html", "app.js", "install.js", "style.css", "manifest.webmanifest", "fonts/NotoSansTifinagh-Regular.ttf", "img/banner.webp", "img/backdrop.jpg", "img/icon-180.png", "data/stats.json"];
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
