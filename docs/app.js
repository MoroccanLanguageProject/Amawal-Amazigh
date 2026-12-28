"use strict";
// ================= CONFIG =================
const LANGS = {fr:"Français",ar:"العربية",en:"English",zh:"中文",ja:"日本語",ko:"한국어",es:"Español",it:"Italiano",de:"Deutsch",
  ru:"Русский",pt:"Português",nl:"Nederlands",ca:"Català",pl:"Polski",sv:"Svenska",no:"Norsk",fa:"فارسی",hi:"हिन्दी",ms:"Bahasa Melayu",id:"Bahasa Indonesia"};
const PIVOTS = {fr:0,ar:1,en:2};
const EXAMPLES = {fr:"eau",ar:"ماء",en:"water",zh:"水",ja:"水",ko:"물",es:"agua",it:"acqua",de:"Wasser",ru:"вода",pt:"água",nl:"water",ca:"aigua",pl:"woda",sv:"vatten",no:"vann",fa:"آب",hi:"पानी",ms:"air",id:"air"};
const MAX_SHOWN = 25, MAX_SENTENCES = 6;
const HIDE_LOANS = true;      // leave borrowed words out; typing the borrowed word itself still finds it
// ==========================================
const T = {
 en:{swap:"Swap languages",kb:"Tifinagh keyboard",kbDel:"Delete",kbSp:"Space",uiLang:"Interface language",search:"Search",ph:"Type a word",phz:"Type a word in Tifinagh or Latin",try:"Try",
  foot:"Free and non-commercial. Tifinagh for sources written only in Latin is converted automatically.",
  count:s=>`${n(s.entries)} Tamazight entries, ${n(s.verbs)} conjugated verbs, ${n(s.roots)} root families, ${n(s.sentences)} example sentences.`,
  exact:"Dictionary entries",partial:"Also found in",bridge:"More words with this meaning",meaning:"Meaning",ok:"Cross-checked",warn:"Unverified",okT:"Two or more pivot languages agree, or listed directly in Wiktionary",warnT:"Found through one pivot language only",mt:"partly automatic",mtT:"Some of these translations were made by a machine and checked against WordNet",
  none:q=>`No result for “${q}”. Check the spelling, or try the word in French, Arabic or English.`,ex:"Example sentences",pl:"plural",cs:"construct state",more:"Show more",loading:"Loading the dictionary…",err:"The dictionary could not be loaded. Check your connection and reload the page.",
  orig:{ar:"Arabic",es:"Spanish",fr:"French",la:"Latin",tr:"Turkish","":""},loan:(l,w,s)=>l?`${s?"from ":"perhaps from "}${l}${w?": "+w:""}`:s?"borrowed":"perhaps borrowed",loanT:"Borrowing recorded by the source of this entry",loanP:"Not recorded by a source: guessed from its form and meaning, or because another dialect's word is a recorded loan",alt:"Words not marked as borrowed",only:q=>`Only borrowed words were found for “${q}”. No Amazigh word for it is in the dictionary yet.`,syn:"Synonyms",ant:"Opposites",exs:"Examples",forms:"forms",dia:"In other dialects",root:"Same root",rootT:"Same consonants and a related meaning. From A. Amaniss where he gives the root, otherwise grouped automatically",conj:"Conjugation",hide:"Hide",found:(f,l)=>`${f} is a form of ${l}`,drv:{s:"causative",tt:"passive",m:"reciprocal"},ten:["Aorist","Perfective","Negative perfective","Imperfective"],imp:"Imperative",impi:"Intensive imperative",pat:"Pattern",
  v:"verb",n:"noun",a:"adjective",r:"adverb",zgh:"Standard Moroccan",tzm:"Ammas (Central)",shi:"Iffus (Southern)",kab:"Kabyle",rif:"Agafa (Northern)",mul:"Several dialects",like:(w,k)=>`Conjugated like ${w} (pattern ${k})`},
 fr:{swap:"Inverser les langues",kb:"Clavier tifinagh",kbDel:"Effacer",kbSp:"Espace",uiLang:"Langue de l’interface",search:"Chercher",ph:"Tapez un mot",phz:"Tapez un mot en tifinagh ou en latin",try:"Essayez",
  foot:"Gratuit et non commercial. Pour les sources écrites seulement en latin, le tifinagh est converti automatiquement.",
  count:s=>`${n(s.entries)} entrées tamazight, ${n(s.verbs)} verbes conjugués, ${n(s.roots)} familles de racines, ${n(s.sentences)} phrases d’exemple.`,
  exact:"Entrées du dictionnaire",partial:"Aussi trouvé dans",bridge:"Autres mots de même sens",meaning:"Sens",ok:"Recoupé",warn:"Non vérifié",okT:"Au moins deux langues pivots concordent, ou mot présent dans le Wiktionnaire",warnT:"Trouvé par une seule langue pivot",mt:"en partie automatique",mtT:"Certaines de ces traductions ont été faites par une machine et vérifiées avec WordNet",
  none:q=>`Aucun résultat pour « ${q} ». Vérifiez l’orthographe ou essayez le mot en français, arabe ou anglais.`,ex:"Phrases d’exemple",pl:"pluriel",cs:"état d’annexion",more:"Voir plus",loading:"Chargement du dictionnaire…",err:"Le dictionnaire n’a pas pu être chargé. Vérifiez la connexion et rechargez la page.",
  orig:{ar:"l’arabe",es:"l’espagnol",fr:"le français",la:"le latin",tr:"le turc","":""},loan:(l,w,s)=>l?`${s?"de ":"peut-être de "}${l}${w?": "+w:""}`:s?"emprunt":"peut-être un emprunt",loanT:"Emprunt signalé par la source de cette entrée",loanP:"Non signalé par une source : supposé d’après la forme et le sens, ou parce que le mot est un emprunt attesté dans un autre parler",alt:"Mots non signalés comme emprunts",only:q=>`Seuls des emprunts ont été trouvés pour « ${q} ». Aucun mot amazigh n’est encore dans le dictionnaire.`,syn:"Synonymes",ant:"Contraires",exs:"Exemples",forms:"formes",dia:"Dans d’autres parlers",root:"Même racine",rootT:"Mêmes consonnes et sens proche. D’après A. Amaniss quand il donne la racine, sinon regroupement automatique",conj:"Conjugaison",hide:"Masquer",found:(f,l)=>`${f} est une forme de ${l}`,drv:{s:"factitif",tt:"passif",m:"réciproque"},ten:["Aoriste","Accompli","Accompli négatif","Inaccompli"],imp:"Impératif",impi:"Impératif intensif",pat:"Modèle",
  v:"verbe",n:"nom",a:"adjectif",r:"adverbe",zgh:"Standard marocain",tzm:"Ammas (Centre)",shi:"Iffus (Sud)",kab:"Kabyle",rif:"Agafa (Nord)",mul:"Divers parlers",like:(w,k)=>`Se conjugue comme ${w} (type ${k})`},
 ar:{swap:"تبديل اللغتين",kb:"لوحة مفاتيح تيفيناغ",kbDel:"حذف",kbSp:"مسافة",uiLang:"لغة الواجهة",search:"بحث",ph:"اكتب كلمة",phz:"اكتب كلمة بتيفيناغ أو باللاتينية",try:"جرّب",
  foot:"مجاني وغير تجاري. حُوِّلت الكلمات إلى تيفيناغ آليًا عندما يكون المصدر باللاتينية فقط.",
  count:s=>`${n(s.entries)} مدخل أمازيغي، ${n(s.verbs)} فعل مصرَّف، ${n(s.roots)} عائلة جذور، ${n(s.sentences)} جملة.`,
  exact:"مداخل القاموس",partial:"ورد أيضًا في",bridge:"كلمات أخرى بالمعنى نفسه",meaning:"المعنى",ok:"متقاطع",warn:"غير مؤكَّد",okT:"تتفق لغتان وسيطتان أو أكثر، أو الكلمة موجودة في ويكاموس",warnT:"وُجد عبر لغة وسيطة واحدة فقط",mt:"آلية جزئياً",mtT:"بعض هذه الترجمات آلية وتمت مقارنتها بقاعدة WordNet",
  none:q=>`لا توجد نتيجة لـ «${q}». تحقق من الإملاء أو جرّب الكلمة بالفرنسية أو العربية أو الإنجليزية.`,ex:"جمل أمثلة",pl:"الجمع",cs:"حالة الإلحاق",more:"عرض المزيد",loading:"جارٍ تحميل القاموس…",err:"تعذّر تحميل القاموس. تحقق من الاتصال وأعد تحميل الصفحة.",
  orig:{ar:"العربية",es:"الإسبانية",fr:"الفرنسية",la:"اللاتينية",tr:"التركية","":""},loan:(l,w,s)=>l?`${s?"من ":"ربما من "}${l}${w?": "+w:""}`:s?"مقترضة":"ربما مقترضة",loanT:"اقتراض مسجَّل في مصدر هذا المدخل",loanP:"غير مسجَّل في مصدر: مُستنتج من شكل الكلمة ومعناها أو لأنه مقترض في لهجة أخرى",alt:"كلمات غير موسومة بالاقتراض",only:q=>`لم توجد لـ «${q}» إلا كلمات مقترضة. لا توجد كلمة أمازيغية في القاموس بعد.`,syn:"مرادفات",ant:"أضداد",exs:"أمثلة",forms:"صيغ",dia:"في لهجات أخرى",root:"من الجذر نفسه",rootT:"الحروف الساكنة نفسها ومعنى قريب. نقلًا عن أ. أمانيس حين يذكر الجذر، وإلا فالتجميع آلي",conj:"التصريف",hide:"إخفاء",found:(f,l)=>`${f} صيغة من ${l}`,drv:{s:"متعدٍّ",tt:"مبني للمجهول",m:"تبادلي"},ten:["الصيغة المبهمة","الماضي","الماضي المنفي","غير التام"],imp:"الأمر",impi:"الأمر الدال على التكرار",pat:"نموذج",
  v:"فعل",n:"اسم",a:"صفة",r:"ظرف",zgh:"الأمازيغية المعيارية المغربية",tzm:"Ammas (الوسط)",shi:"Iffus (الجنوب)",kab:"القبائلية",rif:"Agafa (الشمال)",mul:"لهجات مختلفة",like:(w,k)=>`يُصرَّف مثل ${w} (النموذج ${k})`}};
