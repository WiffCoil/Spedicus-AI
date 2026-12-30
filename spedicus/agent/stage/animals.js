// The animals that are painted by hand, in code; ANIMALS.names says which. The pictures in stage/real were made from this, see scripts/draw_animals.py.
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

// ---- the animals: cut = the part of the sheet that is the picture: x, y, w, h. It is not wider than high, or the animal floats in the silent films ----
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
dog:{cut:[38,58,602,604],coats:{brown:['#a8703f','#f3dfc0','#6e4527'],black:['#4a4552','#e6e0e4','#2d2936'],white:['#f2ece2','#ffffff','#b98d62'],grey:['#949aa8','#eceaee','#646b7c'],golden:['#e3ae5c','#fbeccb','#b97f35']},
  make([c,b,d]){const leg=paw(c,b),q={eyes:[[390,196,39],[498,192,36]],lid:c,brow:dark(d,.3),mouth:[452,302,64],muzzle(){part(through([[450,206],[494,226],[534,268],[532,322],[494,354],[450,360],[402,352],[368,318],[370,266],[408,228]]),b,[366,206,536,360],{edge:.5,k:.45})},
      over(){part(through([[414,240],[450,228],[488,240],[482,266],[452,280],[420,266]]),'#262030',[414,228,488,280],{edge:.7,k:.6});g.fillStyle='#ffffffb0';g.fill(oval(438,242,11,5,-.2));stroke(through([[451,280],[451,314]],true),4,'#2a1426')}};
    return{q,body(){
      const tail=tube([[150,440,24],[98,408,24],[66,350,21],[62,290,17],[84,238,10]]);part(tail,c,[36,220,160,466],{fur:150,lean:1.8,on(){mark(oval(80,246,40,32),b,1)}});
      leg(218,630,32,1);leg(466,630,32,1);
      part(through([[430,340],[496,396],[500,474],[452,524],[350,520],[230,524],[146,526],[96,478],[102,402],[156,356],[260,356],[350,336]]),c,[92,332,504,530],{fur:700,lean:2.6,on(){mark(oval(472,456,52,92,.1),b,1);mark(oval(262,372,86,48,.05),d,.6)}});
      part(oval(164,478,72,70),c,[86,406,240,552],{fur:240,edge:0,k:.6,lean:1.8});stroke(through([[214,428],[236,478],[214,528]],true),3,dark(c,.42));leg(150,658,36);leg(388,658,35);
      const band=through([[352,336],[400,372],[460,382],[520,358]],true);stroke(band,29,'#7d1d2b');stroke(band,23,'#d8394a');part(oval(462,400,19),'#f0bd45',[443,381,481,419],{});
      part(through([[446,62],[520,78],[572,136],[588,212],[572,292],[520,350],[450,372],[380,352],[324,296],[304,214],[318,136],[372,78]]),c,[302,60,590,374],{fur:560,lean:1.6,on(){mark(tube([[448,56,24],[450,150,20],[451,230,44]]),b,.95);mark(oval(500,186,58,64,.2),d,.7)}});
      for(const[p,x]of[[[[372,78],[330,84],[284,140],[252,226],[250,300],[282,336],[322,306],[344,234],[368,160],[392,104]],250],[[[512,74],[556,84],[600,140],[630,222],[634,292],[606,328],[572,300],[556,232],[532,158],[506,106]],500]])part(through(p),d,[x,74,x+138,338],{fur:160,lean:1.8,k:.8})}}}},
