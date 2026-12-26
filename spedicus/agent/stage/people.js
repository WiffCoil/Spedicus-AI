// Who is who, for both stages: the drawn one (face.js, body.js) and the solid one (solid.js). A film may bring more people: job.people is put in here.
// A look is a few words and colors, so that anybody can be put together. Everything may be left out. people.json says the same words to Python.
//   age: kid, teen, adult, old      build: slim, average, broad, round      tall: .7 to 1.12, by itself .74 for a kid
//   skin, hair, top, top2 (its darker or second color), legs, shoe: colors like #aabbcc
//   cut (hair): tuft, side, short, spiky, curly, afro, long, ponytail, braids, bob, bun, bald, mohawk
//   wear: hoodie, tee, shirt, sweater, jacket, suit, dress, cardigan, overalls, coat, apron, uniform, robe, sport, armor, space
//   hat: cap, straw, helmet, chef, crown, beanie, top, wizard, pirate, cowboy, police, fire, party, headband
//   extras: specs, shades, beard, mustache, lash, freckles, earrings, tie, bow, scarf, cape, badge, eyepatch, mask, stethoscope, wrinkles, blush
const WHO={
  you:{age:'adult',build:'average',hair:'#5a2d1e',cut:'tuft',top:'#18b3a6',top2:'#0f8c86',legs:'#3b4fa8',shoe:'#e8432e',wear:'hoodie'},
  mom:{age:'adult',build:'average',hair:'#8a3b1e',cut:'long',top:'#e8558a',top2:'#c23a6e',legs:'#4a3a78',shoe:'#5b3b8c',wear:'dress',extras:['lash','earrings']},
  dad:{age:'adult',build:'broad',tall:1.05,hair:'#3a2a22',cut:'side',top:'#4f7fd6',top2:'#365fb0',legs:'#6b5136',shoe:'#4a3428',wear:'shirt',extras:['mustache']},
  grandma:{age:'old',build:'round',tall:.92,hair:'#d9d6e6',cut:'bun',top:'#9a6fd0',top2:'#7a50b4',legs:'#7a5a8c',shoe:'#b52a18',wear:'cardigan',extras:['specs','lash','wrinkles']},
  grandpa:{age:'old',build:'slim',tall:.96,hair:'#e4e2ea',cut:'bald',top:'#7a8f5a',top2:'#5d7042',legs:'#6b5a48',shoe:'#4a3428',wear:'sweater',extras:['specs','mustache','bow','wrinkles']},
  kid:{age:'kid',build:'slim',hair:'#c9772a',cut:'short',hat:'cap',top:'#ffb52e',top2:'#e08f10',legs:'#2f7d5b',shoe:'#4aa3ff',wear:'tee',extras:['freckles']},
  friend:{age:'adult',build:'slim',hair:'#2b2330',skin:'#a86d48',cut:'curly',top:'#ff7a3c',top2:'#d95a20',legs:'#33406e',shoe:'#ffd83b',wear:'jacket'},
  boss:{age:'adult',build:'round',hair:'#5b5b66',cut:'side',top:'#3b3f55',top2:'#2a2d40',legs:'#2a2d40',shoe:'#1c1c28',wear:'suit',extras:['specs','tie']},
  farmer:{age:'adult',build:'broad',hair:'#7a4a26',cut:'short',hat:'straw',top:'#d9534a',top2:'#3f66b0',legs:'#3f66b0',shoe:'#5a3b22',wear:'overalls'},
  worker:{age:'adult',build:'broad',hair:'#3a2a22',skin:'#c98a5c',cut:'short',hat:'helmet',top:'#ff8a1f',top2:'#d96a08',legs:'#3b4a63',shoe:'#4a3428',wear:'jacket'},
  scientist:{age:'adult',build:'slim',hair:'#2b2330',skin:'#e0a878',cut:'bun',top:'#f4f6fb',top2:'#c9d2e2',legs:'#4a5a78',shoe:'#2b2840',wear:'coat',extras:['specs','lash']},
  cook:{age:'adult',build:'round',hair:'#5a2d1e',cut:'short',hat:'chef',top:'#fdfdfd',top2:'#d5dbe8',legs:'#5b6478',shoe:'#2b2840',wear:'apron',extras:['mustache']},
  king:{age:'old',build:'round',hair:'#8a5a2a',cut:'long',hat:'crown',top:'#8d3fb5',top2:'#ffd83b',legs:'#c23a3a',shoe:'#5a2d1e',wear:'robe',extras:['beard']},
  queen:{age:'adult',build:'slim',hair:'#2f1d18',skin:'#8f5a3c',cut:'long',hat:'crown',top:'#b52a5a',top2:'#ffd83b',legs:'#8a1f44',shoe:'#ffd83b',wear:'dress',extras:['lash','earrings','cape']},
  teacher:{age:'adult',build:'average',hair:'#6b4a2f',skin:'#f0b98c',cut:'bob',top:'#3f9a78',top2:'#2c7259',legs:'#4a4258',shoe:'#5a3428',wear:'sweater',extras:['specs','lash']},
  doctor:{age:'adult',build:'slim',tall:1.03,hair:'#1f1a22',skin:'#7a4a30',cut:'short',top:'#f6f9fc',top2:'#4fb0b8',legs:'#3f6f86',shoe:'#eef2f6',wear:'coat',extras:['stethoscope']},
  'police officer':{age:'adult',build:'broad',hair:'#33251f',cut:'short',hat:'police',top:'#33509a',top2:'#22376e',legs:'#22304f',shoe:'#1c1c28',wear:'uniform',extras:['badge','tie']},
  firefighter:{age:'adult',build:'broad',hair:'#7a3b1e',skin:'#c98a5c',cut:'ponytail',hat:'fire',top:'#c9a24a',top2:'#ffe14a',legs:'#a9843a',shoe:'#1c1c28',wear:'uniform',extras:['lash']},
  astronaut:{age:'adult',build:'average',hair:'#3a2a22',cut:'short',top:'#f2f4f8',top2:'#ff8a1f',legs:'#e2e6ee',shoe:'#9aa3b5',wear:'space'},
  athlete:{age:'teen',build:'slim',tall:1.06,hair:'#1f1a22',skin:'#8f5a3c',cut:'braids',hat:'headband',top:'#ffd83b',top2:'#e8432e',legs:'#e8432e',shoe:'#fdfdfd',wear:'sport'},
  wizard:{age:'old',build:'slim',tall:1.04,hair:'#e9e7ef',cut:'long',hat:'wizard',top:'#4a4fb0',top2:'#ffd83b',legs:'#33367e',shoe:'#5a3b22',wear:'robe',extras:['beard']},
  pirate:{age:'adult',build:'broad',hair:'#2b2330',cut:'long',hat:'pirate',top:'#b5342a',top2:'#f4ecdc',legs:'#4a3a2e',shoe:'#2b2018',wear:'jacket',extras:['eyepatch','beard']},
  knight:{age:'adult',build:'broad',hair:'#a86a35',cut:'side',top:'#b9c4cf',top2:'#3f66b0',legs:'#8d99a6',shoe:'#6b7584',wear:'armor'},
  superhero:{age:'adult',build:'broad',tall:1.08,hair:'#1f1a22',cut:'side',top:'#e8432e',top2:'#ffd83b',legs:'#2f4fb0',shoe:'#ffd83b',wear:'sport',extras:['mask','cape']},
  burglar:{age:'adult',build:'slim',hair:'#33251f',cut:'short',hat:'beanie',top:'#3a3d4a',top2:'#e6e6ea',legs:'#2a2c36',shoe:'#1c1c28',wear:'tee',extras:['mask']},
};
