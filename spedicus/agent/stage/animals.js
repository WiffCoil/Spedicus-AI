// The animals that are painted by hand, in code: cat, wolf, mouse, bear, pig and owl. The pictures in stage/real were made from this, see scripts/draw_animals.py.
// They look to the right, and the light comes from the top left. ANIMALS.draw paints one with a calm face. ANIMALS.face and ANIMALS.over paint only the face anew, in any mood,
// exactly over the one in the picture, so that whoever has the picture can let it blink, talk, cry and be afraid.
const ANIMALS=(()=>{
let g;const TAU=Math.PI*2,rnd=n=>{const x=Math.sin(n*127.1+31.7)*43758.5453;return x-Math.floor(x)};
const mix=(a,b,k)=>'#'+[1,3,5].map(i=>Math.round(parseInt(a.substr(i,2),16)*(1-k)+parseInt(b.substr(i,2),16)*k).toString(16).padStart(2,'0')).join('');
const dark=(q,k)=>mix(q,'#24143a',k),lite=(q,k)=>mix(q,'#fff4dc',k);
// A smooth closed line through points, or an open one.
const through=(p,open)=>{const s=new Path2D(),n=p.length,q=i=>open?p[Math.min(n-1,Math.max(0,i))]:p[(i+n)%n];s.moveTo(...p[0]);for(let i=0;i<(open?n-1:n);i++){const[a,b,d,e]=[q(i-1),q(i),q(i+1),q(i+2)];s.bezierCurveTo(b[0]+(d[0]-a[0])/6,b[1]+(d[1]-a[1])/6,d[0]-(e[0]-b[0])/6,d[1]-(e[1]-b[1])/6,d[0],d[1])}if(!open)s.closePath();return s};
const oval=(x,y,a,b=a,r=0)=>{const s=new Path2D();s.ellipse(x,y,a,b,r,0,TAU);return s};
// A tail or a leg: thick at its start and thin at its end. p = [x, y, half as thick as it is there]
const tube=p=>{const l=[],r=[];p.forEach(([x,y,w],i)=>{const a=p[Math.max(0,i-1)],b=p[Math.min(p.length-1,i+1)],d=Math.hypot(b[0]-a[0],b[1]-a[1])||1,X=-(b[1]-a[1])/d*w,Y=(b[0]-a[0])/d*w;l.push([x+X,y+Y]);r.unshift([x-X,y-Y])});
  const z=p.at(-1),y=p.at(-2),d=Math.hypot(z[0]-y[0],z[1]-y[1])||1;return through([...l,[z[0]+(z[0]-y[0])/d*z[2]*.8,z[1]+(z[1]-y[1])/d*z[2]*.8],...r])};
const stroke=(s,w,col)=>{g.lineWidth=w;g.strokeStyle=col;g.lineCap=g.lineJoin='round';g.stroke(s)};
const blur=(x,y,r,col,sx=1,sy=1)=>{g.save();g.translate(x,y);g.scale(sx,sy);const f=g.createRadialGradient(0,0,0,0,0,r);f.addColorStop(0,col);f.addColorStop(1,col+'00');g.fillStyle=f;g.fillRect(-r,-r,2*r,2*r);g.restore()};
// One part, round in the light. b = its box; on paints what is on it; fur = how many hairs, and lean = where they point; above top it has no line, because it grows out of the body there
function part(s,col,b,{on,fur=0,lean=1.3,k=1,edge=1,seed=1,top=-1e3}={}){const[x,y,X,Y]=b,w=X-x,h=Y-y,r=Math.max(w,h);g.save();g.fillStyle=col;g.fill(s);g.clip(s);if(on)on();
  let f=g.createRadialGradient(x+w*.34,y+h*.24,r*.05,x+w*.42,y+h*.36,r*.78);f.addColorStop(0,`rgba(255,246,222,${.3*k})`);f.addColorStop(.42,'rgba(255,246,222,0)');f.addColorStop(.6,'rgba(36,20,58,0)');f.addColorStop(1,`rgba(36,20,58,${.5*k})`);g.fillStyle=f;g.fillRect(x-20,y-20,w+40,h+40);
  for(let i=0;i<fur;i++){const X=x+rnd(i+seed*7)*w,Y=y+rnd(i+seed*7+900)*h,l=7+rnd(i+50)*10,a=lean+(X-x-w/2)/w*-.7+(rnd(i+9)-.5)*.5;g.beginPath();g.moveTo(X,Y);g.lineTo(X+Math.cos(a)*l,Y+Math.sin(a)*l);g.lineWidth=.8+rnd(i+3)*.9;g.lineCap='round';g.strokeStyle=rnd(i+77)>.5?`rgba(255,240,214,${.06+.14*rnd(i+5)})`:`rgba(30,14,34,${.05+.13*rnd(i+6)})`;g.stroke()}
  g.restore();if(edge){g.save();g.beginPath();g.rect(-1e3,top,4e3,4e3);g.clip();stroke(s,3*edge,dark(col,.5));g.restore()}}
// A marking that lies on the coat, soft at its edges
const mark=(s,col,a=.8)=>{g.save();g.globalAlpha=a;g.filter='blur(2px)';g.fillStyle=col;g.fill(s);g.restore()};
const toes=(x,y,w,col,n=2)=>{for(let i=0;i<n;i++){const X=x+(i-(n-1)/2)*w;stroke(through([[X-2,y-13],[X+2,y-6],[X,y]],true),2.6,dark(col,.5))}};
// The leg of a cat or a wolf, down to where it stands at x, y
const paw=(c,b)=>(x,y,w,far)=>{const q=far?dark(c,.2):c,s=through([[x-w,y-150],[x+w,y-150],[x+w*.82,y-60],[x+w*1.12,y-24],[x+w*1.1,y-4],[x,y],[x-w*.95,y-4],[x-w*.9,y-30],[x-w*.8,y-70]]);part(s,q,[x-w*1.3,y-160,x+w*1.3,y],{fur:90,edge:.9,seed:x,top:y-112,k:far?1:.5,on:()=>mark(oval(x+4,y,w*1.6,36),far?dark(b,.16):b,1)});toes(x+w*.25,y-3,w*.62,b)};

// ---- the face ----
// eyes: [x, y, how large], lid: the color around them, mouth: [x, y, how wide], over: what lies over an open mouth, such as a nose
const MOODS={happy:{mouth:'smile',brow:-.25,up:8},scared:{wide:1,mouth:'scream',brow:-.8,up:8,sweat:1},angry:{mouth:'grit',brow:1,lid:.16,up:-6},sad:{lid:.2,mouth:'down',brow:-1,up:3,tear:1,low:.35},surprised:{wide:1,mouth:'o',brow:-.2,up:16},
  tired:{lid:.5,mouth:'flat',brow:-.4},disgusted:{lid:.3,mouth:'down',brow:.6},proud:{lid:.26,mouth:'smile',brow:.2,up:6},embarrassed:{mouth:'down',brow:-.7,low:.4,red:1},calm:{mouth:'smile'}};
function eye(q,[x,y,r],i,m,{look=[.25,0],blink}){const R=r*(m.wide?1.13:1),s=oval(x,y,R*.96,R),lid=blink?1:m.lid||0;g.save();g.fillStyle='#fffdf8';g.fill(s);g.clip(s);blur(x+R*.5,y+R*.9,R*1.3,'#7d78a8',1,.8);
  const p=R*(m.wide?.42:.64),X=x+look[0]*R*.42,Y=y+(look[1]+(m.low||0))*R*.36;if(q.iris){g.fillStyle=dark(q.iris,.35);g.fill(oval(X,Y,p*1.22));g.fillStyle=q.iris;g.fill(oval(X,Y+1,p*1.12))}g.fillStyle='#17102a';g.fill(oval(X,Y,p*(q.iris?.8:1)));g.fillStyle='#fff';g.fill(oval(X-p*.34,Y-p*.4,p*.32));g.fill(oval(X+p*.36,Y+p*.38,p*.15));
  if(lid){const a=(m.brow||0)*(i?-1:1)*.22,L=y-R+2*R*lid,e=new Path2D();e.moveTo(x-R*1.3,y-R*1.4);e.lineTo(x+R*1.3,y-R*1.4);e.lineTo(x+R*1.3,L-a*R);e.quadraticCurveTo(x,L+(blink?0:-R*.12),x-R*1.3,L+a*R);e.closePath();g.fillStyle=q.lid;g.fill(e);if(!blink)stroke(e,3.5,dark(q.lid,.65))}
  g.restore();stroke(s,blink?5:3.5,dark(q.lid,blink?.14:.72));if(blink)stroke(through([[x-R*.86,y+R*.1],[x,y+R*.52],[x+R*.86,y+R*.1]],true),5,dark(q.lid,.8))}
function mouth(q,m,talk,T){const[x,y,w]=q.mouth,ink='#2a1426',open=(a,b,Y=y)=>{const s=oval(x,Y+b*.8,a,b);g.save();g.fillStyle='#6b1530';g.fill(s);g.clip(s);g.fillStyle='#ef8295';g.fill(oval(x,Y+b*2,a*.8,b*.8));g.restore();stroke(s,4,ink)};
  if(talk>.05)return open(w*(.5+.08*Math.sin(T*9)),(5+w*.42*Math.abs(Math.sin(T*10.4)))*talk);
  if(m.mouth=='scream')return open(w*.56,w*.52+2*Math.sin(T*38));if(m.mouth=='o')return open(w*.3,w*.36);
  if(m.mouth=='grit'){const s=new Path2D();s.roundRect(x-w*.55,y,w*1.1,w*.36,8);g.fillStyle='#fffdf8';g.fill(s);stroke(s,4,ink);for(const i of[-.27,0,.27])stroke(through([[x+w*i,y+2],[x+w*i,y+w*.34]],true),2.5,ink);return}
  if(m.mouth=='down')return stroke(through([[x-w*.5,y+w*.3],[x-w*.2,y+w*.1],[x+w*.15,y+w*.12],[x+w*.5,y+w*.34]],true),4.5,ink);if(m.mouth=='flat')return stroke(through([[x-w*.42,y+w*.14],[x+w*.42,y+w*.12]],true),4.5,ink);
  if(q.beak)return;stroke(through(q.omega?[[x-w*.68,y-w*.06],[x-w*.4,y+w*.2],[x-w*.04,y-w*.02]]:[[x-w*.62,y],[x-w*.3,y+w*.2],[x,y+w*.25]],true),4.5,ink);stroke(through(q.omega?[[x+w*.04,y-w*.02],[x+w*.4,y+w*.2],[x+w*.68,y-w*.06]]:[[x,y+w*.25],[x+w*.3,y+w*.2],[x+w*.62,y]],true),4.5,ink)}
function visage(q,o={}){const m=MOODS[o.feels]||MOODS.calm,T=o.T||0;q.muzzle(m);if(m.red)for(const[x,y,r]of q.eyes)blur(x,y+r*1.5,r*1.1,'#ff5d6c');
  if(!q.beak)mouth(q,m,o.talk||0,T);q.over?.(o.talk>.05?o.talk*Math.abs(Math.sin(T*10.4)):{scream:1,o:.6,grit:.3}[m.mouth]||0);
  q.eyes.forEach((e,i)=>{eye(q,e,i,m,o);const[x,y,r]=e,s=i?-1:1,Y=y-r*(m.wide?1.3:1.14)-(m.up||0),b=m.brow;if(b!=null)stroke(through([[x-s*r*.7,Y-b*r*.3+r*.1],[x,Y-r*.06],[x+s*r*.62,Y+b*r*.3+r*.1]],true),r*.17,q.brow||dark(q.lid,.72))});
  const drop=(x,y,r)=>{const s=new Path2D();s.moveTo(x,y-r*1.7);s.bezierCurveTo(x+r*.4,y-r*.6,x+r,y-r*.2,x+r,y+r*.4);s.bezierCurveTo(x+r,y+r*1.4,x-r,y+r*1.4,x-r,y+r*.4);s.bezierCurveTo(x-r,y-r*.2,x-r*.4,y-r*.6,x,y-r*1.7);g.fillStyle='#a9ddf5';g.fill(s);stroke(s,2.5,'#3f7fa8');g.fillStyle='#fff';g.fill(oval(x-r*.3,y+r*.3,r*.22,r*.32))};
  const[x,y,r]=q.eyes[0];if(m.tear){const k=(T*.6)%1;drop(x-r*.45,y+r*(.95+1.1*k),r*.24*Math.min(1,.45+k*3))}if(m.sweat)drop(x-r*1.35,y-r*(1.1-.5*((T*.8)%1)),r*.22)}

// ---- the animals: cut = the part of the sheet that is the picture: x, y, w, h ----
const KINDS={
cat:{cut:[10,23,562,609],coats:{orange:['#ea9440','#fff1dc','#b8602a','#8dbb3a'],black:['#46424f','#6c6675','#2c2835','#d9c73f'],grey:['#959cab','#eceaee','#686e80','#8dbb3a'],white:['#f3eee6','#ffffff','#d8cdc4','#5fa9d8'],brown:['#94694a','#ecd8bd','#5f3e2c','#a9b83a']},
  make([c,b,d,iris]){const leg=paw(c,b),L=[352,212,47],R=[478,207,42],q={eyes:[L,R],iris,lid:c,brow:dark(d,.35),mouth:[425,289,46],omega:1,muzzle(){part(through([[425,240],[462,248],[484,274],[470,303],[425,313],[380,305],[364,277],[386,250]]),b,[364,236,486,314],{edge:0,k:.5});for(const s of[-1,1])for(const i of[0,1,2]){g.fillStyle=dark(b,.35);g.fill(oval(425+s*(30+i%2*10),270+i*8,2))}},
      over(){part(through([[405,250],[425,246],[445,250],[437,265],[425,271],[413,265]]),'#e8798a',[405,246,445,271],{edge:.8});stroke(through([[425,271],[425,287]],true),4,'#2a1426');
        for(const s of[-1,1])for(const i of[0,1,2])stroke(through([[425+s*52,268+i*11],[425+s*(s>0?72:100),256+i*17],[425+s*(s>0?98-i*8:142-i*5),(s>0?250:246)+i*27]],true),2.6,c=='#46424f'?'#cfc9da':'#5b4a5e')}};
    return{q,body(){
      const tail=tube([[128,452,27],[78,452,27],[44,404,25],[40,340,23],[66,284,22],[76,236,20],[58,200,16]]);part(tail,c,[20,170,130,480],{fur:150,lean:1.8,on(){for(const[x,y]of[[62,420],[40,356],[56,300]])mark(oval(x,y,40,9,-.25),d,.6);mark(oval(56,196,44,34),b==='#6c6675'?c:b,1)}});
      leg(206,602,30,1);leg(452,602,29,1);
      part(through([[440,330],[478,392],[468,470],[420,512],[330,512],[230,516],[140,520],[84,474],[88,398],[142,350],[230,344],[330,330]]),c,[80,320,480,525],{fur:700,lean:2.6,on(){mark(oval(452,440,46,96,.1),b,1);for(const[x,y]of[[176,352],[232,348],[288,346]])mark(tube([[x,y-22,9],[x-6,y+22,8],[x-2,y+58,2]]),d,.65)}});
      part(oval(148,470,70,68),c,[70,400,220,545],{fur:240,edge:0,k:.7,lean:1.8});stroke(through([[196,420],[218,470],[196,520]],true),3,dark(c,.42));leg(134,628,33);leg(372,628,31);
      for(const[p,i]of[[[[262,176],[252,96],[258,34],[312,62],[366,106]],[[276,140],[270,96],[272,60],[304,78],[336,106]]],[[[456,104],[500,58],[548,28],[560,92],[554,172]],[[482,104],[512,76],[540,54],[546,96],[540,138]]]]){part(through(p),c,[250,24,560,180],{fur:60,k:.6});part(through(i),mix('#e39a98',c,.18),[270,50,546,140],{edge:0,k:.6})}
      part(through([[410,82],[494,98],[556,158],[566,230],[530,296],[460,328],[400,332],[326,320],[268,280],[244,214],[260,146],[322,98]]),c,[240,80,568,334],{fur:620,lean:1.6,on(){mark(oval(424,318,100,46),b,.95);for(const[x,l,a]of[[372,40,.12],[414,54,0],[456,40,-.12]])mark(tube([[x-a*90,84,11],[x,84+l*.6,9],[x+a*40,84+l,2]]),d,.75);for(const[x,y,s]of[[246,236,1],[252,270,1],[566,232,-1],[552,264,-1]])mark(tube([[x,y,8],[x+s*24,y+2,6],[x+s*44,y-2,1]]),d,.65)}})}}}},
wolf:{cut:[14,7,612,657],coats:{grey:['#838a9b','#e6e3e6','#4d5266','#e8b93a'],black:['#4a4654','#8b8492','#2b2734','#e8b93a'],white:['#efebe6','#ffffff','#b9b3b8','#6fa9d0'],brown:['#8f6a4e','#ead6ba','#553a2c','#e8b93a']},
  make([c,b,d,iris]){const leg=paw(c,b),jag=p=>{const s=new Path2D();p.forEach((q,i)=>i?s.lineTo(...q):s.moveTo(...q));s.closePath();return s},q={eyes:[[388,204,33],[500,200,30]],iris,lid:c,brow:dark(d,.3),mouth:[462,322,56],muzzle(){part(through([[450,214],[488,232],[518,280],[516,328],[484,358],[446,360],[410,336],[402,288],[420,236]]),b,[402,214,520,360],{edge:.7,k:.6})},
      over(open){part(through([[430,254],[464,242],[500,254],[494,280],[467,294],[438,280]]),'#262030',[430,242,500,294],{edge:.7,k:.6});g.fillStyle='#ffffffb0';g.fill(oval(454,257,11,5,-.2));stroke(through([[466,294],[464,330]],true),4,'#2a1426');if(open<.1)for(const x of[434,492]){const s=jag([[x-6,327],[x+6,327],[x,343]]);g.fillStyle='#fffdf4';g.fill(s);stroke(s,2.5,'#2a1426')}}};
    return{q,body(){
      part(through([[150,400],[96,396],[48,430],[20,494],[22,560],[50,604],[62,560],[80,590],[104,540],[122,560],[136,506],[166,470]]),c,[18,390,170,606],{fur:300,lean:2,on(){mark(oval(44,590,54,54),d,.9)}});
      leg(224,632,30,1);leg(478,632,30,1);
      part(through([[430,320],[500,384],[512,460],[470,530],[400,540],[300,506],[226,508],[150,522],[108,480],[112,404],[164,356],[260,346],[350,322]]),c,[104,316,516,542],{fur:800,lean:2.6,on(){mark(tube([[130,362,30],[240,340,34],[360,320,40]]),d,.6)}});
      part(oval(172,474,70,72),c,[90,400,246,552],{fur:240,edge:0,k:.6,lean:1.8});stroke(through([[222,424],[244,474],[222,524]],true),3,dark(c,.42));leg(158,660,34);leg(396,660,32);
      part(jag([[372,330],[520,330],[522,392],[506,424],[500,470],[480,446],[466,510],[444,462],[420,490],[412,444],[388,452],[384,410]]),b,[372,330,522,510],{fur:180,edge:.6});
      for(const[p,i]of[[[[316,170],[304,88],[318,12],[372,60],[414,118]],[[334,132],[326,84],[332,44],[366,80],[386,112]]],[[[484,112],[532,54],[588,12],[594,92],[574,172]],[[512,110],[544,70],[576,44],[578,92],[562,134]]]]){part(through(p),c,[300,12,596,172],{fur:80,k:.7,on(){mark(oval(p[2][0],p[2][1],34,42),d,.8)}});part(through(i),mix('#d79a98',d,.25),[320,40,580,134],{edge:0,k:.6})}
      part(jag([[448,72],[510,82],[560,118],[582,170],[590,222],[622,252],[592,262],[606,300],[572,298],[572,334],[538,326],[510,366],[452,376],[402,362],[374,330],[334,340],[340,306],[298,310],[314,274],[276,268],[306,228],[312,170],[340,116],[392,82]]),c,[274,70,624,378],{fur:620,lean:1.6,on(){mark(through([[300,262],[372,250],[420,250],[500,250],[540,246],[620,250],[560,400],[330,400]]),b,.95);mark(tube([[448,66,44],[449,140,26],[452,214,6]]),d,.7);for(const x of[388,500])mark(oval(x,168,30,13,x<450?-.25:.25),b,.75)}})}}}},
mouse:{cut:[20,16,508,594],coats:{grey:['#a3a1ad','#efe9ee','#e7a0a4'],white:['#f4f0ea','#ffffff','#efa9ac'],brown:['#a9805c','#f0dfc6','#dc9890']},
  make([c,b,p]){const far=dark(c,.16),q={eyes:[[262,226,38],[372,222,34]],lid:c,brow:dark(c,.68),mouth:[338,306,30],muzzle(){part(through([[300,262],[344,250],[388,262],[398,292],[372,322],[330,332],[292,316],[282,286]]),b,[282,250,398,332],{edge:0,k:.5})},
      over(open){const s=new Path2D();if(open<.1){s.roundRect(329,310,19,20,4);g.fillStyle='#fffdf4';g.fill(s);stroke(s,3,'#2a1426');stroke(through([[338.5,312],[338.5,327]],true),2,'#2a1426')}part(oval(352,264,24,19),mix(p,'#e0607a',.45),[328,245,376,283],{edge:.9});g.fillStyle='#fff';g.fill(oval(344,257,6,4));
        for(const s of[-1,1])for(const i of[0,1,2])stroke(through([[342+s*(s>0?26:42),284+i*8],[342+s*(s>0?44:82),(s>0?277:272)+i*14],[342+s*(s>0?62-i*9:118-i*6),(s>0?274:270)+i*20]],true),2.4,'#6b5a6c')}};
    return{q,body(){
      part(tube([[196,560,15],[130,582,14],[64,560,12],[34,500,10],[50,440,8],[86,414,6],[104,380,4]]),p,[20,370,200,600],{on(){for(let i=0;i<16;i++)stroke(through([[36+i*10,600],[40+i*10,520]],true),1.6,'#24143a22')}});
      part(oval(438,120,86,88,.15),far,[352,32,524,208],{fur:140});part(oval(440,126,60,64,.15),p,[380,62,500,190],{edge:0,k:.8});
      part(through([[300,300],[376,344],[402,432],[394,528],[338,584],[262,592],[190,566],[164,486],[186,392],[232,330]]),c,[160,290,404,594],{fur:560,lean:1.7,on(){mark(oval(316,480,68,96),b,1)}});
      for(const[x,y]of[[238,596],[352,592]]){part(through([[x-34,y-16],[x,y-30],[x+44,y-20],[x+60,y-4],[x+40,y+8],[x-10,y+10],[x-38,y+4]]),p,[x-38,y-30,x+60,y+10],{});toes(x+36,y+4,17,p)}
      part(through([[164,196],[178,130],[234,100],[330,98],[404,126],[438,188],[430,256],[394,312],[330,342],[262,336],[204,300],[172,250]]),c,[160,96,440,344],{fur:460,lean:1.7,on(){mark(oval(338,322,86,44),b,.9)}});
      part(oval(158,118,98,98,-.15),c,[60,20,256,216],{fur:200});part(oval(154,124,69,72,-.15),p,[84,52,224,196],{edge:0,k:.8});
      for(const[t,h]of[[[[212,392,24],[232,436,21],[276,452,16]],[288,450]],[[[384,392,20],[388,430,18],[352,448,14]],[344,448]]]){part(tube(t),c,[190,370,410,470],{fur:50});part(oval(...h,19,16),p,[h[0]-19,h[1]-16,h[0]+19,h[1]+16],{});toes(h[0]+4,h[1]+14,9,p)}}}}},
bear:{cut:[75,16,455,632],coats:{brown:['#8a5a38','#d8ae7e','#5e3a26'],black:['#4b4350','#a58c78','#332c3a'],white:['#f1ece2','#fffaf0','#cfc6bc']},
  make([c,b,d]){const claws=(x,y,w,n=4)=>{for(let i=0;i<n;i++){const X=x+(i-(n-1)/2)*w;part(through([[X-6,y-12],[X+6,y-12],[X+5,y+2],[X,y+9],[X-4,y+2]]),'#efe4cf',[X-6,y-12,X+6,y+9],{edge:.7})}};
    const q={eyes:[[262,170,27],[366,167,25]],lid:c,brow:dark(d,.4),mouth:[328,250,48],muzzle(){part(through([[328,184],[378,196],[402,232],[390,274],[328,292],[264,276],[250,234],[276,198]]),b,[250,184,402,292],{k:.6,fur:90,edge:.6})},
      over(){part(through([[296,204],[328,194],[362,204],[356,226],[328,240],[302,226]]),'#2b2030',[296,194,362,240],{edge:.7,k:.6});g.fillStyle='#ffffffb0';g.fill(oval(316,206,11,5,-.2));stroke(through([[328,240],[328,262]],true),4,'#2a1426')}};
    return{q,body(){
      const arm=(p,far)=>part(through(p),far?dark(c,.12):c,far?[430,330,530,560]:[76,330,216,572],{fur:260,seed:p[0][0],lean:1.6,k:.7,top:far?0:372});
      for(const[x,f]of[[206,0],[400,1]]){part(through([[x-68,516],[x+62,516],[x+64,590],[x+84,622],[x+64,642],[x-40,642],[x-70,622]]),f?dark(c,.1):c,[x-74,500,x+86,644],{fur:240,seed:x});claws(x+24,634,24)}
      arm([[424,330],[476,350],[514,410],[526,484],[518,540],[488,556],[460,536],[440,470],[420,400]],1);claws(490,552,15);
      part(through([[300,270],[410,300],[474,380],[484,480],[452,574],[380,606],[290,610],[200,602],[134,560],[114,470],[134,370],[200,300]]),c,[110,270,486,612],{fur:1100,lean:1.6,on(){mark(oval(326,474,112,118),mix(b,c,.25),.95)}});
      arm([[196,322],[138,350],[96,410],[80,484],[86,544],[118,566],[152,548],[174,484],[206,420],[232,360]],0);claws(118,562,16);
      for(const[x,y,r]of[[196,66,46],[420,64,43]]){part(oval(x,y,r),c,[x-r,y-r,x+r,y+r],{fur:70});part(oval(x+3,y+6,r*.58),mix(b,'#c47a6a',.4),[x-r,y-r,x+r,y+r],{edge:0,k:.7})}
      part(through([[308,46],[404,66],[462,130],[474,206],[444,280],[380,322],[306,330],[234,318],[172,274],[146,204],[158,128],[214,66]]),c,[144,46,476,332],{fur:760,lean:1.6,on(){blur(262,170,70,d,1,.9);blur(366,167,64,d,1,.9)}})}}}},
pig:{cut:[6,23,600,529],coats:{pink:['#f3a9ae','#f9c6c4','#e07f8c']},
  make([c,b,d]){const leg=(x,y,w,far)=>{const q=far?dark(c,.16):c;part(through([[x-w*1.1,y-130],[x+w*1.1,y-130],[x+w*.8,y-50],[x+w*.84,y-3],[x,y],[x-w*.84,y-3],[x-w*.8,y-50]]),q,[x-w*1.2,y-140,x+w*1.2,y],{top:y-96,k:far?1:.5,on(){g.fillStyle='#6b4453';g.fillRect(x-w*2,y-30,w*4,40);g.fillStyle='#3a2233';g.beginPath();g.moveTo(x-6,y);g.lineTo(x+4,y-26);g.lineTo(x+12,y);g.fill()}})};
    const q={eyes:[[356,190,34],[500,186,31]],lid:c,brow:dark(d,.5),mouth:[440,306,50],muzzle(){const s=through([[440,268],[496,280],[506,318],[474,346],[438,350],[396,340],[380,308],[394,278]]);part(s,mix(c,b,.5),[380,240,506,350],{edge:0,k:.3})},
      over(){part(oval(442,250,70,50),d,[372,200,512,300],{k:.35});part(oval(445,246,64,44),mix(c,d,.35),[381,202,509,290],{k:.6,edge:0});for(const x of[420,468]){g.fillStyle='#7d3346';g.fill(oval(x,248,11,18))}}};
    return{q,body(){
      const t=through([[98,300],[60,306],[34,280],[50,250],[78,262],[70,294],[38,308],[18,290]],true);stroke(t,19,dark(c,.5));stroke(t,13,c);
      leg(224,520,31,1);leg(446,520,30,1);
      part(through([[440,190],[494,280],[488,390],[430,446],[320,458],[200,456],[110,420],[78,340],[96,246],[170,186],[290,166]]),c,[76,164,496,460],{fur:60,lean:2.6,on(){mark(oval(330,470,170,60),b,.9)}});
      leg(150,546,35);leg(374,546,34);
      part(through([[436,70],[528,92],[582,160],[586,240],[548,312],[470,354],[400,354],[330,322],[286,256],[284,176],[330,102]]),c,[282,68,588,358],{fur:40});blur(330,262,42,'#ef6f86');blur(556,256,34,'#ef6f86');
      for(const[p,i]of[[[[304,146],[300,72],[326,30],[384,48],[420,92],[372,116]],[[330,112],[322,78],[334,52],[372,66],[392,90]]],[[[486,92],[520,46],[578,28],[602,78],[590,142],[546,118]],[[520,84],[544,62],[576,48],[586,82],[580,112]]]]){part(through(p),c,[p[0][0],28,p[0][0]+120,146],{k:.8});part(through(i),d,[i[0][0],48,i[0][0]+80,114],{edge:0,k:.7})}}}}},
owl:{cut:[41,19,418,573],coats:{brown:['#8c6544','#ecd6b0','#5f3f2b'],white:['#f2ede4','#ffffff','#bdb1a8']},
  make([c,b,d]){const scallops=(x0,x1,y0,y1,s,col)=>{for(let y=y0,r=0;y<y1;y+=s*.72,r++)for(let x=x0+(r%2)*s/2;x<x1;x+=s)stroke(through([[x-s*.36,y],[x,y+s*.36],[x+s*.36,y]],true),3.4,col)};
    const q={beak:1,eyes:[[186,196,55],[322,194,52]],iris:'#f0b429',lid:mix(c,d,.25),brow:dark(d,.3),mouth:[258,262,30],muzzle(){part(through([[256,206],[290,236],[288,282],[256,302],[224,282],[224,236]]),b,[224,206,290,302],{edge:0,k:.3})},
      over(open){if(open)part(through([[238,254],[274,254],[270,272+open*16],[256,286+open*22],[242,272+open*16]]),'#8e2f3c',[236,250,276,310],{edge:1});part(through([[228,236],[256,220],[284,236],[276,266],[258,292],[240,266]]),'#eba52e',[228,220,284,292],{edge:1});g.fillStyle='#8a5414';for(const s of[-1,1])g.fill(oval(256+s*9,240,2.6,4))}};
    return{q,body(){
      part(through([[196,500],[300,500],[290,574],[250,588],[206,574]]),d,[190,490,304,588],{});
      part(through([[250,70],[366,110],[424,220],[438,360],[404,480],[330,548],[250,560],[168,548],[98,480],[62,360],[76,220],[134,110]]),c,[60,70,440,562],{fur:500,lean:1.6,on(){mark(oval(256,430,132,140),b,1);scallops(150,376,344,540,48,mix(c,b,.25))}});
      for(const s of[-1,1]){const X=x=>250+s*x;part(through([[X(160),232],[X(196),300],[X(204),400],[X(176),500],[X(142),470],[X(122),380],[X(126),280]]),mix(c,d,.45),s<0?[46,230,130,500]:[370,230,454,500],{fur:80,on(){scallops(s<0?40:366,s<0?140:460,300,500,34,dark(d,.2))}})}
      for(const x of[196,312]){for(const i of[-1,0,1])part(oval(x+i*19,566,12,20,-i*.25),'#e79a2b',[x+i*19-12,546,x+i*19+12,586],{edge:.9})}
      for(const p of[[[84,186],[72,100],[60,28],[128,60],[196,104]],[[316,104],[384,58],[446,24],[438,100],[424,186]]])part(through(p),mix(c,d,.35),[p[0][0]-20,24,p[0][0]+110,186],{fur:60});
      part(through([[256,84],[352,100],[420,164],[424,236],[384,300],[310,322],[256,316],[200,322],[126,302],[84,238],[88,166],[158,100]]),c,[82,84,426,324],{fur:420,lean:1.6,on(){mark(tube([[256,70,34],[256,150,20],[256,206,4]]),d,.8)}});
      part(oval(182,206,80,84,.12),b,[102,122,262,290],{fur:90,k:.6,edge:.7});part(oval(330,204,76,82,-.12),b,[254,122,406,286],{fur:90,k:.6,edge:.7})}}}}};

const of=(name,coat)=>{const k=KINDS[name];return k.make(k.coats[coat]||Object.values(k.coats)[0])},size=name=>KINDS[name].cut.slice(2);
const sheet=(ctx,name,coat,f)=>{const was=g,[x,y]=KINDS[name].cut;g=ctx;g.save();g.translate(-x,-y);f(of(name,coat));g.restore();g=was};
const face=(ctx,name,coat,o)=>sheet(ctx,name,coat,a=>visage(a.q,o));
return{names:Object.keys(KINDS),size,face,coats:name=>Object.keys(KINDS[name].coats),eyes:name=>{const[x,y,w,h]=KINDS[name].cut;return of(name).q.eyes.map(([X,Y,r])=>[(X-x)/w,(Y-y)/h,r/w])},
  draw(ctx,name,coat){sheet(ctx,name,coat,a=>{a.body();visage(a.q)})},
  // The face over a picture that play.js has just drawn, with the middle of its foot at 0, 0. d.animal = [name, coat], see realistic.art. o = {feels, talk, look, T, blink}
  over(ctx,d,o){const[name,coat]=d.animal,[a,b,w,h]=d.box,[W,H]=size(name),k=400/Math.max(w,h),s=d.real?1:720/Math.max(W,H),e=n=>d.real?0:24+(720-n*s)/2;ctx.save();ctx.translate((e(W)-a-w/2)*k,(e(H)-b-h)*k);ctx.scale(s*k,s*k);face(ctx,name,coat,o);ctx.restore()}}})();