fox:{cut:[14,13,634,649],coats:{orange:['#e67a34','#fff3e2','#4a2c30','#c58a2a'],white:['#f3efe9','#ffffff','#c9c3c8','#6fa9d0'],grey:['#8f929e','#eeebee','#4b4a58','#c58a2a'],black:['#4b4552','#d9d3da','#2c2835','#e0b23a']},
  make([c,b,d,iris]){const leg=paw(c,d),q={eyes:[[386,214,35],[512,210,32]],iris,lid:c,brow:dark(c,.6),mouth:[456,338,34],muzzle(){part(through([[454,246],[492,276],[508,320],[490,356],[456,372],[420,358],[402,322],[416,278]]),b,[402,246,508,372],{edge:0,k:.3})},
      over(){part(through([[430,292],[456,282],[484,292],[478,312],[457,324],[436,312]]),'#262030',[430,282,484,324],{edge:.7,k:.6});g.fillStyle='#ffffffb0';g.fill(oval(448,294,8,4,-.2));stroke(through([[457,324],[457,344]],true),3.6,'#2a1426')}};
    return{q,body(){
      part(through([[176,430],[120,446],[56,410],[20,330],[26,240],[70,166],[120,126],[134,180],[158,250],[166,330],[196,390]]),c,[16,120,200,450],{fur:360,lean:-1.2,on(){mark(through([[10,200],[60,214],[90,190],[120,222],[170,206],[150,90],[40,100]]),b,1)}});
      leg(234,632,26,1);leg(462,632,26,1);
      part(through([[420,350],[482,404],[486,478],[440,520],[340,506],[240,506],[164,514],[122,474],[126,404],[176,366],[270,362],[350,344]]),c,[118,340,490,520],{fur:640,lean:2.6,on(){mark(oval(460,450,46,92,.1),b,1)}});
      part(oval(180,470,62,64),c,[110,404,248,540],{fur:200,edge:0,k:.6,lean:1.8});stroke(through([[224,424],[244,470],[224,516]],true),3,dark(c,.42));leg(168,658,29);leg(392,658,28);
      for(const[p,i]of[[[[326,180],[306,100],[318,18],[374,64],[422,124]],[[344,140],[330,92],[334,54],[370,84],[394,116]]],[[[486,122],[536,60],[594,18],[602,100],[578,180]],[[514,118],[548,78],[580,52],[584,96],[566,142]]]]){part(through(p),c,[302,14,606,184],{fur:80,k:.7,on(){mark(oval(p[2][0],p[2][1]+8,46,46),d,.95)}});part(through(i),mix(b,'#d79a98',.3),[326,50,588,144],{edge:0,k:.6})}
      part(through([[452,82],[534,100],[584,166],[606,232],[644,276],[582,304],[530,342],[492,376],[456,388],[418,376],[376,342],[322,306],[262,280],[302,232],[322,166],[372,100]]),c,[262,80,646,390],{fur:560,lean:1.6,on(){mark(through([[240,262],[330,262],[396,272],[440,300],[474,300],[516,270],[580,260],[670,258],[560,420],[350,420]]),b,1)}})}}}},
