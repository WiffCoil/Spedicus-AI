// The head of a person on the drawn stage: skull, skin and face. Hair and hats are in hair.js.
const SKIN='#ffc9a0',LOOKS=WHO;  // See people.js.
// How wide the skull is to each side, and where it begins and ends, for the hair and hats.
const SKULL=(q={})=>({w:q.age=='kid'||q.build=='round'||q.build=='broad'?143:140,top:-150,chin:q.age=='kid'?147:q.age=='old'?160:152});
// head(x, y, size, face, look): about 280 wide and 300 high around (x,y). look = an entry of WHO, where anything may be missing. face, everything may be left out:
//   eyes: open wide shut half sq joy      look: [x,y] -1..1       mouth: o scream flat smile smirk grit wob puff laugh
//   brow: -1 (worried) .. 1 (angry)       lid: 0..1 how far the upper lids hang (for half and open)
//   red, puff, sweat, cry: 0..1           squash, fly (hair in the wind), tilt, t (time), skin (another color for now)
// and for more expression:
//   browL, browR: like brow, for the one on the left and on the right of the picture      browY: -1..1 both lower or higher
//   talk: 0..1 speaks this loud: the mouth keeps moving, with the corners of the feeling in mouth
//   pupil: size, 1 = as always (.6 shock, 1.4 love)      cheek: 0..1 pushed up under the eyes, a true smile
//   yaw: -1..1 the head turns to the left or right      late: this many seconds, so that two people do not blink together
//   tear: 0..1 water in the eyes      frown: 0..1 creases over the nose, corners of the mouth down      tongue: 0..1 sticks out
let head;{
const KEEP=new Map(),num=(q,or)=>/^#[0-9a-f]{6}$/i.test(q)?q:or;
const tn=(q,k)=>{const n=q+k;let r=KEEP.get(n);if(!r){const v=parseInt(q.slice(1),16),to=k<0?[46,16,44]:[255,250,232],m=Math.abs(k);r='#'+[v>>16,v>>8&255,v&255].map((a,i)=>Math.round(mix(a,to[i],m)).toString(16).padStart(2,'0')).join('');if(KEEP.size>900)KEEP.clear();KEEP.set(n,r)}return r};
const sum=q=>{const v=parseInt(q.slice(1),16);return((v>>16)*.3+(v>>8&255)*.59+(v&255)*.11)/255};
const Z=(fill,w,ink,f)=>{c.beginPath();f();if(fill){c.fillStyle=fill;c.fill()}if(w){c.lineWidth=w;c.strokeStyle=ink;c.lineJoin=c.lineCap='round';c.stroke()}};
const oval=(x,y,a,b,fill,w=0,ink)=>Z(fill,w,ink,()=>c.ellipse(x,y,Math.max(0,a),Math.max(0,b),0,0,TAU));
const faint=(a,f)=>{c.save();c.globalAlpha*=a;f();c.restore()},two=f=>{f(-1);f(1)};
const soft=(x,y,a,b,col,k)=>k>0&&G(x,y,[a/100,b/100],0,()=>glow(0,0,100,col,k));
const round=(q,x=-50,y=-70,r=250)=>{const g=c.createRadialGradient(x,y,r*.1,x,y,r);g.addColorStop(0,tn(q,.24));g.addColorStop(.5,q);g.addColorStop(1,tn(q,-.24));return g};
const felt=(q,x=170)=>{const g=c.createLinearGradient(-x,-60,x,60);g.addColorStop(0,tn(q,.24));g.addColorStop(.42,q);g.addColorStop(1,tn(q,-.3));return g};
const CAP=/^(cap|straw|helmet|chef|beanie|top|wizard|pirate|cowboy|police|fire|crown)$/;
// The mouth: half width, opening, corners up or down, how round it is.
const MOUTH={o:[23,56,0,1],scream:[52,76,-12,.55],laugh:[68,64,15,0],smile:[57,42,14,0],smirk:[42,0,9,0],flat:[31,0,0,0],grit:[56,38,-9,.6],wob:[46,0,-13,0],puff:[13,0,-3,0]};
// Speech: how wide, how open and how round, one after the other.
const SAY=[[1,.95,.25],[1.15,.42,0],[.52,.9,1],[.86,0,0],[1,.3,.2],[.95,.68,.4],[.45,.5,1]];
const says=t=>{const n=Math.floor(t*8.5),k=io((t*8.5-n)*1.5),a=SAY[Math.floor(rnd(n+3)*6.99)],b=SAY[Math.floor(rnd(n+4)*6.99)];return a.map((v,i)=>mix(v,b[i],k))};
const IRIS=['#4b93c9','#5d9c58','#9a6433','#6d87a8','#3f9a94'];
head=(x,y,s,f,q)=>{q=q||LOOKS.you||{};f=f||{};const t=f.t||0,L=f.look||[0,0],X=[].concat(q.extras||[]),has=n=>X.includes(n),kid=q.age=='kid',old=q.age=='old',teen=q.age=='teen';
  const yaw=cl(f.yaw||0,-1,1),turn=(g,far=1)=>{if(!yaw)return g();c.save();c.translate(yaw*27*far,0);c.scale(1-.09*Math.abs(yaw),1);g();c.restore()}; // What is on the front of the head goes to where it turns.
  const own=num(q.skin,SKIN),sk=num(f.skin,own),dusk=sum(own)<.62,ink=tn(sk,dusk?-.62:-.56),mid=tn(sk,-.34),dark='#2c1626',rosy=dusk?'#d9563f':'#ff6f61',hc=num(q.hair,'#5a2d1e'),hink=tn(hc,sum(hc)<.3?-.5:-.6),hat=CAP.test(q.hat);
  const wide=q.build=='round'?1:q.build=='broad'?.8:0,slim=q.build=='slim',pf=f.puff||0,B=SKULL(q),W=B.w-3;
  // Where things are, by age and build.
  const ey=kid?20:teen?11:6,ex=kid?61:57,es=kid?1.16:teen?1.06:old?.93:1,beard=has('beard'),tash=beard||has('mustache'),frown=f.frown||0,vis=has('mask')&&tn(num(q.top,'#3a3d4a'),-.45);
  const kind=MOUTH[f.mouth]?f.mouth:'flat',talk=cl(f.talk||0);let[mw,mo,mk,mr]=MOUTH[kind];
  if(!talk&&f.mouth_k<1&&f.mouth==f.mouth_to&&MOUTH[f.mouth_was])[mw,mo,mk,mr]=MOUTH[f.mouth_was].map((v,i)=>mix(v,[mw,mo,mk,mr][i],f.mouth_k)); // From one feeling to the next the mouth goes all the way, and does not jump.
  if(talk){const v=says(t);mw=mix(38,mw,.45)*v[0];mo=v[1]*(18+38*talk);mr=v[2];mk*=.85}
  mk-=frown*9;const chin=B.chin+Math.max(0,mo-40)*.2,my=(kid?104:old?102:98)+(tash?8+mo*.08:0);
  const skull=()=>{c.moveTo(-W,-20);c.bezierCurveTo(-W-10,-193,W+10,-193,W,-20);const a=W+(wide?12:slim?-6:4)+pf*44,b=(wide?112:kid?104:94)+pf*18,j=(wide?96+wide*8:kid?88:old?76:slim?58:72)+pf*26;c.bezierCurveTo(a,b,j,chin,0,chin);c.bezierCurveTo(-j,chin,-a,b,-W,-20);c.closePath()};
  G(x,y,s,f.tilt||0,()=>{const sq=f.squash||0;c.scale(1+sq*.12,1-sq*.12);
    if(typeof hairBack=='function')hairBack(q,f,t);
    two(d=>{const a=d*(W+3)-(d*yaw>0?yaw*22:0);oval(a,20,25,33,round(tn(sk,-.06),a-10,2,60),5.5,ink);faint(.6,()=>line(4.5,()=>c.arc(a-d,20,13,d>0?-1.5:Math.PI-1.3,d>0?1.3:Math.PI+1.5),ink));if(f.red)soft(a,20,24,32,'#ff4030',f.red*.6);
      if(has('earrings')){oval(a+d*2,64,10,11,round('#ffcf3a',a-3,59,18),4.5,'#8a5a14');oval(a+d*2-3,60,3,3,'#fff')}});
    Z(round(sk,-46,-50,270),0,0,skull);c.save();c.beginPath();skull();c.clip();
    two(d=>soft(d*92,70,56,44,rosy,(has('blush')?.75:kid?.48:.34)*(f.skin&&f.skin!=own?.4:1)));
    if(f.red){soft(0,40,190,150,'#ff3527',f.red*.45);two(d=>soft(d*88,60,70,56,'#ff2a22',f.red*.6))}
    soft(120,120,120,130,tn(sk,-.4),.3);
    if(hat||q.cut!='bald'){const g=c.createRadialGradient(4,150,212,4,150,304),z=tn(sk,-.6);g.addColorStop(0,z+'00');g.addColorStop(.35,z+'10');g.addColorStop(1,z+(hat?'b0':'88'));c.fillStyle=g;c.fillRect(-170,-170,340,330)}
    else soft(-52,-104,54,28,'#ffffff',.75);
    c.restore();Z(0,5.5,ink,skull);
    turn(()=>{if(has('freckles'))faint(.6,()=>{two(d=>{for(const[a,b]of[[66,64],[82,72],[98,63],[78,56],[92,80]])oval(d*a,b+(kid?8:0),3.6,3.2,tn(sk,-.42))});oval(-8,46,2.6,2.6,tn(sk,-.42));oval(9,49,2.6,2.6,tn(sk,-.42))});
    if(has('wrinkles'))faint(.42,()=>line(4,()=>{two(d=>{c.moveTo(d*32,62);c.quadraticCurveTo(d*60,74,d*86,58);c.moveTo(d*104,2);c.lineTo(d*120,-6);c.moveTo(d*106,14);c.lineTo(d*122,16);c.moveTo(d*70,84);c.quadraticCurveTo(d*88,102,d*78,124)});if(q.cut=='bald'&&!hat){c.moveTo(-46,-92);c.quadraticCurveTo(0,-100,46,-92);c.moveTo(-34,-110);c.quadraticCurveTo(0,-117,34,-110)}},ink))});
    if(beard)turn(whiskers,.3);
    if(has('eyepatch'))line(8,()=>{c.moveTo(ex+20,ey-20);c.quadraticCurveTo(0,-70,-150,-96);c.moveTo(ex+20,ey-10);c.quadraticCurveTo(110,-10,146,-26)},'#2b2536');
    if(typeof hairFront=='function')hairFront(q,f,t);
    turn(()=>{if(vis)Z(felt(vis),5,tn(vis,-.5),()=>{c.moveTo(0,-28);c.bezierCurveTo(40,-62,112,-58,W+2,-34);c.bezierCurveTo(134,34,112,66,66,62);c.bezierCurveTo(32,62,18,32,0,32);c.bezierCurveTo(-18,32,-32,62,-66,62);c.bezierCurveTo(-112,66,-134,34,-W-2,-34);c.bezierCurveTo(-112,-58,-40,-62,0,-28)});
    two(eye);turn(nose,.35);mouth(kind=='puff'&&!talk);if(tash)mustache();
    if(has('specs')||has('shades'))glasses();
    two(brow)});
    if(f.sweat)for(let i=0;i<3;i++){const k=(t*.9+i/3)%1;G([-128,132,104][i],-60+k*120,1-k*.3,0,drop)}
    if(typeof hatOn=='function')hatOn(q,f,t)});
  function drop(){Z('#8fdcff',4,'#3a86b8',()=>{c.moveTo(0,-22);c.bezierCurveTo(6,-8,15,-2,15,6);c.bezierCurveTo(15,22,-15,22,-15,6);c.bezierCurveTo(-15,-2,-6,-8,0,-22)});oval(-5,5,3.5,5,'#ffffff')}
  function slant(d){return(d<0?f.browL:f.browR)??f.brow??0}
  function eye(d){const x=d*ex,e=f.eyes||'open',b=slant(d),ck=f.cheek||0,lash=has('lash'),tone=vis?tn(vis,.12):tn(sk,-.09);
    if(d>0&&has('eyepatch')){Z(felt('#332c40',200),5,'#15101f',()=>{c.moveTo(x-46,ey-28);c.quadraticCurveTo(x,ey-44,x+46,ey-28);c.quadraticCurveTo(x+46,ey+42,x,ey+46);c.quadraticCurveTo(x-46,ey+42,x-46,ey-28)});faint(.3,()=>line(6,()=>{c.moveTo(x-28,ey-20);c.quadraticCurveTo(x-14,ey-26,x-2,ey-26)},'#fff'));return}
    const shut=e=='shut'||(e!='joy'&&e!='sq'&&(t+.6+(f.late||0))%2.9<.12),big_=e=='wide',rx=(big_?44:37)*es,ry=(big_?51:43)*es,lk=vis?'#fff':dark;
    if(e=='joy')return line(10,()=>{c.moveTo(x-34*es,ey+16);c.quadraticCurveTo(x,ey-38*es,x+34*es,ey+16)},lk);
    if(e=='sq')return line(10,()=>{c.moveTo(x-d*28,ey-24);c.lineTo(x+d*24,ey+3);c.lineTo(x-d*28,ey+28)},lk);
    if(shut){if(!vis)soft(x,ey-2,48,40,tn(sk,-.4),.22);line(8.5,()=>{c.moveTo(x-34*es,ey+6);c.quadraticCurveTo(x,ey+28,x+34*es,ey+6);if(lash)for(const[a,g]of[[30,9],[20,15],[8,18]]){c.moveTo(x+d*a,ey+g);c.lineTo(x+d*(a+9),ey+g+12)}},lk);return}
    // The upper lid: how far down it is at the nose and at the ear. The brows pull at it.
    const half=e=='half',base=half?ey-15+(f.lid||0)*62:ey-ry-8+(f.lid||0)*ry*1.7,k=half?9:26,free=big_?.35:1,in_=base+free*(Math.max(0,b)*k*1.35-(half?Math.max(0,-b)*k:0)),ou=base+free*(Math.max(0,-b)*k-(half?Math.max(0,b)*k*.6:0)),lo=ey+ry+6-ck*30,ring=()=>c.ellipse(x,ey,rx,ry,0,0,TAU);
    const lidline=()=>{c.moveTo(x-d*(rx+6),in_+4);c.quadraticCurveTo(x,Math.min(in_,ou)-(half?6:12)+Math.abs(in_-ou)*.42,x+d*(rx+6),ou+4)},over=()=>{lidline();c.lineTo(x+d*70,ey-90);c.lineTo(x-d*70,ey-90);c.closePath()};
    const under=()=>{if(ck){c.beginPath();c.moveTo(x-60,ey-90);c.lineTo(x-60,lo+14);c.quadraticCurveTo(x,lo-20,x+60,lo+14);c.lineTo(x+60,ey-90);c.clip()}}; // what the cheeks leave free
    c.save();c.beginPath();ring();c.clip();c.save();under();const g=c.createLinearGradient(0,ey-ry,0,ey+ry);g.addColorStop(0,'#c9d0e6');g.addColorStop(.38,'#ffffff');g.addColorStop(1,'#f3f4fb');c.fillStyle=g;c.fillRect(x-60,ey-70,120,140);
    const z=es*(f.pupil||1),px=x+cl(L[0],-1.2,1.2)*17*es-d*3,py=ey+cl(L[1],-1.2,1.2)*20*es+1,ir=(big_?20:25)*es*mix(1,f.pupil||1,.35),col=dusk?'#7a4626':IRIS[[...(hc+(q.top||''))].reduce((a,v)=>(a*7+v.charCodeAt())%997,0)%5];
    const ig=c.createLinearGradient(0,py-ir,0,py+ir);ig.addColorStop(0,tn(col,-.45));ig.addColorStop(1,tn(col,.32));oval(px,py,ir,ir*1.04,ig,3.5,tn(col,-.65));oval(px,py,(big_?9.5:14)*z,(big_?10:15)*z,'#170c1c');oval(px-8*es,py-10*es,7.5*es,8.5*es,'#fff');oval(px+8*es,py+9*es,3.6*es,3.6*es,'rgba(255,255,255,.85)');
    const wet=f.tear??(f.cry?.55:0);if(wet>0){const h=ey+ry-wet*24-2*wob(t,1.6,d);Z('rgba(140,214,255,.72)',3,'rgba(255,255,255,.9)',()=>{c.moveTo(x-60,ey+70);c.lineTo(x-60,h);c.quadraticCurveTo(x,h+12,x+60,h);c.lineTo(x+60,ey+70);c.closePath()})}
    c.restore();if(ck)line(6,()=>{c.moveTo(x-60,lo+14);c.quadraticCurveTo(x,lo-20,x+60,lo+14)},vis?tn(vis,-.6):ink)
    faint(.2,()=>G(0,9,1,0,()=>Z('#3a2a60',0,0,over)));Z(tone,0,0,over);line(8.5,lidline,dark);c.restore();
    c.save();under();Z(0,4,vis?tn(vis,-.6):ink,ring);c.restore();if(!half&&!f.lid)line(7.5,()=>{const a=Math.max(0,b)*free*.55,o=Math.max(0,-b)*free*.35,A=Math.PI*(d>0?1.12:1.06),E=Math.PI*(d>0?1.94:1.88);c.ellipse(x,ey,rx,ry,0,A+(d>0?a:o),E-(d>0?o:a))},dark);
    if(lash){const u=Math.max(ou-ey,-ry*.62);line(6,()=>{for(const[a,v,m]of[[.8,-2,19],[.92,12,17]]){c.moveTo(x+d*rx*a,ey+u+v);c.quadraticCurveTo(x+d*(rx*a+m*.7),ey+u+v-2,x+d*(rx*a+m),ey+u+v-12)}},dark)}
    if(wet>.7)G(x+d*rx*.55,ey+ry+6+10*((t*.8+d*.2+1)%1),.75,0,drop)}
  function brow(d){const b=slant(d),u=(f.eyes=='wide'?13:f.eyes=='joy'?10:0)+(f.browY||0)*20,x=d*ex,y0=ey*.75-62-(kid?6:0)-(es-1)*30,w=(kid?6.5:old?10:dusk?9:8.5)*(has('lash')?.8:1),l=sum(hc),col=l>.6?tn(hc,-.32):l<.12?hc:tn(hc,-.28);
    const top=hat?-78:-122,A=[x-d*33,Math.max(top,y0+b*23-u)],E=[x+d*42,Math.max(top,y0+4-b*19-u*.8)],M=[x+d*8,(A[1]+E[1])/2-15+Math.abs(b)*5];
    Z(col,3,tn(col,-.35),()=>{c.moveTo(A[0],A[1]-w);c.quadraticCurveTo(M[0],M[1]-w,...E);c.quadraticCurveTo(M[0],M[1]+w*1.25,A[0],A[1]+w);c.quadraticCurveTo(A[0]-d*w*.9,A[1],A[0],A[1]-w)});
    if(frown&&d>0&&!vis)faint(.65*frown,()=>line(5,()=>two(e=>{c.moveTo(e*8,ey-46);c.quadraticCurveTo(e*5,ey-34,e*9,ey-22);c.moveTo(e*10,ey+12);c.quadraticCurveTo(e*20,ey+16,e*24,ey+24)}),ink))}
  function nose(){const w=kid?13:old?22:wide?21:17,y=kid?56:old?52:48;soft(0,y,w*1.8,w*1.5,rosy,.3);soft(6,y+w*.7,w*1.3,w*.7,tn(sk,-.5),.4);line(5,()=>{c.moveTo(-w,y);c.bezierCurveTo(-w*.9,y+w*.95,w*.9,y+w*.95,w,y)},mid);soft(-4,y-w*.35,w*.7,w*.5,'#ffffff',.75)}
  function mouth(small){const edge=tn(sk,-.78),sm=kind=='smirk'?(mw/42)**2:0;G(0,my,kid?.92:1,0,()=>{
    const cy=-mo*.4*(1-mr)-mk*.5,U=cy+mk*1.5-mr*mo*.67,D=cy+mk*1.5+mo*1.34-mr*mo*.67,r=mw+sm*5,ry=cy-sm*13,bot=cy+.75*(D-cy),up=()=>{c.moveTo(-mw,cy+sm*5);c.bezierCurveTo(-mw*mix(.45,.95,mr),U,r*mix(.45,.95,mr),U,r,ry)},low=()=>c.bezierCurveTo(r*mix(.82,1,mr),D,-mw*mix(.82,1,mr),D,-mw,cy+sm*5);
    if(small){oval(0,0,9,7,'#7a1f35',5,edge);line(4,()=>two(d=>{c.moveTo(d*18,-7);c.lineTo(d*24,-11);c.moveTo(d*19,4);c.lineTo(d*26,6)}),mid);return}
    if(mo<5){if(kind=='wob'&&!talk)line(8,()=>{for(let i=0;i<=24;i++){const a=-mw+i*mw/12,v=(a/mw)**2;c.lineTo(a,-6-mk*v+(3.4-1.6*v)*Math.sin(i*.8+t*9))}},edge);
      else{line(8,up,edge);line(5,()=>{if(mk>2){c.moveTo(r-3,ry-9);c.quadraticCurveTo(r+9,ry-2,r+5,ry+8);if(!sm){c.moveTo(3-mw,cy-9);c.quadraticCurveTo(-mw-9,cy-2,-mw-5,cy+8)}}else if(mk<-2)two(d=>{c.moveTo(d*(mw+2),cy-3);c.lineTo(d*(mw+8),cy+6)})},edge)}
      if(!beard)faint(.35,()=>line(5,()=>{const v=17+Math.max(0,mk*.3);c.moveTo(-14,v);c.quadraticCurveTo(0,v+5,14,v)},mid))}
    else{const grit=kind=='grit'&&!talk;c.save();c.beginPath();up();low();c.closePath();c.clip();const g=c.createLinearGradient(0,cy-20,0,bot);g.addColorStop(0,'#4a0d20');g.addColorStop(1,'#8f2338');c.fillStyle=grit?'#fff':g;c.fillRect(-90,-90,190,190);
      if(grit){line(4,()=>{c.moveTo(-70,cy+mo*.42);c.quadraticCurveTo(0,-2,70,cy+mo*.42);for(let i=-2;i<3;i++){c.moveTo(i*19,-50);c.lineTo(i*18,50)}},'#b9b4cc');faint(.2,()=>line(16,up,'#3a2a60'))}
      else{oval(0,bot+2,mw*.62,mo*.36,'#f2707f');faint(.5,()=>line(4,()=>{c.moveTo(0,bot-mo*.22);c.lineTo(0,bot)},'#b53a52'));if(kind!='o'||talk){line(mr>.8?mo*.2:Math.min(28,mo*.5,mw*.6),up,'#ffffff');}}
      c.restore();Z(0,5.5,edge,()=>{up();low();c.closePath()});if(mk>8)line(5,()=>two(d=>{const a=d>0?r:mw;c.moveTo(d*(a-3),cy-9);c.quadraticCurveTo(d*(a+8),cy-4,d*(a+6),cy+6)}),edge)}
    if(f.tongue){const b=mo<5?cy+mk*1.1:bot-8,n=f.tongue;Z('#f2707f',5,'#8f2338',()=>{c.moveTo(-20,b);c.lineTo(20,b);c.bezierCurveTo(24,b+46*n,-24,b+46*n,-20,b);c.closePath()});faint(.6,()=>line(4,()=>{c.moveTo(0,b+3);c.lineTo(0,b+18*n)},'#b53a52'))}})}
  function whiskers(){const e=old&&q.cut=='long'?96:old?52:26,w=3*wob(t,.6);Z(felt(hc),5.5,hink,()=>{c.moveTo(-W-3,-6);c.bezierCurveTo(-W-10,70,-W-4,126,-92,chin+e*.35);c.quadraticCurveTo(-70,chin+e*.3,-58,chin+e*.62);c.quadraticCurveTo(-26,chin+e*.6,w,chin+e);c.quadraticCurveTo(26,chin+e*.6,58,chin+e*.62);c.quadraticCurveTo(70,chin+e*.3,92,chin+e*.35);c.bezierCurveTo(W+4,126,W+10,70,W+3,-6);c.quadraticCurveTo(W-10,54,92,66);c.quadraticCurveTo(40,58,0,66);c.quadraticCurveTo(-40,58,-92,66);c.quadraticCurveTo(-W+10,54,-W-3,-6)});
    faint(.4,()=>line(4,()=>two(d=>{c.moveTo(d*112,86);c.quadraticCurveTo(d*106,120,d*82,142);c.moveTo(d*34,146);c.quadraticCurveTo(d*30,chin+e*.3,d*18,chin+e*.55)}),hink));Z(tn(sk,-.05),0,0,()=>c.ellipse(0,my+2,Math.max(50,mw+7),Math.max(20,mo*.62+8),0,0,TAU))}
  function mustache(){const u=mk*.5,w=beard?72:66,y=old?70:66;two(d=>{Z(felt(hc),5.5,hink,()=>{c.moveTo(0,y-7);c.bezierCurveTo(d*20,y-16,d*46,y-8,d*w,y+14-u);c.bezierCurveTo(d*52,y+32-u*.4,d*20,y+26,0,y+11);c.closePath()});faint(.4,()=>line(4,()=>{c.moveTo(d*14,y+3);c.quadraticCurveTo(d*34,y+4,d*48,y+13-u*.6)},hink))})}
  function glasses(){const dk=has('shades'),r=kid?55:50,k=dk?'#1d1a2b':sum(hc)>.6?'#7a4f6a':'#3a3048';line(6,()=>two(d=>{c.moveTo(d*(ex+r-2),ey-8);c.lineTo(d*(W+2),ey-4)}),k);two(d=>{const x=d*ex,lens=()=>c.roundRect(x-r,ey-40,2*r,84,[18,18,38,38]);if(dk){faint(.9,()=>Z(felt('#2b2740',160),0,0,lens));Z(0,7,k,lens)}else oval(x,ey+2,r,r-1,'rgba(214,236,255,.14)',6.5,k);faint(dk?.4:.55,()=>line(7,()=>{c.moveTo(x-r*.62,ey+4);c.lineTo(x-r*.2,ey-r*.56);if(dk){c.moveTo(x-r*.3,ey+10);c.lineTo(x-r*.05,ey-14)}},'#fff'))});line(7,()=>{c.moveTo(-ex+r,ey-4);c.quadraticCurveTo(0,ey-14,ex-r,ey-4)},k)}
};}
