// Cartoon stage: a character, rooms, fire, and a camera that never stands still. World = 1080 x 1920.
const W=1080,H=1920,INK='#1c1330',TAU=Math.PI*2;
const cv=document.createElement('canvas');cv.width=W;cv.height=H;let c=cv.getContext('2d');document.body.append(cv);
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,k)=>a+(b-a)*k;
const io=k=>{k=cl(k);return k*k*(3-2*k)},out=k=>1-(1-cl(k))**3,back=k=>{k=cl(k)-1;return 1+2.7*k**3+1.7*k**2};
const at=(t,a,d=.35)=>cl((t-a)/d),wob=(t,f=1,p=0)=>Math.sin(t*f*TAU+p);
const rnd=n=>{const x=Math.sin(n*127.1+31.7)*43758.5453;return x-Math.floor(x)};
const hit=(t,a,d=.5)=>t<a?0:Math.exp(-(t-a)/d*4); // a knock that dies away
// The place behind the actors is drawn with a softer pen, and darker at night, so that the actors stand out from it.
let PEN=INK,DARK=0;const DIM={};
const shade=q=>!DARK||typeof q!='string'||q[0]!='#'||q.length!=7?q:DIM[q]||=(n=>`rgb(${[(n>>16)*.36+16|0,(n>>8&255)*.36+14|0,(n&255)*.5+40|0]})`)(parseInt(q.slice(1),16));
const lit=f=>{const k=DARK;DARK=0;f();DARK=k}; // lamps, screens and windows do not get dark
const area=(x,y,w,h,q)=>{c.fillStyle=shade(q);c.fillRect(x,y,w,h)};
// What never moves in a place is painted once and kept: a rich backdrop costs no more time than a bare one.
const KEPT=new Map(),LEFT=140,WIDE=1360,HIGH=2200;
function still(name,d,f){const key=name+(d?1:0)+FORM.tag();let q=KEPT.get(key);if(!q){if(KEPT.size>3)KEPT.delete(KEPT.keys().next().value);
    q=document.createElement('canvas');q.width=WIDE*1.2;q.height=HIGH*1.2;const was=c;c=q.getContext('2d');c.scale(1.2,1.2);c.translate(LEFT,LEFT);FORM.fixed(f);c=was;KEPT.set(key,q)}
  c.drawImage(q,-LEFT,-LEFT,WIDE,HIGH)}
function P(fill,line=9,f){c.beginPath();f();if(fill){c.fillStyle=shade(fill);c.fill()}if(line){c.lineWidth=line;c.strokeStyle=PEN;c.lineJoin=c.lineCap='round';c.stroke()}}
const rr=(x,y,w,h,r,fill,l=9)=>P(fill,l,()=>c.roundRect(x,y,w,h,r));
const el=(x,y,a,b,fill,l=9,r=0)=>P(fill,l,()=>c.ellipse(x,y,Math.abs(a),Math.abs(b),r,0,TAU));
const poly=(pts,fill,l=9)=>P(fill,l,()=>{pts.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.closePath()});
const grad=(x0,y0,x1,y1,...s)=>{const g=c.createLinearGradient(x0,y0,x1,y1);s.forEach((q,i)=>g.addColorStop(i/(s.length-1),q));return g};
const glow=(x,y,r,col,a=1)=>{if(!(r>0))return;const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,col);g.addColorStop(1,col[0]=='#'?col+'00':col.replace(/,[\d. ]+\)$/,',0)'));c.save();c.globalAlpha*=a;c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r);c.restore()};
const G=(x,y,s,r,f)=>{c.save();c.translate(x,y);c.rotate(r||0);Array.isArray(s)?c.scale(...s):c.scale(s,s);f();c.restore()};
// camera: look at (x,y) in the middle of the upper picture, zoom z, shake in px
function cam(x,y,z,sh=0,t=0,r=0){c.translate(W/2+sh*wob(t,13)*.9+sh*wob(t,21,1)*.5,800+sh*wob(t,17,2));c.rotate(r+sh*wob(t,11)/2600);c.scale(z,z);c.translate(-x,-y)}
function limb(x1,y1,x2,y2,bend,w,col){ // arm or leg as a bent tube
  const mx=(x1+x2)/2+(y2-y1)*bend,my=(y1+y2)/2-(x2-x1)*bend;
  for(const [lw,s] of [[w+(PEN==INK?16:10),PEN],[w,shade(col)]]){c.beginPath();c.moveTo(x1,y1);c.quadraticCurveTo(mx,my,x2,y2);c.lineWidth=lw;c.strokeStyle=s;c.lineCap='round';c.stroke()}}