rabbit:{cut:[82,8,372,700],coats:{brown:['#b48a62','#f6e8d2','#e39b98'],white:['#f5f1ea','#ffffff','#f0abae'],grey:['#a0a3ae','#efedf0','#e39ba0'],black:['#4c4753','#b9b1bd','#c98a92']},
  make([c,b,p]){const q={eyes:[[252,308,40],[376,304,37]],lid:c,brow:dark(c,.66),mouth:[322,386,42],omega:1,muzzle(){part(through([[322,336],[362,342],[392,370],[380,404],[322,418],[266,406],[252,372],[282,344]]),b,[252,336,392,418],{edge:0,k:.4})},
      over(open){if(open<.1){const s=new Path2D();s.roundRect(309,389,27,24,5);g.fillStyle='#fffdf4';g.fill(s);stroke(s,3,'#2a1426');stroke(through([[322.5,391],[322.5,410]],true),2.4,'#2a1426')}part(through([[302,346],[322,341],[343,346],[336,361],[322,369],[309,361]]),mix(p,'#e0607a',.5),[302,341,343,369],{edge:.8});stroke(through([[322,369],[322,385]],true),3.6,'#2a1426');
        for(const s of[-1,1])for(const i of[0,1,2])stroke(through([[322+s*46,366+i*9],[322+s*76,360+i*14],[322+s*(s>0?100-i*7:112-i*6),358+i*22]],true),2.4,mix(dark(c,.5),'#cfc9da',c=='#4c4753'?.8:0))}};
    return{q,body(){
      part(oval(132,610,46,44),b,[86,566,178,654],{fur:160});
      for(const[o,i,x]of[[[[336,226],[326,130],[352,40],[392,14],[420,58],[418,146],[388,236]],[[356,206],[350,130],[370,64],[390,48],[402,84],[396,150],[374,214]],326],[[[214,240],[178,150],[172,56],[204,12],[246,40],[272,130],[276,230]],[[224,212],[200,140],[196,70],[210,46],[232,72],[248,140],[252,212]],170]]){part(through(o),c,[x,12,x+106,240],{fur:160,k:.8});part(through(i),p,[x+20,46,x+90,214],{edge:0,k:.8})}
      part(through([[290,410],[366,450],[402,530],[402,616],[350,676],[270,686],[190,676],[144,612],[150,530],[212,446]]),c,[140,408,406,688],{fur:560,lean:1.7,on(){mark(oval(312,570,70,96),b,1)}});
      part(oval(206,622,66,60,.2),c,[136,556,276,686],{fur:200,edge:0,k:.6});stroke(through([[236,564],[270,606],[262,656]],true),3,dark(c,.42));
      for(const[x,y]of[[226,690],[368,686]]){part(through([[x-56,y-18],[x,y-34],[x+56,y-24],[x+74,y-4],[x+50,y+12],[x-10,y+14],[x-58,y+8]]),c,[x-60,y-34,x+76,y+14],{fur:70});toes(x+46,y+7,20,c)}
      part(through([[312,186],[388,204],[436,256],[450,328],[424,394],[370,430],[308,436],[242,426],[194,386],[176,320],[196,248],[244,202]]),c,[174,184,452,438],{fur:480,lean:1.7,on(){mark(oval(320,404,92,46),b,.95);for(const[x,r]of[[252,56],[376,52]])mark(oval(x,304,r,r),b,.55)}});blur(222,376,32,'#f08a94');blur(414,372,28,'#f08a94');
      for(const[t,h]of[[[[214,480,25],[238,530,23],[284,548,20]],[298,546]],[[[388,480,22],[392,524,21],[362,546,19]],[352,545]]]){part(tube(t),c,[186,452,420,576],{fur:60});part(oval(...h,22,20),b,[h[0]-22,h[1]-20,h[0]+22,h[1]+20],{edge:.8});toes(h[0]+3,h[1]+16,10,b)}}}}},