const L2T={a:"ⴰ",b:"ⴱ",c:"ⵛ","č":"ⵞ",d:"ⴷ","ḍ":"ⴹ",e:"ⴻ",f:"ⴼ",g:"ⴳ","ǧ":"ⴵ",h:"ⵀ","ḥ":"ⵃ",i:"ⵉ",j:"ⵊ",k:"ⴽ",l:"ⵍ",m:"ⵎ",n:"ⵏ",o:"ⵓ",p:"ⵒ",q:"ⵇ","ɣ":"ⵖ",r:"ⵔ","ṛ":"ⵕ",s:"ⵙ","ṣ":"ⵚ",t:"ⵜ","ṭ":"ⵟ",u:"ⵓ",v:"ⵠ",w:"ⵡ",x:"ⵅ",y:"ⵢ",z:"ⵣ","ẓ":"ⵥ","ɛ":"ⵄ","ʷ":"ⵯ","ţ":"ⵜⵙ","ḷ":"ⵍ"};
const T2L={}; for(const k in L2T) if(!"oţḷ".includes(k)) T2L[L2T[k]]=k;
const $=id=>document.getElementById(id);
const store={get(k){try{return localStorage.getItem(k)}catch{return null}},set(k,v){try{localStorage.setItem(k,v)}catch{}}};
let ui=store.get("ui")||({fr:"fr",ar:"ar"}[(navigator.language||"").slice(0,2)]||"en"), lang="fr", rev=false, D={}, t=T[ui];
function n(x){return Number(x).toLocaleString(ui==="ar"?"ar-MA":ui)}
// The silent ⴻ is written only between two identical consonants
const toTif=s=>s.normalize("NFC").toLowerCase().replace(/./gu,c=>L2T[c]||c).replace(/ⴻ+/g,(m,i,t)=>{const a=t.slice(0,i).replace(/ⵯ+$/,"").slice(-1);return a&&a===t[i+m.length]&&a!==" "?"ⴻ":""});
// Dialects are named by their place in Morocco
const PLACE={rif:["ⵜⴰⵎⴰⵣⵉⵖⵜ ⵏ ⵓⴳⴰⴼⴰ","Tamaziɣt n ugafa"],tzm:["ⵜⴰⵎⴰⵣⵉⵖⵜ ⵏ ⵡⴰⵎⵎⴰⵙ","Tamaziɣt n wammas"],shi:["ⵜⴰⵎⴰⵣⵉⵖⵜ ⵏ ⵉⴼⴼⵓⵙ","Tamaziɣt n iffus"]};
const place=v=>PLACE[v]?`${PLACE[v].join(" ")} (${t[v].match(/\((.*)\)/)[1]})`:t[v];

