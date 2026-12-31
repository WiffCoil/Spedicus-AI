// The director. It turns the choices for a line (see cartoon.py) into an acted-out picture:
// {place, night, who, does, feels, thing, thing_does, size, alive, camera, when, shout, speaker, also}
// and for stories, all of it optional: with, with_does, with_feels: a second person, who acts as fully as the first     speaker: a name, 'thing' or 'narrator'; whoever does not speak listens
//   does and with_does 'dances with', 'argues', 'pulls away' or 'whispers': both take part, whoever of them it was said of
//   enters, leaves: who, with or both walk in or out     camera 'close on with'     cut: fade or wipe, how a new scene begins     caption: a card at its start, such as "The next morning"
const FEEL={
  happy:{eyes:'open',mouth:'smile',brow:-.2,browY:.4,cheek:.6},scared:{eyes:'wide',mouth:'scream',brow:-1,browY:.3,pupil:.65,sweat:1},angry:{eyes:'open',mouth:'grit',brow:1.2,red:.5,frown:1,pupil:.85},
  sad:{eyes:'half',lid:.08,mouth:'wob',brow:-1.1,tear:.7,cry:1,look:[0,.35]},surprised:{eyes:'wide',mouth:'o',brow:-.2,browY:1,pupil:.8},tired:{eyes:'half',lid:.42,mouth:'flat',brow:-.45,browY:-.4,frown:.3},
  disgusted:{eyes:'half',lid:.12,mouth:'wob',brow:.7,browL:1,browR:.2,frown:1,tongue:.9,cheek:.4,sick:.55},proud:{eyes:'half',lid:.12,mouth:'smirk',brow:.3,browL:-.2,browR:.5,browY:.5,cheek:.3},
  embarrassed:{eyes:'open',mouth:'wob',brow:-.9,red:.9,look:[-.9,.5],cheek:.3},calm:{eyes:'open',mouth:'smirk',brow:0}}; // sick: how green, on any skin
const look_=who=>LOOKS[who]||LOOKS.you,people=(who,x,y,s,o)=>{const q=look_(who),m=FORM.nudge(who);x+=m.x;y+=m.y;if(m.r)o={...o,lean:(o.lean||0)+m.r};if(!MIR)return guy(x,y,s*TALL(q),o,q);c.save();c.translate(x,0);c.scale(-1,1);guy(0,y,s*TALL(q),other_way(o),q);c.restore()};
// Somebody in a picture that is drawn as in a mirror: only how they stand is turned around. An eyepatch, a badge and the number on a shirt stay where they were.
const other_way=o=>{const p=turned({A:[[-150,-250,.2],[150,-250,-.2]],...o,...(o.arms?{A:o.arms}:{})}),f=o.face||{},neg=l=>l&&[-l[0],l[1]];return{...o,...p,arms:o.arms||o.walk?o.arms&&p.A:p.A,under:o.under&&o.under.map(i=>1-i),dir:-(o.dir||1),face:{...f,look:neg(f.look),look_:neg(f.look_),tilt:-(f.tilt||0),yaw:-(f.yaw||0),browL:f.browR??f.brow,browR:f.browL??f.brow},
  ...(o.held?{held:()=>{c.save();c.scale(-1,1);o.held();c.restore()}}:{})}};
const dye=(a,b,k)=>'#'+[1,3,5].map(i=>Math.round(mix(parseInt(a.substr(i,2),16),parseInt(b.substr(i,2),16),k)).toString(16).padStart(2,'0')).join('');

// ---- things: shapes on a sheet, drawn by whoever filled the sketchbook ----
// The outline of each kind of shape, in a box from (-X,-Y) to (X,Y).
const OUTLINE={
  oval(X,Y,q){if(q.surface!='furry')return c.ellipse(0,0,X,Y,0,0,TAU);const n=Math.max(16,Math.round((X+Y)/9)),k=1+9/Math.max(40,Math.min(X,Y)); // fur: little tufts all around
    for(let i=0;i<=n;i++){const a=i/n*TAU,b=(i+.62)/n*TAU;c.lineTo(Math.cos(a)*X*.985,Math.sin(a)*Y*.985);if(i<n)c.lineTo(Math.cos(b)*X*k,Math.sin(b)*Y*k)}c.closePath()},
  box(X,Y){c.roundRect(-X,-Y,2*X,2*Y,Math.min(X,Y)*.32)},
  triangle(X,Y){c.moveTo(0,-Y);c.lineTo(X,Y);c.lineTo(-X,Y);c.closePath()},
  dome(X,Y){c.moveTo(-X,Y);c.bezierCurveTo(-X,-Y*1.7,X,-Y*1.7,X,Y);c.closePath()},
  bowl(X,Y){c.moveTo(-X,-Y);c.bezierCurveTo(-X,Y*1.7,X,Y*1.7,X,-Y);c.closePath()},
  drop(X,Y){c.moveTo(0,-Y);c.bezierCurveTo(X*.4,-Y*.2,X,0,X,Y*.4);c.bezierCurveTo(X,Y*1.2,-X,Y*1.2,-X,Y*.4);c.bezierCurveTo(-X,0,-X*.4,-Y*.2,0,-Y);c.closePath()},
  star(X,Y){for(let i=0;i<10;i++){const r=i%2?.46:1,a=i/10*TAU-TAU/4;c.lineTo(Math.cos(a)*r*X,Math.sin(a)*r*Y)}c.closePath()},
  heart(X,Y){c.moveTo(0,Y);c.bezierCurveTo(-X*1.7,-Y*.1,-X*.8,-Y*1.5,0,-Y*.45);c.bezierCurveTo(X*.8,-Y*1.5,X*1.7,-Y*.1,0,Y);c.closePath()}};
// What a part is made of. Drawn inside its outline, with v = a darker and l = a lighter tone of its own color.
const TONE=(hex,k)=>{const n=parseInt(hex.slice(1),16),t=k<0?[43,28,80]:[255,255,240],m=Math.abs(k);return`rgb(${[n>>16,n>>8&255,n&255].map((v,i)=>Math.round(v+(t[i]-v)*m))})`};
const ink=(v,f)=>{c.beginPath();f();c.lineWidth=4;c.strokeStyle=v;c.lineCap='round';c.stroke()};
const SURFACE={
  furry(X,Y,v){ink(v,()=>{for(let y=-Y*.72,r=0;y<Y;y+=30,r++)for(let x=-X+(r%2?13:28);x<X;x+=34){const z=rnd(r*31+Math.round(x+X));c.moveTo(x+z*8,y);c.lineTo(x+z*8+3,y+9+z*5);c.lineTo(x+z*8+9,y+1)}})},
  feathered(X,Y,v){ink(v,()=>{for(let y=-Y*.6,r=0;y<Y;y+=24,r++)for(let x=-X+(r%2?0:17);x<X;x+=34){c.moveTo(x-13,y);c.quadraticCurveTo(x,y+22,x+13,y)}})},
  scaly(X,Y,v){ink(v,()=>{for(let y=-Y,r=0;y<Y+20;y+=20,r++)for(let x=-X+(r%2?0:15);x<X+20;x+=30){c.moveTo(x-15,y);c.arc(x,y,15,Math.PI,0,true)}})},
  spotted(X,Y,v){const n=Math.max(4,Math.min(14,X*Y/1500));for(let i=0;i<n;i++){const a=i*2.4,r=Math.sqrt((i+.5)/n)*.86,z=(.7+.6*rnd(i+4))*Math.min(17,4+Math.min(X,Y)*.17);el(Math.cos(a)*r*X,Math.sin(a)*r*Y,z*1.15,z,v,0)}},
  striped(X,Y,v){const n=X>=Y;for(let i=-3;i<=3;i++){const k=i*Math.max(X,Y)*.3,z=Math.max(X,Y)*.06;n?poly([[k-z,-Y*1.2],[k+z,-Y*1.2],[k+z*1.5,Y*1.2],[k-z*.2,Y*1.2]],v,0):poly([[-X*1.2,k-z],[X*1.2,k-z*1.4],[X*1.2,k+z*.4],[-X*1.2,k+z]],v,0)}},
  wooden(X,Y,v){const n=X>=Y,A=n?X:Y,B=n?Y:X;ink(v,()=>{for(let b=-B+16,i=0;b<B;b+=24,i++){const m=k=>n?c.moveTo(-A,k):c.moveTo(k,-A),z=8*(rnd(i+3)-.5);m(b);n?c.bezierCurveTo(-A*.3,b+z+7,A*.3,b+z-7,A,b):c.bezierCurveTo(b+z+7,-A*.3,b+z-7,A*.3,b,A)}});ink(v,()=>c.ellipse(n?A*.35:0,n?0:A*.3,11,8,0,0,TAU))},
  checked(X,Y,v){c.save();c.globalAlpha=.55;for(let x=-X;x<X;x+=44){c.fillStyle=v;c.fillRect(x+8,-Y*1.2,20,Y*2.4)}for(let y=-Y;y<Y;y+=44)c.fillRect(-X*1.2,y+8,X*2.4,20);c.restore()},
  shiny(X,Y,v,l){c.save();c.globalAlpha=.75;poly([[-X*.62,-Y],[-X*.3,-Y],[-X*.72,Y],[-X*1.04,Y]],'#fff',0);poly([[-X*.18,-Y],[-X*.06,-Y],[-X*.48,Y],[-X*.6,Y]],'#fff',0);c.restore()}};
function shape(q){const{x,y,w,h}=q,L=Math.min(9,2+Math.min(w,h)/6);G(x,y,1,(q.tilt||0)*Math.PI/180,()=>{const X=w/2,Y=h/2,path=()=>{c.beginPath();(OUTLINE[q.kind]||OUTLINE.oval)(X,Y,q)},a=-(q.tilt||0)*Math.PI/180;
  path();c.fillStyle=q.color;c.fill();
  if(Math.min(w,h)>26){c.save();path();c.clip(); // The light comes from the top left, however the part is turned.
    const v=TONE(q.color,-.17),dx=Math.cos(a)*.17-Math.sin(a)*.2,dy=Math.sin(a)*.17+Math.cos(a)*.2;
    c.fillStyle=v;c.fillRect(-X*1.3,-Y*1.3,w*1.3,h*1.3);c.save();c.translate(-dx*Math.min(X,Y),-dy*Math.min(X,Y));c.beginPath();(OUTLINE[q.kind]||OUTLINE.oval)(X*1.02,Y*1.02,{});c.fillStyle=q.color;c.fill();c.restore();
    if(SURFACE[q.surface])SURFACE[q.surface](X,Y,TONE(q.color,q.color=='#2b2840'?.22:-.24),TONE(q.color,.5));
    c.restore()}
  path();c.lineWidth=L;c.strokeStyle=INK;c.lineJoin='round';c.stroke()})}
function bounds(d){let a=1e9,b=1e9,e=-1e9,f=-1e9;for(const q of d){const r=(q.tilt||0)*Math.PI/180,w=(Math.abs(q.w*Math.cos(r))+Math.abs(q.h*Math.sin(r)))/2,h=(Math.abs(q.w*Math.sin(r))+Math.abs(q.h*Math.cos(r)))/2;
  a=Math.min(a,q.x-w);e=Math.max(e,q.x+w);b=Math.min(b,q.y-h);f=Math.max(f,q.y+h)}return{x:(a+e)/2,top:b,foot:f,w:e-a,h:f-b}}
const facing=d=>d.find(q=>/^(head|face)$/i.test(q.part||''))||[...d].sort((p,q)=>q.w*q.h-p.w*p.h)[0];
// (x,y) = the middle of its foot; at s = 1 its longest side is 400
let NOW={};
// Artwork from elsewhere, {art: address}, gets the same thick outline as everything here, and is kept ready to be drawn. A thing as from an animated film, {real: true}, has no outline, like the people beside it.
async function real_art(d){const i=new Image();i.src=d.art;await i.decode();const a=Object.assign(document.createElement('canvas'),{width:i.width,height:i.height}),A=a.getContext('2d');A.drawImage(i,0,0);
  const p=A.getImageData(0,0,a.width,a.height).data,m=[0,0,0];let n=0;for(let k=0;k<p.length;k+=404)if(p[k+3]>200){n++;for(const j of[0,1,2])m[j]+=p[k+j]}d.tone=`rgb(${m.map(v=>Math.round(v/(n||1)))})`;d.pic=a;d.box=[0,0,a.width,a.height]}
async function outline_art(d){if(d.real)return real_art(d);const i=new Image();i.src=d.art;await i.decode();const z=720,m=24,g=(w=z+2*m)=>Object.assign(document.createElement('canvas'),{width:w,height:w}),a=g(),b=g(),A=a.getContext('2d'),B=b.getContext('2d');
  const sc=z/Math.max(i.width||z,i.height||z),iw=(i.width||z)*sc,ih=(i.height||z)*sc;A.drawImage(i,m+(z-iw)/2,m+(z-ih)/2,iw,ih);const p=A.getImageData(0,0,a.width,a.width).data;let x0=1e9,y0=1e9,x1=0,y1=0;for(let y=0;y<a.width;y+=2)for(let x=0;x<a.width;x+=2)if(p[(y*a.width+x)*4+3]>40){x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)}
  let n=0,m3=[0,0,0];for(let i=0;i<p.length;i+=404)if(p[i+3]>200){n++;for(const j of[0,1,2])m3[j]+=p[i+j]}
  const S=g(),Q=S.getContext('2d');Q.drawImage(a,0,0);Q.globalCompositeOperation='source-in';Q.fillStyle=INK;Q.fillRect(0,0,S.width,S.width);for(let k=0;k<20;k++)B.drawImage(S,14*Math.cos(k/20*TAU),14*Math.sin(k/20*TAU));B.drawImage(a,0,0);
  d.tone=`rgb(${m3.map(v=>Math.round(v/(n||1)))})`;d.pic=b;d.box=[Math.max(0,x0-15),Math.max(0,y0-15),x1-x0+30,y1-y0+30]}
function thing(d,x,y,s,o={}){if(d&&d.pic){const q=o.squash||0,[a,b,w,h]=d.box,k=400/Math.max(w,h);return G(x,y,s,o.r||0,()=>{const T=o.T||0,v=o.talk?.05*o.talk*Math.abs(wob(T,3.3)):0; // It has its own face, so it speaks and breathes with its whole body.
    c.scale((o.around?-1:1)*(1+q*.22+(o.gulp||0)*.12)*(1-v*.6),(1-q*.22)*(1+v)*(o.flat??1));c.imageSmoothingQuality='high';c.drawImage(d.pic,a,b,w,h,-w*k/2,-h*k,w*k,h*k);if(o.alive&&d.animal&&typeof ANIMALS!='undefined'){const f=d=>ANIMALS.over(c,d,{feels:o.feels,talk:o.talk,look:o.look,T,blink:(T+.9)%2.7<.12});d.face?d.face(f):f(d)}
    if(o.alive)for(const m of NOW.wears||[])ONTOP[m]&&G(0,-h*k+14,Math.min(1.3,w*k/300),.05*wob(T,1),()=>ONTOP[m](T))})}
  if(!d||!d.length)return;const b=bounds(d),k=400/Math.max(b.w,b.h),T=o.T||0,q=o.squash||0;
  G(x,y,s,o.r||0,()=>{c.scale(1+q*.22,(1-q*.22)*(o.flat??1));c.scale(k,k);c.translate(-b.x,-b.foot);d.forEach(shape);
    if(o.alive){const f=facing(d),m=FEEL[o.feels]||FEEL.calm,z=Math.min(f.w,f.h)/210;G(f.x,f.y-f.h*.04,z,0,()=>{brush.face(0,20,100,110);const L=o.look||[.3*wob(T,.3),0],wide=m.eyes=='wide',blink=(T+.9)%2.7<.12;
      for(const e of[-1,1]){if(blink)P(null,9,()=>{c.moveTo(e*40-24,0);c.quadraticCurveTo(e*40,14,e*40+24,0)});else{el(e*40,0,wide?36:30,wide?42:34,'#fff',8);el(e*40+L[0]*12,L[1]*12+2,wide?11:15,wide?11:15,INK,0);el(e*40+L[0]*12-4,L[1]*12-4,4,4,'#fff',0)}
        if(m.brow!=null)P(null,11,()=>{c.moveTo(e*16,-52+m.brow*16);c.lineTo(e*66,-52-m.brow*16)})}
      const talk=o.talk>.05?(14+16*Math.abs(wob(T,3.3)))*o.talk:0;
      if(o.gulp>.02){el(0,74,26+58*o.gulp,8+70*o.gulp,'#6b1226',9);el(0,74+44*o.gulp,(26+58*o.gulp)*.6,22*o.gulp,'#ff7d8f',0)}else if(talk)el(0,62,26,talk,'#6b1226',8);else if(m.mouth=='scream'||m.mouth=='o')el(0,62,22,26+3*wob(T,6),'#6b1226',8);
      else if(m.mouth=='smile'||m.mouth=='smirk')P(null,9,()=>c.arc(0,40,30,.25,2.9));else if(m.mouth=='grit'){rr(-34,48,68,28,10,'#fff',8);P(null,4,()=>{for(const i of[-14,0,14]){c.moveTo(i,50);c.lineTo(i,74)}})}
      else P(null,9,()=>{c.moveTo(-26,66);c.quadraticCurveTo(-8,50,8,62);c.quadraticCurveTo(18,70,28,60)});for(const w of NOW.wears||[])WEARS[w]?.(T);const top=(b.foot-b.h-f.y+f.h*.04)/z;for(const w of NOW.wears||[])ONTOP[w]&&G(0,top,Math.min(1.5,b.w/z/230),.05*wob(T,1),()=>ONTOP[w](T))})}})}
// What a thing puts on it keeps on: round the face, or on top of its head.
const WEARS={mustache(T){for(const e of[-1,1])G(0,34,1,e*.05*wob(T,1.6),()=>P('#4a2f28',8,()=>{c.moveTo(0,-8);c.quadraticCurveTo(e*30,-26,e*62,4);c.quadraticCurveTo(e*84,14,e*92,-14);c.quadraticCurveTo(e*92,42,e*48,34);c.quadraticCurveTo(e*16,30,0,12);c.closePath()}))},
  glasses(){for(const e of[-1,1])rr(e*42-38,-32,76,62,20,'#2b2840',8);rr(-10,-12,20,10,4,INK);for(const e of[-1,1])P('rgba(255,255,255,.55)',0,()=>{c.moveTo(e*42-22,10);c.lineTo(e*42-2,-22);c.lineTo(e*42+10,-22);c.lineTo(e*42-10,10)})},
  tie(){for(const e of[-1,1])poly([[0,112],[e*52,88],[e*52,136]],'#e8432e',8);el(0,112,14,16,'#b52a18',7)},
  scarf(T){rr(-110,92,220,40,20,'#e8432e',9);rr(40,110,40,100,12,'#e8432e',9)}};
const ONTOP={hat(){rr(-95,-22,190,28,14,'#2b2840',9);rr(-58,-130,116,116,12,'#2b2840',9);rr(-58,-52,116,26,4,'#e8432e',0)},crown(){poly([[-80,0],[-90,-100],[-42,-52],[0,-120],[42,-52],[90,-100],[80,0]],'#ffd83b',10);el(0,-30,12,12,'#e8432e',6)}};

