// Claim Check toolkit: deterministic render(t) helpers, camera board, marker annotations, captions.
// Every visual must be a pure function of t (no Date, no Math.random) so frames render the same every time.
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const seg=(t,a,b)=>clamp((t-a)/(b-a));
const eOut=x=>1-Math.pow(1-x,3);
const eIn=x=>x*x*x;
const eInOut=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const back=x=>{const c1=1.4,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2)};
const lerp=(a,b,x)=>a+(b-a)*x;
const $=id=>document.getElementById(id);
const NS='http://www.w3.org/2000/svg';
function attr(e,o){for(const k in o)e.setAttribute(k,o[k]);return e;}
function mk(tag,parent,a){const e=document.createElementNS(NS,tag);attr(e,a||{});parent.appendChild(e);return e;}
function op(id,v){const e=typeof id==='string'?$(id):id; if(e) e.style.opacity=v;}
function tf(id,s){const e=typeof id==='string'?$(id):id; if(e) e.setAttribute('transform',s);}
function css(id,o){const e=typeof id==='string'?$(id):id; if(e) Object.assign(e.style,o);}
function win(t,a,b,f=0.35){return seg(t,a,a+f)*(1-seg(t,b-f,b));}   // visible a..b with fades
function rel(el,panel){const a=(typeof el==='string'?$(el):el).getBoundingClientRect(),b=$(panel).getBoundingClientRect();return {x:a.left-b.left,y:a.top-b.top,w:a.width,h:a.height};}
// call rel()/textRel() only in init() before the first render (camera at scale 1, panel at its own origin)
function textRel(el,panel){const r=document.createRange();r.selectNodeContents(typeof el==='string'?$(el):el);const a=r.getBoundingClientRect(),b=$(panel).getBoundingClientRect();return {x:a.left-b.left,y:a.top-b.top,w:a.width,h:a.height};}

// ---------- theme + series accent ----------
const THEMES={
 paper:{bg:'#EFE8DA',dot:'#E1D8C6',panel:'#F7F3EA',edge:'#E4DED2',ink:'#141518',muted:'#5E5A52',card:'#FFFFFF',cardEdge:'#D9D1C1',good:'#1F9D55',bad:'#D7261E',shadow:'rgba(60,45,20,.28)',grainBlend:'multiply',grainOp:.06,receipt:'#FFFFFF',capBg:'#141518',capInk:'#FFFFFF',capHi:'#FFD23F'},
 dark:{bg:'#0D0E11',dot:'#1E2127',panel:'#121418',edge:'#1F2227',ink:'#F2EEE6',muted:'#9399A3',card:'#1A1D23',cardEdge:'#2E333B',good:'#3DDC84',bad:'#FF4D45',shadow:'rgba(0,0,0,.65)',grainBlend:'overlay',grainOp:.06,receipt:'#F4F0E8',capBg:'#F2EEE6',capInk:'#0D0E11',capHi:'#D7261E'},
 sun:{bg:'#FFD23F',dot:'#F4C524',panel:'#FFE27A',edge:'#E8B800',ink:'#121214',muted:'#5A4708',card:'#FFFFFF',cardEdge:'#121214',good:'#0E8A4A',bad:'#D7261E',shadow:'rgba(80,60,0,.30)',grainBlend:'multiply',grainOp:.05,receipt:'#FFFFFF',capBg:'#121214',capInk:'#FFFFFF',capHi:'#FFD23F'},
 navy:{bg:'#13204A',dot:'#1C2B5E',panel:'#182758',edge:'#26387A',ink:'#F6F2E9',muted:'#A9B3D6',card:'#1E2E66',cardEdge:'#34488F',good:'#39D98A',bad:'#FF6B63',shadow:'rgba(0,0,0,.5)',grainBlend:'overlay',grainOp:.05,receipt:'#F6F2E9',capBg:'#F6F2E9',capInk:'#13204A',capHi:'#D7261E'}};
const ACCENTS={A:{paper:'#1F5FFF',dark:'#5B8CFF',sun:'#1F3FFF',navy:'#7FB0FF'},B:{paper:'#D35400',dark:'#FF8A00',sun:'#B83A00',navy:'#FF9F43'},C:{paper:'#E5322B',dark:'#FF4D45',sun:'#D7261E',navy:'#FF6B63'},D:{paper:'#6B3FE0',dark:'#A58BFF',sun:'#5B2BD9',navy:'#B39CFF'}};
let TH=null, ACC='#E5322B';
function applyTheme(theme,series){TH=THEMES[theme];ACC=ACCENTS[series][theme];const r=document.documentElement.style;
  for(const k in TH) r.setProperty('--'+k,TH[k]); r.setProperty('--acc',ACC);}

