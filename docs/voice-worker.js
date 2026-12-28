"use strict";
// Says a Tifinagh word on this device, away from the page so that nothing freezes. No sound is stored.
const FILES={"ort.js": [53796, "b8a78c408c40da65"], "ort.mjs": [24738, "30ed0b5cd1182ede"], "ort.wasm.gz": [3799557, "ff3ceb5edf9744c4"], "letters.onnx": [15317381, "f0015119b5bb43a6"], "sound.onnx": [22322107, "9c6c24dba0a8a0fd"]};   // size, fingerprint
const IDS={" ": 34, "a": 7, "b": 2, "d": 15, "e": 33, "f": 13, "g": 24, "h": 0, "i": 21, "j": 1, "k": 23, "l": 22, "m": 26, "n": 29, "q": 17, "r": 11, "s": 20, "t": 12, "u": 6, "w": 32, "y": 35, "z": 16, "â": 19, "ÿ": 28, "ġ": 25, "š": 8, "ε": 3, "ḍ": 30, "ḥ": 10, "ḫ": 18, "ṣ": 4, "ṭ": 5, "ẓ": 31};
const CACHE="agaraw-voice", key=f=>new URL("voice/"+f+"?h="+FILES[f][1],self.location.href).href;
const LATIN=Object.fromEntries([..."ⴰⴱⴳⴷⴹⴼⴽⵀⵃⵄⵅⵇⵉⵊⵍⵎⵏⵓⵔⵕⵖⵙⵚⵛⵜⵟⵡⵢⵣⵥⵯⴵⵞⵒⵠⴸⴻ"].map((c,i)=>[c,[..."abgdḍfkhḥɛxqijlmnurṛɣsṣctṭwyzẓʷǧčpvde"][i]]));
const SPELL={"ɛ":"ε",x:"ḫ","ɣ":"ġ",c:"š","ǧ":"dj","č":"tš",p:"b",v:"f","ṛ":"â","ʷ":"ÿ"};   // the letters the voice was trained with

// The reading rules, the same as in scripts/voice/train.py
function read(word){
  const u=[], vowel=x=>x!==undefined&&"aiue".includes(x);
  for(const ch of word){const c=LATIN[ch], p=u[u.length-1]; if(!c)continue;
    if(p===c&&!vowel(c))u[u.length-1]=c+c; else if(c==="ʷ"&&p)u[u.length-1]+=c; else u.push(c)}
  for(let i=u.length-1;i>0;i--){
    if(vowel(u[i])||vowel(u[i-1])||vowel(u[i+1]))continue;
    if(i===u.length-1&&u[i]==="t"&&u[i-1].length===1&&i>1&&vowel(u[i-2]))continue;
    u.splice(i,0,"e")}
  return u.join("");
}
const spell=t=>[...t.replace(/[^\u2D30-\u2D7F]+/g," ").trim().split(" ").map(read).join(" ")].map(c=>SPELL[c]??c).join("");

async function stored(f){const c=await caches.open(CACHE).catch(()=>null), r=await c?.match(key(f));return r&&r.arrayBuffer()}
async function get(f,tell){
  const old=await stored(f); if(old){tell(old.byteLength);return old}
  const r=await fetch(key(f)); if(!r.ok)throw Error(f);
  const d=new Uint8Array(FILES[f][0]), from=r.body.getReader(); let n=0;
  for(;;){const {done,value}=await from.read();if(done)break;if(n+value.length>d.length)throw Error(f);d.set(value,n);n+=value.length;tell(value.length)}
  const h=[...new Uint8Array(await crypto.subtle.digest("SHA-256",d))].map(x=>x.toString(16).padStart(2,"0")).join("");
  if(!h.startsWith(FILES[f][1]))throw Error("damaged "+f);
  const c=await caches.open(CACHE).catch(()=>null);
  if(c){for(const k of await c.keys())if(k.url.split("?")[0]===key(f).split("?")[0])await c.delete(k);await c.put(key(f),new Response(d)).catch(()=>{})}
  return d.buffer;
}
let voice=null;
function load(){return voice??=(async()=>{
  const all=Object.values(FILES).reduce((a,x)=>a+x[0],0); let n=0, last=-1;
  const tell=k=>{n+=k;const p=Math.min(99,Math.floor(100*n/all));if(p!==last)postMessage({percent:last=p})}, b={};
  for(const f in FILES)b[f]=await get(f,tell);
  const url=(x,type)=>URL.createObjectURL(new Blob([x],{type}));
  importScripts(url(b["ort.js"],"text/javascript"));
  ort.env.wasm.numThreads=1; ort.env.wasm.wasmPaths={mjs:url(b["ort.mjs"],"text/javascript")};
  ort.env.wasm.wasmBinary=await new Response(new Blob([b["ort.wasm.gz"]]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const o={executionProviders:["wasm"]};
  return [await ort.InferenceSession.create(new Uint8Array(b["letters.onnx"]),o),await ort.InferenceSession.create(new Uint8Array(b["sound.onnx"]),o)];
})().catch(e=>{voice=null;throw e})}

function noise(seed){return()=>{const r=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
  return Math.sqrt(-2*Math.log(r()+1e-12))*Math.cos(2*Math.PI*r())}}
async function say(text){
  const [letters,sound]=await load(), s=spell(text), ids=[0];
  for(const c of s)if(c in IDS)ids.push(IDS[c],0);
  if(ids.length<3)throw Error("no letters");
  const L=ids.length, e=await letters.run({ids:new ort.Tensor("int64",BigInt64Array.from(ids,BigInt),[1,L])});
  // time for each letter: a word alone needs more than in a sentence, and room before and after
  const d=Array.from(e.logd.data,Math.exp); let sum=0; for(let i=1;i<L-1;i++)sum+=d[i];
  const more=Math.max(1,(160+70*s.replace(/ /g,"").length)/16/sum); for(let i=1;i<L-1;i++)d[i]*=more;
  d[0]=Math.max(d[0],5); d[L-1]=Math.max(d[L-1],8);
  const at=[]; let t=0,done=0; d.forEach((x,i)=>{t+=x;const n=Math.max(1,Math.round(t)-Math.round(done));done=t;for(let k=0;k<n;k++)at.push(i)});
  const F=at.length, C=192, z=new Float32Array(C*F), r=noise(7), m=e.m.data, v=e.logs.data;
  for(let c=0;c<C;c++)for(let f=0;f<F;f++){const i=at[f]*C+c;z[c*F+f]=m[i]+r()*Math.exp(v[i])*.667}
  const x=Float32Array.from((await sound.run({z:new ort.Tensor("float32",z,[1,C,F])})).wave.data);
  let top=1e-6; for(const y of x)top=Math.max(top,Math.abs(y));
  for(let i=0;i<x.length;i++)x[i]*=.9/top*Math.min(1,i/80,(x.length-1-i)/240);
  return x;
}
let queue=Promise.resolve();
onmessage=({data})=>{
  if(data.check)return Promise.all(Object.keys(FILES).map(async f=>!!await (await caches.open(CACHE)).match(key(f)))).then(a=>postMessage({ready:a.every(Boolean)}),()=>postMessage({ready:false}));
  queue=queue.then(()=>say(data.text)).then(x=>postMessage({text:data.text,x},[x.buffer]),e=>postMessage({text:data.text,failed:String(e&&e.message||e)}));
};