// ---- props that an action brings along, painted: the light comes from the top left, and lines are thin ----
const FLOOR=1600;
// Something painted in a color: on draws what is on it, b = from where to where it gets darker, k = how round it looks
const paint_=(col,path,b,on,k=1)=>{const[x,y,X,Y]=b;c.save();c.beginPath();path();c.fillStyle=col;c.fill();c.clip();if(on)on();const g=c.createLinearGradient(x,y,mix(x,X,.75),Y);[[0,`rgba(255,244,214,${.34*k})`],[.35,'rgba(255,244,214,0)'],[.6,`rgba(24,12,38,${.08*k})`],[1,`rgba(24,12,38,${Math.min(1,.46*k)})`]].forEach(q=>g.addColorStop(...q));c.fillStyle=g;c.fillRect(x-80,y-80,X-x+160,Y-y+160);c.restore();c.beginPath();path();c.lineWidth=2.5;c.strokeStyle=TONE(col,-.55);c.lineJoin='round';c.stroke()};
const faint_=(a,f)=>{c.save();c.globalAlpha*=a;f();c.restore()},box_=(x,y,w,h,r)=>()=>c.roundRect(x,y,w,h,r),orb_=(x,y,a,b=a)=>()=>c.ellipse(x,y,Math.abs(a),Math.abs(b),0,0,TAU);
const wood_=(x,y,w,h,col,z=0,r=5,k=.8)=>paint_(col,box_(x,y,w,h,r),[x,y,x+w,y+h],()=>{const n=w>=h,A=n?w:h,B=n?h:w,q=Math.max(3,Math.round(B/11));for(let i=0;i<q;i++){const b=(i+.2+.6*rnd(i+z*7))*B/q,m=(rnd(i+z*3+9)-.5)*B/q*1.6,P_=(a,d)=>n?[x+a*A,y+d]:[x+d,y+a*A];faint_(.1+.22*rnd(i+z),()=>line(1.5+2.5*rnd(i+z+4),()=>{c.moveTo(...P_(0,b));c.bezierCurveTo(...P_(.3,b+m),...P_(.65,b-m),...P_(1,b+m*.4))},TONE(col,i%3?-.6:.45)))}
  if(A>260&&B>34){const a=.2+.6*rnd(z+31),K=n?[x+a*A,y+B*.52]:[x+B*.52,y+a*A];faint_(.4,()=>{for(const v of[1,.55])el(...K,(n?15:7)*v,(n?7:15)*v,v<1?TONE(col,-.6):null,0);line(2,()=>c.ellipse(...K,n?17:8,n?8:17,0,0,TAU),TONE(col,-.6))})}},k);
const tube_=(w,f,col,dark,lite)=>{line(w+4,f,dark);line(w,f,col);faint_(.6,()=>line(w*.28,f,lite))};
const rope_=(w,f)=>{line(w+4,f,'#4a3018');line(w,f,'#b98a4e');faint_(.75,()=>{c.setLineDash([5,8]);line(w*.8,f,'#8a5f30');c.lineDashOffset=5;line(w*.4,f,'#e6c48e');c.setLineDash([]);c.lineDashOffset=0})};
const ground=(x,y,w,a=1)=>G(x,y,[w/100,w*.15/100],0,()=>glow(0,0,125,'rgba(18,8,30,.62)',a)); // the soft shadow that puts somebody on the floor
const puff=(x,y,u,n=5)=>{if(u>0&&u<.7)for(let i=0;i<n;i++){const v=u/.7,g=(i-(n-1)/2)/n*2;for(let j=0;j<3;j++)glow(x+g*260*out(v)+j*22-20,y-80*v*(1-Math.abs(g))-j*14,54+60*v,'rgba(214,198,172,.5)',1-v)}};
const dust_=(x,y,r,a)=>{for(let j=0;j<3;j++)glow(x+(j-1)*r*.7,y-(j%2)*r*.4,r*1.3,'rgba(214,198,172,.55)',a)};
const knocks=(x,y,k,d=1)=>{if(k>.12)for(const q of[-.8,0,.8])G(x,y,1,q+(d<0?Math.PI:0),()=>faint_(k*.8,()=>P('#fff6d8',0,()=>{c.moveTo(56,0);c.lineTo(70,-5);c.lineTo(70+80*k,0);c.lineTo(70,5);c.closePath()})))};
const spark_=(x,y,r,a=1)=>{if(r>1){glow(x,y,r*1.7,'rgba(255,226,130,.75)',a);faint_(a,()=>P('#fffbe8',0,()=>{for(let i=0;i<8;i++){const q=i/8*TAU,z=i%2?r*.16:r;c.lineTo(x+Math.cos(q)*z,y+Math.sin(q)*z)}c.closePath()}))}};
const tear_=(x,y,r)=>{const g=c.createLinearGradient(x-r,y-r,x+r,y+r*1.4);g.addColorStop(0,'rgba(240,251,255,.95)');g.addColorStop(.5,'rgba(160,214,240,.75)');g.addColorStop(1,'rgba(80,150,200,.85)');c.beginPath();c.moveTo(x,y-r*1.7);c.bezierCurveTo(x+r*.4,y-r*.6,x+r,y-r*.2,x+r,y+r*.4);c.bezierCurveTo(x+r,y+r*1.4,x-r,y+r*1.4,x-r,y+r*.4);c.bezierCurveTo(x-r,y-r*.2,x-r*.4,y-r*.6,x,y-r*1.7);c.fillStyle=g;c.fill();c.lineWidth=1.5;c.strokeStyle='rgba(50,100,150,.5)';c.stroke();el(x-r*.35,y+r*.2,r*.2,r*.3,'#ffffff',0)};
const heart_=()=>{paint_('#d23a55',()=>{c.moveTo(0,34);c.bezierCurveTo(-70,-14,-34,-60,0,-24);c.bezierCurveTo(34,-60,70,-14,0,34);c.closePath()},[-40,-46,40,36]);faint_(.6,()=>el(-19,-26,9,6,'#ffffff',0,-.6))};
const thought_=(x,y,s)=>{faint_(.93,()=>{for(const[a,b,r]of[[-90,10,60],[-30,-30,80],[50,-20,70],[110,14,50],[10,24,90]])el(x+a*s,y+(b+9)*s,(r+3)*s,(r*.85+3)*s,'#a9b6cc',0);for(const[a,b,r]of[[-90,10,60],[-30,-30,80],[50,-20,70],[110,14,50],[10,20,86]])el(x+a*s,y+b*s,r*s,r*s*.85,'#f7f9fd',0)});glow(x-40*s,y-40*s,120*s,'rgba(255,255,255,.9)')};
const clod_=(x,y,a,b)=>paint_('#6d4a33',orb_(x,y,a,b),[x-a,y-b,x+a,y+b]);
const earth_=(path,b,z=0)=>paint_('#694631',path,b,()=>{for(let i=0;i<60;i++)el(mix(b[0],b[2],rnd(i+z)),mix(b[1],b[3],rnd(i+z+70)),2+6*rnd(i+5),2+4*rnd(i+6),i%3?'rgba(30,16,10,.4)':'rgba(190,150,110,.45)',0)});
const inside=(f,g)=>{c.save();c.beginPath();f();c.clip();g();c.restore()};
// A wooden box of upright boards that somebody hides behind: its top at y
function crate_(x,y,w,h,z=0){ground(x,y+h,w*.62);const n=Math.round(w/125);for(let i=0;i<n;i++)wood_(x-w/2+i*w/n,y+10,w/n,h-10,['#8d6240','#99704a','#84593a'][i%3],z+i);for(const q of[.16,.8]){wood_(x-w/2-4,y+h*q,w+8,44,'#a2764c',z+9);for(const e of[-1,1])el(x+e*(w/2-24),y+h*q+22,5,5,'#4b4650',0)}wood_(x-w/2-18,y-20,w+36,46,'#b08455',z+5);c.fillStyle=grad(0,y+26,0,y+64,'rgba(20,8,20,.4)','rgba(20,8,20,0)');c.fillRect(x-w/2,y+26,w,38)}
// A basket from L to R with its rim at B
function basket_(L,R,B,h){ground((L+R)/2,B+h,(R-L)*.55);const f=()=>{c.moveTo(L,B);c.lineTo(R,B);c.lineTo(R-46,B+h);c.quadraticCurveTo((L+R)/2,B+h+22,L+46,B+h);c.closePath()};paint_('#6d4526',f,[L,B,R,B+h],()=>{for(let j=0;j<Math.ceil(h/36);j++)for(let i=-1;i<11;i++){const x=L+i*56+(j%2)*28,y=B+30+j*36+6*Math.sin((x-L)/(R-L)*3.14);paint_(j%2?'#b1804a':'#a27140',box_(x,y,60,33,15),[x,y,x+30,y+40])}},.9);for(const m of[0,1])for(let i=0;i<Math.floor((R-L+40)/30);i++)G(L-14+i*30,B-14+m*17,1,m?-.5:.5,()=>paint_(m?'#a87643':'#c0905a',box_(-6,-11,42,21,10),[0,-12,20,14]))}
// A door: its middle at x, standing on y; open 0..1; peek draws who looks through its round window; hinge 1 = on the right
function doorway(x,y,h,o={}){const w=400,k=o.open||0,col=o.col||'#4b7d92';wood_(x-w/2-38,y-h-38,w+76,40,'#d9c8a8',3);for(const e of[-1,1])wood_(x+e*(w/2+19)-19,y-h-4,38,h+4,'#d9c8a8',4+e);
  inside(()=>c.rect(x-w/2,y-h,w,h),()=>{c.fillStyle=grad(0,y-h,0,y,'#fff6d4','#f2b663');c.fillRect(x-w/2,y-h,w,h);if(o.inside)o.inside();c.fillStyle=grad(x-w/2,0,x-w/2+60,0,'rgba(40,15,20,.45)','rgba(40,15,20,0)');c.fillRect(x-w/2,y-h,60,h)});
  c.save();c.translate(x+w/2,0);c.transform(1-.82*k,.16*k,0,1,0,0);c.translate(-w,0);wood_(0,y-h,w,h,col,11,4);for(const q of[.44,.17]){const Y=y-h*q,H_=h*(q>.2?.22:.12);faint_(.5,()=>rr(46,Y-4,w-92,H_+8,6,TONE(col,-.6),0));wood_(52,Y+2,w-104,H_-4,col,q*50);faint_(.35,()=>line(3,()=>{c.moveTo(54,Y+H_);c.lineTo(w-54,Y+H_)},'#ffffff'))}
  inside(orb_(w/2,y-h+190,104),()=>{c.fillStyle=k?'#ffe9b0':grad(0,y-h+90,0,y-h+290,'#1d2a4a','#3a4a70');c.fillRect(0,y-h,w,400);c.translate(w/2,y-h+190);if(o.peek)o.peek();c.fillStyle=grad(-90,-90,60,60,'rgba(255,255,255,.4)','rgba(255,255,255,0)','rgba(255,255,255,.08)');c.fillRect(-110,-110,220,220)});tube_(16,orb_(w/2,y-h+190,106),'#b9935a','#4f3a1e','#f6e0b0');
  if(o.lock)o.lock(w);else knob_(44,y-h*.4-160);c.restore()}
const knob_=(x,y,r=21)=>{glow(x+5,y+9,r*1.6,'rgba(15,8,20,.6)');paint_('#c79a45',orb_(x,y,r),[x-r,y-r,x+r,y+r],0,1.3);el(x-r*.35,y-r*.4,r*.24,r*.17,'#fffbe8',0)};
const padlock=(x,y,k)=>G(x,y,1,0,()=>{const f=()=>{c.moveTo(-38,-20-34*(1-k));c.arc(0,-66-34*(1-k),38,Math.PI,TAU);c.lineTo(38,-20)};glow(8,40,130,'rgba(15,8,20,.5)');tube_(23,f,'#9aa3b0','#3d434e','#ffffff');paint_('#c9983c',box_(-72,-34,144,116,18),[-72,-34,72,82],()=>faint_(.3,()=>line(2,()=>{for(let i=0;i<11;i++){c.moveTo(-72,-28+i*11);c.lineTo(72,-28+i*11)}},'#fff3c8')),1.2);el(0,14,14,14,'#2a1c10',0);P('#2a1c10',0,()=>{c.moveTo(-6,16);c.lineTo(6,16);c.lineTo(11,50);c.lineTo(-11,50)})});
const chain=(x1,y1,x2,y2,k)=>{const n=13,r=Math.atan2(y2-y1,x2-x1);for(let i=0;i<=n*k;i++)G(mix(x1,x2,i/n),mix(y1,y2,i/n)+18*Math.sin(i/n*3.14),1,r,()=>tube_(7,orb_(0,0,22,i%2?3:11),'#8d95a3','#363b45','#ffffff'))};
// An armchair; seat = how high one sits in it. f draws who sits there.
function armchair(x,y,s,seat,f){const h=seat-450,V='#96405a',cush=(X,Y,w,H_,r,col,k)=>paint_(col,box_(X,Y,w,H_,r),[X,Y,X+w,Y+H_],()=>{glow(X+w*.35,Y+H_*.2,Math.max(w,H_)*.6,'rgba(255,214,220,.3)');faint_(.3,()=>line(2,()=>c.roundRect(X+9,Y+9,w-18,H_-18,Math.max(4,r-9)),TONE(col,.6)))},k);
  G(x,y,s,0,()=>{ground(0,4,330);for(const e of[-1,1])wood_(e*160-18,-42,36,44,'#5a3a26',e);cush(-190,-800-h,380,560,96,V);cush(-152,-764-h,304,420,74,'#a94c67',.7);for(const[a,b]of[[-70,-640],[70,-640],[0,-560],[-70,-480],[70,-480]]){faint_(.4,()=>line(3,()=>{for(const e of[-1,1]){c.moveTo(a,b-h);c.quadraticCurveTo(a+e*18,b-h-20,a+e*40,b-h-34)}},'#4a1526'));glow(a,b-h+4,26,'rgba(40,5,20,.7)');paint_('#8a3850',orb_(a,b-h,8),[a-8,b-h-8,a+8,b-h+8])}cush(-200,-420-h,400,390+h,30,'#86364e');cush(-178,-452-h,356,112,44,'#b25a74',.8)});f&&f();
  G(x,y,s,0,()=>{for(const e of[-1,1]){cush(e*212-48,-560-h,96,530+h,46,V);faint_(.5,()=>line(3,orb_(e*212,-512-h,32),'#5a1d33'))}})}
const giftbox=(x,y,s,r=0)=>G(x,y,s,r,()=>{const R='#d8b04a',ribbon=(X,Y,w,h)=>paint_(R,()=>c.rect(X,Y,w,h),[X,Y,X+w,Y+h]);paint_('#b8456e',box_(-90,-140,180,140,5),[-90,-140,90,0],()=>{for(let i=0;i<24;i++)el(-84+(i%6)*34+(i/6|0)%2*17,-118+(i/6|0)*34,4,4,'rgba(255,226,236,.55)',0)});ribbon(-17,-140,34,140);c.fillStyle=grad(0,-122,0,-94,'rgba(30,5,20,.45)','rgba(30,5,20,0)');c.fillRect(-90,-122,180,28);paint_('#c95680',box_(-102,-174,204,52,6),[-102,-174,102,-122]);ribbon(-17,-174,34,52);
  for(const e of[-1,1])paint_(R,()=>{c.moveTo(0,-176);c.bezierCurveTo(e*20,-260,e*110,-250,e*84,-196);c.quadraticCurveTo(e*50,-172,0,-176);c.closePath()},[-90,-250,90,-170],()=>el(e*50,-206,22,12,'rgba(90,55,10,.5)',0,-e*.5));paint_(R,orb_(0,-180,15,13),[-15,-193,15,-167])});
// Arms for a thing that has to act: from its sides to where its hands are, [x, y, bend, hand], in the color of its body, with white gloves.
const size=d=>{const b=d.pic?{w:d.box[2],h:d.box[3]}:bounds(d),k=400/Math.max(b.w,b.h);return[b.w*k,b.h*k]};
const stand=(x,y,w)=>G(x,y,1,0,()=>{DARK=NOW.night?1:0;(STAND[ON[NOW.place]||'table'])(w);DARK=0});
function rubber(d,x,y,S,hands){if(d.pic)return;const[w,h]=size(d),big_=[...d].sort((p,q)=>q.w*q.h-p.w*p.h)[0],z=cl(S,.6,1.5);hands.forEach((q,i)=>{if(!q)return;const e=q[4]||(i?1:-1),X=x+e*w*S*.36,Y=y-h*S*.42,[ax,ay,n,k]=q,mx=(X+ax)/2+(ay-Y)*n,my=(Y+ay)/2-(ax-X)*n,r=Math.atan2(ay-my,ax-mx);
  limb(X,Y,ax,ay,n,30*z,TONE(big_.color,-.1));G(ax,ay,1.12*z,0,()=>hand(0,0,r,k||'rest',-e,'#ffffff'))})}

// ---- feelings: how somebody stands, and never quite still. T = the time, u = since it happened ----
// A = the hands. The others are those of guy(); what is missing is 0.
const hum=(T,f,p=0)=>wob(T,f,p)*.7+wob(T,f*1.7,p*2+1)*.3;
const STANCE={
  happy:T=>({A:[[-192,-392+16*wob(T,1.1),.3,'open'],[192,-392+16*wob(T,1.1,.6),-.3,'open']],hy:-6-7*Math.abs(wob(T,1.1)),tilt:.07*wob(T,.55),chest:.5,lean:.025*wob(T,.55),twist:.15*wob(T,.55)}),
  scared:T=>({A:[[-190+5*wob(T,9),-532+6*wob(T,8),.6,'open'],[190+5*wob(T,9,1),-532+6*wob(T,8,2),-.6,'open']],hy:14,lean:-.07,shrug:1,chest:-.6,sink:16,twist:-.25,dx:4*wob(T,11),breathe:2.5,feet:[[-40,-16,.12],[40,-16,-.12]]}),
  angry:T=>({A:[[-176+3*wob(T,12),-318,.5,'fist'],[176+3*wob(T,12,1),-318,-.5,'fist']],hy:10,lean:.07,shrug:.6,chest:.6,tilt:.03*wob(T,6),breathe:2.6,feet:[[-86,-16,0],[86,-16,0]]}),
  sad:T=>({A:[[-104,-222,.05],[96+6*wob(T,.4),-226,-.05]],hy:30+5*wob(T,.8),hx:6,tilt:.12+.02*wob(T,.4),chest:-1,shrug:.12+.3*Math.max(0,wob(T,1.6))**4,sink:8}),
  surprised:T=>({A:[[-206,-476+8*wob(T,1.3),.35,'open'],[206,-476+8*wob(T,1.3,1),-.35,'open']],hy:-12,lean:-.07,shrug:.6,chest:.4,twist:-.15,breathe:2}),
  tired:T=>{const n=(T*.42)%1,d=n<.82?io(n/.82):1-back((n-.82)/.18);return{A:[[-92+8*wob(T,.3),-212,.02],[110+8*wob(T,.3),-212,-.02]],hy:26+26*d,hx:10*d,tilt:.1+.12*d,lean:.03+.045*wob(T,.27),chest:-1,sink:14,breathe:2}}, // The head sinks, and starts up again.
  disgusted:T=>({A:[[-128,-290,.6,'fist'],[216+6*wob(T,2),-500+6*wob(T,1.4),-.3,'flat']],hy:0,hx:-16,lean:-.11,tilt:-.13+.02*wob(T,3),shrug:.7,twist:-.7,chest:-.3}),
  proud:T=>({A:[[-134,-292,.85,'fist'],[134,-292,-.85,'fist']],hy:-16,lean:-.04+.02*wob(T,.5),tilt:-.09,chest:1,twist:.25,breathe:1.8}),
  embarrassed:T=>({A:[[-20,-318,.5,'rest'],[142+7*wob(T,2.2),-588+8*wob(T,2.2,1),-.6,'rest']],hy:16,hx:-6,lean:-.02+.02*wob(T,.6),tilt:-.13,shrug:.7,chest:-.6,twist:.45*wob(T,.5)}),
  calm:T=>({A:[[-142,-250+4*wob(T,.6),.2],[142,-250+4*wob(T,.6,.4),-.2]],tilt:.03*wob(T,.45),lean:.012*hum(T,.3),twist:.12*hum(T,.2)})};
