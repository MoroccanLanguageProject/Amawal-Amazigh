// Made by scripts/build_app.py from scripts/sw_template.js: edit the template, not docs/sw.js.
// Keeps the dictionary on the phone. Each file is stored with its fingerprint, so an update downloads only what changed.
const FILES = {
"app.js": "e05aa703caee7913",
"data/entries.json": "3096c9150f06cc10",
"data/examples.json": "33bc1abc946f6c0a",
"data/lex/ar.json": "8b9b282d7cce2166",
"data/lex/ca.json": "aead30be60c5c66f",
"data/lex/de.json": "3361c9787131e371",
"data/lex/en.json": "5643a79f6066c5f3",
"data/lex/es.json": "0c0808d763d0b647",
"data/lex/fa.json": "9181c73986ffc27a",
"data/lex/fr.json": "3899ec887e7a7cf8",
"data/lex/hi.json": "a810fbad0f3ea35f",
"data/lex/id.json": "169c76664f1963fd",
"data/lex/it.json": "e6f553a959fac537",
"data/lex/ja.json": "1551f0f1d1ea6482",
"data/lex/ko.json": "786facb093c69982",
"data/lex/ms.json": "20751a5f48987322",
"data/lex/nl.json": "6ce82bec9924aa13",
"data/lex/no.json": "5f0fa1ef322d094b",
"data/lex/pl.json": "57aad2c12dfa7930",
"data/lex/pt.json": "f7e3b2e3cca22609",
"data/lex/ru.json": "901a547093d6335b",
"data/lex/sv.json": "97545c1af046c1e2",
"data/lex/zh.json": "c460b1383a844822",
"data/meanings.json": "4c95b5e9a65f4e6b",
"data/patterns.json": "3f6deb962ba80e68",
"data/relations.json": "64f3d8134976f7ad",
"data/sentences.json": "2ed429c9836d4831",
"data/stats.json": "2cb5b6bf78c54079",
"data/verbs.json": "de1f1e61b0c107d8",
"fonts/NotoSansTifinagh-Regular.ttf": "35303a158b698028",
"img/backdrop.jpg": "f2b4b6ba6559012d",
"img/banner.webp": "ee1e79befc5cd4e3",
"img/icon-180.png": "305d5f2a5744dfde",
"img/icon-192.png": "7f429e2c578d800c",
"index.html": "a3c38b943bc24aed",
"install.js": "bb430e57dd588f55",
"manifest.webmanifest": "230d976fcd032569",
"style.css": "839f2a203bf47e3d",
"voice-worker.js": "95594936de68edd4",
"voice.js": "e894338b22882127"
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