horse:{cut:[19,12,583,748],coats:{brown:['#a4683d','#e8c9a0','#4a2c24'],black:['#4b4551','#8a8190','#26222d'],white:['#f1ece4','#e9d3c8','#c9c0ba'],grey:['#9a9eab','#d6d2d8','#5f6373'],golden:['#d9a45a','#f6e2bd','#f7ead0']},
  make([c,b,d]){const leg=(x,y,w,far)=>{const q=far?dark(c,.18):c;part(through([[x-w*1.2,y-210],[x+w*1.2,y-210],[x+w*.86,y-120],[x+w*.8,y-60],[x+w*.98,y-24],[x+w*1.12,y-2],[x,y],[x-w*1.12,y-2],[x-w*.98,y-24],[x-w*.8,y-60],[x-w*.86,y-120]]),q,[x-w*1.3,y-216,x+w*1.3,y],{fur:80,top:y-150,k:far?1:.5,on(){mark(oval(x,y-34,w*2,32),mix(b,'#ffffff',.4),1);g.fillStyle='#3b2c36';g.fillRect(x-w*2,y-27,w*4,40)}})};
    const hair=(p,b_)=>part(through(p),d,b_,{fur:0,on(){const[x,y,X,Y]=b_;for(let i=0;i<9;i++)stroke(through([[x+(X-x)*(i/9),y-10],[x+(X-x)*(i/9+.1),(y+Y)/2],[x+(X-x)*(i/9-.05),Y+10]],true),2,dark(d,.35))}});
    const q={eyes:[[438,196,32],[546,192,29]],lid:c,brow:dark(d,.4),mouth:[508,384,50],muzzle(){part(through([[500,282],[552,292],[588,332],[584,386],[546,420],[494,424],[440,410],[416,366],[424,318],[456,290]]),b,[414,280,590,426],{fur:70,edge:.4,k:.6})},
      over(){for(const[x,r]of[[468,-.35],[542,.35]]){g.fillStyle='#4a2834';g.fill(oval(x,334,11,16,r))}}};
    return{q,body(){
      hair([[130,392],[84,376],[44,420],[30,510],[42,600],[24,664],[74,650],[104,588],[116,500],[146,450]],[24,376,150,668]);
      leg(222,730,27,1);leg(452,730,27,1);
      part(through([[430,400],[480,456],[474,532],[420,578],[320,584],[220,586],[142,572],[104,510],[112,428],[170,388],[260,398],[340,392]]),c,[100,380,484,590],{fur:640,lean:2.6,on(){mark(oval(300,596,160,34),b,.7)}});
      part(through([[366,180],[440,160],[500,250],[494,360],[488,470],[440,530],[380,520],[310,440],[300,400],[338,320]]),c,[296,160,502,532],{fur:300,lean:1.9,edge:0,k:.25});stroke(through([[490,350],[490,440],[474,510]],true),3,dark(c,.5));
      leg(150,756,31);leg(388,756,30);
      hair([[400,90],[352,116],[322,190],[306,270],[282,340],[270,424],[318,408],[340,440],[366,380],[392,320],[404,230],[424,140]],[268,88,426,442]);
      for(const[p,i]of[[[[398,130],[384,72],[402,18],[438,52],[454,106]],[[410,112],[400,72],[408,46],[428,68],[438,100]]],[[[514,104],[534,50],[572,16],[588,72],[572,130]],[[532,104],[546,64],[566,44],[572,74],[560,112]]]]){part(through(p),c,[382,14,590,134],{fur:40,k:.7});part(through(i),mix('#d79a98',c,.35),[398,42,576,116],{edge:0,k:.6})}
      part(through([[486,84],[552,100],[588,160],[592,226],[584,290],[598,340],[588,396],[546,430],[492,434],[434,418],[406,368],[416,300],[398,232],[392,160],[424,104]]),c,[390,82,600,436],{fur:420,lean:1.6,on(){mark(tube([[494,110,16],[496,200,18],[502,300,34]]),mix(b,'#ffffff',.7),1)}});
      hair([[486,66],[446,70],[440,110],[462,150],[474,126],[492,172],[508,130],[528,150],[534,100],[516,72]],[438,64,536,172])}}}},