// ---------- events (sound cues read by mix.py) ----------
window.EVENTS=[];
function ev(kind,t,extra){EVENTS.push([kind,+t.toFixed(3),extra||0]);}

// ---------- board layouts (rotate per video; never the same as the previous video) ----------
// returns [[x,y],...] top-left corners of n panels (1080x1920 each) without overlap
const LAYOUTS=['zigzag','stairs','snake3','wave'];
function layoutPanels(preset,n){
  if(!LAYOUTS.includes(preset)) throw new Error('unknown layout '+preset);
  const P=[];
  for(let i=0;i<n;i++){const prev=i?P[i-1][1]:0; let x,y;
    if(preset==='zigzag'){x=[0,1240,1240,0][i%4]; y=prev;}
    else if(preset==='stairs'){x=[0,1240,2480,1240][i%4]; y=i?prev+700:0;}
    else if(preset==='snake3'){const r=Math.floor(i/3),c=i%3; x=(r%2?2-c:c)*1240; y=prev;}
    else {const r=Math.floor(i/4),c=i%4; x=(r%2?3-c:c)*1240; y=c===0?prev:prev+(c%2?700:-700);}
    let moved=true; while(moved){moved=false; for(const p of P) if(Math.abs(p[0]-x)<1160&&Math.abs(p[1]-y)<2080){y=p[1]+2080;moved=true;}}
    P.push([x,y]);}
  const minY=Math.min(...P.map(p=>p[1])); return P.map(p=>[p[0],p[1]-minY]);
}
// ---------- one-take camera ----------
let CAMK=[];
function camSetup(keys){CAMK=keys; keys.forEach((k,i)=>{if(i>0) ev('cam',k.at-k.dur,k.dur);});}
function camAt(t){let k0=CAMK[0];
  for(let i=1;i<CAMK.length;i++){const k=CAMK[i],s=k.at-k.dur;
    if(t<s) return {x:k0.x,y:k0.y,z:k0.z,p:0};
    if(t<k.at){const p=eInOut((t-s)/k.dur),d=k.dip==null?0.10:k.dip;
      return {x:lerp(k0.x,k.x,p),y:lerp(k0.y,k.y,p),z:lerp(k0.z,k.z,p)*(1-d*Math.sin(Math.PI*p)),p};}
    k0=k;}
  return {x:k0.x,y:k0.y,z:k0.z,p:0};}
function camApply(t,worldEl,bgEl){const c=camAt(t);
  const dx=2.2*Math.sin(t*0.9)+1.2*Math.sin(t*2.3), dy=1.8*Math.cos(t*0.7)+1.0*Math.sin(t*1.9);   // operator drift
  worldEl.style.transform=`translate(${540+dx}px,${960+dy}px) scale(${c.z}) translate(${-c.x}px,${-c.y}px)`;
  if(bgEl) bgEl.style.transform=`translate(540px,960px) scale(${0.6+0.4*c.z}) translate(${-c.x*0.7}px,${-c.y*0.7}px)`;
  return c;}
// centre of panel i (+ offset); use for camera keys
function pc(i,dx=0,dy=0){return {x:PANELS[i][0]+540+dx,y:PANELS[i][1]+960+dy};}
// whole-board framing for the final reveal
function boardView(){const xs=PANELS.map(p=>p[0]),ys=PANELS.map(p=>p[1]);
  const x0=Math.min(...xs),x1=Math.max(...xs)+1080,y0=Math.min(...ys),y1=Math.max(...ys)+1920;
  return {x:(x0+x1)/2,y:(y0+y1)/2,z:Math.min(1080/(x1-x0),1920/(y1-y0))*0.9};}
// pins on every panel + red strings between consecutive panels (shown at the reveal)
let STR=[];
function boardDecor(worldEl,svg){STR=[];
  PANELS.forEach((p,i)=>{const pin=document.createElement('div');pin.className='pin';pin.style.left=(p[0]+525)+'px';pin.style.top=(p[1]+24)+'px';worldEl.appendChild(pin);
    if(i>0){const a=PANELS[i-1];STR.push(mk('path',svg,{d:`M${a[0]+540},${a[1]+40} Q${(a[0]+p[0])/2+540-140},${(a[1]+p[1])/2+260} ${p[0]+540},${p[1]+40}`,fill:'none',stroke:'#B3241B','stroke-width':8,opacity:0}));}});}
