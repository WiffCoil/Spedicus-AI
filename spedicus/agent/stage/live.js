// The film while it is still being made; see live.py. It is drawn right here, by the same program that draws the finished video, and the voices are its clock:
// a computer that cannot draw 30 pictures a second leaves some out, and words and mouths still fit together.
(()=>{'use strict'; // The stage has short names of its own, such as at and size.
const $=id=>document.getElementById(id),view=$('view'),ID=location.pathname.split('/')[2];

// ---- a smaller stage ----
// The stage draws for 1080 x 1920 dots, and in a chat a quarter of them is enough. A shrunken sheet still says that it is W x H, and takes every place and size
// as if it were. So nothing in the drawing code has to know of it.
const SMALL=new Map(),PEN_=CanvasRenderingContext2D.prototype,true_=(p,n)=>Object.getOwnPropertyDescriptor(p,n),wide_=true_(HTMLCanvasElement.prototype,'width'),high_=true_(HTMLCanvasElement.prototype,'height'),paste_=PEN_.drawImage;
PEN_.drawImage=function(i,...a){const k=SMALL.get(i);if(k&&a.length==2)a=[...a,W,H];else if(k&&a.length==8)a=[a[0]*k,a[1]*k,a[2]*k,a[3]*k,...a.slice(4)];return paste_.call(this,i,...a)};
function shrink(q,k){const p=q.getContext('2d'),first=!SMALL.has(q);SMALL.set(q,k);wide_.set.call(q,Math.round(W*k));high_.set.call(q,Math.round(H*k));if(first){
    Object.defineProperties(q,{width:{get:()=>W,set(){}},height:{get:()=>H,set(){}}});const K=()=>SMALL.get(q);
    p.setTransform=(a=1,b=0,c=0,d=1,e=0,f=0)=>{if(typeof a=='object')({a,b,c,d,e,f}=a);PEN_.setTransform.call(p,...[a,b,c,d,e,f].map(v=>v*K()))};
    p.getTransform=()=>{const m=PEN_.getTransform.call(p);return new DOMMatrix([m.a,m.b,m.c,m.d,m.e,m.f].map(v=>v/K()))};p.resetTransform=()=>p.setTransform();
    for(const n of['shadowBlur','shadowOffsetX','shadowOffsetY']){const o=true_(PEN_,n);Object.defineProperty(p,n,{get:()=>o.get.call(p)/K(),set:v=>o.set.call(p,v*K())})} // These do not follow the transform by themselves.
    const f=true_(PEN_,'filter');if(f)Object.defineProperty(p,'filter',{get:()=>f.get.call(p),set:v=>f.set.call(p,String(v).replace(/([\d.]+)px/g,(_,n)=>n*K()+'px'))})}
  p.setTransform()}
// The backdrop of a place is painted once, which takes up to two seconds in the size of the video. Here it is painted as small as the rest, and those of the last twelve
// places are kept instead of four, so that a story which goes home and back again never paints its places anew.
const PLACES_=new Map(),blur_=true_(PEN_,'filter');let fine=1;
if(blur_)Object.defineProperty(PEN_,'filter',{configurable:true,get(){return blur_.get.call(this)},set(v){const k=this.canvas.width==Math.round(WIDE*1.2*fine)?fine:1;blur_.set.call(this,k==1?v:String(v).replace(/([\d.]+)px/g,(_,n)=>n*k+'px'))}}); // Its softness counts in dots.
still=function(name,d,f){const key=name+(d?1:0)+FORM.tag();let q=PLACES_.get(key);if(q)PLACES_.delete(key);else{if(PLACES_.size>11)PLACES_.delete(PLACES_.keys().next().value);
    q=document.createElement('canvas');q.width=Math.round(WIDE*1.2*fine);q.height=Math.round(HIGH*1.2*fine);const was=c;c=q.getContext('2d');c.scale(1.2*fine,1.2*fine);c.translate(LEFT,LEFT);try{FORM.fixed(f)}finally{c=was}}
  PLACES_.set(key,q);c.drawImage(q,-LEFT,-LEFT,WIDE,HIGH)};
const SIZES=[720,540,405,300];let size=0;
function resize(n){size=n;const k=fine=SIZES[n]/W;view.width=SIZES[n];view.height=Math.round(H*k);shrink(cv,k);HELD=null}

// ---- what there is of the film ----
let scenes=[],state='making',version=-1,opening=false,broken=false;const things={},puppets={},sounds=new Map(),had=new Map();let fresh={}; // Painted people can come long before the scene that needs them, so they wait in `fresh`. The sounds and things by their number.
const get=async path=>{for(let n=0;;n++){const r=await fetch(path).catch(e=>{if(n>5)throw e});if(r?.ok)return r;if(r&&r.status<500)throw Error('gone');await new Promise(k=>setTimeout(k,300<<n))}};
const part=n=>get('part/'+n);let sound=null;const player=()=>sound||=new AudioContext();
async function follow(){try{for(;;){const f=await(await get('film?have='+version)).json();await take(f);version=f.version;state=f.state;news();if(state!='making')return}}
  catch(e){if(state=='making')state='failed';news()}}
// What is new is fetched and made ready while the scenes before it play. Only then does it count.
async function take(f){Object.assign(WHO,f.people);FORM.take(f.own);STUDIO.take(f.own);
  await Promise.all(f.scenes.map(async s=>{if(!sounds.has(s.voice)){sounds.set(s.voice,null);const raw=await(await part(s.voice)).arrayBuffer();try{sounds.set(s.voice,await player().decodeAudioData(raw))}catch(e){console.error(e)}}})); // Better a silent scene than no film.
  await Promise.all([...Object.entries(f.things).map(async([n,k])=>{if(had.get('thing '+n)!=k){had.set('thing '+n,k);things[n]=await(await part(k)).json()}}),
    ...Object.entries(f.puppets).map(async([n,k])=>{if(had.get('puppet '+n)!=k){had.set('puppet '+n,k);fresh[n]=await(await part(k)).json()}})]);
  if(JSON.stringify(f.scenes)==JSON.stringify(scenes))return;
  opening=true;try{if(Object.keys(fresh).length){const all=fresh;fresh={};await puppets_(all)}await open_({own:f.own,book:things,shots:f.scenes.map(s=>({...s.shot})),timeline:f.scenes});
    for(const d of Object.values(things))if(d.pic)delete d.art; // It is a picture now, and need not be read again with every scene.
    scenes=f.scenes;while((!playing||waiting)&&ready<scenes.length){ahead();if(playing)break;await new Promise(k=>setTimeout(k))} // Somebody who waits sees the next scene as soon as it can be drawn.
  }catch(e){failed(e)}finally{opening=false;count=0}
  $('place').max=end();// Nothing is drawn in a tab that nobody looks at, nor while the stage is set. The clock went on all the same, and a scene that comes late must not begin in the middle of a word.
  if(playing)waiting||now()>end_was&&end_was<end()?resume(end_was):speak();else show();end_was=end();
  if(!started&&location.hash=='#start'&&(scenes.length>1||f.state!='making'))begin(true)}
const end=()=>scenes.at(-1)?.end||0;let end_was=0;

// ---- the clock ----
let playing=false,waiting=0,started=false,at=0,since=0,speaking=new Map();
const now=()=>playing&&!waiting?at+Math.max(0,sound.currentTime-since-(sound.outputLatency||0)):at;
// Every voice that is still to come is laid out ahead, so that a slow picture never makes one late.
function speak(){for(const s of scenes){const b=sounds.get(s.voice);if(!b||speaking.has(s.voice)||s.start+b.duration<=now())continue;const q=sound.createBufferSource(),t=since+s.start-at;q.buffer=b;q.connect(sound.destination);q.start(Math.max(t,sound.currentTime),Math.max(0,sound.currentTime-t));speaking.set(s.voice,q)}}
function hush(){for(const q of speaking.values())q.stop();speaking.clear()}
function resume(from){hush();waiting=0;at=from;since=sound.currentTime+.03;speak();news()}
async function begin(by_itself){started=true;if(!scenes.length)return;const from=at>=end()&&state!='making'?0:at;player().resume();for(let n=0;n<80&&sound.state!='running';n++)await new Promise(k=>setTimeout(k,25)); // Wireless headphones take a moment.
  if(playing)return; // Clicked twice.
  if(sound.state!='running'&&by_itself)return; // The browser wants a click before anything is heard.
  playing=true;resume(from);tell('playing');faces()}
function halt(is='paused'){at=Math.min(now(),end());playing=false;waiting=0;hush();show();tell(is);news();faces()}
const toggle=()=>playing?halt():begin(),jump=t=>{at=Math.min(Math.max(0,t),end());waiting=0;playing?resume(at):show();news()};
const tell=is=>parent!=window&&parent.postMessage({live:ID,is,at:Math.min(now(),end())},location.origin);

// ---- the picture ----
function draw(t){frame(Math.max(0,Math.floor(t*30+1e-6)),true)}
// Two or three words at a time, and the one that is said lights up, as shorts.py has them in the video.
const words=view.getContext('2d');
function captions(t){const s=scenes.find(s=>t<s.end);if(!s)return;let n=0;for(const many of s.groups){const g=s.words.slice(n,n+=many);if(t<g[0][1]||t>=g[many-1][2])continue;
    const p=words,k=view.width/W;p.save();p.scale(k,k);p.font='900 100px "Arial Black", Inter, "Liberation Sans", Arial, sans-serif';const m=p.measureText('X'),z=104/(m.fontBoundingBoxAscent+m.fontBoundingBoxDescent)*100;p.font=p.font.replace('100px',z+'px');
    const said=g.map(w=>w[0].toUpperCase()),gap=p.measureText(' ').width,rows=[[]];let x=0;said.forEach((w,i)=>{const l=p.measureText(w).width;if(x&&x+l>W-180){rows.push([]);x=0}rows.at(-1).push([w,l,i]);x+=l+gap});
    const lit=g.findLastIndex(w=>t>=w[1]);p.textBaseline='alphabetic';p.lineJoin='round';p.lineWidth=18;rows.forEach((r,j)=>{let x=(W-r.reduce((a,w)=>a+w[1]+gap,-gap))/2;const y=1276-(rows.length-1-j)*104;
      for(const[w,l,i]of r){p.strokeStyle='#000';p.strokeText(w,x,y);x+=l+gap}x=(W-r.reduce((a,w)=>a+w[1]+gap,-gap))/2;for(const[w,l,i]of r){p.fillStyle=i==lit?'#ffe100':'#fff';p.fillText(w,x,y);x+=l+gap}});p.restore();return}}
function show(t=now()){if(opening||broken||!scenes.length)return;try{draw(waiting?end()+(performance.now()-waiting)/1000:Math.min(t,end()-.01))}catch(e){return failed(e)} // While the next scene is awaited, the last one stays alive.
  paste_.call(words,cv,0,0);if(!waiting)captions(t);$('place').value=t;const s=Math.min(t,end())|0;$('time').textContent=`${s/60|0}:${String(s%60).padStart(2,'0')}`}
// A place is painted the first time that it is seen, which would be a hitch in the film. So every scene is drawn once before its time, unseen: at once if nobody
// is watching, otherwise in the silence after a line, when all mouths are shut. Many lines share a place, so most of them cost next to nothing.
let ready=0;const failed=e=>{broken=true;console.error(e);if(playing)halt();news()}; // Voices over a picture that stands still would be no film.
function ahead(most=0){const from=performance.now();do{try{draw(scenes[ready++].start+.1)}catch(e){failed(e)}}while(!broken&&ready<scenes.length&&performance.now()-from<most)}
const silent=t=>{const s=scenes.find(s=>t<s.end);return s&&t>=(s.words.at(-1)?.[2]??s.start)};
// If this computer is too slow for the size, the next smaller one is taken.
let drawn=-1,count=0,from=0,slow=0;
function tick(){requestAnimationFrame(tick);if(opening)return;let t=now();if(ready<scenes.length&&!broken){while(ready<scenes.length&&scenes[ready].end<=t)ready++;if(ready<scenes.length&&(!playing||silent(t))){ahead(60);t=now();count=0}}if(!playing)return;
  if(t>=end()){if(state!='making')return halt('ended');if(!waiting){at=end();hush();waiting=performance.now();news()}}
  const n=waiting?performance.now()/33|0:t*30|0;if(n==drawn)return;drawn=n;show(t);const T=performance.now();if(!count++)from=T;else if(T-from>2500){const fps=count/(T-from)*1000;view.dataset.pace=`${Math.round(fps)} pictures a second, ${SIZES[size]} wide`;count=0;slow=fps<16&&!document.hidden?slow+1:0;if(slow>1&&size<SIZES.length-1){slow=0;resize(size+1)}}}
function news(){const text=broken?'This film cannot be shown here before it is finished.':waiting?'The next scene is being drawn':!playing&&at>=end()&&at?{stopped:'He was stopped here.',failed:'The film broke off here.'}[state]||'':'';$('news').hidden=!text;$('news').textContent=text;if(broken)tell('broken')}
const shapes={play:'M8 5v14l11-7z',pause:'M6 5h4v14H6zM14 5h4v14h-4z'};
function faces(){$('big').hidden=playing;$('go').setAttribute('aria-label',playing?'Pause':'Play');$('go').querySelector('path').setAttribute('d',shapes[playing?'pause':'play'])}

resize(devicePixelRatio>1.5?0:1);
$('big').onclick=$('go').onclick=view.onclick=toggle;$('again').onclick=()=>{jump(0);if(!playing)begin()};$('place').oninput=e=>jump(+e.target.value);
document.onkeydown=e=>{if(e.key==' '&&e.target.tagName!='BUTTON'){e.preventDefault();toggle()}};
tick();follow();})();