rat:{cut:[9,-200,686,686],coats:{grey:['#77727f','#c9c2ca','#d9959a'],black:['#48434f','#8d8593','#c07f88'],white:['#f1ece6','#ffffff','#eba6a9'],brown:['#86664f','#dcc3a3','#d28f8a']},
  make([c,b,p]){const q={eyes:[[498,190,28],[584,190,24]],lid:c,brow:dark(c,.7),mouth:[592,294,32],muzzle(){part(through([[560,234],[620,232],[668,254],[672,284],[634,310],[584,322],[532,312],[514,278]]),b,[512,232,674,322],{edge:0,k:.4})},
      over(open){if(open<.1){const s=new Path2D();s.roundRect(588,300,16,23,3);g.fillStyle='#f7e3a4';g.fill(s);stroke(s,2.8,'#2a1426');stroke(through([[596,302],[596,320]],true),2,'#2a1426')}part(oval(664,254,21,17,.2),mix(p,'#d0506a',.4),[643,237,685,271],{edge:.9});g.fillStyle='#fff';g.fill(oval(657,248,6,3.5));
        for(const i of[0,1,2])stroke(through([[574,268+i*9],[534,262+i*15],[490-i*-6,264+i*23]],true),2.4,'#4b3f50')}};
    return{q,body(){
      part(tube([[180,430,18],[110,446,16],[44,410,14],[26,330,12],[60,256,10],[110,216,8],[104,160,6],[70,130,3]]),p,[14,120,190,466],{on(){for(let i=0;i<34;i++)stroke(through([[10+i*6,120+i*11],[80+i*4,110+i*10]],true),1.6,'#24143a26')}});
      const foot=(x,y,far)=>{part(through([[x-36,y-18],[x,y-30],[x+42,y-22],[x+58,y-6],[x+36,y+4],[x-14,y+6],[x-38,y]]),far?dark(p,.15):p,[x-38,y-30,x+60,y+6],{});toes(x+34,y+2,15,p,3)};
      foot(290,454,1);foot(520,452,1);
      part(oval(560,110,38,40),dark(c,.12),[522,70,598,150],{fur:40});part(oval(562,114,25,27),p,[536,86,588,142],{edge:0,k:.8});
      part(through([[480,210],[546,300],[552,390],[506,444],[400,460],[270,464],[176,448],[132,380],[140,284],[204,196],[300,150],[400,160]]),c,[128,146,556,466],{fur:820,lean:2.5,on(){mark(oval(420,466,190,48),b,.95);mark(oval(300,150,150,40),dark(c,.4),.5)}});
      part(oval(226,376,90,84),c,[136,292,320,464],{fur:260,edge:0,k:.6,lean:1.9});stroke(through([[288,312],[318,376],[292,440]],true),3,dark(c,.42));foot(214,476);
      part(through([[466,100],[540,104],[604,146],[650,210],[690,252],[676,290],[628,318],[566,336],[490,330],[426,290],[398,224],[412,148]]),c,[396,98,692,338],{fur:460,lean:1.2,on(){mark(oval(590,306,120,40),b,.9)}});
      part(oval(430,116,48,50,-.2),c,[382,66,478,166],{fur:70});part(oval(430,120,32,35,-.2),p,[398,84,462,156],{edge:0,k:.8});
      part(tube([[440,376,30],[448,424,24],[462,452,16]]),c,[404,340,484,470],{fur:70,top:390});foot(466,476)}}}},
duck:{cut:[18,0,510,664],coats:{white:['#f7f3ea','#ffffff','#d6cec6'],brown:['#a07a56','#e6cfa9','#6b4a35'],golden:['#f7cf4e','#fdeaa0','#d99b2e'],black:['#4b4753','#8a8391','#2d2936'],grey:['#a3a6b1','#e9e7ea','#6d7180']},
  make([c,b,d]){const o='#f09a2e',q={beak:1,eyes:[[354,142,34],[452,138,31]],lid:c,brow:dark(d,.5),mouth:[410,220,40],muzzle(){},
      over(open){if(open)part(through([[362,206],[458,206],[470,222+open*20],[414,232+open*38],[352,222+open*20]]),'#8e2f3c',[350,206,472,272],{edge:1,on(){g.fillStyle=dark(o,.1);g.fill(oval(412,242+open*30,60,14))}});part(through([[348,196],[384,176],[412,170],[444,175],[486,192],[510,212],[488,230],[414,236],[338,232],[318,214]]),o,[318,168,510,238],{k:.8});g.fillStyle='#8a4a14';for(const x of[396,430])g.fill(oval(x,188,5,3))}};
    return{q,body(){
      for(const[x,f]of[[246,0],[372,1]]){const z=f?dark(o,.14):o;part(tube([[x,540,13],[x,590,12],[x+2,626,12]]),z,[x-16,530,x+16,630],{});part(through([[x-16,622],[x+20,612],[x+66,634],[x+74,652],[x+44,648],[x+26,660],[x+4,650],[x-22,656],[x-30,640]]),z,[x-30,612,x+76,660],{})}
      part(through([[330,280],[440,300],[498,380],[492,480],[424,550],[310,570],[200,552],[120,490],[70,410],[24,350],[34,318],[90,330],[150,350],[230,330]]),c,[20,276,502,574],{fur:460,lean:2.6,on(){mark(oval(410,470,96,90),b,1)}});
      part(through([[320,90],[480,90],[480,240],[470,340],[420,390],[340,372],[300,320],[316,230]]),c,[296,86,484,392],{fur:120,edge:0,k:.08});stroke(through([[316,250],[304,300],[272,326]],true),3,dark(c,.5));stroke(through([[474,250],[470,300],[486,346]],true),3,dark(c,.5));
      part(through([[150,384],[230,366],[320,390],[350,440],[320,496],[250,520],[170,512],[104,470],[74,440],[110,430]]),mix(c,d,.35),[74,364,352,522],{fur:120,on(){for(const i of[0,1,2])stroke(through([[330-i*20,430+i*24],[240,470+i*18],[120+i*26,446+i*24]],true),3,dark(mix(c,d,.35),.35))}});
      part(through([[402,38],[474,56],[518,112],[520,184],[482,244],[404,264],[330,244],[288,184],[290,112],[334,56]]),c,[286,36,522,266],{fur:320,lean:1.6});part(through([[380,44],[364,16],[392,22],[402,4],[418,24],[440,18],[426,46]]),c,[362,4,442,48],{k:.4})}}}},
