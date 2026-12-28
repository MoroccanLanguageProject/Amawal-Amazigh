"use strict";
// The sound button on each word. The voice is downloaded once, only after a first tap.
(()=>{
const MB=42, RATE=16000;
const T={
 en:{say:"Listen",ask:`The voice is downloaded once (about ${MB} MB). Then it also works without internet.`,get:"Download",no:"Not now",by:"Voice: Abdelhaque Id Ali",load:p=>`Downloading the voice: ${p}%`,open:"Preparing the voice…",bad:"The voice could not be loaded. Check the internet connection and try again.",close:"Close"},
 fr:{say:"Écouter",ask:`La voix se télécharge une seule fois (environ ${MB} Mo). Elle marche ensuite aussi sans internet.`,get:"Télécharger",no:"Plus tard",by:"Voix : Abdelhaque Id Ali",load:p=>`Téléchargement de la voix : ${p} %`,open:"Préparation de la voix…",bad:"La voix n’a pas pu être chargée. Vérifiez la connexion internet et réessayez.",close:"Fermer"},
 ar:{say:"استمع",ask:`يُحمَّل الصوت مرة واحدة فقط (حوالي ${MB} ميغابايت)، ثم يعمل أيضًا بدون إنترنت.`,get:"تحميل",no:"ليس الآن",by:"الصوت: عبد الحق إد علي",load:p=>`جارٍ تحميل الصوت: ${p}%`,open:"جارٍ تحضير الصوت…",bad:"تعذّر تحميل الصوت. تحقق من الاتصال بالإنترنت ثم حاول مرة أخرى.",close:"إغلاق"}};
const tr=()=>T[document.documentElement.lang]||T.en, box=document.getElementById("voice");
const ICON='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500z" fill="currentColor"/><path class="v1" d="M15.500 9a4.200 4.200 0 0 1 0 6"/><path class="v2" d="M18.200 6.300a8 8 0 0 1 0 11.400"/></svg>';
const able=typeof Worker!=="undefined"&&typeof WebAssembly!=="undefined"&&typeof DecompressionStream!=="undefined"&&"caches" in window&&(window.AudioContext||window.webkitAudioContext);
let worker=null, ready=null, ctx=null, src=null, want=null, view=null; const heard=new Map();

const make=(tag,txt,fn)=>{const e=document.createElement(tag);e.textContent=txt;if(fn){e.type="button";e.onclick=fn}return e};
function show(v){view=v;const t=tr();box.replaceChildren();box.hidden=!v;if(!v)return;
  if(v.ask){const p=make("p",t.ask);p.append(document.createElement("br"),make("small",t.by));box.append(p,make("button",t.get,()=>{unlock();show({percent:0});ask()}),make("button",t.no,()=>{idle();show(null)}));box.lastChild.className="no"}
  else if(v.failed){box.append(make("p",t.bad),make("button",t.close,()=>show(null)))}
  else box.append(make("p",v.percent<99?t.load(v.percent):t.open))}
const mark=(b,c)=>{if(b)b.className="say"+(c?" "+c:"")};
function idle(){mark(want?.b);want=null}
function unlock(){ctx??=new (window.AudioContext||window.webkitAudioContext)();if(ctx.state!=="running")ctx.resume().catch(()=>{})}
function play(x,b){if(src){src.onended=null;try{src.stop()}catch{}mark(src.button)}
  const a=ctx.createBuffer(1,x.length,RATE);a.getChannelData(0).set(x);src=ctx.createBufferSource();src.buffer=a;src.button=b;src.connect(ctx.destination);
  mark(b,"on");src.onended=()=>mark(b);src.start()}
function ask(){worker.postMessage({text:want.text})}
function start(){return new Promise(ok=>{
  if(!worker){worker=new Worker("voice-worker.js");
    worker.onerror=()=>{worker=null;ready=null;if(want){idle();show({failed:true})}ok()};
    worker.onmessage=({data:d})=>{
      if("ready" in d){ready=d.ready;ok()}
      else if("percent" in d){if(!ready&&view&&!view.ask)show({percent:d.percent})}
      else if(d.failed){if(want?.text===d.text){idle();if(d.failed!=="no letters")show({failed:true})}}
      else{ready=true;if(heard.size>40)heard.clear();heard.set(d.text,d.x);if(view&&!view.ask)show(null);if(want?.text===d.text){const b=want.b;want=null;play(d.x,b)}}}}
  worker.postMessage({check:true})})}
async function tap(text,b){
  unlock();idle();
  if(heard.has(text)){play(heard.get(text),b);return}
  want={text,b};mark(b,"busy");
  if(ready===null)await start();
  if(want?.b!==b)return;
  if(ready)ask();else if(!view||view.failed)show({ask:true});      // while it downloads, the last word tapped is said at the end
}
window.sayButton=(text)=>{if(!able||!/[\u2D30-\u2D67]/.test(text))return null;
  const b=make("button","",()=>tap(text,b));b.innerHTML=ICON;b.className="say";b.title=tr().say;b.setAttribute("aria-label",`${tr().say}: ${text}`);return b};
new MutationObserver(()=>{if(view)show(view)}).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
})();