const NUMS=['lean','hy','hx','tilt','shrug','chest','twist','sink','dx'],stance=(a,b,k,T)=>{const p=(STANCE[a]||STANCE.calm)(T),q=(STANCE[b]||STANCE.calm)(T),r={breathe:mix(p.breathe||1,q.breathe||1,cl(k)),feet:null};for(const n of NUMS)r[n]=mix(p[n]||0,q[n]||0,k);
  r.feet=(k>.5?q:p).feet||null;r.A=p.A.map((m,i)=>arm_(m,q.A[i],k));return r};
const arm_=(m,n,k)=>[mix(m[0],n[0],k),mix(m[1],n[1],k),mix(m[2],n[2],cl(k)),k>.45?n[3]:m[3]];
const turned=p=>({...p,A:[1,0].map(i=>[-p.A[i][0],p.A[i][1],-(p.A[i][2]||0),p.A[i][3]]),lean:-(p.lean||0),hx:-(p.hx||0),tilt:-(p.tilt||0),twist:-(p.twist||0),feet:p.feet&&[1,0].map(i=>[-p.feet[i][0],p.feet[i][1],-p.feet[i][2]])});
// How fast a feeling comes, how hard it hits the body, and how high it makes one jump.
const COMES={happy:[.32,.8,50],scared:[.17,1.1,30],angry:[.22,.9,0],sad:[.9,.12,0],surprised:[.15,1.3,64],tired:[1,.1,0],disgusted:[.28,.7,0],proud:[.5,.5,0],embarrassed:[.4,.5,0],calm:[.5,.2,0]};
// From one feeling to the next: a moment before, the jolt, and then what stays. {face, body, squash, hop}
function mood(was,to,T,u,skin){if(!FEEL[was])was='calm';if(!FEEL[to])to='calm';const[d,hard,hop]=COMES[to],new_=was!=to,k=u<0?0:d<.45?back(u/d):io(u/d),kk=cl(k),a=FEEL[was],b=FEEL[to],ant=u<0?io((u+.26)/.26):0,z=(new_?1:.4)*hard,ring=u<0?0:Math.exp(-u*7)*Math.cos(u*19);
  const f={brow:null,feel:to,was,turn:kk};for(const n of['browY','cheek','tear','cry','frown','red','sweat','tongue','sick','lid'])f[n]=mix(a[n]||0,b[n]||0,kk);f.pupil=mix(a.pupil||1,b.pupil||1,k);for(const n of['browL','browR'])f[n]=mix(a[n]??a.brow,b[n]??b.brow,cl(k,0,1.25));
  const n=(d<.45?u>=0:k>.35)?b:a;f.eyes=n.eyes;f.mouth=n.mouth;if(n.look)f.look=[...n.look];if(f.eyes!='half')f.lid=0;if(f.sick>.02)f.skin=dye(skin||SKIN,'#b4d67c',f.sick);f.browY+=-.7*ant*z+.8*Math.max(0,ring)*z;
  if(new_&&hard>.4&&u>-.1&&u<.01)f.eyes=to=='surprised'||to=='scared'||to=='angry'?'sq':'shut';else if(new_&&d>=.45&&Math.abs(u-.39*d)<.07)f.eyes='shut'; // A slow feeling comes behind a blink.
  if(new_){f.mouth_was=a.mouth;f.mouth_to=f.mouth;f.mouth_k=io((u-(d<.45?0:.39*d))/.16)}
  // What stays is alive.
  if(n==b){if(to=='happy'&&u<.55&&(new_||u>=0))f.eyes='joy',f.mouth='laugh';if(to=='tired'){const y=(u+3.1)%4.4;f.lid=.36+.2*(.5+.5*wob(T,.42));if(y>3.6)f.mouth='o',f.eyes='shut',f.browY=.7}if(to=='surprised'&&u>1.1)f.pupil+=.15*io((u-1.1)*3);if(to=='scared')f.pupil*=1+.12*wob(T,7);if(to=='angry')f.red+=.15*wob(T,1.3),f.browL+=.12*wob(T,3);
    if(to=='embarrassed')f.look=(T*.55)%1<.72?[-.8,.5]:[.1,-.1];if(to=='disgusted')f.tongue*=.6+.4*Math.abs(wob(T,.8))}
  return{face:f,body:stance(was,to,k,T),squash:(.6*ant-.62*ring)*z,hop:new_&&u>0&&u<.3?hop*Math.sin(u/.3*Math.PI):0}}
// ---- speech ----
const loud=(s,T,t,long)=>{const q=TL&&TL[s.number]?TL[s.number].words||[]:[];return q.length?Math.max(0,...q.map(v=>Math.min(1,(T-v[1]+.07)/.07,(v[2]+.07-T)/.07))):cl((long-.2-t)/.1)}; // Only while a word is said.
// How hard a word is hit right now: long words and the last ones most. The head and the hands go down with it.
const stress=(s,T)=>{const q=TL&&TL[s.number]?TL[s.number].words||[]:[];let m=0;for(const[w,a]of q){const v=(T-a+.05)/.4;if(v>0&&v<1)m=Math.max(m,Math.min(1,w.length/8+(/[.!?]$/.test(w)?.35:0))*Math.sin(v**.6*Math.PI))}return m};
const SAYS=[[[-142,-250,.2],[198,-404,-.3,'open']],[[-196,-410,.3,'open'],[196,-410,-.3,'open']],[[-134,-292,.85,'fist'],[186,-560,-.5,'point']],[[-150,-262,.2],[34,-388,-.6,'flat']],[[-200,-430,.3,'open'],[142,-250,-.2]],[[-120,-350,.5,'open'],[120,-350,-.5,'open']]];
const talks=(A,T,k)=>{const v=T/.95,n=Math.floor(v),g=i=>SAYS[Math.floor(rnd(i+2)*5.99)],f=io((v-n)*2.4),beat=13*wob(T,2.1);return A.map((m,i)=>{const h=arm_(g(n)[i],g(n+1)[i],f);return arm_(m,[h[0],h[1]+beat,h[2],h[3]],k)})};
// Eyes that dart about, now here, now there.
const dart=(T,f,m)=>{const n=Math.floor(T*f),k=io((T*f-n)*6),g=i=>[(rnd(i+11)-.5)*2*m,(rnd(i+47)-.5)*m];const a=g(n),b=g(n+1);return[mix(a[0],b[0],k),mix(a[1],b[1],k)]};
// ---- where things can be touched: how far a thing goes to the left (-1) and right (1) at v = 0 (top) to 1 (foot) ----
function shadow(f,X,Y,w,h){const q=document.createElement('canvas');q.width=w;q.height=h;const was=c;c=q.getContext('2d',{willReadFrequently:true});c.scale(.25,.25);c.translate(X,Y);f();c=was;return q.getContext('2d').getImageData(0,0,w,h).data}
function feel_out(d){const[w,h]=size(d),A=shadow(()=>thing(d,0,0,1),216,416,108,108),r=[];for(let y=0;y<108;y++){let a=-1,b=-1;for(let x=0;x<108;x++)if(A[(y*108+x)*4+3]>90){if(a<0)a=x;b=x}r.push(a<0?null:[a*4-216,b*4-212])}
  d.rim=[];for(let i=0;i<=24;i++){const y=cl(Math.round((416-h*(1-i/24))/4),0,107);let g=null;for(let k=0;k<30&&!g;k++)g=r[y+k]||r[y-k];d.rim.push(g||[-w/2,w/2])}}
const rim=(d,e,v)=>{const q=d.rim?d.rim[Math.round(cl(v)*24)]:[-size(d)[0]/2,size(d)[0]/2];return e<0?q[0]:e>0?q[1]:(q[0]+q[1])/2};
const TOPS=new Map(),topOf=q=>{const K=FORM.kin(q);if(!TOPS.has(K)){const A=shadow(()=>guy(0,0,1,{t:0,arms:[[-100,-220,0],[100,-220,0]]},q),60,1200,30,100);let y=0;while(y<99&&![4,10,15,20,26].some(x=>A[(y*30+x)*4+3]>90))y++;TOPS.set(K,y*4-1200)}return TOPS.get(K)}; // the top of the hat or the hair
// These cannot be told from a face alone, so the camera shows all of it.
const WHOLE=new Set(['pushes','pulls','locks the door','knocks','gives','climbs','digs','sits down','hugs','is stuck','falls','throws','hides','dances with','pulls away','sneaks','whispers','waves']);
const TOGETHER=new Set(['climbs on','opens the door','knocks at the door','grabs','hides behind','follows','sits in your chair','waves','chases','hits']);
// Here the person needs the whole stage, so the thing only looks on.
const OWN=new Set(['pushes','pulls','locks the door','knocks','gives','climbs','sleeps','is stuck','hides']);

// Where the second person watches from, when the first one needs the stage: the whole deed is drawn smaller (F, on the same floor), begins at ox, and leaves room for the other one at X. away: the deed turns its back to them.
const AWAY={climbs:[1,190,215],'locks the door':[.77,276,165],knocks:[.77,276,165],pushes:[.75,250,150],pulls:[.73,312,150]},BESIDE={sleeps:[.72,14,925],'climbs on':[.84,-60,915],'hides behind':[.72,0,915],digs:[.74,-120,890],chases:[.7,0,0],follows:[.74,-20,0]};
const watching=(does,td,d,more)=>{if(AWAY[does]){let[F,ox,X]=AWAY[does];if(does=='climbs'&&d)[F,ox,X]=[.76,296,175];if(does=='pulls'&&!d)[F,ox]=[.82,265];return{F,ox,X,away:1}}
  const[F,ox,X]=d&&TOGETHER.has(td)&&BESIDE[td]||(d||more)&&BESIDE[does]||(does=='digs'?BESIDE.digs:[.72,0,915]);return{F,ox,X,flee:d&&(td=='chases'||td=='follows')?td:''}};
const STARTLED={runs:'surprised',climbs:'surprised',chases:'scared',hits:'surprised',grabs:'surprised'}; // how the other one takes it, if nobody says so

// What two people do with each other, and what the other one does then. listens: only the stage says so.
const JOINT={'dances with':'dances with',argues:'argues','pulls away':'pulls away',whispers:'listens',listens:'whispers'},TUG=T=>26*wob(T,.7)+9*wob(T,2.3);