// Key that lets "tamazight", "tamaziɣt" and "ⵜⴰⵎⴰⵣⵉⵖⵜ" find each other.
function amz(s){
  s=s.normalize("NFC").toLowerCase().replace(/./gu,c=>T2L[c]||c);
  s=s.replace(/gh/g,"ɣ").replace(/kh/g,"x").replace(/ch|sh|š/g,"c").replace(/ou/g,"u").replace(/3|ε|ع/g,"ɛ").replace(/7/g,"h").replace(/9/g,"q").replace(/γ/g,"ɣ").replace(/ʷ|°/g,"");
  return s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[e'’\- ]/g,"");
}
function fold(s){
  s=s.toLowerCase().normalize("NFKC").replace(/[\u064b-\u0652\u0670\u0640]/g,"").replace(/[أإآٱ]/g,"ا").replace(/ي\b/g,"ي").replace(/’/g,"'").trim();
  return s.normalize("NFD").replace(/([a-z])[\u0300-\u036f]+/g,"$1").normalize("NFC");
}
const ART={fr:/^(le |la |les |un |une |des |l'|se |s'|du |de la )/,en:/^(to be |to |a |an |the )/,ar:/^ال(?=..)/};
const parts=(g,l)=>fold(g.replace(/\([^)]*\)|\[[^\]]*\]/g," ")).split(/[,;/|،؛.]/).map(x=>x.trim().replace(ART[l],"")).filter(Boolean);

