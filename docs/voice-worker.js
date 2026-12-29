"use strict";
// Says a Tifinagh word on this device, away from the page so that nothing freezes. No word is stored.
// The sounds were recorded by a real speaker (ar1) and are joined by the MBROLA program; the reading rules are ours.
const FILES={"mbrola.wasm.gz": [38972, "f93f653091e3fbe0"], "ar1.gz": [5152608, "319689725afdf27a"]};   // size, fingerprint
const CACHE="agaraw-voice", key=f=>new URL("voice/"+f+"?h="+FILES[f][1],self.location.href).href;
const LATIN=Object.fromEntries([..."ⴰⴱⴳⴷⴹⴼⴽⵀⵃⵄⵅⵇⵉⵊⵍⵎⵏⵓⵔⵕⵖⵙⵚⵛⵜⵟⵡⵢⵣⵥⵯⴵⵞⵒⵠⴸⴻ"].map((c,i)=>[c,[..."abgdḍfkhḥɛxqijlmnurṛɣsṣctṭwyzẓʷǧčpvde"][i]]));

// The reading rules, from Tifinagh to sounds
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

async function stored(f){const c=await caches.open(CACHE).catch(()=>null), r=await c?.match(key(f));return r&&r.arrayBuffer()}
async function get(f,tell){
  const old=await stored(f); if(old){tell(old.byteLength);return old}
  const r=await fetch(key(f)); if(!r.ok)throw Error(f);
  const d=new Uint8Array(FILES[f][0]), from=r.body.getReader(); let n=0;
  for(;;){const {done,value}=await from.read();if(done)break;if(n+value.length>d.length)throw Error(f);d.set(value,n);n+=value.length;tell(value.length)}
  const h=[...new Uint8Array(await crypto.subtle.digest("SHA-256",d))].map(x=>x.toString(16).padStart(2,"0")).join("");
  if(!h.startsWith(FILES[f][1]))throw Error("damaged "+f);
  const c=await caches.open(CACHE).catch(()=>null);
  if(c){const now=Object.keys(FILES).map(key);for(const k of await c.keys())if(!now.includes(k.url))await c.delete(k);   // files of an older voice
    await c.put(key(f),new Response(d)).catch(()=>{})}
  return d.buffer;
}
let voice=null;
function load(){return voice??=(async()=>{
  const all=Object.values(FILES).reduce((a,x)=>a+x[0],0); let n=0, last=-1;
  const tell=k=>{n+=k;const p=Math.min(99,Math.floor(100*n/all));if(p!==last)postMessage({percent:last=p})};
  const open=async f=>new Response(new Blob([await get(f,tell)]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const program=await WebAssembly.compile(await open("mbrola.wasm.gz"));
  return {program,sounds:new Uint8Array(await open("ar1.gz"))};
})().catch(e=>{voice=null;throw e})}

// Runs MBROLA once, as on a computer: "mbrola -e ar1 word.pho word.wav", with files that exist only in memory
async function mbrola(pho){
  const {program,sounds}=await load(), args=["mbrola","-e","ar1","word.pho","word.wav"].map(a=>new TextEncoder().encode(a+"\0"));
  const files={ar1:{d:sounds,n:sounds.length},"word.pho":{d:new TextEncoder().encode(pho)}}; files["word.pho"].n=files["word.pho"].d.length;
  const fds=[null,null,null,null]; let mem;
  const view=()=>new DataView(mem.buffer), bytes=(p,n)=>new Uint8Array(mem.buffer,p,n);
  const each=(p,n,f)=>{const v=view();let sum=0;for(let i=0;i<n;i++){const a=v.getUint32(p+8*i,true),l=v.getUint32(p+8*i+4,true),k=f(a,l);sum+=k;if(k<l)break}return sum};
  const wasi={
    args_sizes_get(c,s){view().setUint32(c,args.length,true);view().setUint32(s,args.reduce((n,a)=>n+a.length,0),true);return 0},
    args_get(v,b){for(const a of args){view().setUint32(v,b,true);bytes(b,a.length).set(a);v+=4;b+=a.length}return 0},
    fd_prestat_get(fd,p){if(fd!==3)return 8;view().setUint32(p,0,true);view().setUint32(p+4,1,true);return 0},
    fd_prestat_dir_name(fd,p){bytes(p,1)[0]=46;return 0},
    fd_fdstat_get(fd,p){bytes(p,24).fill(0);bytes(p,1)[0]=fd<3?2:fd===3?3:4;view().setBigUint64(p+8,~0n&0xffffffffffffffffn,true);view().setBigUint64(p+16,0xffffffffffffffffn,true);return 0},
    fd_fdstat_set_flags(){return 0},
    path_open(dir,_,p,n,flags,r,i,f,out){const name=new TextDecoder().decode(bytes(p,n)).replace(/^\.?\//,"");
      if(flags&1&&!files[name]||flags&8)files[name]={d:new Uint8Array(1<<16),n:0};if(!files[name])return 44;
      fds.push({f:files[name],at:0});view().setUint32(out,fds.length-1,true);return 0},
    fd_read(fd,p,n,out){const o=fds[fd];const k=o?each(p,n,(a,l)=>{const x=o.f.d.subarray(o.at,Math.min(o.f.n,o.at+l));bytes(a,x.length).set(x);o.at+=x.length;return x.length}):0;view().setUint32(out,k,true);return 0},
    fd_write(fd,p,n,out){const o=fds[fd];const k=each(p,n,(a,l)=>{if(o){if(o.at+l>o.f.d.length){const d=new Uint8Array(2*(o.at+l));d.set(o.f.d);o.f.d=d}
      o.f.d.set(bytes(a,l),o.at);o.at+=l;o.f.n=Math.max(o.f.n,o.at)}return l});view().setUint32(out,k,true);return 0},
    fd_seek(fd,to,from,out){const o=fds[fd];if(!o)return 70;o.at=Number(to)+[0,o.at,o.f.n][from];view().setBigUint64(out,BigInt(o.at),true);return 0},
    fd_close(){return 0}, proc_exit(c){throw {exit:c}}};
  const run=await WebAssembly.instantiate(program,{wasi_snapshot_preview1:wasi}); mem=run.exports.memory;
  try{run.exports._start()}catch(e){if(!e||e.exit!==0)throw Error("mbrola "+(e?.exit??e))}
  const w=files["word.wav"]; if(!w||w.n<=44)throw Error("no sound");
  const v=new DataView(w.d.buffer), x=new Float32Array((w.n-44)>>1); for(let i=0;i<x.length;i++)x[i]=v.getInt16(44+2*i,true)/32768;
  return x;
}

// The sound of each letter, and how long it lasts in ms
const SOUND={a:"a",b:"b",g:"g",d:"d",f:"f",k:"k",h:"h",x:"x",q:"q",i:"i",j:"Z",l:"l",m:"m",n:"n",u:"u",r:"r",s:"s",c:"S",t:"t",w:"w",y:"j",z:"z",p:"b",v:"v",
  "ḍ":"d.","ḥ":"X","ɛ":"H","ṛ":"r","ɣ":"G","ṣ":"s.","ṭ":"t.","ẓ":"z.",e:"i","ʷ":"w"};
const TIME={b:70,g:70,d:65,f:95,k:85,h:70,x:105,q:90,j:85,l:62,m:70,n:62,r:45,s:100,c:105,t:80,w:60,y:60,z:80,"ḍ":75,"ḥ":105,"ɛ":85,"ṛ":50,"ɣ":80,"ṣ":105,"ṭ":85,"ẓ":85,"ʷ":35,p:85,v:75};
// Slower, clearer speech: vowels stretch most, then l m n r w y, then the others
const SLOW=c=>"aiue".includes(c)?1.3:"lmnrwyṛɛɣʷ".includes(c)?1.16:1.08;
const curve=(t,X,Y)=>{if(t<=X[0])return Y[0];for(let i=1;i<X.length;i++)if(t<=X[i])return Y[i-1]+(Y[i]-Y[i-1])*(t-X[i-1])/(X[i]-X[i-1]);return Y[Y.length-1]};
async function sayWord(word,alone,last){
  const S=[]; for(const c of read(word).replace(/ǧ/g,"dj").replace(/č/g,"tc")){const p=S[S.length-1];if(p&&p.c===c&&!"aiue".includes(c))p.long=true;else S.push({c})}
  const N=S.length, near=i=>S[i]&&"ḥɛxqɣh".includes(S[i].c);
  const sounds=z=>{const o=[];S.forEach(({c},i)=>{let p=c==="ẓ"?z:SOUND[c];if(c==="e"&&(near(i-1)||near(i+1)))p="a";
    if("aiue".includes(c)&&o.length&&/^[dtsz]\.$/.test(o[o.length-1]))p+=".";o.push(p)});return o};
  let st=S.findLastIndex?.(x=>"aiu".includes(x.c))??-1; if(st<0)st=S.map(x=>"aiu".includes(x.c)).lastIndexOf(true); if(st<0)st=S.map(x=>x.c).lastIndexOf("e"); if(st<0)st=0;
  const D=S.map(({c,long},i)=>{const end=i===N-1&&last;
    return (c==="e"?48:"aiu".includes(c)?{a:98,i:82,u:84}[c]*(i===st?1.42:1)*(end?1.25:1):TIME[c]*(long?1.85:1)*(end?1.2:1))*SLOW(c)*(alone?1:.88)});
  const sum=D.reduce((a,b)=>a+b,0)/1000, top=(D.slice(0,st).reduce((a,b)=>a+b,0)+D[st]*.35)/1000, Y=last?[108,132,82]:[112,128,108], X=[0,Math.max(.03,top)]; X.push(Math.max(X[1]+.05,sum));
  const pitch=t=>Math.floor(curve(t,X,Y)*(1+.008*Math.sin(2*Math.PI*4.3*t+1)));
  const pho=P=>{let t=0,s=`_ 60 50 ${pitch(0)}\n`;P.forEach((p,i)=>{s+=`${p} ${Math.round(D[i])} `+[10,50,90].map(k=>`${k} ${pitch((t+D[i]*k/100)/1000)}`).join(" ")+"\n";t+=D[i]});return s+`_ 90 20 ${pitch(t/1000)}\n`};
  const dark=sounds("z."), x=await mbrola(pho(dark));
  if(!S.some(o=>o.c==="ẓ"))return x;
  // ẓ is not an Arabic sound: the friction of z, between the dark vowels of ẓ
  const y=await mbrola(pho(dark.map((p,i)=>S[i].c==="ẓ"?"z":"aiue".includes(S[i].c)?p.replace(".",""):p))), n=Math.min(x.length,y.length), m=new Float32Array(n); let t=60;
  S.forEach(({c},i)=>{if(c==="ẓ"){const a=Math.floor((t+12)*16),b=Math.floor((t+D[i]-12)*16);for(let k=Math.max(0,a-240);k<Math.min(n,b+240);k++)m[k]=Math.max(m[k],curve(k,[a-240,a,b,b+240],[0,1,1,0]))}t+=D[i]});
  return x.subarray(0,n).map((v,k)=>v*(1-m[k])+y[k]*m[k]);
}
async function say(text){
  const W=text.replace(/[^\u2D30-\u2D7F]+/g," ").trim().split(" ").filter(w=>read(w)); if(!W.length)throw Error("no letters");
  const parts=[]; for(let i=0;i<W.length;i++)parts.push(await sayWord(W[i],W.length===1,i===W.length-1));
  const x=new Float32Array(parts.reduce((a,p)=>a+p.length,0)); let at=0; for(const p of parts){x.set(p,at);at+=p.length}
  let top=1e-6; for(const y of x)top=Math.max(top,Math.abs(y));
  for(let i=0;i<x.length;i++)x[i]*=.9/top*Math.min(1,i/80,(x.length-1-i)/240);
  return x;
}
let queue=Promise.resolve();
onmessage=({data})=>{
  if(data.check)return Promise.all(Object.keys(FILES).map(async f=>!!await (await caches.open(CACHE)).match(key(f)))).then(a=>postMessage({ready:a.every(Boolean)}),()=>postMessage({ready:false}));
  queue=queue.then(()=>say(data.text)).then(x=>postMessage({text:data.text,x},[x.buffer]),e=>postMessage({text:data.text,failed:String(e&&e.message||e)}));
};