function boardRender(t,t0){STR.forEach((p,i)=>attr(p,{opacity:0.8*seg(t,t0+i*0.07,t0+0.4+i*0.07)}));}

// ---------- hand-drawn marker annotations (rough.js) ----------
const RG=rough.generator(); const ANN=[];
function annotate(parent,shape,args,opt,t0,dur){
  const o=Object.assign({roughness:1.3,bowing:1.1,strokeWidth:7,stroke:ACC,seed:7,disableMultiStroke:false},opt||{});
  let dr; if(shape==='circle') dr=RG.ellipse(args[0],args[1],args[2],args[3],o); else if(shape==='line') dr=RG.line(args[0],args[1],args[2],args[3],o);
  else if(shape==='rect') dr=RG.rectangle(args[0],args[1],args[2],args[3],o); else if(shape==='curve') dr=RG.curve(args,o);
  const paths=RG.toPaths(dr).map(p=>mk('path',parent,{d:p.d,fill:'none',stroke:o.stroke,'stroke-width':o.strokeWidth,'stroke-linecap':'round','stroke-linejoin':'round'}));
  const lens=paths.map(p=>p.getTotalLength()); const tot=lens.reduce((a,b)=>a+b,0);
  paths.forEach((p,i)=>attr(p,{'stroke-dasharray':lens[i]+' '+(lens[i]+5),'stroke-dashoffset':lens[i]}));
  ANN.push({paths,lens,tot,t0,dur}); ev('marker',t0,dur);}
function arrow(parent,x1,y1,x2,y2,opt,t0,dur){const a=Math.atan2(y2-y1,x2-x1),h=34;
  annotate(parent,'curve',[[x1,y1],[(x1+x2)/2+18,(y1+y2)/2-18],[x2,y2]],opt,t0,dur*0.75);
  annotate(parent,'line',[x2,y2,x2-h*Math.cos(a-0.5),y2-h*Math.sin(a-0.5)],Object.assign({},opt,{seed:((opt&&opt.seed)||1)+3}),t0+dur*0.75,dur*0.12);
  annotate(parent,'line',[x2,y2,x2-h*Math.cos(a+0.5),y2-h*Math.sin(a+0.5)],Object.assign({},opt,{seed:((opt&&opt.seed)||1)+5}),t0+dur*0.87,dur*0.13);}
function underline(parent,r,opt,t0,dur){annotate(parent,'curve',[[r.x-6,r.y+r.h+2],[r.x+r.w/2,r.y+r.h+9],[r.x+r.w+8,r.y+r.h-2]],Object.assign({strokeWidth:8},opt),t0,dur);}
function ring(parent,r,opt,t0,dur,pad=34){annotate(parent,'circle',[r.x+r.w/2,r.y+r.h/2,r.w+pad*2,r.h+pad*1.6],opt,t0,dur);}
function tick(parent,x,y,opt,t0,dur=0.35){annotate(parent,'curve',[[x-30,y],[x-8,y+28],[x+34,y-36]],Object.assign({stroke:TH.good,strokeWidth:9},opt),t0,dur);}
function annRender(t){for(const A of ANN){let done=(t-A.t0)/A.dur*A.tot;
  A.paths.forEach((p,i)=>{const L=A.lens[i];const d=clamp(done,0,L);done-=L;p.setAttribute('stroke-dashoffset',L-d);});}}

// ---------- hook headline (fully visible from frame 0) ----------
function headlineBuild(el,text,breaks,hiIdx){const ws=text.split(/\s+/);let h='<div class="ln">';
  ws.forEach((w,i)=>{h+=`<span class="${hiIdx.includes(i)?'hi':''}">${w}</span> `; if(breaks.includes(i)) h+='</div><div class="ln">';});
  el.innerHTML=h+'</div>';}

// ---------- timing helpers ----------
let L=[];
// start time of the first word in line li that starts with `word` (lowercase, letters/digits only)
function Wt(li,word){for(const x of L[li].words) if(x.w.toLowerCase().replace(/[^a-z0-9-]/g,'').startsWith(word)) return x.s;
  console.warn('Wt miss',li,word); return L[li].s;}