const get=async u=>{const r=await fetch(u,{cache:"no-cache"});if(!r.ok)throw Error(u);return r.json()};
const once={}; const data=(k,u)=>once[k]??=get(u).then(d=>D[k]=d).catch(e=>{delete once[k];throw e});
async function base(){
  await Promise.all([data("entries","data/entries.json"),data("meanings","data/meanings.json"),data("rel","data/relations.json"),data("ex","data/examples.json")]);
  if(!D.keys){D.keys=D.entries.map(e=>amz(e[0]));D.lkeys=D.entries.map(e=>amz(e[1]));D.pkeys=D.entries.map(e=>e[5]?e[5].split(/[,;/ ]+/).map(amz):[]);
D.verbSet=new Set(D.rel[2]);D.like=D.rel[3]||{};
    D.back=new Map();D.meanings.forEach((m,k)=>m.forEach(([i,c])=>{(D.back.get(i)||D.back.set(i,[]).get(i)).push([k,c])}))}
}
const lex=c=>data("lex_"+c,`data/lex/${c}.json`);
async function lexMap(c){const L=await lex(c);return D["map_"+c]??=new Map(L)}

const el=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e};
const rtl=l=>l==="ar"||l==="fa"?"rtl":"ltr";
function word(txt,l){const s=el("span","",txt);s.lang=l;s.dir=rtl(l);return s}
const loan=i=>{const o=D.entries[i][9];return o&&o[0]!=="ber"?o[2]:0};      // 0 no, 1 perhaps, 2 recorded
const out_=i=>HIDE_LOANS&&loan(i)>0, native=ids=>ids.filter(i=>!out_(i));
let hidden=0;
function card(i,conf,extra){
  const [tif,lat,pos,v,,pl,cs,senses,forms,o]=D.entries[i], c=el("article","e"), w=el("div","w");
  const a=el("span","t",tif);a.lang="zgh";a.dir="ltr";const b=el("span","l",lat);b.dir="ltr";w.append(a,b);
  w.append(el("span","i",[t[pos],place(v)].filter(Boolean).join(" · ")));
  if(loan(i)){const x=el("span","b loan",t.loan(t.orig[o[0]]??"",o[1],o[2]>1));x.title=o[2]>1?t.loanT:t.loanP;w.append(x)}
  if(conf){const x=el("span","b "+(conf>1?"ok":"warn"),conf>1?t.ok:t.warn);x.title=conf>1?t.okT:t.warnT;w.append(x)}
  c.append(w);
  const inf=[forms&&`${t.forms}: ${forms}`,pl&&`${t.pl}: ${pl} (${[...pl].map(x=>T2L[x]||x).join("")})`,cs&&`${t.cs}: ${cs} (${[...cs].map(x=>T2L[x]||x).join("")})`].filter(Boolean);
  if(inf.length){const p=el("p","i",inf.join(" · "));c.append(p)}
  const g=el("dl","g");
  for(const [l,k] of Object.entries(PIVOTS)){const x=[...new Set(senses.map(s=>s[k]).filter(Boolean))];if(!x.length)continue;
    const dd=el("dd");dd.append(word(x.slice(0,8).join(" ; "),l));if(senses.some(s=>s[3]&&s[k])&&l!=="fr"){const a=el("span","b warn",t.mt);a.title=t.mtT;dd.append(" ",a)}g.append(el("dt","",LANGS[l]),dd)}
  if(extra?.length){g.append(el("dt","",LANGS[lang]));const dd=el("dd");
    extra.forEach(([ws,cf],j)=>{if(j)dd.append(" ; ");dd.append(word(ws.join(", "),lang));if(cf<2){dd.append(" ");const x=el("span","b warn",t.warn);x.title=t.warnT;dd.append(x)}});g.append(dd)}
  c.append(g);relations(i,c);
  if((D.verbSet?.has(tif)||D.like[tif])&&pos==="v"&&(v==="zgh"||!v)){const b=el("button","more",t.conj);b.type="button";let box;
    b.setAttribute("aria-expanded","false");
    b.onclick=async()=>{if(box){box.hidden=!box.hidden}else{b.disabled=true;try{box=D.verbSet.has(tif)?conjugation((await data("verbs","data/verbs.json"))[tif]):likeTable(D.like[tif],await data("patterns","data/patterns.json"));c.append(box)}catch{c.append(el("p","",t.err))}b.disabled=false}
      if(box){b.textContent=box.hidden?t.conj:t.hide;b.setAttribute("aria-expanded",String(!box.hidden))}};c.append(b)}
  return c;
}
const lat=s=>[...s].map(x=>T2L[x]||x).join("");
function chip(i,note){const e=D.entries[i],b=el("button","chip");b.type="button";const a=el("span","",e[0]);a.lang="zgh";a.dir="ltr";const l=el("span","cl",e[1]);l.dir="ltr";b.append(a," ",l);
  if(note)b.append(" ",el("small","",note));
  b.title=[...new Set(e[7].map(m=>m[PIVOTS[ui]]||m[2]||m[0]||m[1]))].slice(0,3).join(" ; ");
  b.onclick=()=>{rev=true;$("q").value=e[0];paint();search();scrollTo({top:0})};return b}