// ---- one shot ----
const SIZE={small:.62,big:1.1,giant:2.1};
// These look to the right in their pictures (stage/real). Beside a person, who stands on the left, they are turned around.
const RIGHTWARD=/\b(badger|bear|beaver|bird|boar|camel|capybara|cat|chick|chicken|cow|crow|deer|dinosaur|dog|dove|duck|eagle|elephant|flamingo|fox|giraffe|goat|goose|griffin|hamster|hedgehog|horse|leopard|lion|monkey|mouse|ostrich|otter|owl|ox|panda|parrot|penguin|pig|pigeon|rabbit|raccoon|rat|rooster|seagull|sheep|skunk|sloth|squirrel|swan|tiger|turkey|wolf|worm|zebra|donkey|kitten|puppy)s?$/i;
// Whoever comes into a room or leaves it is heard: the door, and the steps. The walk keeps to the times of these sounds (see sound.py): in after 0.1 seconds, behind a door after 0.75, and out 1.3 seconds before the end, behind a door 2.2.
const INDOORS=new Set(['bedroom','kitchen','bathroom','living room','laundry room','school','office','shop','restaurant','hospital','hallway','castle','attic','library','house','hut','tower','tower room']);
// For these somebody needs the whole of the first place in the picture; the arms of these are full.
const FIRST=new Set(['sleeps','climbs','locks the door','knocks','pushes','pulls','digs','hides','is stuck','falls','throws']),HOLDS=new Set(['holds','eats','throws','hugs','gives']);
// The two change places: whoever was second is played as the first one, on the other side.
const swapped=s=>({...s,who:s.with,does:s.with_does||'stands',feels:s.with_feels||'calm',was:s.with_was,with:s.who,with_does:s.does,with_feels:s.feels,with_was:s.was,flip:!s.flip,comes:[s.comes[1],s.comes[0]],goes:[s.goes[1],s.goes[0]]});
function play(s,book){let second_=null;book=FORM.book(s,book);if(!s.end){const two=s.with&&s.with!='nobody'&&s.with!=s.who&&s.who&&s.who!='nobody',who_=v=>[v=='who'||v=='both',v=='with'||v=='both'];s={...s,comes:who_(s.enters),goes:who_(s.leaves)};
  if(s.camera=='close on with')s=two?{...swapped(s),camera:'close on face'}:{...s,camera:'close on face'};else if(two&&FIRST.has(s.with_does)&&!FIRST.has(s.does)&&(!HOLDS.has(s.does)||s.with_does=='falls'))s=swapped(s);
  if(two){const sure={argues:'angry','pulls away':'angry','dances with':'happy'};if(JOINT[s.with_does]&&(s.does||'stands')=='stands'&&(!s.thing||s.with_does!='hugs'))s=swapped(s);
    if(JOINT[s.does]){for(const f of['feels','with_feels'])if((s[f]||'calm')=='calm')s[f]=sure[s.does]||s[f];if(s.flip&&s.thing&&s.does!='pulls away'){const n=JOINT[s.does];s={...swapped(s),does:n}}} // Beside a thing whoever is on the left is played first.
    if(s.with_does=='hugs'&&s.does=='stands'&&!s.thing)s.does='hugs';s.mate=s.with;const lent=s.thing&&HOLDS.has(s.with_does)&&!HOLDS.has(s.does);
    second_=play({...s,co:1,who:s.with,does:s.with_does=='runs'&&s.does!='runs'?'walks':s.with_does||'stands',feels:s.with_feels||s.thing&&STARTLED[s.thing_does]||STARTLED[s.does]||'calm',was:s.with_was||'calm',mate:s.who,with:'',with_does:'',enters:s.comes[1]?'who':'',leaves:s.goes[1]?'who':'',thing:lent?s.thing:'',thing_does:'sits',also:'',crowd:null,sings:'',camera:'still',size:s.size=='giant'?'big':s.size,shout:'',flip:0},book);if(lent)s.thing=''}
  else{s.with='';if(s.does=='pulls away')s.does='pulls'}if(s.co)s.comes=[s.enters=='who',0],s.goes=[s.leaves=='who',0]}
return(t,T,p,w,co)=>{const long=p>0?t/p:3;if(!co){FORM.before(s,t,long,()=>earlier(s.number-1));FORM.use(s.look,T)}NOW=s;if(s.end){goodbye(s,t,T,p,book);FORM.use();if(s.look)brush.over(s.look,T,s.number+' '+t.toFixed(3));FORM.over(s,t,T,long);return}
  const door=INDOORS.has(s.place)&&long>2.2,in0=door&&s.comes[0]?.75:.1,in1=in0+cl(long*.45,.65,1.35),out0=Math.max(.1,long-(door?2.2:1.3)),out1=long-(door?.9:.05),e=co?co.e:Math.max(s.comes[0]?Math.min(in1,long*.7):0,s.number==0?.12:Math.max(.12,Math.min(s.when?w(s.when,long*.35):long*.35,long*.75))); // when it happens
  const k=hit(t,e,.5),on=t>=e,u=t-e,d=s.thing&&book[s.thing]||null,who=s.who!='nobody'&&s.who,seat=s.place=='car',does=co&&co.joint?co.joint:co&&(s.does=='sleeps'||s.does=='pulls away'||co.small&&!co.both&&['sits down','hides','is stuck','sleeps','falls','runs','walks'].includes(s.does)||co.far&&(FIRST.has(s.does)||['sits down','runs','walks','hugs','sneaks'].includes(s.does)))||seat&&['dances with','pulls away','sneaks'].includes(s.does)||seat&&s.mate&&(AWAY[s.does]||['runs','digs'].includes(s.does))?'stands':s.does||'stands',td=!d||who&&TOGETHER.has(s.thing_does)&&(OWN.has(does)||second_&&JOINT[does]||seat&&s.mate)?'sits':s.thing_does||'sits',Q=look_(s.who),H=TALL(Q),M=mood(s.was,s.feels,T,u,Q.skin),face=M.face;
  const wide=who&&(WHOLE.has(does)||second_&&does=='runs')||TOGETHER.has(td)||!!s.crowd&&s.crowd.who.length>0,cam_=wide&&/^close/.test(s.camera)?'zoom in':s.camera||'push in';
  const floats=FLOATS[s.place],giant=s.size=='giant'&&!TOGETHER.has(td)&&!(who&&['pushes','pulls','locks the door','knocks','gives','climbs','sleeps','pulls away'].includes(does)),near=cam_=='close on face'&&who&&1,close=cam_=='close on thing'&&d;
  const held=d&&who&&!giant&&!near&&!close&&(['holds','eats','throws','hugs'].includes(does)||does=='gives'&&(s.mate||!s.alive&&!book[s.also]));
  const more=!near&&!close&&!(s.mate&&(s.with_does!=null||does=='hugs'&&!d||JOINT[does]))&&s.also&&book[s.also],[dw,dh]=d?size(d):[400,400],ready=u<0?cl((u+.28)/.28):0,g=back(at(t,e,.4)); // ready: the moment before, when a body gathers itself
  // A second person, where there is room for one. Where there is none beside the first, room is made (watch).
  const both_=co?co.both:does==s.with_does&&['walks','runs','sneaks'].includes(does),beside=second_&&who&&!near&&!close,indoors=td=='knocks at the door'&&!held;
  const watch=beside&&!seat&&!giant&&!indoors&&(more||TOGETHER.has(td)||AWAY[does]||!both_&&does=='digs'&&!d||d&&(held?td=='swallows':!both_&&!['stands','walks','points','cries','laughs','shakes','thinks','calls','cheers','looks closely','jumps','panics','falls','waves','sneaks'].includes(does)&&!JOINT[does]))?watching(does,held?'':td,d,more):null;
  const duo=beside&&!indoors?{x:790,y:FLOOR,s:1.12,turn:1}:null,both=both_&&!watch,close_=duo&&!watch,joint=co?co.joint:close_&&JOINT[does],tug=joint=='pulls away',L_=watch?-watch.ox/watch.F:0,R_=watch?(1080-watch.ox)/watch.F:1080,COUNT=COUNTER[s.place]?watch?FLOOR-(FLOOR-COUNTER[s.place])/watch.F:COUNTER[s.place]:0; // L_, R_: the edges of the picture
  if(watch)Object.assign(duo,{x:(watch.X-watch.ox)/watch.F,s:(watch.F<.8?.86:.92)/watch.F,y:FLOOR-24/watch.F,far:1,left:watch.away,turn:!watch.away,flee:watch.flee});
  const flip_=watch&&(watch.away?!s.flip:s.flip),turned=s.turned!=(flip_||false);
  // where they are
  let px=d&&!giant&&!held?(seat?290:310):540,py=seat&&!held?1740:FLOOR,ps=d&&!giant&&!held?1.12:1.25,S=(SIZE[s.size]||.8)*(who&&!giant?1:1.35),x=who?800:540,y=(COUNT||1110),r=0,a=1,q=0,flat_=1;
  if(co){px=540;ps=co.s}
  if(giant){x=540;y=1180;S=who?1.9:2;if(who){py=1700;ps=.95;px=300}else S=1.9}
  if(TOGETHER.has(td)||s.size=='giant'&&!giant)S=cl(S,.85,1.1);
  if(!who&&d&&!giant){if(seat)x=800;else y=COUNT||1120}
  if(close){x=540;y=1120;S=1.95}
  if(more&&!held&&!giant&&!seat&&td!='swallows'){if(who){px=230;ps=1.02;x=turned?560:850;S=Math.min(S,turned?.7:.82)}else{x=turned?290:770;S=Math.min(S,1.1)}} // Three beside each other, and room for all.
  let stands=d&&!held&&!floats&&!COUNTER[s.place]&&!giant,prop=null,behind=null,hands=null,onto=null,before=false;
  const by=y; let gulp=0,many=0,burn=0,puddle=0,boom=-1,stink=0,splash=-1,talk=s.speaker=='thing'&&loud(s,T,t,long);
  if(floats)y+=26*wob(T,.35);if(s.alive)q+=.05*wob(T,.7);
  if(d&&s.speaker=='thing'){const b=talk>0?stress(s,T):0;q-=.2*b;r+=.05*wob(T,.8)*talk;y-=10*b}else if(d&&s.alive&&who&&s.speaker==s.who)r-=.05*io(t*3),q+=.1*Math.max(0,wob(T,.8))**6; // It speaks with all of its body, and turns to whoever speaks to it.
  const low=(z=1.5)=>{y=floats?1240:FLOOR;S=Math.min(S*z,640/dh,600/dw);stands=false}; // Down on the floor a thing is bigger, so that it stays above the words.
  if(td=='falls'){const f=cl((u+.42)/.42);y=mix(-250,by,f*f);r=(1-f)*1.2;q=u<0?-.6*f:1.5*hit(t,e,.35)}
  if(td=='flies in'){const f=out(at(t,e-.3,.6));x=mix(1700,x,f);y=mix(y-500,y,f)+(f<1?0:16*wob(T,1));r=.5*(1-f);stands=false}
  if(td=='grows'){S*=mix(.35,1.35,g);q=.5*k+.7*ready}
  if(d&&d.pic&&who&&!giant&&!held&&!close)S=Math.min(S,470/dw); // Artwork must not run off the edge.
  if(td=='shrinks')S*=mix(1.2,.32,io(at(t,e,.5)));
  if(td=='swallows'){gulp=cl((u+.45)/.35)*(1-cl((u-.35)/.2));const full=on?back(cl((u-.45)/.35)):0;S*=1+.3*full;q=.8*full*Math.abs(wob(T,1.6))*.4}
  if(td=='shakes'){x+=(on?16:4)*wob(T,14);r=.08*wob(T,11)}
  if(td=='spins'){r=on?u*7:-.5*ready+.05*wob(T,1);const m=dh*S/2;x-=m*Math.sin(r);y-=m*(1-Math.cos(r))+(on?40:0)}
  if(td=='floats away'){y-=on?u*u*160+u*120:0;x+=30*wob(T,.5);r=.12*wob(T,.5);stands=false}
  if(td=='chases'){low(1.6);if(who){px=mix(620,900,p);x=px-450}else x=mix(150,1050,p);const h=Math.abs(wob(T,1.8));y-=70*h;q=.4*(1-h)-.2;r=.1}
  if(td=='follows'){low(1.6);const h=Math.abs(wob(T,1.1));if(who){px=mix(690,800,p);x=px-440}else x=mix(200,880,p);y-=46*h;q=.3*(.6-h);r=.05*wob(T,1.1)}
  if(td=='hits'&&who){const f=cl((u+.3)/.3);x=mix(x+260,px+190,f*f)+(on?170*out(at(t,e,.5)):0);r=on?.5*out(at(t,e,.5)):-.2*f;q=.8*k;stands=false;px=400}
  if(td=='melts'){flat_=mix(1,.22,io(at(t,e,1)));puddle=io(at(t,e,1))}
  if(td=='hides'){y=by+400*S*(1-.55*g);stands=false}
  if(td=='multiplies')many=on?Math.min(11,Math.floor(u*9)+1):0;
  if(td=='explodes'){boom=u;q=.9*ready;if(on)a=0}
  if(td=='burns')burn=Math.max(0,g); if(td=='stinks')stink=1; if(td=='splashes'){splash=u;q=.8*k}
  if(td=='talks')talk=1;
  if(td=='jumps'){if(!who||!more)low(1.35);const h=Math.abs(wob(T,.95));y-=330*h;q=.9*Math.max(0,.3-h)/.3-.35*h;stands=stands&&more}
  if(td=='runs'){low();x=who?mix(600,1000,p):mix(140,960,p);const h=Math.abs(wob(T,2.2));y-=64*h;r=.12;q=.35*(.5-h)}
  if(td=='breaks'&&on)a=0;
  // With arms, a thing can do what a person does.
  if(td=='waves'&&!held){const z=dw*S/2+90;if(who)x=780;hands=[[x-z*.78,y-dh*S*.2,.5,'fist'],[Math.min(990,x+z*.86)+34*wob(T,1.8),y-dh*S*.62-170,-.25,'open']];r=.05*wob(T,.9)}
  if(td=='sits in your chair'&&!held){x=who?750:540;S=Math.min(who?1:1.25,360/dw,400/dh)*(s.size=='small'?.8:1);y=1190;stands=false;behind=()=>armchair(x,FLOOR,who?1:1.1,450,()=>drawThing());hands=[[x-196,y-88,.35,'rest'],[x+196,y-88,-.35,'rest']];if(who)px=215,ps=1.02}
  if(td=='hides behind'&&!held){const v=.5+.5*Math.sin(Math.max(0,u)*2.6-1.57),o=on?1-.55*v:.25;low(2);if(who){px=440;ps=1.2;x=px+mix(60,265,o);S=Math.min(700/dh,520/dw);behind=()=>drawThing();hands=[null,[px+110*ps*H,FLOOR-470*ps*H,-.5,'grip']];onto=1}else{x=540+mix(0,300,o);behind=()=>{drawThing();ground(540,FLOOR+6,230);if(more){const m=size(more);thing(more,540,FLOOR,Math.min(1.9,700/m[1],620/m[0]),{T})}else plant(540,FLOOR+10,3.1,T,1)};onto=1}r=.1*o}
  if(td=='climbs on'&&!held){const f=io(cl((u+.25)/.75)),h=Math.sin(f*Math.PI);stands=false;if(more){const m=size(more),z=Math.min(1.5,620/m[1],560/m[0]),X=who?760:540,top=FLOOR-m[1]*z;S=Math.min(S,.85);x=mix(X+330,X,f*f);y=mix(FLOOR,top+18,f)-60*h;behind=()=>{ground(X,FLOOR,m[0]*z*.5);thing(more,X,FLOOR,z,{T,squash:.5*hit(t,e+.5,.4)});drawThing()};if(who)px=230;onto=1}
    else if(who){px=500;ps=1.12;S=Math.min(.78,S,300/dh);const top=FLOOR+(topOf(Q)+14)*ps*H;x=mix(px+330,px+14*wob(T,.8),f*f);y=mix(FLOOR,top+22,f)-50*h;before=true;face.squash=.7*hit(t,e+.48,.5);r=.06*wob(T,.8)}
    else{stands=true;x=mix(960,540,f*f);y=mix(FLOOR,by,f)-70*h}
    q=-.35*h+.7*hit(t,e+.5,.4);if(f<.96){const z=dw*S/2;hands=[[x-z-20,y-dh*S*.75+70*wob(T,2),.4,'grip'],[x+z*.3,y-dh*S-20+70*wob(T,2,3),-.3,'grip']]}}
  if(td=='grabs'&&!held){const f=out(at(t,e-.12,.22)),back_=on?io(cl((u-.18)/.5)):0,X=x-dw*S*.5;if(more){const mx=mix(who?540:300,X-20,back_),my=by-90;hands=[[mix(X-20,mx-30,f),my-30,.2,'grip'],[mix(X+40,mx+66,f),my+50,-.2,'grip',-1]];onto=[mx,by-30*back_]}
    else if(who){px+=70*back_;const hx=px+128*ps*H,hy=py-410*ps*H;hands=[[mix(X-20,hx,f),mix(y-160,hy,f),.2,'grip'],[mix(X+60,hx+26,f),mix(y-120,hy+84,f),-.2,'grip',-1]]}else{const z=1+.5*f;hands=[[x-240*z,y-60,.3,'open'],[x+240*z,y-60,-.3,'open']];S*=1+.25*f}
    x+=70*back_*(more?1:.6);r=.12*back_;q=.4*k}
  if((td=='opens the door'||td=='knocks at the door')&&!held){const open=td=='opens the door',P_=1170,X=open?(who?720:540):330;stands=false;y=P_;S=Math.min(S,open?330/dw:1.05,420/dh);x=open?X:810;const f=open?back(cl(u/.45)):0;if(who){px=215;ps=1}
    const n=u>-.1?Math.max(0,Math.cos((u+.02)*TAU*2.2)):.3,z=!open&&u>-.1&&u<1.7?n:0;
    behind=()=>{for(let i=0;i<3;i++){const X_=(open?X-300:60)-i*34,w=(open?600:1000)+i*68,Y=P_+i*143;paint_('#a9a399',()=>c.rect(X_,Y,w,147),[X_,Y-60,X_+w,Y+190],()=>{for(let j=0;j<90;j++)el(X_+w*rnd(j+i*9),Y+150*rnd(j+i*9+99),1+3*rnd(j),1+2*rnd(j),j%2?'rgba(50,44,50,.3)':'rgba(255,255,255,.4)',0)});paint_('#c4beb2',()=>c.roundRect(X_-8,Y-6,w+16,30,5),[X_,Y-6,X_+w,Y+50]);c.fillStyle=grad(0,Y+24,0,Y+52,'rgba(25,12,30,.4)','rgba(25,12,30,0)');c.fillRect(X_,Y+24,w,28)};
      doorway(X,P_,760,{open:f,inside:()=>{if(open&&f>0){c.save();c.globalAlpha=.5;for(let i=0;i<8;i++)G(X,830,1,i/8*TAU+T*.3,()=>poly([[0,0],[600,-70],[600,70]],'#fff',0));c.restore();if(f<.7)drawThing()}},
        peek:()=>{if(!open&&who&&u>.25){const up=60-40*io((u-.25)/.3);if(second_)for(const[q,v,f]of[[Q,-1,face],[look_(s.with),1,mood(s.with_was||'calm',s.with_feels||'calm',T,u-.14,look_(s.with).skin).face]])G(v*(s.flip?-46:46),up+(1-TALL(q))*70,.42,.05*v,()=>head(0,0,1,{...f,look:[1,.1],t:T},q));else G(0,up,.6,0,()=>head(0,0,1,{...face,look:[1,.1],t:T},Q))}}});if(!open||f>=.7)drawThing()};
    hands=open?(f>.7?[[x-dw*S/2-70,y-dh*S*.7,.3,'open'],[X+150,y-dh*S*.55,-.3,'grip']]:null):[[mix(x-dw*S/2-40,X+214,.35+.65*z),P_-430,.2,'fist'],null];prop=()=>{if(!open)knocks(X+214,P_-430,z,-1)};if(who&&!open)before='gone'}
  const focus=close||near||giant||watch||duo&&does=='falls'?540:who&&d&&!held?560:who?cl(px,440,640):540;
  // the person: hands, feet, lean and where the head is. loc: from the stage to the body, glob: back; reach: a hand that really is at (X,Y) on the stage
  const Z=()=>ps*H,shake=cam_=='shake'?34:0,BOX=1040,talker=who&&s.speaker==s.who?loud(s,T,t,long):0;let{A,lean,hy,hx,tilt,shrug,chest,twist,sink,breathe,feet,dx}=M.body,psq=M.squash,walk=0,comes=s.comes[0]&&!near?1:0,down=0,stuck=0,front=null,bedded=0,seated=0,carry=null,mid=null,late=0,thrown=0,reach_=[],shake_=0,away_=0,talker_=1,hold=[];
  let step=null,way_=1,amp=0;const bob=()=>5*breathe*wob(T,.6)+sink+(walk&&!seated&&step!=null?-15*walk*Math.abs(Math.cos(step*TAU)):walk&&!seated?-9*Math.min(1.3,walk)*Math.abs(Math.cos(T*2.2*(walk>1?1.25:1)*TAU)):0);
  const loc=(X,Y)=>{const a=X-px,b=Y-py,C=Math.cos(lean),D=Math.sin(lean);return[(a*C+b*D)/(Z()*(1+psq*.16)),(b*C-a*D)/(Z()*(1-psq*.16))-bob()]},glob=(X,Y)=>{const a=X*Z()*(1+psq*.16),b=(Y+bob())*Z()*(1-psq*.16),C=Math.cos(lean),D=Math.sin(lean);return[px+a*C-b*D,py+a*D+b*C]};
  const reach=(i,X,Y,n,kind,v=1)=>{reach_[i]=[X,Y,n,kind,v]},pose=(to,v=g)=>{A=A.map((m,i)=>to[i]?arm_(m,to[i],v):m)},rest=STANCE.calm(T).A,side=(e,v)=>{const a=rim(d,e,v)*S,b=-dh*(1-v)*S;return[x+a*Math.cos(r)-b*Math.sin(r),y+a*Math.sin(r)+b*Math.cos(r)]}; // side: a point on the edge of the thing
  if(does!='stands'){lean*=.3;hy*=.5;tilt*=.6;hx*=.5;feet=null}else if(!seat&&!near)py-=M.hop;px+=dx;
  // Whoever stands on the left stays there from one picture to the next (s.flip, see scenes()): without a thing the whole pair is drawn as in a mirror, beside a thing the two only change places.
  let lead=0;const tall2=s.mate?TALL(look_(s.mate)):0,right=seat&&H!=tall2?H>tall2:s.flip,flip=watch?flip_:right&&!co&&(near||duo&&!seat&&!giant&&(!d||held||tug)&&!both); // In a car the grown-up has the wheel.

  if(close_){if(seat){px=310;Object.assign(duo,{x:780,s:ps});if(d&&!held)x=more?610:545,S=Math.min(S,.6,250/dw)}else if(giant){px=250;ps=.95;Object.assign(duo,{x:830,y:py,s:.95})}if(seat||giant){if(right)[px,duo.x]=[duo.x,px],duo.left=1,duo.turn=0}
    else if(d&&!held&&!tug){duo.small=1;if(s.flip){px=512;ps=.92;py-=20;Object.assign(duo,{x:px-300,s:.95,left:1,turn:0});late=1}else{px=212;ps=.95;Object.assign(duo,{x:512,y:FLOOR-34,s:.9,turn:s.with_does!='points'});if(does=='points')px=196,duo.x=560,late=1}if(x>700)x=does=='points'&&!s.flip?876:850;S=Math.min(S,330/dw)}
    else{px=330;ps=1.12;if(does=='falls'){if(s.with_does=='falls')px=470,ps=.62,Object.assign(duo,{x:625,s:.62});else ps=.92,Object.assign(duo,{x:mix(790,940,g),y:FLOOR-30,s:.92})}}
    if(!d&&!seat&&!giant&&!both&&(does=='points'||s.with_does=='points')){px-=85;duo.x+=75} // An arm's length and a bit, so that nobody is poked in the face.
    if(joint&&!seat&&(!d||tug||giant)){const gap=Math.abs(H-TALL(look_(s.with)))>.12,D_={'dances with':gap?360:400,whispers:gap?420:490,argues:530,'pulls away':530}[does];if(D_)px=540-D_/2,duo.x=540+D_/2}else if(does=='whispers'||does=='listens')px=185,duo.x=530;
    if(does=='waves'&&!d&&!seat&&!giant){const e=s.with_does=='waves'?-1:1;px-=30*e;duo.x+=40*e}
    if(does=='sleeps')Object.assign(duo,{x:770,y:1530,s:1.05});
    if(both)Object.assign(duo,{x:d&&!held?px+300:does=='runs'?870:930,y:py,s:ps,turn:0}),px=d&&!held?px:540;if(both&&s.flip){if(d&&!held)[px,duo.x]=[duo.x,px];else lead=duo.x-540,duo.x=540;duo.left=1}}else if(duo&&duo.flee)Object.assign(duo,{x:px+(td=='chases'?365:330),turn:0});
  // The other one, as seen from here: on which side (1 = right), how tall, and where the head is. what: on which side the thing is.
  const mate=co?co:duo?{dir:duo.left&&!duo.flee?-1:1,tall:TALL(look_(s.with))*duo.s,at:duo.x,what:1}:near&&s.mate?{dir:1,tall:tall2*ps,at:1500,what:1}:d&&who&&s.alive&&!held&&!giant&&!close&&(s.speaker=='thing'||s.speaker==s.who)?{dir:x<px?-1:1,tall:(FLOOR-y+dh*S*.5)/640,at:x,what:1,pet:1}:null,pair=duo||co,around=d&&d.pic&&s.alive&&(who||s.also_alive&&more&&!turned)&&!held&&!giant&&!OWN.has(does)&&!['runs','chases','follows'].includes(td)&&(!who||x>px)&&RIGHTWARD.test(s.thing);
  const hears=mate&&(mate.pet?s.speaker=='thing':s.speaker==s.mate),mine=mate&&s.speaker==s.who,CHAIR=pair?.98:1.22;
  // A walk through the picture: from where to where, how much of it is left, and since when it is over. One arrives and stands still; two who walk together go on.
  let stroll=null,sneak=0;const treads=['chases','follows','opens the door','sits in your chair','climbs on','hides behind','grabs'].includes(td)||floats;
  if(does=='walks'&&!near&&!seat&&!treads&&(both||co&&co.both||(!duo||watch)&&!co)){const by_=d&&!held||more||co&&co.small,two=both&&!by_,a=two?-130+lead:px-(by_?400:500),b=two?480+lead:px+(by_?0:90),D_=Math.min(long*.85,(b-a)/250),go=both?p:1-(1-cl(t/D_))**1.25;px=mix(a,b,go);stroll={left:b-px,v:both?-9:t-D_};twist=.2}
  else if(does=='walks'&&close_&&!both)comes=1;else if(does=='walks'&&co&&!co.both)comes=1,walk=0;else if((does=='walks'&&!near||td=='follows'&&who&&!held||co&&co.flee=='follows')&&does!='runs'){walk=1;if(!co&&!['chases','follows'].includes(td)&&!['opens the door','sits in your chair'].includes(td))px=mix(px-(d||more?150:260),px+(d||more?0:40),out(p));A=null;lean+=.04;twist=.35;tilt+=.03*wob(T,2.2)}
  if(does=='sneaks'){sneak=1;if(co&&!co.both)comes=1;else if(!near&&!treads&&!s.goes[0]){const by_=d&&!held||more||co&&co.small,b=both&&!by_||co?px-(by_?0:110):px+(by_||duo?0:170),a=comes&&!both?L_-190:b-(close_&&!both&&d&&!held&&s.flip?200*Z():by_||duo&&!both?330:450),K=200*Z(),g_=p*(b-a)/K,n=Math.floor(g_);comes=0; // One step, a stop, and the next one: at each stop both feet are on the floor.
      const m=n+io((g_-n)*1.5);px=a+m*K;stroll={at:.25+m/2,v:-9}}}
  if((td=='chases'&&who&&!held||co&&co.flee=='chases')&&does!='runs'){walk=1.4;lean=.14;if(!['panics','cries'].includes(does))A=[[-140,-640+20*wob(T,5),.3,'open'],[176,-640+20*wob(T,5,1),-.3,'open']]}
  if(does=='runs'){walk=1.6;lean=.15;if(co?co.small:both&&d&&!held&&!giant)px=mix(px-300,px,p);else if(!['chases','follows'].includes(td)){const X=d&&!giant?Math.min(420,x-dw*S*.5-190*Z()):duo&&!both?giant?290:430:880;px=mix(X-(d&&!giant?300:680),X,p)-(both||co?200:0)+lead}A=null;py-=Math.abs(30*wob(T,2.75));breathe=2;hy-=4}
  if(does=='jumps'){const h=on?Math.abs(Math.sin(u*4.2))*Math.exp(-u*.6):0;psq=1.2*ready-.5*h+(on&&h<.16&&u>.1?(.16-h)*4*Math.exp(-u*.6):0);py-=h*330;sink+=20*ready;A=[[-150,-260,.2,'fist'],[150,-260,-.2,'fist']];pose([[-184,-640,.15,'open'],[184,-640,-.15,'open']],on?.4+.6*h:-.25*ready);if(h>.1)feet=[[-74,-20-90*h,-.4],[74,-20-40*h,.4]]}
  if(does=='falls'){const f=cl(u/.42),b=on?1.42*(f*f-.12*Math.sin(cl((u-.42)/.25)*Math.PI)):-.1*ready;const m=td=='chases'||td=='follows'||close_&&d&&!held&&s.flip?-1:1,z=Z()*790;late=on;lean=-b*m;px=mix(px,m>0?co||duo&&s.with_does=='falls'?px+30:Math.min(close_&&d?740:close_?850:1000,(close_?130:60)+z):Math.max(80,1020-z),f);py+=(d?100:70)*f;const v=on?3:1.4;A=[...rest];pose([[-200,-500+90*wob(T,v)*(1-.7*cl(u-.5)),.2,'open'],[200,-500+90*wob(T,v,2)*(1-.7*cl(u-.5)),-.2,'open']],on?1:.7*ready);if(on)feet=[[-60,-30-40*f,-.3],[90,-50-90*f*(1-.4*cl(u-.6)),.3]];if(f>=1)Object.assign(face,{eyes:'sq',mouth:'wob',tongue:0});else if(on)Object.assign(face,{eyes:'wide',mouth:'scream',lid:0});psq=f>=1?.8*hit(u,.42,.3):0;prop=()=>puff(470,FLOOR+66,u-.4,7);front=()=>{if(f>=1)for(let i=0;i<4;i++){const[X,Y]=glob(0,-640);spark_(X+Math.cos(T*4+i*1.57)*190,Y-150*H+Math.sin(T*4+i*1.57)*44,30)}}}
  if(seat&&!held)py-=570*Math.max(0,1-H);
  if(does=='points'){const[X,Y]=d&&!giant?loc(x-dw*S*.5,y-dh*S*.5):co&&co.thing?loc(...co.thing):mate&&!near&&mate.dir>0?loc(mate.at-90,FLOOR-(duo||co?430:520)*mate.tall):[330,-560],v=d&&close_&&!duo.left?Math.min(-1.2,Math.atan2(Y+450,X-92)):Math.atan2(Y+450,X-92),l=226-70*ready+18*hit(u,.12,.4);lean+=.05*g;A=[...rest];pose([[-134,-292,.85,'fist'],[92+l*Math.cos(v),-450+l*Math.sin(v),-.04,'point']],on?1:.35*ready);twist=.4*g}
  if(does=='cheers'){const h=on?Math.abs(wob(T,1.3)):0;py-=70*h;psq=.9*ready+.6*Math.max(0,.25-h);chest=.8*g;pose([[-178,-660+26*wob(T,2.6),.12,wob(T,1.3)>0?'fist':'open'],[178,-660+26*wob(T,2.6,1),-.12,wob(T,1.3)>0?'fist':'open']],on?g:-.2*ready);if(on&&h>.3)feet=[[-64,-20-40*h,-.25],[64,-20-60*h,.25]];if(on&&!['sad','angry','scared'].includes(s.feels))face.mouth='laugh';front=()=>{if(on)for(let i=0;i<18;i++){const v=(u*.55+rnd(i))%1;G(px+(rnd(i+5)-.5)*900,380+v*900,1,T*5+i,()=>{const q=Math.cos(T*7+i*2);c.scale(1,Math.abs(q)*.9+.1);rr(-12,-8,24,16,2,TONE(['#e0b83c','#cf5a86','#4f9fc8','#74b86c'][i%4],q>0?.15:-.2),0)})}}}
  if(does=='shakes'){px+=(5+7*g)*wob(T,13);A=[[74,-404,.5,'rest'],[-74,-366,-.5,'rest']];Object.assign(face,{mouth:'grit',sweat:1,tongue:0});shrug=1;chest=-.6;sink=16;twist=.1*wob(T,13);feet=[[-36,-16,.12],[36,-16,-.12]];front=()=>{for(const m of[-1,1])for(let i=0;i<3;i++){faint_(.5-.1*i,()=>line(5,()=>{const X=px+m*(205+18*i+5*wob(T,9,i))*Z(),Y=py-(640-i*130)*Z();c.moveTo(X,Y);c.quadraticCurveTo(X+m*22,Y+45,X,Y+90)},'#eaf7ff'))}}}
  if(does=='cries'){const n=(T*.7)%1<.5,v=7*wob(T,4),h=Math.max(0,wob(T,1.5))**2;Object.assign(face,{eyes:'shut',mouth:'wob',browL:-1.2,browR:-1.2,browY:.3,tear:1,cry:1,tongue:0});if(h>.5)face.mouth='scream';A=[[-108,-566+(n?v:0),.75,'fist'],[108,-566-(n?0:v),-.75,'fist']];shrug=.3+.6*h;chest=-.9;hy=18-8*h;tilt=.05*wob(T,.75);sink=10;prop=(b=>()=>{if(b)b();G(px,py+22,[(130+90*p)*Z()/100,.27],0,()=>{paint_('#8fb9cf',orb_(0,0,100),[-100,-100,100,100],0,.7);faint_(.6,()=>el(-30,-38,44,12,'#ffffff',0))})})(prop)}
  if(does=='laughs'){const h=Math.abs(wob(T,2.4))*(on?1:.3);Object.assign(face,{eyes:'joy',mouth:'laugh',browL:-.4,browR:-.4,browY:.6,cheek:0,tear:0,frown:0,tongue:0});lean=-.1*g;hy=-16*h;tilt=-.12*g+.05*wob(T,2.4);psq=.4*h;shrug=.6*h;const[X,Y]=d&&!giant?loc(x-dw*S*.5,y-dh*S*.5):[0,0],v=Math.atan2(Y+450,X-92);pose([[-14,-320,.55,'flat'],pair?[60,-420,-.9,'flat']:d&&!giant?[92+214*Math.cos(v),-450+214*Math.sin(v),0,'point']:[44,-296,-.55,'flat']]);
    front=()=>{for(let i=0;i<4;i++){const m=(T*.55+i/4)%1,z=i%2?1:-1;c.save();c.globalAlpha=Math.min(1,(1-m)*2);big('HA',cl(px+z*(200+70*m)*Z()-(z>0&&d?20:0),120,970),py-(760+300*m)*Z(),58+34*m,'#fff0b8',z*.2,8);c.restore()}for(const z of[-1,1]){const[X,Y]=glob(z*(150+30*h),-650-20*h);tear_(X,Y,11*Z())}}}
  if(does=='thinks'){hy=-4;tilt=.09+.02*wob(T,.5);face.look=[.6+.2*wob(T,.4),-.9];if(!['scared','happy'].includes(s.feels))face.mouth='flat';face.tongue=0;face.browL=.5;face.browR=-.5;face.browY=.5;A=[[84,-352,.5,'rest'],[40,-498+5*wob(T,1.6),-.9,'fist']]}
  if(does=='looks closely'){const v=10*wob(T,.6);lean=.1;hx=14;hy=6;tilt=.04*wob(T,.6);A=[[-134,-292,.85,'fist'],[150+v,-462,-.5,'grip']];face.browR=-.7;face.browY=.4;const b=Q.age=='kid'?14:0;carry=()=>{const X=78+v,Y=-634+b;tube_(22,()=>{c.moveTo(X+42,Y+80);c.lineTo(156+v,-418)},'#6b4229','#2b1810','#c9925e');c.save();c.beginPath();c.arc(X,Y,78,0,TAU);c.clip();G(X,Y,1.75,tilt,()=>head(-57,Q.age=='kid'?-22:-8,1,{...face,look:face.look_||[.5,0],tilt:0,t:T},Q));c.restore();glow(X-28,Y-34,60,'rgba(255,255,255,.55)');tube_(12,orb_(X,Y,84),'#b99a62','#4a3718','#fff3d0')}}
  // Hand 1 is the one on the side of the other person. Where there is little room between the two, the other hand is used.
  const waver=(co?co.small||co.far||co.waved:duo&&(duo.small||watch||s.with_does=='waves'))?0:1;
  if(does=='waves'){const e=waver?1:-1,v=wob(T,1.7);A=[...rest];pose([null,null].map((_,i)=>i==waver?[e*(218+26*v),-622+10*Math.abs(v),-e*.2,'wave']:null),back(at(t,.1,.4)));tilt=e*.05+.03*wob(T,.85);if(['happy','calm','proud'].includes(s.feels))face.mouth='smile'}
  if(sneak){lean=.1;sink=24;hy+=8;shrug=.6;psq=0;twist=.3;A=[[-150,-470+10*wob(T,.8),.75,'rest'],pair?[128,-400+10*wob(T,.8,1),-.9,'rest']:[196,-462+10*wob(T,.8,1),-.75,'rest']];face.tongue=0;if(['calm','happy'].includes(s.feels))face.mouth='flat';face.look=(T*.36+s.number*.3)%1<.7?[.8,.1]:[-.8,0]}
  if(does=='dances with'){const v=T*1.6,n=Math.floor(v),q=v-n,e=(n%2?1:-1)*(co&&co.turned?-1:1),f=io(q/.6)*2-1,h=q<.6?Math.sin(q/.6*Math.PI):0,Y=joint?mate.tall:0;if(!co)px+=30*e*f;if(duo&&!watch)duo.x+=30*e*f;py-=40*h;psq=q<.6?-.15*h:.35*Math.sin((q-.6)/.4*Math.PI);lean=.055*e*f;tilt=.09*e*f;hy=-6*h;feet=h>.05?[[-62,-16-(e>0?12:42)*h,-.2*h],[62,-16-(e>0?42:12)*h,.2*h]]:null;if(['happy','calm','proud'].includes(s.feels))face.mouth=h>.3?'laugh':'smile';
    A=[[-190,-430+120*wob(T,.8),.3,'open'],[190,-430-120*wob(T,.8),-.3,'open']];if(co&&joint)reach(1,...co.hold[0],-.2,'grip');else if(joint){const lo=450*Math.max(Z(),Y)-205*Math.max(Z(),Y),hi=Math.max(lo+60,440*Math.min(Z(),Y));hold=[[(px+103*ps*H+duo.x-92*Y)/2,FLOOR-40*h-mix(lo,hi,.5+.5*wob(T,.4))]];reach(1,...hold[0],-.2,'grip')}}
  if(does=='argues'){const v=T/1.4+s.number*.5,n=Math.floor(v),o=n%2?0:1,m=mix(1-o,o,io((v-n)*4)),me=s.speaker==s.who||!mate?1:s.speaker==s.mate?0:co?1-m:m,i=waver,e=i?1:-1,up=[e*(204+15*wob(T,3.1)),-590+12*wob(T,3.1,1),-e*.35,'point'],out_=[-e*(186+8*wob(T,1.6)),-392+26*wob(T,1.6),e*.3,'open'];
    A=[[-134,-292,.85,'fist'],[134,-292,-.85,'fist']].map((a,j)=>arm_(a,j==i?up:i?out_:a,me));lean=.08*me-.05*(1-me);hy=12*me*Math.abs(wob(T,1.6));tilt=.04*me*wob(T,1.6);shake_=.3*(1-me)*wob(T,1.4);chest=.4;face.tongue=0;if(s.speaker!=s.who&&s.speaker!=s.mate&&s.speaker!='thing')face.talk=me>.6?.35+.5*Math.abs(hum(T,1.9)):0}
  if(does=='whispers'||does=='listens'){const w_=does=='whispers',f=io(at(t,.05,.5)),up=mate?cl((Z()-mate.tall)/.2,0,1):0;lean=f*((w_?.08:.03)+.09*up);sink+=44*up*f;hx=(w_?14:4)*f;tilt=f*(w_?.06:.1);face.tongue=0;A=[...rest];pose(w_?[null,[158,-556+4*wob(T,1.2),-.8,'flat']]:[[-24,-330,.5,'rest'],[40,-322,-.5,'rest']],f);
    if(w_){if(s.speaker!=s.who&&s.speaker!=s.mate&&s.speaker!='thing')face.talk=(T*.8)%1<.7?.3+.2*Math.abs(hum(T,1.9)):0}else if(on)face.browY=(face.browY||0)+.6*g,face.look=[.9*(mate?1:0),.1]}
  if(tug){const w_=TUG(T),e=co?-1:1;Object.assign(face,{mouth:'grit',browL:1,browR:1,browY:-.3,sweat:1,tongue:0,lid:0});if(e*w_>14)face.eyes='sq';else if(face.eyes=='half')face.eyes='open';lean=-.15+e*.0022*w_;twist=.5;shrug=.5;psq=0;feet=[[14,-16,-lean*.8],[104,-6,-lean*.8]];if(!co){px+=.3*w_;duo.x+=.3*w_;const m=Math.min(Z(),mate.tall),M_=Math.max(Z(),mate.tall),Y=FLOOR-400*mix(m,M_,.35);x=540+w_;
      if(d){S=Math.min(270/dw,300/dh);y=Y+dh*S/2;r=.06*wob(T,.9);q=.15*wob(T,1.4);stands=false}hold=d?[side(1,.42),side(1,.7)]:[[x+118,Y],[x+190,Y+6]];(d?[side(-1,.42),side(-1,.7)]:[[x-118,Y],[x-190,Y+6]]).forEach((q,i)=>reach(1-i,q[0]+(d?-4:0),q[1],i?.2:-.2,'grip'));
      if(!d)mid=()=>rope_(15,()=>{c.moveTo(x-250,Y+90);c.quadraticCurveTo(x-240,Y+14,x-190,Y+6);c.lineTo(x+190,Y+6);c.quadraticCurveTo(x+240,Y+14,x+250,Y+90)})}else co.hold.forEach((q,i)=>reach(1-i,q[0]-(co.rope?0:4),q[1],i?.2:-.2,'grip'))}
  if(does=='panics'){walk=1.5;const v=wob(T,.9);A=[[-160,-640+24*wob(T,5),.5,'open'],[160,-640+24*wob(T,5,1),-.5,'open']];px+=34*v;tilt=.12*wob(T,2.4);twist=.5*v;shrug=.7;face.sweat=1;if(s.feels!='angry')Object.assign(face,{eyes:'wide',lid:0,mouth:'scream',pupil:.55,tongue:0});face.look=[.9*wob(T,1.3),.2*wob(T,2.1)]}
  if(does=='calls'){const n=loud(s,T,t,long),own=s.speaker==s.who;A=[...rest];pose([on?[-198,-420+34*wob(T,.9),.3,'open']:null,[142,-552,-.9,(X,Y)=>G(X-2,Y-42,1,.14,()=>{paint_('#23242c',box_(-30,-84,60,150,13),[-30,-84,30,66]);paint_('#7fb4cc',box_(-24,-74,48,128,6),[-24,-74,24,54],0,.6)})]],back(at(t,.05,.3)));tilt=.08+.03*wob(T,.8);if(on&&!own&&s.speaker!='thing')face.talk=(T*.6)%1<.6?.7:0;face.tongue=0;front=()=>{const[X,Y]=glob(158,-640);for(let i=0;i<3;i++){const v=(T*1.1+i/3)%1;c.save();c.globalAlpha=1-v;line(5,()=>c.arc(X+14*Z(),Y,(54+90*v)*Z(),-.9,.5),'#ffffff');c.restore()}}}
  if(does=='sleeps'&&!seat)bedded=1,stands=false;
  if(does=='hides'){const f=on?.75+.5*hit(t,e+.1,.7)*cl(u/.1):0;hy=0;psq=0;lean=0;sink=0;walk=0;down=1;const v_=on?cl(u/.12):0;for(const i of[0,1])reach(i,px+(i?1:-1)*185,BOX-6+(1-v_)*160,.3*(i?-1:1),'grip');py=BOX-54-(1-f)*110*H+640*Z();if(on){const v=dart(T,1.3,.9);face.look=[v[0],.1]}}
  if(does=='is stuck'){ps*=.92;px+=9*wob(T,2.2);py=1080-178+640*Z()+10*wob(T,1.4)+(H<.85?10:0);lean=.05*wob(T,2.2);tilt=-.08*wob(T,2.2);shrug=.8;stuck=1;for(const i of[0,1])reach(i,px-9*wob(T,2.2)+(i?1:-1)*150,1072,.4*(i?-1:1),'grip');face.sweat=Math.max(face.sweat,.7)}
  if(does=='sits down'&&!seat){const f=io(cl((u+.1)/.3));seated=1;const lift=60*Math.max(0,1-H);py=mix(FLOOR-120,1302+lift*.5+250*Z(),f);psq=.7*hit(t,e+.2,.4)-.3*(1-f);lean=0;hy+=6*hit(t,e+.2,.6);for(const i of[0,1])reach(i,px+(i?1:-1)*(CHAIR==1.22?262:212),CHAIR==1.22?1128:1132,.25*(i?-1:1),'rest',f)}
  // together with the thing
  if(does=='pushes'){const v=on?Math.min(1,u/1.5):0,st=.5+.5*wob(T,1.6);Object.assign(face,{mouth:'grit',browL:1,browR:1,browY:-.3,sweat:1,tongue:0,eyes:st>.7?'sq':face.eyes=='half'?'open':face.eyes,lid:0});lean=on?.24+.03*st:.1+.1*ready;walk=on?.8:0;shrug=.6;twist=.5;psq=0;if(d){low(1.7);S=Math.max(S,Math.min(560/dh,560/dw));x=(more?760:730)+150*v+(on?8*st:0);r=.03*st*g;const h=dh*S,Y=Math.max(y-h+50,FLOOR-430*Z()),deep=cl((FLOOR-260*Z()-Y)/-200);if(Y>FLOOR-330*Z())lean+=.16,sink=30;const w=cl(1-(FLOOR-Y)/h),ed=v=>side(-1,v)[0]+16;px=ed(w)-lean*430*Z()-300*Z()+20;reach(0,ed(w),Y,.1,'flat');reach(1,ed(Math.min(.95,w+90/h)),Y+90*H,-.15,'flat')}else{px=430+130*v;A=[[262,-540,.1,'flat'],[272,-430,-.1,'flat']]}
    front=()=>{if(on)for(let i=0;i<3;i++){const m=(T*1.3+i/3)%1;dust_((d?x-dw*S*.4:px+200)-170*m,FLOOR-10-70*m,26+34*m,1-m)}if(!d){const[X]=glob(320,-480);wood_(X,FLOOR-900,60,900,'#b9a585',2)}}}
  if(does=='pulls'){const j=on?Math.max(0,wob(T,1.1)):0;Object.assign(face,{mouth:'grit',browL:1,browR:1,browY:-.3,sweat:1,tongue:0,lid:0});if(j>.6)face.eyes='sq';else if(face.eyes=='half')face.eyes='open';lean=(on?-.27-.07*j:-.1);twist=.5;shrug=.5;psq=0;px=(d?350:450)-24*j;if(d){low(1.6);S=Math.max(S,Math.min(520/dh,520/dw));x=mix(850,770,on?cl(u/1.6):0)-14*j;r=-.03-.04*j}feet=[[40,-16,-lean*.8],[128,-4,-lean*.8]];A=[[120,-420,.4,'grip'],[212,-404,-.3,'grip']];
    const v=dh*S<300?.45:.55;mid=()=>{const a=glob(70,-428),b=glob(236,-402);rope_(15,()=>{c.moveTo(a[0]-24,a[1]+86);c.quadraticCurveTo(a[0]-20,a[1]+16,...a);c.lineTo(...b)})};front=()=>{const b=glob(232,-402),a=d?side(-1,v):[1200,b[1]],z=d?side(1,v):0;rope_(15,()=>{c.moveTo(...b);c.quadraticCurveTo((a[0]+b[0])/2,(a[1]+b[1])/2+(on?4:50),a[0]+8,a[1]);if(d)c.quadraticCurveTo((a[0]+z[0])/2,(a[1]+z[1])/2+26,z[0]-6,z[1])});if(d)paint_('#b98a4e',orb_(a[0]+10,a[1]+4,17,19),[a[0]-7,a[1]-15,a[0]+27,a[1]+23])}}
  if((does=='locks the door'||does=='knocks')&&!['opens the door','knocks at the door'].includes(td)){const lock=does[0]=='l',X=800,DX=X-200,n=u>-.1&&u<1.7?Math.max(0,Math.cos((u+.02)*TAU*2.2)):0;ps=1.15;behind=null;stands=false;hands=null;before='alone';const kY=FLOOR-615*cl(H,.78,1),nY=FLOOR-560*Z();px=DX-(lock?300:308)*Z();twist=.4;A=[[-134,-292,.85,'fist'],A[1]];reach(1,lock?DX+4:DX-10-64*(1-n),lock?kY:nY-14*(1-n),-.3,lock?'grip':'fist');lean=lock?.03:.02+.02*n;
    prop=()=>{doorway(X,FLOOR,1000,{peek:d?()=>thing(d,0,90-(lock?0:150*(1-io((u-.5)/.4)))+8*wob(T,1),Math.min(.52,.52*400/Math.max(dw,dh)),{T,alive:s.alive,feels:s.thing_feels||'calm',look:[-.8,.1],talk}):null,lock:w=>{if(lock){paint_('#a9a7a0',box_(20,kY-74,70,148,14),[20,kY-74,90,kY+74]);el(55,kY,13,19,'#1d1720',0)}else knob_(48,kY,23)}});
      if(lock){if(u>.25){const v=cl((u-.25)/.25);chain(X-215,1060,X+215,930,v);chain(X-215,930,X+215,1060,v);if(u>.45)padlock(X,990,back(cl((u-.55)/.2)))}G(DX+18,kY,1,on?1.57*io(cl(u/.2)):0,()=>{paint_('#c79a45',box_(-8,-9,64,18,5),[-8,-9,56,9]);paint_('#c79a45',orb_(-34,0,40,32),[-74,-32,6,32]);el(-34,0,14,11,'#3a2a18',0)})}};
    front=()=>{if(lock&&u>.55)for(let i=0;i<6;i++){const v=cl((u-.55)/.4),m=i/6*TAU;if(v<1)spark_(X+Math.cos(m)*(90+110*v),970+Math.sin(m)*(90+110*v),34*(1-v))}if(!lock)knocks(DX+6,nY,n,-1)}}
  if(does=='gives'&&!held&&s.mood&&!d&&!more){const v=on?back(cl((u-.05)/.35)):0;lean=.08*v;A=[rest[0],[mix(150,236,v),mix(-262,-352,v)+8*wob(T,.8),-.9,'flat']]} // What is given away and was not drawn is no present with a ribbon: an open hand says it.
  else if(does=='gives'&&!held){const v=on?io(cl((u-.1)/.4)):0,G_=d&&!giant?x-dw*S*.5-60:0;if(G_)px=mix(px,Math.max(px,G_-330*Z()),v);lean=.09*v;if(!['sad','angry','scared'].includes(s.feels))face.mouth='smile';face.tongue=0;const gx=mix(30,218,v),gy=mix(-262,-318,v),m=more&&more!=d?more:null,z=m?.52:1;const w=m?[rim(m,-1,.9)*z,rim(m,1,.9)*z]:[-84,84];A=[[gx+w[0]+20,gy-4,.3,'flat'],[gx+w[1]-6,gy-8,-.3,'flat']];carry=()=>m?thing(m,gx,gy,z,{T,squash:.3*k}):giftbox(gx,gy,.92,.03*wob(T,1));
    front=()=>{const[X,Y]=glob(gx,gy-90);if(on)for(let i=0;i<5;i++)spark_(X+Math.cos(T+i*1.26)*170*Z(),Y+Math.sin(T+i*1.26)*140*Z(),20+9*wob(T,2,i))}}
  if(does=='climbs'){const f=on?io(cl(u/1.6)):0;px=d?320:540;if(d&&!giant){stands=false;x=800;S=Math.min(S,.95,420/dw);y=700;prop=()=>{for(const X of[640,1010])paint_('#6d4a33',()=>{c.moveTo(X,736);c.lineTo(X+44,736);c.quadraticCurveTo(X+10,770,X,834);c.closePath()},[X,736,X+44,834]);wood_(560,698,640,38,'#a2764c',6);c.fillStyle=grad(0,736,0,770,'rgba(20,8,20,.3)','rgba(20,8,20,0)');c.fillRect(560,736,640,34)}}const LX=px;py-=mix(10,360,f);
    behind=(b=>()=>{if(b)b();for(let i=0;i<9;i++)wood_(LX-166,420+i*136,332,28,'#b88d5c',i);for(const m of[-1,1])wood_(LX+m*176-18,330,36,1330,'#9a6f45',20+m)})(behind);
    const rung=(y0,i)=>{const k=(1660-y0)/272-i*.5,n=Math.floor(k),m=k-n;return[1660-(n+i*.5+io((m-.55)/.45))*272+ -136+30,m>.55?Math.sin((m-.55)/.45*Math.PI):0]}; // A hand or foot stays on its rung until the body is past it.
    feet=[0,1].map(i=>{const[Y,l]=rung(py+60,i),q=loc(px+(i?1:-1)*62,Y-14);return[q[0]*1,Math.max(-190,q[1]+bob())-14*l,0]});for(const i of[0,1]){const[Y,l]=rung(py-430*Z(),i);reach(i,LX+(i?1:-1)*170,Math.max(Y+8,py-660*Z()),.25*(i?-1:1),'grip')}lean=.025*wob(T,1.3)*(on?1:.2);tilt=.05*wob(T,1.3);face.look=face.look||(d?[.8,-.4]:[0,-1]);twist=.2*wob(T,1.3)}
  if(does=='digs'){const v=(T*.9)%1,z=v<.45?io(v/.45):1-io((v-.45)/.55),K=Z(),GX=px+262*K;lean=.08+.13*z;psq=0;sink=16*z;face.tongue=0;const B=[GX+10,FLOOR+(12-130*(1-z))*K],a=[px+(104+24*z)*K,FLOOR-(436-60*z)*K],b=[mix(a[0],B[0],.4),mix(a[1],B[1],.4)];reach(0,...a,.3,'grip');reach(1,...b,-.3,'grip');const n=Math.atan2(B[0]-a[0],B[1]-a[1]);feet=[[-70,-16,0],[96,-16,0]];if(d&&!giant)x=Math.max(x,880),S=Math.min(S,.9,360/dw);
    mid=()=>{tube_(20,()=>{c.moveTo(...a);c.lineTo(...B)},'#a2764c','#4a2f1c','#e2bd8a');G(...a,1,-n,()=>wood_(-36,-22,72,24,'#a2764c',3,10));G(...B,Math.max(.8,K*.85),-n,()=>paint_('#8b939c',()=>{c.moveTo(-54,-60);c.lineTo(54,-60);c.quadraticCurveTo(58,30,0,84);c.quadraticCurveTo(-58,30,-54,-60)},[-54,-60,54,84],()=>{faint_(.5,()=>line(4,()=>{c.moveTo(0,-60);c.lineTo(0,30)},'#e8edf2'));glow(0,90,70,'rgba(90,58,38,.9)')},1.2))};
    prop=()=>{const h=60+110*p;earth_(()=>{c.moveTo(px-330,FLOOR+40);c.quadraticCurveTo(px-215,FLOOR-h*1.6,px-90,FLOOR+40);c.closePath()},[px-330,FLOOR-h,px-90,FLOOR+40])};
    front=()=>{earth_(()=>{c.moveTo(GX-120,FLOOR+96);c.quadraticCurveTo(GX-20,FLOOR+22,GX+70,FLOOR+40);c.quadraticCurveTo(GX+150,FLOOR+22,GX+230,FLOOR+96);c.closePath()},[GX-120,FLOOR+22,GX+230,FLOOR+96],9);for(let i=0;i<7;i++){const m=(T*.9+.5-rnd(i)*.12)%1;if(m<.7)clod_(GX-m*760*K-rnd(i+3)*60,FLOOR-120-1300*m*(1-m*1.15)-rnd(i+6)*90,12+10*rnd(i),10+8*rnd(i+1))}}}
  if(does=='hugs'&&!d){if(duo){const z=TALL(look_(s.with))*duo.s;const m=io((u+.45)/.45),far_=z<Z()*.9||z>Z()*1.1?266:290;px=mix(330,410,m);duo.x=mix(790,410+far_,m);py-=34*Math.sin(m*Math.PI);duo.hug=1;duo.front=z<Z()*.9;lean=.05;tilt=.12;reach(1,duo.x+34,FLOOR-405*duo.s*TALL(look_(s.with)),-.3,'flat',g);reach(0,duo.x-60,FLOOR-330*duo.s*TALL(look_(s.with)),.3,'flat',g);if(on)face.eyes='joy';late=1}else{const v=.5+.5*wob(T,1);pose([[-196+60*v,-470,.4,'open'],[196-60*v,-470,-.4,'open']])}}
  // What is carried is in front of the chest, and the hands are where its edges are.
  const say=()=>({T,alive:s.alive,feels:s.alive?s.thing_feels||'calm':'',talk}),thin=d&&dh>dw*1.25&&(rim(d,1,.72)-rim(d,-1,.72))*.66<64;
  const inArms=(l,foot,cx,v,kind,deep)=>{const z=l/400,Y=foot-dh*z*(1-v),a=rim(d,-1,v)*z,b=rim(d,1,v)*z;A=[[cx+a+deep,Y,.3,kind],[cx+b-deep,Y,-.3,kind]];if(b-a<150&&deep<20)A=[[cx+rim(d,-1,.86)*z+20,foot-dh*z*.1,.3,'flat'],[cx+rim(d,1,.5)*z+4,foot-dh*z*.5,-.3,kind]];carry=()=>thing(d,cx,foot,z,{...say(),r:0,squash:k*.7+(does=='hugs'?.35*wob(T,1.2):0)})};
  if(held&&(does=='holds'||does=='gives')){if(!co&&(!close_||!seat))px=close_?330:430;const l=Math.min(340,({small:220,big:330}[s.size]||330)/Math.sqrt(H)),y0=6*wob(T,.8),up=does=='holds'?-26*k:0;tilt=.05*wob(T,.5);lean=0;
    if(does=='gives'){const v=30*g;if(!['sad','angry','scared'].includes(s.feels))face.mouth='smile';lean=.05*g;inArms(Math.min(l,300),-200+y0,66+v,.7,'grip',8)}
    else if(thin){const z=l/400,X=196,Y=-392+y0+up,v=.72;A=[A[0],[X,Y,-.5,'grip']];if(s.feels=='embarrassed'||s.feels=='disgusted')A[0]=rest[0];carry=()=>thing(d,X+6-rim(d,0,v)*z,Y+dh*z*(1-v),z,{...say(),squash:k*.4})}
    else inArms(l,-300+Math.min(140,dh*l/400*.42)+y0+up,24,dh>dw?.62:.55,'grip',8);face.look=face.look||[.25,.8*(.5+.5*wob(T,.3))]}
  if(held&&does=='hugs'){if(!co)px=close_?330:500;inArms(350,-172,26+8*wob(T,.6),.6,'flat',36);lean=.05*wob(T,.6);tilt=.14+.03*wob(T,.6);hx=-20;hy=-6;shrug=.5;face.tongue=0;face.eyes=face.eyes=='wide'?'wide':'joy';if(face.mouth=='flat')face.mouth='smile'}
  if(held&&does=='eats'){const b=.5+.5*wob(T,1.1),z=(thin?240:200)/400,tall=dh>dw*1.2||dh>dw*.6&&rim(d,1,.05)-rim(d,-1,.05)<dw*.35,cv=tall?.03:.5,nb=s.alive?0:Math.min(2,Math.max(0,Math.floor(T*1.1-.25)-Math.floor((T-u)*1.1-.25))),kid=Q.age=='kid'?-10:0,mx=6+66*(1-b)-(tall?0:nb*15),my=-540-kid+52*(1-b)-(tall?nb*16:0),cx=mx-(tall?rim(d,0,.03):rim(d,-1,cv))*z,foot=my+dh*z*(1-cv),hv=tall?.72:.86;px=close_?330:480;
    A=[[-134,-292,.85,'fist'],[cx+(tall?rim(d,0,hv):mix(rim(d,0,hv),rim(d,1,hv),.45))*z,foot-dh*z*(1-hv)+8,-.7,'grip']];Object.assign(face,b>.6?{mouth:'laugh',puff:0}:{mouth:'puff',puff:.55+.35*wob(T,4.4)},{tongue:0});if(b>.6&&s.feels!='happy')face.mouth='scream';tilt=.06*b;hx=8*b;if(!face.look)face.look=[.5,.7];
    if(co)px=540;carry=()=>{c.save();for(let i=0;i<nb;i++)for(const m of[-22,20]){c.beginPath();c.rect(-900,-1400,1800,1800);tall?c.arc(mx+m,my+2+i*20,25,0,TAU):c.arc(mx-2+i*17,my+m+(i%2)*8,25,0,TAU);c.clip('evenodd')}thing(d,cx,foot,z,say());c.restore()};front=()=>{if(on&&b<.75)for(let i=0;i<6;i++){const v=(T*1.4+i/6)%1,[X,Y]=glob(20+90*v*(rnd(i)-.3)*2,-520+260*v*v);el(X,Y,7*Z(),6*Z(),d.pic?d.tone:d[0].color,3)}}}
  if(held&&does=='throws'){const z=.6,w=io(cl((u+.5)/.42)),f=on?cl(u/.16):0,v=on?cl((u-.35)/.5):0;px=(on?310+40*out(u/.25):310-34*w)-(close_?60:0)+(co?190:0);lean=on?mix(.2,.04,io(v)):-.15*w;twist=on?.7*(1-v):-.6*w;feet=on?v<1?[[-70,-16,.3*(1-v)],[104,-16,0]]:null:w>.02?[[-60,-16,0],[60,-16-50*w,-.25*w]]:null;const h0=[mix(190,176,w),mix(-420,-676,w)],h1=[306,-560],h2=[190,-330],h=on?f<1?[mix(h0[0],h1[0],f),mix(h0[1],h1[1],f)]:[mix(h1[0],h2[0],io((u-.16)/.35)),mix(h1[1],h2[1],io((u-.16)/.35))]:h0;
    A=[[on?mix(170,-150,f):mix(-142,170,w),on?mix(-500,-330,f):mix(-250,-500,w),.3,on?'fist':'open'],[...h,-.25,on&&f>=1?'open':'grip']];const hv=thin?.7:.85,gx=rim(d,0,hv)*z;if(on&&f>=1){thrown=1;const v=u-.16,[X,Y]=glob(h1[0],h1[1]);const o=[px+300*Z(),py-560*Z()],far_=duo?1.9:1; // over the head of whoever stands there
    S=z*Z();S*=1-.25*cl(v);x=o[0]+v*430-gx*S;y=o[1]+dh*S*.4-v*820*far_+v*v*900;r=v*4;q=-.3;stands=false}else carry=()=>G(h[0],h[1]+4,1,mix(thin?1.15:.75,thin?.3:-.3,w)+(on?.5*f:0),()=>thing(d,-gx,dh*z*(1-hv),z,say()))}
  if(td=='hits'&&who&&on){lean=-.3*out(at(t,e,.3));px-=90*out(at(t,e,.3));Object.assign(face,{eyes:'sq',mouth:'scream',tongue:0});A=[[-206,-540,.2,'open'],[206,-560,-.2,'open']];psq=.8*k;carry=mid=null;reach_=[]}
  if(td=='grabs'&&!held&&who&&!more){lean=.16*(on?1:0);if(on){A=[[-190,-600+60*wob(T,3),.3,'open'],A[1]];reach(1,hands[0][0]+10,hands[0][1]-4,-.1,'fist')}}
  if(td=='follows'&&who&&!held){face.look=[-1,.1];tilt=-.08;twist=-.3}
  if(before==true&&does=='stands'){face.look=[.1,-1];A=[[-188,-590+20*wob(T,2),.3,'open'],[188,-590+20*wob(T,2,1),-.3,'open']];hy=6;shrug=.8}
  // Who speaks nods along, and shows it with the hands.
  if(talker>=0&&who&&s.speaker==s.who&&!(co&&s.does=='sleeps')){const f=cl(Math.min(t/.25,(long-t)/.25));face.talk=talker*(.55+.35*Math.abs(hum(T,1.7)));face.tongue=0;tilt+=f*(.045*wob(T,1.15)+.02*wob(T,2.7));hy+=f*(-5+9*wob(T,2.1));hx+=f*5*wob(T,.8);twist+=f*.18*wob(T,.7);if(A&&does=='stands'&&before!=true&&td!='hits'&&td!='chases'&&td!='grabs')A=talks(A,T,f*({scared:.5,sad:.55,tired:.5,embarrassed:.55}[s.feels]||.85))}
  // Two people talk: whoever speaks stresses words with the head and the hands, the other one listens and lets it show.
  if(mine){const b=talker>0?stress(s,T):0;hy+=15*b;lean+=.03*b;face.browY=(face.browY||0)+.45*b;if(does=='stands'&&!carry&&A)A=A.map((m,i)=>[m[0]+(i?14:0)*b,m[1]+24*b,m[2],m[3]])}
  if(hears&&['stands','sits down','holds','hugs'].includes(does)){const v=T/1.25+s.number*.37,n=Math.floor(v),q=v-n,yes=rnd(n+5)>.3,dip=z=>z>0&&z<1?Math.sin(z*Math.PI)**2:0,f=s.feels,on_=cl(t/.3);
    if(f=='angry')tilt+=.02*wob(T,.8),shake_=yes?.22*Math.sin(q*TAU*2)*Math.sin(q*Math.PI):0,lean+=.03;
    else if(f=='sad'||f=='embarrassed'||f=='tired')hy+=on_*(5+16*dip(q/.55)*(yes?1:0));
    else if(f=='scared'||f=='surprised'||f=='disgusted')lean-=.035*on_,hy+=4*dip(q/.4),face.browY=(face.browY||0)+.3*dip(q/.4);
    else hy+=yes?on_*(18*dip(q/.3)+10*dip((q-.3)/.24)):0,tilt+=on_*(.05+.02*wob(T,.31)),lean+=.025*on_}
  if(co&&s.does=='sleeps')Object.assign(face,{eyes:'shut',lid:0,mouth:'flat',look:[0,.4]}),hy+=22+5*wob(T,.35),tilt+=.16,talker_=0;
  if(co&&co.takes&&does=='stands'){const v=back(cl((u-.05)/.4));pose([[84,-352,.3,'open'],[196,-372,-.3,'open']],v*.95);if(u>.3&&!['sad','angry','scared','disgusted'].includes(s.feels))face.mouth='smile'}
  if(co&&co.hug)pose([[70,-340,.6,'flat'],[150,-410,-.3,'flat']],g),tilt+=.12*g,lean+=.05*g,on&&(face.eyes='joy');
  // Walking in and out: the steps are as long as the way, so that no foot slides, and at the end the weight still goes on for a moment.
  if(comes&&!seated&&!bedded&&!down&&!stuck&&!near){const v=t-in1,away=co?co.out+70:px-L_+190;if(v<.5){const r_=away*(1-cl((t-in0)/(in1-in0)))**1.3;px-=r_;step=-r_/(400*Z());amp=1-io((v+.1)/.28);lean+=.05*amp;if(v>-.12)lean-=.05*Math.exp(-(v+.12)*6)*Math.sin((v+.12)*13)}}
  if(s.goes[0]&&!seated&&!bedded&&!down&&!stuck&&!near){const v=t-out0,away=co?co.out+70:px-L_+190;if(v>-.3){const r_=away*cl(v/(out1-out0))**1.35;lean+=.05*Math.sin(cl((v+.3)/.3)*Math.PI);if(v>0){px-=r_;step=r_/(400*Z());way_=-1;amp=io(v/.22);lean-=.05*amp}away_=io((v+.3)/.35)}}
  if(stroll){step=stroll.at??-stroll.left/(400*Z());amp=1-io((stroll.v+.1)/.28);lean+=.05*amp;if(stroll.v>-.12)lean-=.05*Math.exp(-(stroll.v+.12)*6)*Math.sin((stroll.v+.12)*13)}
  if(amp>0){if(floats)amp=0,step=null;else{if(!carry&&A){const m=stride(step,way_).arms;A=A.map((a,i)=>sneak||does=='waves'&&i==waver?a:arm_(a,m[i],amp*(['angry','scared','embarrassed'].includes(s.feels)&&u>0?.6:.92)))}walk=amp;twist=mix(twist,.3*way_,amp)}}
  if(near){const by_=[py,px];ps=(2.35+.2*io(at(t,e,.4)))/H;px=540+(does=='shakes'?14*wob(T,13):0)+dx-(mate?46:0);py=740+640*ps*H-M.hop;lean*=.25;walk=0;feet=null;late=0;psq=does=='stands'?psq*.6:0;if(!['cries','thinks','laughs','calls','shakes','cheers','panics','looks closely','stands'].includes(does)){A=M.body.A;reach_=[];carry=mid=front=null}bedded=down=stuck=seated=0}
  // Where the eyes go: to what happens, or here and there.
  const talks_to=mate&&(hears||mine||s.speaker!='thing'&&!(watch&&watch.away&&u>0)&&!(co?co.thing&&u>0:d&&!held&&u>0)),eyes=()=>{if(mate){const v=dart(T,.7,s.feels=='scared'?.4:.16),h=near?mate.pet?.4:cl((H-tall2)*1.9,-.6,.6):cl((640*Z()-640*mate.tall)/420,-.75,.75),side=talks_to?mate.dir:co?co.side:mate.what,shy=s.feels=='embarrassed'||s.feels=='sad';
    const l=face.look&&!shy?face.look:shy&&!mine&&u>0?[side*((T*.55)%1<.7?-.25:.6),.55]:[side*.85,talks_to?h:co?.05:near?.3:cl((y-dh*S*.5-(py-640*Z()))/420,-1,1)],z=[cl(l[0]+v[0],-1,1),cl(l[1]+v[1],-1,1)];return away_?[mix(z[0],-.9,away_),mix(z[1],0,away_)]:z}
    const[X,Y]=near?[540,740]:glob(hx,-640+hy),v=dart(T,s.feels=='scared'?2.6:.8,s.feels=='scared'?.45:s.feels=='calm'||s.feels=='happy'?.28:.12),n=d&&!(held&&!thrown)&&!(giant&&does=='points');const l=face.look||(n?[near?.8:cl((x-X)/330,-1,1),near?.45:cl((y-dh*S*.5-Y)/420,-1,1)]:duo?[u>0||duo.talk?.8:.1,0]:[0,0]);return face.look?l:[cl(l[0]+v[0],-1,1),cl(l[1]+v[1],-1,1)]};
  if(!near)({lean,psq,tilt,twist,hy,q,r,A}=FORM.sway({lean,psq,tilt,twist,hy,q,r,A},u,!reach_.length&&!carry&&!mid&&!late&&does!='climbs'));
  // the camera
  if(!co){if(s.cut)c.translate(540,860),c.scale(...[0,0].fill(1+.05*(1-out(t/1.3)))),c.translate(-540,-860);const fx=flip?1080-focus:focus,fy=close?760:900;
  const z={'push in':mix(1,1.12,io(p)),'zoom in':mix(1,1.42,io(at(t,e,.35))),'zoom out':mix(who&&d&&!held?1.22:1.5,1,out(at(t,e-.2,.6))),still:1.04+.02*wob(T,.1)}[cam_]||mix(1,1.1,io(p));
  cam(mix(540,fx,.5),mix(800,fy,z>1.2?.5:0),watch||duo&&does=='falls'?1+(z-1)*.15:wide||more?1+(z-1)*.45:z,shake*(.25+k)+({explodes:60,falls:22,hits:46,breaks:40}[td]||0)*k+({falls:34,jumps:14}[does]||0)*k,T);
  // Behind the actors everything has a softer line, and light air in front of it.
  PEN=s.night?'#120f2c':'#6b5470';DARK=s.night&&s.place!='space'&&s.place!='nowhere'&&s.place!='sea'?1:0;(PLACES[s.place]||PLACES.nowhere)(T,s.night,k);c.globalAlpha=1;PEN=INK;DARK=0;
  c.fillStyle=s.night?'rgba(30,24,80,.10)':'rgba(255,250,235,.16)';c.fillRect(-300,-300,1700,2500);if(s.look||s.turns_back||typeof brush=='object'&&brush.keep)brush.behind()}
  const plain=c.getTransform();if(flip){MIR=1;c.save();c.translate(1080,0);c.scale(-1,1)}
  if(watch){c.save();c.translate(watch.ox,FLOOR*(1-watch.F));c.scale(watch.F,watch.F)}
  if(near){person_();if(front)front();if(d)thing(d,925,1050,.62,{T,around,alive:s.alive,feels:s.alive?s.thing_feels||'calm':'',r:.08*wob(T,.7),squash:.6*k,talk})}
  else{
    const shown=before!='alone';
    if(prop)prop();if(bedded)bed();
    if(who&&giant)drawThing();
    if(behind)behind();
    if(s.crowd&&!close)crowd_(s.crowd);
    if(duo&&!close&&!duo.left&&!duo.front&&!tug)second();
    if(who&&!close&&before!='gone'&&!bedded&&!late&&!(tug&&duo))person_();
    if(more&&td!='swallows'&&!onto&&!['gives','pushes','pulls'].includes(does)){ // The second thing stands beside the first, not under the words.
      if(giant)G(0,0,1,0,()=>{const X=duo?540:830;ground(X,FLOOR+40,130);thing(more,X,FLOOR+40,.8,{T,squash:.4*k})});
      else if(!seat){const X=who?held||turned?880:548:turned?790:290,Y=floats?by+20*wob(T,.4,1):by;if(!COUNTER[s.place]&&!floats&&stands===false&&!bedded)stand(X,Y,280);else if(stands)stand(X,Y,who?240:300);thing(more,X,Y,who?.6:.9,{T,squash:.4*k,r:.03*wob(T,.7),alive:s.also_alive,feels:s.also_feels||'calm',around:s.also_alive&&(who||turned)&&RIGHTWARD.test(s.also)})}
      else thing(more,duo?470:560,1340,.45,{T,squash:.4*k})}
    if(d&&!(who&&giant)&&!(held&&!thrown)&&!behind&&shown){if(stands){const tw=Math.max(300,Math.min(close?760:560,dw*S+70));stand(x,by,more&&who?Math.min(tw,360):tw)}else if(!floats&&!COUNTER[s.place]&&!close&&!giant&&!bedded&&td!='flies in'&&td!='hits'&&!held)ground(x,FLOOR+6,dw*S*.42*(1-cl((FLOOR-y)/1300)));drawThing()}
    
    if(more&&!onto&&(does=='pushes'||does=='pulls'))thing(more,x,y-dh*S*.96,.6,{T,r:.05*wob(T,2)}); // riding on top
    if(does=='climbs'&&behind&&d&&!giant)drawThing();
    if(Array.isArray(onto))thing(more,onto[0]+40,onto[1],.6,{T});
    if(hands&&!held&&a>0&&shown)rubber(d,x,y,S,hands);
    if(more&&td=='swallows'){const f=cl((u+.1)/.45),g_=f*f*(3-2*f);if(f<1)thing(more,mix(who?430:200,x,g_),mix(1500,y-190*S,g_)-260*Math.sin(Math.PI*g_),.62*(1-.8*g_),{T,r:5*g_})}
    if(tug&&duo)person_(),second();else if(duo&&!close&&duo.left)second();if(late&&!close)person_();if(duo&&duo.front){second();person_(reach_.map(([X,Y])=>[X,Y]))}if(front)front();if(prop&&before=='gone')prop();
    if(s.crowd&&who&&book[s.crowd.lead]){const m=book[s.crowd.lead],[w_,h_]=size(m),[X,Y]=glob(hx,topOf(Q)+34+hy);thing(m,X,Y,Math.min(250/w_,260/h_)*ps*H,{T,feels:'calm',r:lean+tilt*.6})}
    if(s.sings=='who'&&who){const[X,Y]=glob(120,-760);notes_(X,Y,T)}else if(s.sings&&d&&a>0)notes_(x+dw*S*.2,y-dh*S*.82,T);
    if(!close&&!co&&FRONT[s.place]&&!['locks the door','knocks','climbs','digs','pushes','pulls'].includes(does)){c.save();c.setTransform(plain);MIR=0;FRONT[s.place](T,s.night,k);c.restore();MIR=flip?1:0}
    if(td=='hides'&&!close&&!held){const tw=Math.max(320,420*S);crate_(x,by+10,tw,FLOOR-by,4)}
    if(stuck){const L=px-250,R=px+250,B=1080;basket_(L,R,B,500);person_([[L+100,B-6],[R-100,B-6]])}
    if(down){const B=BOX;crate_(px,B,600,580);if(on)person_([[px-185,B-4],[px+185,B-4]])}}
  if(watch)c.restore();if(flip){c.restore();MIR=0}if(co)return;
  // The notes of a song: they come out of whoever sings, sway and fade.
  function notes_(X,Y,T){const cols=['#ffd23c','#ff7aa8','#7fd4ff','#b4f07a'];for(let i=0;i<6;i++){const v=(T*.42+i/6)%1,z=rnd(i+3)*2-1,w=30+12*rnd(i);G(cl(X+z*230*v+26*Math.sin(T*2+i*2),60,1020),Math.max(330,Y-430*v),(.7+.7*v),.22*Math.sin(T*2.2+i),()=>{c.globalAlpha*=Math.min(1,v*6)*Math.min(1,(1-v)*2.6);const q=cols[i%4],two=i%3==1,f=e=>{c.save();c.strokeStyle=INK;c.fillStyle=e?INK:q;const n=e?7:0;for(const m of two?[0,62]:[0]){c.save();c.translate(m,0);c.rotate(-.35);c.beginPath();c.ellipse(0,0,w*.62+n,w*.44+n,0,0,TAU);c.fill();c.restore();c.fillRect(m+w*.42-n,-100-n,10+2*n,98+n)}if(two)c.fillRect(w*.42-n,-104-n,72+2*n,20+2*n);else{c.beginPath();c.moveTo(w*.42-n,-104-n);c.quadraticCurveTo(w*.42+58+n,-74,w*.42+38+n,-26+n);c.quadraticCurveTo(w*.42+36,-62,w*.42-n,-66+n);c.fill()}c.restore()};f(1);f(0)})}}
  // only: just these places of the person once more, in front of what stands before them.
  function person_(only){const look=eyes(),f={...face,look,look_:look,tilt,t:T,...(mate?{late:co?1.3:0,yaw:mix(cl(look[0]*.75+shake_,-1,1),way_<0?-1:step!=null?.8:0,step!=null?Math.max(amp,away_):0)}:step!=null||away_?{yaw:mix(0,way_<0||away_?-1:.8,Math.max(amp,away_))}:{})};face.look_=look;
    if(A&&!only)A=A.map((m,i)=>{const w=reach_[i];if(!w)return m;return arm_(m,[...loc(w[0],w[1]),w[2],w[3]],w[4])});
    const W_=c.getTransform(),held=carry||mid?()=>{if(carry)G(0,bob(),1,0,carry);if(mid){c.save();c.setTransform(W_);mid();c.restore()}}:null;
    const draw=()=>{if(!only&&!near&&!floats&&!seated&&!down&&!stuck&&!seat&&does!='climbs'&&!(co&&co.bed))ground(px,FLOOR+8+(does=='falls'?py-FLOOR:0),(does=='falls'&&on?330:150)*ps*Math.min(1,H)*(1-cl((FLOOR-py)/900)));people(s.who,px,py,ps,{t:T,walk,...(step!=null?{step,dir:way_}:{}),lean,...(A?{arms:A}:{}),feet,sit:seated,sink,squash:psq,hx,hy,shrug,chest,twist,breathe,held,face:f})};
    if(only)return inside(()=>only.forEach(([X,Y])=>{c.moveTo(X+58*H,Y);c.arc(X,Y,58*Math.sqrt(H),0,TAU)}),draw);if(seated)armchair(px,FLOOR,CHAIR,CHAIR==1.22?290:361,draw);else if(down)inside(()=>c.rect(-300,-300,1700,1700),draw);else if(stuck)inside(()=>c.rect(-300,-300,1700,1860),draw);else draw();
    if(held&&does=='hugs'||duo&&duo.hug&&on)for(let i=0;i<5;i++){const v=(T*.45+i/5)%1;G(px+(duo&&duo.hug?125:0)+(i%2?1:-1)*(190+60*i%170)*Z(),py-(420+620*v)*Z(),(1-v*.6)*1.5,.2*wob(T,.7,i),()=>faint_(Math.min(1,(1-v)*2.5)*.9,heart_))}
    const hy_=py-640*Z();if(does=='cries'&&!near)for(const m of[-1,1])for(let i=0;i<4;i++){const v=(T*1.1+i/4)%1;tear_(px+m*(96+130*v)*Z(),hy_+(30-60*v+v*v*600)*Z(),12*Z())}
    if(does=='sleeps')zzz(px+130,hy_-90,T);if(does=='runs'||td=='chases')speed(t,'rgba(255,255,255,.2)',16);if(does=='thinks'&&!near){const X=cl(px+(d&&!giant?150:220),230,850),Y=py+(topOf(Q)-140)*Z();for(const[a_,b,m]of[[-100,176,16],[-66,128,24]])el(X+a_+2,Y+b+3,m+2,m*.9+2,'#a9b6cc',0),el(X+a_,Y+b,m,m*.9,'#f7f9fd',0);G(X,Y,1+.03*wob(T,.8),0,()=>{thought_(0,0,1.45);if(more)thing(more,0,86,.4,{T});else big('?',0,10,140,'#5f6f94',.1*wob(T,1),0)})}}
  // The whole town, behind whoever is in front: all of them do the same thing at once, and all of them have the same thing.
  function crowd_(C){const d=book[C.thing],[w,h]=d?size(d):[1,1],go=C.way=='runs'||C.way=='walks',spots=s.with?[70,1010,300,1000]:who?[130,950,345,745]:[205,875,425,660];
    [...C.who.keys()].reverse().forEach(i=>{const q=look_(C.who[i]),z=TALL(q),far=i>1,up=far?(who?120:95):0,sc=who?(far?.8:.92):(far?1:1.16),X=spots[i]+(go?mix(-70,70,p):0),t_=T+(C.way=='dances'||C.way=='jumps'?0:i*.31),m=mood('calm',C.feels,t_,2,q.skin),b=m.body,f=m.face;
      const hop=C.way=='jumps'?120*Math.abs(wob(T,.9)):C.way=='dances'?34*Math.abs(wob(T,1.7)):0,Y=FLOOR-up-hop,walk=C.way=='runs'?1.6:C.way=='walks'?1:0,hands=C.where=='in the hands'&&C.way!='points';let A=b.A;
      if(C.way=='dances')A=[[-185,-560+150*wob(T,1.7),.3,'open'],[185,-560-150*wob(T,1.7),-.3,'open']];
      if(C.way=='points')A=X<540?[[-130,-262,-.2,'rest'],[205,-500,.1,'open']]:[[-205,-500,-.1,'open'],[130,-262,.2,'rest']];
      if(C.way=='runs')A=[[-150,-600+30*wob(T,5,i),.3,'open'],[176,-620+30*wob(T,5,i+1),-.3,'open']];
      if(hands)A=[[-92,-440,.5,'grip'],[92,-440,-.5,'grip']]; // High enough to be seen above the words.
      f.look=C.way=='stares'||C.way=='points'?[cl((540-X)/260,-1,1),.1]:f.look||[cl((540-X)/500+.3*wob(T,.4,i),-1,1),0];
      const s_=sc*z,lean=C.way=='runs'?.13:(b.lean||0)+(C.way=='dances'?.07*wob(T,.85):0);if(!floats)ground(X,FLOOR-up+8,140*sc*Math.min(1,z)*(1-hop/500));
      people(C.who[i],X,Y,sc,{t:t_,walk,lean,...(A&&!(walk==1&&!hands)?{arms:A}:{}),sink:b.sink,hx:b.hx,hy:b.hy,shrug:b.shrug,chest:b.chest,twist:b.twist,breathe:b.breathe,face:{...f,look_:f.look,tilt:b.tilt,t:t_}});
      const shine=(x_,y_)=>{if(C.glows){c.save();c.globalCompositeOperation='screen';glow(x_,y_,250*s_*(1+.08*wob(T,.7,i)),'rgba(150,235,255,.85)');c.restore()}};
      if(d&&C.where=='on the head'){const top=topOf(q);shine(X,Y+(top-90)*s_);thing(d,X-Math.sin(lean)*top*s_,Y+(top+34)*s_,Math.min(250/w,260/h)*s_,{T:t_,feels:'calm',r:lean+.05*wob(T,1.1,i)})}
      if(d&&hands)shine(X,Y-450*s_),thing(d,X,Y-352*s_,Math.min(230/w,250/h)*s_,{T:t_,feels:'calm',r:.04*wob(T,1.1,i)})})}
  // The second person is played by the same rules as the first one, turned around so that the two face each other, and feels something a moment later.
  function second(){const m=duo.turn,X=px-duo.x,far_=Math.abs(X),th=d&&!held&&!floats?[540+(x-duo.x)*(m?-1:1),y-dh*S*.5]:null;c.save();c.translate(duo.x,duo.y-FLOOR);if(m){c.scale(-1,1);MIR^=1}c.translate(-540,0);
    second_(t,T,p,w,{e:e+((s.with_does||'stands')=='stands'?.14:0),s:duo.s,small:duo.small,far:duo.far,flee:duo.flee,both,bed:bedded,joint:joint&&JOINT[does],turned:m,waved:does=='waves',rope:!d,hold:hold.map(([X,Y])=>[540+(X-duo.x)*(m?-1:1),Y-duo.y+FLOOR]),dir:both||duo.flee?-1:1,tall:Z(),at:540+far_,out:(m?R_-duo.x:duo.x-L_)+190,thing:th,side:th?Math.sign(th[0]-540):1,hug:duo.hug,takes:does=='gives'&&(d?held:!s.mood)});
    if(m)MIR^=1;c.restore();NOW=s}
  // Asleep: the head on the pillow, and the thing at the other end of the bed.
  function bed(){const Y=1110,br=8*wob(T,.35),hs=.98*Math.sqrt(H),wake=on&&(s.feels=='scared'||s.feels=='surprised');ground(540,FLOOR+14,640);for(const X of[40,980])wood_(X,Y+100,60,FLOOR-Y-100,'#6b4630',X);wood_(10,770,92,700,'#7a5236',3,22);
    paint_('#d9d3c6',box_(70,Y-10,970,120,30),[70,Y-10,1040,Y+110],()=>faint_(.3,()=>line(2,()=>{for(let i=0;i<9;i++){c.moveTo(100+i*110,Y-10);c.quadraticCurveTo(110+i*110,Y+50,100+i*110,Y+110)}},'#8a8478')));wood_(30,1180,1020,210,'#8d6240',7);
    G(250,Y-70,1,-.08,()=>paint_('#eef0f4',()=>{c.moveTo(-160,-50);c.quadraticCurveTo(10,-84,170,-52);c.quadraticCurveTo(196,10,172,82);c.quadraticCurveTo(0,104,-164,84);c.quadraticCurveTo(-190,10,-160,-50)},[-170,-70,190,110],()=>{glow(30,20,150,'rgba(90,100,130,.5)');faint_(.3,()=>line(3,()=>{c.moveTo(-150,-40);c.quadraticCurveTo(-110,-10,-96,20);c.moveTo(160,70);c.quadraticCurveTo(130,50,116,20)},'#8a93a8'))},.7));
    G(278,Y-128+(1-hs)*90,hs,-.2+.02*wob(T,.35),()=>head(0,0,1,{...face,...(wake?{eyes:'wide',lid:0,mouth:s.feels=='scared'?'scream':'o'}:{eyes:'shut',lid:0,mouth:s.feels=='happy'?'smile':wob(T,.35)>0?'o':'flat',browL:-.2,browR:-.2,browY:.3*wob(T,.35),tear:0,cry:0,frown:0}),look:d?[.8,-.1]:[0,0],tongue:0,sweat:wake?face.sweat:0,t:T},Q));
    paint_('#4c6d9c',()=>{c.moveTo(350,Y+120);c.quadraticCurveTo(372,Y-40-br,560,Y-62-br);c.quadraticCurveTo(700,Y-80-br,820,Y-30);c.quadraticCurveTo(1030,Y-26,1060,Y+60);c.lineTo(1064,Y+260);c.quadraticCurveTo(960,Y+290,860,Y+268);c.quadraticCurveTo(720,Y+296,600,Y+270);c.quadraticCurveTo(480,Y+290,360,Y+256);c.closePath()},[350,Y-90,1064,Y+290],()=>{for(let i=0;i<7;i++)faint_(.35,()=>line(9+4*(i%2),()=>{const X=520+i*84;c.moveTo(X,Y-60+20*(i%3)-br);c.quadraticCurveTo(X+50*(i%2?1:-1),Y+90,X+20,Y+280)},i%2?'#2f4a72':'#86a5cc'));faint_(.25,()=>line(2,()=>{for(let i=0;i<15;i++){c.moveTo(340+i*52,Y-100);c.lineTo(340+i*52,Y+300)}for(let j=0;j<8;j++){c.moveTo(340,Y-70+j*48);c.lineTo(1070,Y-70+j*48)}},'#dce8f6'))});
    paint_('#e9edf4',()=>{c.moveTo(350,Y+120);c.quadraticCurveTo(372,Y-40-br,520,Y-62-br);c.quadraticCurveTo(462,Y+50,474,Y+262);c.quadraticCurveTo(420,Y+276,358,Y+256);c.closePath()},[350,Y-60,520,Y+262],()=>faint_(.3,()=>line(5,()=>{c.moveTo(470,Y-50);c.quadraticCurveTo(410,Y+60,420,Y+260)},'#8a93a8')),.8);if(!(on&&s.feels=='scared'))zzz(330,Y-330,T)}
  function drawThing(){const o={T,around,gulp,alive:s.alive,feels:s.thing_feels||'calm',talk,r,squash:q,flat:flat_,...(td=='sits in your chair'||td=='hides behind'?{look:[-.9,.1]}:{})};
    if(stink)smoke(x,y-300*S,T,7,'#8fbf3a',.9);if(puddle)el(x,by,260*S*puddle,34*puddle,d.pic?d.tone:d[0].color);
    if(boom>=0){if(boom<.9){ball(x,y-190*S,(120+330*out(boom/.5))*S*.75,T);}smoke(x,y-100,T,8,'#4a4458',1.4)}
    if(td=='breaks'&&on&&d.pic){const[X,Y,w,h]=d.box,k=400/Math.max(w,h)*S,n=3;for(let i=0;i<n*n;i++){const e=i%n,f=i/n|0,v=rnd(i)*TAU;G(x+(e-1)*w*k/n+Math.cos(v)*u*520,y-(n-f-.5)*h*k/n+Math.sin(v)*u*400+u*u*1100,1,u*5*(i%2?1:-1),()=>c.drawImage(d.pic,X+e*w/n,Y+f*h/n,w/n,h/n,-w*k/n/2,-h*k/n/2,w*k/n,h*k/n))}}
    else if(td=='breaks'&&on)d.forEach((h,i)=>{const v=rnd(i)*TAU,o2={...h};G(x+Math.cos(v)*u*620,y-180*S+Math.sin(v)*u*500+u*u*900,S*.9,u*6*(i%2?1:-1),()=>shape({...o2,x:0,y:0}))});
    if(a>0){const m=FORM.nudge(s.thing);thing(d,x+m.x,y+m.y,S,m.r?{...o,r:r+m.r}:o);for(let i=0;i<many;i++){const[mx,my]=[[960,560],[700,600],[130,420],[420,380],[960,240],[700,300],[130,180],[420,150],[960,1560],[660,1560],[110,1560]][i];thing(d,mx,my+20*wob(T,.8,i),.5*back(cl(u*9-i)),{...o,r:.12*wob(T,.9,i)})}}
    if(burn){fire(x,y-20,330*S*burn,460*S*burn,T);glow(x,y-200,600,'rgba(255,150,40,.4)')}
    if(splash>=0&&splash<1.6)drops(x,y-200*S,splash,22,900,{g:1500});if(td=='hits'&&k>.1)for(let i=0;i<6;i++){const v=i/6*TAU;spark_(px+150+Math.cos(v)*220*(1.2-k),900+Math.sin(v)*220*(1.2-k),50*k+8)}
    if(td=='glows'&&on){c.save();c.globalCompositeOperation='screen';glow(x,y-190*S,520*S*g,'rgba(255,240,150,.85)');c.restore()}if(td=='falls')puff(x,by,u)}
  c.setTransform(1,0,0,1,0,0);if(boom>=0&&boom<.12)flash(.7*(1-boom/.12));
  if(s.shout){const n=s.shout.length;c.save();big(s.shout,540,270,Math.min(210,1260/Math.max(4,n))*back(at(t,e,.25))*(1+.02*wob(T,3)),'#ffe100',-.05+.015*wob(T,2),30);c.restore()}
  FORM.use();flat();if(!co){if(s.look)brush.over(s.look,T,s.number+' '+t.toFixed(3),s.turns_into?io(t/.6):1);else if(s.turns_back&&t<.5)brush.over(s.turns_back,T,s.number+' '+t.toFixed(3),1-io(t/.5));vig(s.night&&!s.look?.4:s.look?.1:.22)}else vig(s.night?.4:.22); // A dream begins in the usual look and turns into its own.
  FORM.over(s,t,T,long);
  if(s.cut&&s.number&&!s.change)curtain(s.cut,t/(s.cut=='wipe'?.42:.5),0);if(s.cut_next&&!s.change_next)curtain(s.cut_next,(t-long+.3)/.3,1);
  if(s.caption)card(s.caption,t,long)}}
