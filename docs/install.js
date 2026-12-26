"use strict";
// Installing the site as an app, saving it for use without internet, and updates
(()=>{
const T={
 en:{get:"Use the dictionary as an app, even without internet.",btn:"Install",ios:"Put the dictionary on your iPhone, even without internet: open this page in Safari, tap Share, then “Add to Home Screen”.",close:"Close",
  saving:p=>`Saving the dictionary for use without internet: ${p}%`,ok:"Ready for use without internet",wait:"The dictionary will be fully saved the next time you open it with internet.",upd:"New version available",use:"Update"},
 fr:{get:"Utilisez le dictionnaire comme une application, même sans internet.",btn:"Installer",ios:"Mettez le dictionnaire sur votre iPhone, même sans internet : ouvrez cette page dans Safari, touchez Partager, puis « Sur l’écran d’accueil ».",close:"Fermer",
  saving:p=>`Enregistrement pour l’utilisation sans internet : ${p} %`,ok:"Prêt à être utilisé sans internet",wait:"Le dictionnaire sera entièrement enregistré à la prochaine ouverture avec internet.",upd:"Nouvelle version disponible",use:"Mettre à jour"},
 ar:{get:"استعمل القاموس كتطبيق، حتى بدون إنترنت.",btn:"تثبيت",ios:"ضع القاموس على الآيفون، حتى بدون إنترنت: افتح هذه الصفحة في Safari، ثم اضغط على «مشاركة» ثم «إضافة إلى الشاشة الرئيسية».",close:"إغلاق",
  saving:p=>`جارٍ حفظ القاموس للاستعمال بدون إنترنت: ${p}%`,ok:"جاهز للاستعمال بدون إنترنت",wait:"سيُحفظ القاموس كاملاً عند فتحه مرة أخرى مع الإنترنت.",upd:"تتوفر نسخة جديدة",use:"تحديث"}};
if(!("serviceWorker" in navigator))return;
const sw=navigator.serviceWorker, HOUR=36e5, box=document.getElementById("app"), bar=document.getElementById("update");
const app=matchMedia("(display-mode: standalone)").matches||navigator.standalone===true;
const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1);
const make=(tag,txt,fn)=>{const e=document.createElement(tag);e.textContent=txt;if(fn){e.type="button";e.onclick=fn}return e};
const mem={get:k=>{try{return localStorage.getItem(k)}catch{return null}},set:(k,v)=>{try{localStorage.setItem(k,v)}catch{}}};
let ask=null, reg=null, state=null, fresh=null, switching=false, checked=Date.now();

function show(){
  const t=T[document.documentElement.lang]||T.en; box.replaceChildren(); bar.replaceChildren(); bar.hidden=!fresh;
  if(fresh)bar.append(make("span",t.upd),make("button",t.use,()=>change(fresh)));
  if(state)box.append(make("p",state.failed?t.wait:state.n<state.of?t.saving(Math.floor(100*state.n/state.of)):t.ok));
  else if(!app&&!mem.get("noinstall")&&(ask||ios)){
    box.append(make("p",ask?t.get:t.ios));
    if(ask)box.append(make("button",t.btn,async()=>{const a=ask;ask=null;show();a.prompt();await a.userChoice}));
    const x=make("button","×",()=>{mem.set("noinstall","1");show()});x.className="x";x.setAttribute("aria-label",t.close);box.append(x)}
  box.hidden=!box.childNodes.length;
}
function change(w){switching=true;w.postMessage("use new version")}
async function saveAll(){const r=await sw.ready;state={n:0,of:1};show();r.active.postMessage("save all");navigator.storage?.persist?.().catch(()=>{})}
function ready(w){                    // a new version is on the phone, waiting
  if(document.getElementById("q").value||document.activeElement===document.getElementById("q")||performance.now()>8000){fresh=w;show()}
  else change(w)}                     // nothing typed yet: switch at once
sw.addEventListener("message",e=>{if(e.data.failed||"n" in e.data){state=e.data;show()}});
sw.addEventListener("controllerchange",()=>{if(switching)location.reload()});
addEventListener("beforeinstallprompt",e=>{e.preventDefault();ask=e;show()});
addEventListener("appinstalled",()=>{ask=null;saveAll()});
addEventListener("online",()=>{if(state?.failed)saveAll()});
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&Date.now()-checked>HOUR){checked=Date.now();reg?.update().catch(()=>{})}});
new MutationObserver(show).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
show();
sw.register("sw.js",{updateViaCache:"none"}).then(r=>{reg=r;
  if(r.waiting&&sw.controller)ready(r.waiting);
  r.addEventListener("updatefound",()=>{const w=r.installing;w?.addEventListener("statechange",()=>{if(w.state==="installed"&&sw.controller)ready(w)})});
  if(app)saveAll();
}).catch(()=>{});
})();