bird:{cut:[9,2,519,607],coats:{blue:['#4f8fd0','#fbe3c0','#2d5c98'],red:['#d8503f','#f8d9bb','#96302c'],golden:['#f4c841','#fdf0b4','#cc8f27'],green:['#6aa84f','#eef0bd','#3f7138'],brown:['#9a6f4c','#f0dcbc','#64432f'],black:['#4a4653','#8d8694','#2b2734'],white:['#f4f0e8','#ffffff','#c9c1bb']},
  make([c,b,d]){const o='#f0a033',q={beak:1,eyes:[[286,206,42],[410,202,39]],lid:c,brow:dark(d,.4),mouth:[356,264,30],muzzle(){},
      over(open){if(open)part(through([[326,254],[390,254],[384,268+open*20],[358,280+open*28],[332,268+open*20]]),'#8e2f3c',[324,252,392,312],{edge:1});part(through([[318,250],[340,232],[358,226],[378,231],[402,248],[384,264],[360,288],[336,266]]),o,[318,226,402,288],{k:.9})}};
    return{q,body(){
      part(through([[150,390],[90,420],[24,424],[14,452],[40,470],[30,496],[70,500],[130,480],[196,450]]),d,[12,386,200,502],{fur:60,lean:2.9,on(){for(const i of[0,1])stroke(through([[40,470-i*22],[110,452-i*16],[180,420]],true),3,dark(d,.4))}});
      for(const x of[290,384]){stroke(through([[x,520],[x+2,584]],true),15,dark(o,.5));stroke(through([[x,520],[x+2,584]],true),10,o);for(const e of[-30,2,32]){stroke(through([[x+2,582],[x+e,600]],true),14,dark(o,.5));stroke(through([[x+2,582],[x+e,600]],true),9,o)}}
      part(through([[344,60],[440,84],[504,160],[524,270],[506,400],[440,500],[340,536],[230,510],[154,430],[136,320],[166,190],[236,92]]),c,[134,58,526,540],{fur:620,lean:1.7,on(){mark(oval(378,412,118,124,-.1),b,1);for(const[x,r]of[[286,66],[410,62]])mark(oval(x,212,r,r),mix(c,b,.45),.8)}});
      part(through([[320,72],[290,26],[326,34],[340,6],[360,36],[392,22],[376,72]]),c,[288,4,394,76],{k:.5});blur(236,276,30,'#f27a72');blur(462,272,27,'#f27a72');
      part(through([[176,316],[236,306],[284,350],[286,420],[244,472],[176,488],[106,470],[132,440],[104,420],[140,396],[134,350]]),mix(c,d,.6),[102,304,290,490],{fur:140,lean:2.4,on(){for(const i of[0,1,2])stroke(through([[150+i*26,350+i*36],[196+i*18,376+i*30],[250+i*8,366+i*30]],true),3.4,dark(d,.25))}})}}}},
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