// One place in a walk: n = how many double steps from where it ends, so that both feet stand still on the floor while the body moves on. dir -1 = to the left.
// A foot on the floor goes back evenly, 400 long for a double step; the other one swings to the front in an arc.
const stride=(n,dir=1)=>{const feet=[],arms=[],l=dir<0?-1:1;for(const i of[0,1]){const d=i?1:-1,v=(n+i/2)*TAU,s=Math.sin(v),q=Math.cos(v),h=Math.max(0,q),m=q<0?Math.asin(s)*2/Math.PI:s,k=Math.max(0,Math.abs(m)-.35)*Math.sign(m),j=l<0?1-i:i;
  feet[j]=[l*(d*14+m*100),-16-h*(46+h*18)-Math.max(0,-k)*16,l*(-k*.75+(m<0?h*.5:0))];arms[j]=[l*(d*122-m*50),-262+Math.min(0,m)*62,-l*d*.25]}
  const a=Math.sin(n*TAU)>0?1:0,b=l<0?1-a:a;return{feet,arms,order:[b,1-b]}};
const line=(w,f,col=PEN)=>{c.beginPath();f();c.lineWidth=w;c.strokeStyle=col;c.lineCap=c.lineJoin='round';c.stroke()};
function flame(x,y,w,h,t,n=0){ // one tongue: hot and bright inside, thin and clear at its edges
  for(const [k,low,mid] of [[1.16,'rgba(255,70,10,.34)','rgba(255,60,10,.2)'],[1,'rgba(255,96,18,.95)','rgba(248,58,14,.8)'],[.74,'rgba(255,158,40,.95)','rgba(255,120,24,.85)'],[.46,'rgba(255,226,120,.98)','rgba(255,190,60,.9)'],[.24,'rgba(255,252,230,1)','rgba(255,240,170,.9)']]){
    const hh=h*k*(1+.12*wob(t,3.1,n)+.08*wob(t,5.3,n*2)),ww=w*k**.7,sw=w*.24*wob(t,1.9,n*1.7);
    P(null,0,()=>{c.moveTo(x-ww/2,y);c.bezierCurveTo(x-ww*.72,y-hh*.42,x-ww*.1+sw*.4,y-hh*.5,x+sw,y-hh);c.bezierCurveTo(x+ww*.18+sw*.4,y-hh*.55,x+ww*.72,y-hh*.36,x+ww/2,y);c.quadraticCurveTo(x,y+ww*.16,x-ww/2,y)});
    c.fillStyle=grad(x,y,x+sw,y-hh,low,low,mid,'rgba(255,60,10,0)');c.fill()}}
function fire(x,y,w,h,t){glow(x,y-h*.35,Math.max(w,h)*.95,'rgba(255,130,30,.42)');for(const [d,k] of [[-.34,.62],[.34,.68],[-.17,.86],[.18,.8],[0,1]])flame(x+d*w,y,w*.42*(.8+.3*k),h*k,t+d*3,d*9);
  for(let i=0;i<7;i++){const k=(t*.8+rnd(i))%1;glow(x+(rnd(i+20)-.5)*w*.9+30*wob(t,.9,i),y-h*(.3+k*1.1),7+5*rnd(i+4),'rgba(255,190,80,1)',1-k)}}
const CLEAR={};
const clear_=(q,a)=>{const n=CLEAR[q]||=q[0]=='#'?[1,3,5].map(i=>parseInt(q.slice(i,i+2),16)):[107,100,120];return `rgba(${n},${a})`};
const cloud_=(x,y,r,col,a,n=0)=>{for(let i=0;i<5;i++){const v=i/5*TAU+n;glow(x+Math.cos(v)*r*.42,y+Math.sin(v)*r*.36,r*(.62+.2*rnd(n+i)),clear_(col,.62),a)}glow(x-r*.18,y-r*.24,r*.7,'rgba(255,250,240,.3)',a)};
function smoke(x,y,t,n=6,col='#6b6478',s=1){for(let i=0;i<n;i++){const k=(t*.45+i/n)%1;cloud_(x+Math.sin(i*2+k*4)*60*s,y-k*420*s,(46+84*k)*s,col,.8*(1-k)*Math.min(1,k*6),i*1.7)}}
function ball(x,y,r,t,seed=1){ // explosion: a fire ball that boils, with smoke around it and sparks
  for(let i=0;i<11;i++){const v=i/11*TAU+t*.2+seed;cloud_(x+Math.cos(v)*r*.82,y+Math.sin(v)*r*.8,r*(.36+.1*rnd(i+seed)),'#4a3f3c',.75,i)}
  for(const [far,size,col] of [[.62,.52,'rgba(214,50,12,.95)'],[.44,.5,'rgba(255,112,22,.95)'],[.24,.46,'rgba(255,188,56,.95)']])for(let i=0;i<9;i++){const v=i/9*TAU-t*.3+far*7+seed,q=r*far*(1+.12*wob(t,2.3,i*2.1+seed));glow(x+Math.cos(v)*q,y+Math.sin(v)*q,r*size*(.8+.4*rnd(i+far*50+seed)),col)}
  glow(x,y,r*.62,'rgba(255,252,232,1)');for(let i=0;i<16;i++){const v=rnd(i+seed)*TAU,q=r*(.9+.5*rnd(i+30));line(3+4*rnd(i+8),()=>{c.moveTo(x+Math.cos(v)*q,y+Math.sin(v)*q);c.lineTo(x+Math.cos(v)*q*1.14,y+Math.sin(v)*q*1.14)},'rgba(255,214,130,.85)')}}