function relations(i,c){
  const [s,d,r,a,nat]=D.rel[0][i], add=(label,kids,title)=>{const p=el("div","rel"),h=el("span","rl",label);if(title)h.title=title;p.append(h,...kids);c.append(p)};
  if(nat)add(t.alt,nat.map(o=>chip(o,t[D.entries[o][3]])));
  if(s)for(const [j,all] of s){const os=native(all);if(!os.length)continue;if(j<0){add(t.syn,os.map(o=>chip(o)));continue}const m=D.entries[i][7][j],g=(m[PIVOTS[ui]]||m[0]||m[2]||m[1]);const x=s.length>1||D.entries[i][7].length>1?`${t.syn} (${g.length>40?g.slice(0,38)+"…":g})`:t.syn;add(x,os.map(o=>chip(o)))}
  if(a&&native(a).length)add(t.ant,native(a).map(o=>chip(o)));
  if(d&&native(d).length)add(t.dia,native(d).map(o=>chip(o,t[D.entries[o][3]])));
  if(r>=0){const [k,ms]=D.rel[1][r],o=ms.filter(x=>D.entries[x[0]][0]!==D.entries[i][0]&&!out_(x[0]));
    if(o.length)add(`${t.root} ${[...k].map(x=>L2T[x]||x).join(" ")} (${[...k].join("-").toUpperCase()})`,o.map(([x,tag])=>chip(x,t.drv[tag])),t.rootT)}
  const ex=D.ex[i];if(ex){const box=el("div","exs");for(const [z,f] of ex){const p=el("p"),b=el("span","",z);b.dir="ltr";b.lang="tzm";const tf=el("span","",toTif(z));tf.dir="ltr";tf.lang="zgh";p.append(tf,el("br"),b,el("br"),word(f,"fr"));box.append(p)}
    const dt=el("details");dt.append(el("summary","",`${t.exs} (${n(ex.length)})`),box);c.append(dt)}
}
const PRON=["ⵏⴽⴽⵉ",["ⴽⵢⵢⵉ","ⴽⵎⵎⵉ"],["ⵏⵜⵜⴰ","ⵏⵜⵜⴰⵜ"],["ⵏⴽⴽⵯⵏⵉ","ⵏⴽⴽⵯⵏⵜⵉ"],["ⴽⵯⵏⵏⵉ","ⴽⵯⵏⵏⵉⵎⵜⵉ"],["ⵏⵜⵏⵉ","ⵏⵜⵏⵜⵉ"]];
function form(w){const s=el("td"),a=el("div","",w||"–"),b=el("div","cl",lat(w));a.lang="zgh";a.dir=b.dir="ltr";s.append(a,b);return s}
function conjugation(pats){const box=el("div","scroll");
  pats.forEach(p=>{if(pats.length>1)box.append(el("h3","",t.pat+" "+p[0]));
    const tb=el("table"),h=el("tr");h.append(el("th"));t.ten.forEach(x=>h.append(el("th","",x)));tb.append(h);
    for(let k=0;k<6;k++){const same=[1,2,3,4].every(j=>p[j][2*k]===p[j][2*k+1]);
      for(let g=0;g<(same?1:2);g++){const tr=el("tr"),pr=el("th"),w=typeof PRON[k]==="string"?PRON[k]:same?PRON[k].join(" / "):PRON[k][g];pr.append(el("div","",w),el("div","cl",lat(w)));tr.append(pr);for(let j=1;j<5;j++)tr.append(form(p[j][2*k+g]));tb.append(tr)}}
    box.append(tb);
    [[t.imp,p[5]],[t.impi,p[6]]].forEach(([n,f])=>{const x=el("p","imp",n+": ");x.append(word([...new Set(f)].filter(Boolean).map(w=>`${w} (${lat(w)})`).join(" · "),"zgh"));box.append(x)})});
  return box}
function likeTable(types,P){const box=el("div");    // verbs of the manual: the table of their model verb
  types.forEach(k=>{const [w,tb]=P[k];box.append(el("p","like",t.like(`${w} (${lat(w)})`,k)),conjugation([tb]))});return box}
function list(items,make){const box=document.createDocumentFragment();let at=0;const holder=el("div");
  const btn=el("button","more",t.more);btn.type="button";
  const step=()=>{items.slice(at,at+MAX_SHOWN).forEach(x=>holder.append(make(x)));at+=MAX_SHOWN;btn.hidden=at>=items.length};
  btn.onclick=step;step();box.append(holder,btn);return box}