// The last picture of a shot once more, for the way from one scene to the next.
function earlier(n){const L=TL[n],l=L.end-L.start,t=Math.max(0,l-1/30);c.save();flat();SHOTS[n](t,L.start+t,cl(t/l),(w,d=0)=>{const q=L.words.find(z=>z[0].toLowerCase().replace(/[^a-z']/g,'').startsWith(w));return q?q[1]-L.start:d});c.restore()}
// Between two scenes, k = 0..1. A fade goes through black; for a wipe three bands run across, which cover the old picture (closing) and then uncover the new one.
function curtain(kind,k,closing){k=cl(k);if(kind=='fade'){const a=closing?io(k):1-io(k);if(a>.004){c.fillStyle=`rgba(8,4,16,${a})`;c.fillRect(0,0,W,H)}return}
  if(closing?k<=0:k>=1)return;const lean_=260;[['#ffd83b',0],['#e8432e',.1],[INK,.2]].forEach(([q,d],i)=>{const v=io((k-(closing?d:.2-d))/.8),X=mix(-lean_,W+lean_,v);c.fillStyle=q;c.beginPath();if(closing){c.moveTo(-9,0);c.lineTo(X+lean_/2,0);c.lineTo(X-lean_/2,H);c.lineTo(-9,H)}else{c.moveTo(W+9,0);c.lineTo(X+lean_/2,0);c.lineTo(X-lean_/2,H);c.lineTo(W+9,H)}c.closePath();c.fill()})}
// A card at the top of the picture, above all heads: it drops in, stays for a second and a half and goes up again.
function card(text,t,long){text=String(text).slice(0,24);const stay=Math.min(1.75,long-.25),k=t<stay?back(cl((t-.06)/.34)):1-io((t-stay)/.22);if(k<=0||!text)return;c.save();c.translate(540,mix(-130,236,k));c.rotate(-.02+.012*Math.sin(t*2.1));let z=88;const font=()=>c.font=`italic 700 ${z}px Georgia, "Palatino Linotype", "DejaVu Serif", "Liberation Serif", serif`;font();const wide=c.measureText(text).width;if(wide>800)z*=800/wide,font();const w=Math.min(800,wide)/2+58,h=70;
  c.fillStyle='rgba(18,8,30,.35)';c.beginPath();c.roundRect(-w+8,-h+14,2*w,2*h,20);c.fill();rr(-w,-h,2*w,2*h,20,'#fff4d6',9);c.lineWidth=4;c.strokeStyle='#d9a94e';c.beginPath();c.roundRect(-w+15,-h+15,2*w-30,2*h-30,11);c.stroke();
  c.textAlign='center';c.textBaseline='middle';c.fillStyle=INK;c.fillText(text,0,4);c.restore()}

const PICTURES={};
// At the end of a story its hero waves, and not a stranger. That can be an animal.
function goodbye(s,t,T,p,book){cam(540,800,1+.06*io(p),0,T);PLACES.nowhere(T,0,0);if(s.look)brush.behind();const told=/^(the end|to be continued)\b/i.test(s.end),pet=told&&s.thing&&book[s.thing];if(pet)thing(pet,540,1620-30*Math.abs(wob(T,1.4)),1.9,{T,alive:true,feels:'happy'});else people(told?s.who:'you',540,1760,1.15/(told?TALL(look_(s.who))**.5:1),{t:T,chest:.6,arms:[[-172,-660+26*wob(T,2),.1,'wave'],[172,-660+26*wob(T,2,1),-.1,'wave']],face:{...FEEL.happy,mouth:'laugh',t:T,look:[0,-.5]}});
  // A story ends like a storybook: no button, only the two words between two flourishes.
  if(/^(the end|to be continued)\b/i.test(s.end)){const v=io(cl(t/.7)),y=470+6*wob(T,.3);c.save();c.globalAlpha=v;c.translate(540,y);c.scale(.94+.06*v,.94+.06*v);c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';c.font='italic 700 190px Georgia, "Palatino Linotype", "DejaVu Serif", "Liberation Serif", serif';const text=/^to be/i.test(s.end)?'To be continued':'The End',z=Math.min(1,860/c.measureText(text).width);c.scale(z,z);c.strokeStyle=INK;c.lineWidth=30;c.strokeText(text,0,0);c.fillStyle='#fff4d6';c.fillText(text,0,0);
    const l=io(cl((t-.25)/.8));for(const[e,w]of[[INK,20],['#ffd23c',8]]){c.strokeStyle=e;c.lineWidth=w;c.lineCap='round';for(const m of[-1,1])for(const f of[-1,1]){c.beginPath();c.moveTo(m*34,f*170);c.bezierCurveTo(m*(34+90*l),f*(170+34*l),m*(34+170*l),f*(170-34*l),m*(34+290*l),f*170);c.stroke()}}c.restore();for(const f of[-1,1])star(540,y+f*170*z,30*l,'#ffd23c',.06*wob(T,.5));vig(.3);return}
  const g=back(cl(t/.3)),pic=PICTURES[s.picture];G(540,350,g,0,()=>{if(pic){el(0,0,190,190,'#fff',14);c.save();c.beginPath();c.arc(0,0,180,0,TAU);c.clip();c.drawImage(pic,-180,-180,360,360);c.restore()}else star(0,0,170,'#ffd83b',T)});
  big(s.end,540,640,Math.min(110,1500/Math.max(5,s.end.length))*g,'#fff');const b=1+.05*wob(T,1.5)-.12*hit(t,.7,.3);if(s.end!='SUBSCRIBE')G(540,790,b,0,()=>{rr(-270,-62,540,124,62,'#e8432e',12);big('SUBSCRIBE',0,4,72,'#fff')});vig(.2)}
// ---- a sheet from the sketchbook, for looking at it ----
function sheet(d,alive){flat();c.fillStyle='#ffffff';c.fillRect(0,0,W,H);thing(d,540,1300,2.1,{T:0,alive,feels:'calm'})}
// What a shot has to know of those around it: how everybody felt before, who already stands on the left, and how the next scene begins. Shots that come one by one can be given again, all of them so far.
function scenes(shots){let side={},things={},place='';shots.forEach((s,i)=>{const b=shots[i-1]||{},was=n=>!n||n=='nobody'?'calm':b.who==n?b.feels:b.with==n?b.with_feels||'calm':'calm',real=n=>n&&n!='nobody';s.number=i;s.was=was(s.who);s.with_was=was(s.with);s.cut_next=(shots[i+1]||{}).cut||'';s.turns_into=!!s.look&&i>0&&(b.look||'')!=s.look&&!s.cut;s.turns_back=!s.look&&b.look&&!s.cut&&!s.end?b.look:'';
  if(s.place!=place||s.cut)side={},things={},place=s.place;s.flip=s.turned=false;
  // -1 = stands on the left, 1 = on the right. Where the two were before counts, and otherwise who is on the left. Two things beside each other keep their places as well.
  if(real(s.who)&&real(s.with)&&s.with!=s.who){s.flip=(side[s.who]||0)-(side[s.with]||0)>0;side[s.who]=s.flip?1:-1;side[s.with]=-side[s.who]}
  if(s.thing&&s.also){s.turned=(things[s.also]||0)-(things[s.thing]||0)>0;things[s.thing]=s.turned?-1:1;things[s.also]=-things[s.thing]}})}
window.open_=async job=>{SHOTS.length=0;for(const[n,d]of Object.entries(job.book||{})){if(d.art)try{await outline_art(d)}catch(e){delete job.book[n];continue} if(d.pic||d.length)feel_out(d)}for(const s of job.shots)if(s.picture){const i=new Image();i.src=s.picture;await i.decode();PICTURES[s.picture]=i}FORM.take(job.own);scenes(job.shots);FORM.plan(job.shots);job.shots.forEach(s=>{const f=play(s,job.book);f.hold=FORM.hold(s.look,s.look?brush.hold(s.look):1);f.even=!!FORM.of(s.look);SHOTS.push(f)});start(job.timeline)};