function drops(x,y,t,n,v,o={}){for(let i=0;i<n;i++){const a=-Math.PI*(o.a0??.08)-rnd(i)*Math.PI*(o.a1??.84),q=v*(.5+rnd(i+50)*.8),px=x+Math.cos(a)*q*t,py=y+Math.sin(a)*q*t+(o.g??900)*t*t;const s=.5+rnd(i+9)*.8;
  if(o.fire)flame(px,py,46*s,96*s,t+i,i);else G(px,py,s,Math.atan2(Math.sin(a)*q+2*(o.g??900)*t,Math.cos(a)*q),()=>{const col=o.col&&o.col[0]=='#'?o.col:'#7cc4ec';P(null,0,()=>{c.moveTo(-34,0);c.quadraticCurveTo(-6,-13,8,-13);c.arc(8,0,13,-TAU/4,TAU/4);c.quadraticCurveTo(-6,13,-34,0)});
    c.fillStyle=grad(0,-13,0,13,clear_(col,.95),clear_(col,.55),clear_(col,.9));c.fill();el(9,-5,5,3,'rgba(255,255,255,.9)',0)})}}
// While MIR is 1 the picture is being drawn as in a mirror, for whoever acts to the left. Letters are turned back, and so are people (see people() in play.js).
let MIR=0;
function big(txt,x,y,s,col='#fff',r=0,line=26){if(s>5)G(x,y,MIR?[-1,1]:1,MIR?-r:r,()=>{c.font=`900 ${s}px "Arial Black", Inter, "Liberation Sans", Arial, sans-serif`;c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';c.lineWidth=line;c.strokeStyle=INK;c.strokeText(txt,0,0);c.fillStyle=col;c.fillText(txt,0,0)})}
function speed(t,col='rgba(255,255,255,.5)',n=26,x=540,y=800){c.save();c.strokeStyle=col;for(let i=0;i<n;i++){const a=i/n*TAU+rnd(i+Math.floor(t*12))*.2,r=560+rnd(i+Math.floor(t*12)*7)*260;c.lineWidth=5+rnd(i)*12;c.beginPath();c.moveTo(x+Math.cos(a)*r,y+Math.sin(a)*r*1.3);c.lineTo(x+Math.cos(a)*1700,y+Math.sin(a)*2100);c.stroke()}c.restore()}
const vig=(a,col='0,0,0')=>{const g=c.createRadialGradient(540,860,320,540,860,1150);g.addColorStop(0,`rgba(${col},0)`);g.addColorStop(1,`rgba(${col},${a})`);c.fillStyle=g;c.fillRect(0,0,W,H)};
// film: SHOTS[i](t, T, p, word) ; word('steam') = when that word is said in this line
const SHOTS=[];let TL,HELD=null;
window.start=tl=>{TL=tl;HELD=null};
window.frame=(n,quiet)=>{const T=n/30;let i=TL.findIndex(l=>T<l.end);if(i<0)i=TL.length-1;const l=TL[i];let k=i,t=T-l.start;if(i>=SHOTS.length){k=SHOTS.length-1;t=T-TL[k].start}
  const L=TL[k],word=(w,d=0)=>{const q=L.words.find(z=>z[0].toLowerCase().replace(/[^a-z']/g,'').startsWith(w));return q?q[1]-L.start:d};
  const still_=SHOTS[k].even?FORM.rest(t,SHOTS[k].hold):SHOTS[k].hold>1?t%(SHOTS[k].hold/30):0;t-=still_; // Paper and clay are moved by hand, a few times a second. In between, the picture is there already.
  const held=SHOTS[k].hold>1&&SHOTS[k];if(held&&HELD&&HELD[0]==held&&Math.abs(HELD[1]-t)<1e-4)return quiet||cv.toDataURL('image/jpeg',.9);HELD=null;
  c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.globalCompositeOperation='source-over';c.fillStyle='#000';c.fillRect(0,0,W,H);
  c.save();SHOTS[k](t,T-still_,cl(t/(L.end-L.start)),word);c.restore();if(held)HELD=[held,t];return quiet||cv.toDataURL('image/jpeg',.9)};