// ---------- captions (3-word chunks, active key word in accent) ----------
function buildChunks(timing,maxW){const chunks=[];
  for(const Ln of timing.lines){let cur=[];Ln.words.forEach((w,i)=>{cur.push(w);if(/[.,?:!]$/.test(w.w)||cur.length>=maxW||i===Ln.words.length-1){chunks.push(cur);cur=[];}});}
  chunks.forEach((c,i)=>{c.s=c[0].s;c.e=(i<chunks.length-1)?Math.min(chunks[i+1][0].s,c[c.length-1].e+0.5):c[c.length-1].e+0.5;});return chunks;}
function renderCaptions(t,chunks,el,hiWords,opts={}){let cs=null;for(const c of chunks){if(t>=c.s-0.04&&t<c.e){cs=c;break;}}
  if(!cs||(opts.hideBetween&&opts.hideBetween.some(([a,b])=>t>=a&&t<b))){el.innerHTML='';el.dataset.k='';return;}
  if(el.dataset.k!=cs.s){el.dataset.k=cs.s;el.innerHTML=cs.map(w=>{const c=w.w.replace(/[^A-Za-z0-9'-]/g,'').toLowerCase();return `<span class="w${hiWords.includes(c)?' hi':''}">${w.w}</span>`;}).join(' ');}
  [...el.children].forEach((sp,i)=>{const a=seg(t,cs[i].s-0.06,cs[i].s+0.06);sp.style.opacity=0.18+0.82*a;sp.classList.toggle('now',t>=cs[i].s-0.04&&t<cs[i].e+0.05);});}

// ---------- film grain (deterministic, 12 fps) ----------
let GR=null;
function grainInit(c){GR={c,ctx:c.getContext('2d'),img:c.getContext('2d').createImageData(c.width,c.height),last:-1};c.style.mixBlendMode=TH.grainBlend;c.style.opacity=TH.grainOp;}
function grain(t){if(!GR)return;const f=Math.floor(t*12);if(f===GR.last)return;GR.last=f;let s=((f+1)*2654435761)>>>0;const d=GR.img.data;
  for(let i=0;i<d.length;i+=4){s^=s<<13;s^=s>>>17;s^=s<<5;const v=(s>>>0)&255;d[i]=d[i+1]=d[i+2]=v;d[i+3]=255;}GR.ctx.putImageData(GR.img,0,0);}

// ---------- receipt card ----------
function receiptBuild(el,rows){el.innerHTML=rows.map(r=>`<div class="row ${r[2]||''}"><span class="lb">${r[0]}</span><span class="vl">${r[1]}</span></div>`).join('');}
function receiptRender(t,el,t0,dt){[...el.children].forEach((r,i)=>{const a=seg(t,t0+i*dt,t0+i*dt+0.12);r.style.opacity=a;r.style.transform=`translateY(${(1-a)*8}px)`;});}
// rows print one by one: add one 'print' sound per row
function receiptSounds(n,t0,dt){for(let i=0;i<n;i++) ev('print',t0+i*dt,0);}

// ---------- isometric drawing (data centers, chips, boxes) ----------
const C30=Math.cos(Math.PI/6);
function iso(o,x,y,z){return [o[0]+(x-y)*C30,o[1]+(x+y)*0.5-z];}
function Pth(pts){return 'M'+pts.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' L')+' Z';}
function drawBox(g,o,x,y,w,d,h,col,z0=0,stroke='#0F1012'){
  const A=iso(o,x,y,z0+h),B=iso(o,x+w,y,z0+h),Cc=iso(o,x+w,y+d,z0+h),D=iso(o,x,y+d,z0+h),E=iso(o,x+w,y,z0),F=iso(o,x+w,y+d,z0),G=iso(o,x,y+d,z0);
  [[Pth([D,Cc,F,G]),col[1]],[Pth([B,E,F,Cc]),col[2]],[Pth([A,B,Cc,D]),col[0]]].forEach(([d,f])=>mk('path',g,{d,fill:f,stroke,'stroke-width':2.5,'stroke-linejoin':'round'}));}

// ---------- stamp (verdict) ----------
function stampRender(t,el,at){const sp=seg(t,at-0.02,at+0.2);css(el,{opacity:sp>0?1:0,transform:`rotate(-4deg) scale(${sp>0?lerp(1.7,1,eOut(sp)):1.7})`});}

// =====================================================================================
// FORMAT v3 (Dec 2026): full-screen scenes, payoff-first hook, a picture change every 1-2 s,
// big centred captions, loop ending. Board/camera helpers above stay for old pages only.
// =====================================================================================
// ---------- scenes: one full-screen <div class="scene" id="S<i>"> per beat ----------
let SCN=[];
// list: [{id:'S0',at:0},{id:'S1',at:L[1].s,tr:'punch'|'slide'|'rise'|'cut'},...]  (at = when the scene appears)
function scenesSetup(list){SCN=list.map(s=>({el:$(s.id),id:s.id,at:s.at,tr:s.tr||'punch'}));
  for(let i=1;i<SCN.length;i++){if(SCN[i].at<=SCN[i-1].at) throw new Error('scene '+SCN[i].id+' starts before '+SCN[i-1].id); ev('cam',SCN[i].at-0.06,0.2);}}
function sceneAt(t){let k=0;for(let i=0;i<SCN.length;i++) if(t>=SCN[i].at) k=i; return k;}
function scenesRender(t){const k=sceneAt(t),cur=SCN[k],p=eOut(seg(t,cur.at,cur.at+0.24));
  SCN.forEach((s,i)=>{let show=i===k,tr='';
    if(i===k&&i>0){if(s.tr==='punch') tr=`scale(${lerp(1.18,1,p)})`; else if(s.tr==='slide') tr=`translateX(${(1-p)*1080}px)`; else if(s.tr==='rise') tr=`translateY(${(1-p)*1920}px)`;}
    if(i===k-1&&(cur.tr==='slide'||cur.tr==='rise')&&p<1){show=true;tr=cur.tr==='slide'?`translateX(${-p*1080}px)`:`translateY(${-p*1920}px)`;}
    s.el.style.display=show?'block':'none';s.el.style.transform=tr;s.el.style.zIndex=i===k?2:1;});
  return k;}
// punch-in zoom on a detail inside a scene: keys [{at,z,x,y,dur}] (x,y = scene point brought to the screen centre; z:1,x:540,y:960 = back out)
function zoomRender(t,el,keys){let z=1,x=540,y=960;
  for(const k of keys){const p=eInOut(seg(t,k.at,k.at+(k.dur||0.35))); if(p>0){z=lerp(z,k.z,p);x=lerp(x,k.x,p);y=lerp(y,k.y,p);}}
  el.style.transformOrigin='0 0';el.style.transform=`translate(540px,960px) scale(${z}) translate(${-x}px,${-y}px)`;}
// pop an element in on a word (scale with overshoot); works for HTML and SVG (class "pop" sets the transform box)
function popIn(id,t,at,dur=0.28){const e=typeof id==='string'?$(id):id;if(!e)return;const p=seg(t,at,at+dur);
  e.style.opacity=p>0?Math.min(1,p*3):0;e.style.transform=`scale(${p>0?lerp(0.55,1,back(p)):0.55})`;}
// short impact shake (returns a CSS translate)
function shake(t,at,amp=14,dur=0.35){const p=seg(t,at,at+dur);if(p<=0||p>=1)return 'translate(0px,0px)';const a=amp*(1-p);
  return `translate(${(a*Math.sin(t*93)).toFixed(1)}px,${(a*Math.cos(t*71)).toFixed(1)}px)`;}
// ---------- hook tag: at most 4 words, huge, on screen from frame 0 ----------
function hookBuild(el,text,hiIdx){el.innerHTML=text.split(/\s+/).map((w,i)=>`<span class="${hiIdx.includes(i)?'hi':''}">${w}</span>`).join(' ');}
// ---------- big captions: 3-word chunks on a pill, spoken word highlighted ----------
function renderCaps(t,chunks,el,hiWords){let cs=null;for(const c of chunks){if(t>=c.s-0.04&&t<c.e){cs=c;break;}}
  if(!cs&&chunks.length&&t<chunks[0].s) cs=chunks[0];   // the first words are on screen from frame 0
  if(!cs){el.innerHTML='';el.dataset.k='';return;}
  if(el.dataset.k!=cs.s){el.dataset.k=cs.s;el.innerHTML='<span class="pill">'+cs.map(w=>{const c=w.w.replace(/[^A-Za-z0-9'-]/g,'').toLowerCase();return `<span class="w${hiWords.includes(c)?' key':''}">${w.w}</span>`;}).join(' ')+'</span>';}
  const pill=el.firstChild,a=seg(t,cs.s-0.04,cs.s+0.08);pill.style.transform=`scale(${lerp(0.9,1,eOut(a))})`;
  [...pill.children].forEach((sp,i)=>{const on=t>=cs[i].s-0.04;sp.style.opacity=on?1:0.42;sp.classList.toggle('now',on&&t<cs[i].e+0.05);});}