// One rule for the 20 languages: entries whose own gloss has the word, then the bridge:
// word -> meaning number -> every Tamazight word linked to it by French, Arabic or English.
async function fromLang(q,out){
  const f=fold(q).replace(ART[lang]||/^$/,"");
  if(await lookup(f,out))return true;
  // Arabic: the single and the collective noun differ by a final ة (بجعة, بجع)
  return lang==="ar"&&f.length>2&&!hidden?lookup(f.endsWith("ة")?f.slice(0,-1):f+"ة",out):false;
}
async function lookup(f,out){
  const shown=new Set();let partial=null;
  if(lang in PIVOTS){
    const k=PIVOTS[lang],ex=[],pa=[],re=new RegExp("(^|[^\\p{L}])"+f.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+"($|[^\\p{L}])","u");
    D.entries.forEach((e,i)=>{let best=0;e[7].forEach((m,j)=>{if(!m[k])return;const ps=parts(m[k],lang);
      const p=ps.indexOf(f);if(p>=0)best=Math.max(best,100-10*Math.min(j,4)-Math.min(p,5));else if(re.test(fold(m[k])))best=Math.max(best,1)});
      if(best&&out_(i)){hidden++;return}
      if(best>1)ex.push([i,best]);else if(best)pa.push([i,best])});
    ex.sort((a,b)=>!!loan(a[0])-!!loan(b[0])||b[1]-a[1]);          // borrowed words after the others
    if(ex.length){out.append(el("h2","",t.exact),list(ex,x=>card(x[0])));ex.forEach(x=>shown.add(x[0]))}
    if(pa.length)partial=pa;
  }
  const L=await lex(lang), hit=[];
  for(const [k,ws] of L){const p=ws.findIndex(w=>fold(w)===f);if(p>=0)hit.push([k,p])}
  const [en,fr,ar]=await Promise.all(["en","fr","ar"].map(lexMap));
  // Meanings that reach the same words are shown once; confirmed ones come first.
  const groups=hit.map(([k,p])=>({k,p,links:D.meanings[k].filter(x=>!shown.has(x[0])&&!(out_(x[0])&&++hidden))})).filter(g=>g.links.length).sort((a,b)=>b.links[0][1]-a.links[0][1]||a.p-b.p||a.k-b.k);
  const sig=new Set(), use=groups.filter(g=>{const s=g.links.map(x=>x[0]).sort().join();if(sig.has(s))return false;sig.add(s);return true});
  const found=use.length&&list(use,g=>{const s=el("section"),h=el("h2","",t.meaning+": ");
    const lab=[["en",en],["fr",fr],["ar",ar]].filter(x=>x[1].has(g.k));
    lab.forEach(([l,m],i)=>{if(i)h.append(" · ");h.append(word(m.get(g.k).slice(0,3).join(", "),l))});
    s.append(h);const good=g.links.filter(x=>x[1]>1),weak=g.links.filter(x=>x[1]<2);
    (good.length?good:weak).forEach(([i,c])=>s.append(card(i,c)));
    if(good.length&&weak.length){const d=el("details");d.append(el("summary","",`${t.warn} (${n(weak.length)})`));weak.forEach(([i,c])=>d.append(card(i,c)));s.append(d)}
    return s});
  if(found&&shown.size){const d=el("details");d.append(el("summary","",`${t.bridge} (${n(new Set(use.flatMap(g=>g.links.map(x=>x[0]))).size)})`),found);out.append(d)}
  else if(found)out.append(found);
  if(partial){const pa=partial.filter(x=>!use.some(g=>g.links.some(y=>y[0]===x[0])));
    if(pa.length){const d=el("details");d.open=!shown.size&&!found;d.append(el("summary","",`${t.partial} (${n(pa.length)})`),list(pa,x=>card(x[0])));out.append(d)}}
  return shown.size>0||use.length>0||!!partial;
}
async function fromAmz(q,out){
  const f=amz(q);if(!f)return false;const r=[], strict=q.normalize("NFC").toLowerCase();
  D.entries.forEach((e,i)=>{let s=0;if(e[0]===q||e[1]===strict)s=5;else if(D.keys[i]===f||D.lkeys[i]===f)s=4;else if(D.pkeys[i].includes(f))s=3;else if(f.length>2&&D.keys[i].startsWith(f)&&!out_(i))s=1;if(s)r.push([i,s])});
  if(!r.some(x=>x[1]>1)&&f.length>2){                  // maybe a conjugated form
    const V=await data("verbs","data/verbs.json");
    D.forms??=(()=>{const m=new Map();for(const l in V)for(const p of V[l])for(const w of p.slice(1).flat()){if(!w)continue;const k=amz(w);(m.get(k)||m.set(k,new Set).get(k)).add(l)}return m})();
    const ls=D.forms.get(f);
    if(ls){for(const l of ls)out.append(el("p","",t.found(q,`${l} (${lat(l)})`)));r.length=0;D.entries.forEach((e,i)=>{if(ls.has(e[0])&&e[2]==="v")r.push([i,4])})}
  }
  if(!r.length)return false;
  r.sort((a,b)=>b[1]-a[1]||D.keys[a[0]].length-D.keys[b[0]].length);
  const m=lang in PIVOTS?null:await lexMap(lang);
  const make=([i])=>{let x=null;if(m){const seen=new Set();x=[];const all=(D.back.get(i)||[]).filter(([k])=>m.has(k)).sort((a,b)=>b[1]-a[1]);
      const good=all.filter(y=>y[1]>1);for(const [k,c] of (good.length?good:all).slice(0,6)){const ws=m.get(k).slice(0,3).filter(w=>!seen.has(w));ws.forEach(w=>seen.add(w));if(ws.length)x.push([ws,c])}}
    return card(i,0,x)};
  out.append(el("h2","",t.exact),list(r,make));return true;
}
async function sentences(q,out,token){
  const S=await data("sent","data/sentences.json");if(token!==run)return false;
  const f=rev?amz(q):fold(q), split=/[^\p{L}\p{M}'-]+/u;
  if(f.length<2)return false;
  const hit=S.filter(x=>rev?x[1].split(/[^\p{L}\p{M}]+/u).some(w=>amz(w)===f):(" "+fold(x[2]).split(/[^\p{L}]+/u).join(" ")+" ").includes(" "+f+" ")).slice(0,MAX_SENTENCES);
  if(!hit.length)return false;
  out.append(el("h2","",t.ex));
  hit.forEach(([id,k,fr])=>{const s=el("div","s"),a=el("div","",toTif(k)),b=el("div","",k),c=el("div");a.dir=b.dir="ltr";const book=String(id)[0]==="p";b.lang=book?"zgh":"kab";c.append(word(fr,"fr")," ");
    if(book)c.append(el("span","src",`${t.zgh} · Nouvelle grammaire de l’amazighe, p. ${id.slice(1)}`));
    else{const l=el("a","",`${t.kab} · Tatoeba #${id}`);l.href="https://tatoeba.org/sentences/show/"+id;c.append(l)}s.append(a,b,c);out.append(s)});
  return true;
}
let run=0;
async function search(push=true){
  const q=$("q").value.trim(),out=$("out"),token=++run;$("hero").classList.toggle("small",!!q);if(!q)return out.replaceChildren();
  if(/[\u2d30-\u2d7f]/.test(q)&&!rev){rev=true;paint()}
  if(push)history.replaceState(null,"","#"+new URLSearchParams({l:lang,d:rev?"z":"",q}));
  out.replaceChildren(el("p","",t.loading));
  try{await base();if(token!==run)return;const f=document.createDocumentFragment();
    hidden=0;let ok=rev?await fromAmz(q.includes("ⴻ")?toTif(q):q,f):await fromLang(q,f);
    if(token!==run)return;
    if(!ok&&hidden){f.append(el("p","",t.only(q)));ok=true}
    if(rev||lang==="fr"){if(!ok)out.replaceChildren(el("p","",t.loading));ok=await sentences(q,f,token)||ok;if(token!==run)return}
    out.replaceChildren(ok?f:el("p","",t.none(q)));
  }catch(e){console.error(e);if(token===run)out.replaceChildren(el("p","",t.err))}
}
let sugT;
async function suggest(){
  const q=$("q").value.trim();if(q.length<2)return;await base();const out=[];
  if(rev){const f=amz(q);if(f)for(let i=0;i<D.entries.length&&out.length<8;i++)if(D.keys[i].startsWith(f)){const w=/[\u2d30-\u2d7f]/.test(q)?D.entries[i][0]:D.entries[i][1];if(!out.includes(w))out.push(w)}}
  else{const f=fold(q);for(const [,ws] of await lex(lang)){for(const w of ws)if(out.length<8&&fold(w).startsWith(f)&&!out.includes(w))out.push(w);if(out.length>7)break}}
  $("sug").replaceChildren(...out.map(w=>{const o=el("option");o.value=w;return o}));
}
function paint(){

  t=T[ui];document.documentElement.lang=ui;document.documentElement.dir=rtl(ui);
  document.querySelectorAll("[data-t]").forEach(e=>e.textContent=t[e.dataset.t]);
  $("ui").value=ui;$("lang").value=lang;$("lang").setAttribute("aria-label",LANGS[lang]);
  document.querySelector(".dir").classList.toggle("rev",rev);$("swap").setAttribute("aria-label",t.swap);$("swap").title=t.swap;
  $("q").placeholder=rev?t.phz:t.ph;$("q").dir="auto";
  const ex=rev?["ⴰⵎⴰⵏ","argaz","tamazight"]:[EXAMPLES[lang]];const h=$("hint");h.replaceChildren(t.try+":");
  ex.forEach(w=>{const b=el("button","",w);b.type="button";b.onclick=()=>{$("q").value=w;search()};h.append(b)});
  if(D.stats)$("count").textContent=t.count(D.stats);
  paintKeyboard();
}
// Tifinagh keyboard: on screen for touch and mouse. While it is open, a physical keyboard types Tifinagh too.
const KEYS=["azertyuiɛḥ","qsdfghjklm","wxcɣbnʷ","ẓṛṭṣḍ"], TYPED={o:"ɛ",p:"ḥ",v:"ɣ",Z:"ẓ",R:"ṛ",T:"ṭ",S:"ṣ",D:"ḍ",W:"ʷ"};
let kbOpen=false;
function insert(x){const q=$("q"),n=q.value.length,a=q.selectionStart??n,b=q.selectionEnd??n;
  if(x)q.setRangeText(x,a,b,"end");else if(a!==b)q.setRangeText("",a,b,"end");else if(a)q.setRangeText("",a-1,a,"end");
  q.dispatchEvent(new Event("input",{bubbles:true}))}
function keyboard(open){
  kbOpen=open;const q=$("q"),k=$("kb");k.hidden=!open;$("kbBtn").setAttribute("aria-expanded",open);
  q.inputMode=open?"none":"search";                         // the phone's own keyboard stays closed
  if(open&&!rev){rev=true;q.value="";paint();search(false)}
  if(open)q.focus()}
function key(cls,txt,label,act,repeat,late){
  const b=el("button",cls);b.type="button";b.tabIndex=-1;b.setAttribute("aria-label",label);b.append(...[].concat(txt));let wait,again;
  const stop=()=>{clearTimeout(wait);clearInterval(again)};
  b.onpointerdown=e=>{if(e.button)return;e.preventDefault();if(document.activeElement!==$("q"))$("q").focus();if(!late)act();if(repeat)wait=setTimeout(()=>again=setInterval(act,70),450)};
  b.onpointerup=b.onpointerleave=b.onpointercancel=stop;b.oncontextmenu=e=>e.preventDefault();
  b.onclick=e=>{if(late||!e.detail)act()};                   // screen readers send a click without a pointer; Search waits for the finger to lift
  return b}
function paintKeyboard(){
  $("kbBtn").setAttribute("aria-label",t.kb);$("kbBtn").title=t.kb;$("kb").setAttribute("aria-label",t.kb);
  $("kb").replaceChildren(...KEYS.map((row,i)=>{const d=el("div","row");
    for(const c of row)d.append(key("k",[el("b","",toTif(c==="e"?"e":c)||"ⴻ"),el("small","",c)],c,()=>insert(c==="e"?"ⴻ":L2T[c]||c)));
    if(i===2)d.append(key("k wide","⌫",t.kbDel,()=>insert(""),true));
    if(i===3)d.append(key("k space",t.kbSp,t.kbSp,()=>insert(" ")),key("k go",t.search,t.search,()=>{if(innerWidth<700){keyboard(false);$("q").blur()}search()},false,true));
    return d}))}
$("kbBtn").onclick=()=>keyboard(!kbOpen);
$("q").addEventListener("beforeinput",e=>{
  if(!kbOpen||e.isComposing||e.inputType!=="insertText"||e.data?.length!==1)return;
  const c=TYPED[e.data]||TYPED[e.data.toLowerCase()]||e.data.toLowerCase(),x=c==="e"?"ⴻ":L2T[c];
  if(x&&x!==e.data){e.preventDefault();insert(x)}});
for(const c in LANGS){const o=el("option","",LANGS[c]);o.value=c;$("lang").append(o)}
$("form").onsubmit=e=>{e.preventDefault();search()};
$("swap").onclick=()=>{rev=!rev;if(!rev)keyboard(false);paint();$("q").value="";search(false);$("q").focus()};
$("lang").onchange=e=>{lang=e.target.value;store.set("lang",lang);paint();if(rev)search();else{$("q").value="";search(false)}};
$("ui").onchange=e=>{ui=e.target.value;store.set("ui",ui);paint();search(false)};
$("q").oninput=()=>{clearTimeout(sugT);sugT=setTimeout(()=>suggest().catch(()=>{}),180)};
function readHash(){const p=new URLSearchParams(location.hash.slice(1));if(p.get("l") in LANGS)lang=p.get("l");rev=p.get("d")==="z";$("q").value=p.get("q")||""}
const saved=store.get("lang");if(saved in LANGS)lang=saved;readHash();paint();search(false);
addEventListener("hashchange",()=>{readHash();paint();search(false)});
data("stats","data/stats.json").then(s=>{paint()}).catch(()=>{});
