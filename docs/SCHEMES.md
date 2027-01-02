# Schemes and blueprints

How Spedicus makes films that do not all look like the same film with another filter.

## Places: blueprints (`stage/blueprints.json`, `places.py`, `stage/build.js`)

A blueprint says what makes a kitchen a kitchen: what has to be there, what may be there, where things go and what they can look like.
For every film Spedicus designs a new one from it (`Film.design` in `explain.py`), or chance does if he finds nothing. Within one film
a place stays the same. The last designs of a place are remembered, so that the next film gets another one.

To add a place: write its blueprint, and build parts that are new in `build.js`. A part with `"picture"` or `"beast"` needs no building: it is the painted picture of that name.

**Weather and size.** `explain.weather` reads from the lines whether it rains or snows, and it goes on until a line ends it. Outside, `S.room` then adds dark clouds and the rain or snow to the pieces, so every style draws them its own way without doing anything for it. `schemes.TALL` knows how tall things are, from the blueprints. What is taller than most people gets `shot.tall`, and `S.real(name)` says how tall it is beside a person. `S.cast` keeps to it; a scheme that places things itself has to ask for it.
**Who somebody is.** `S.hair(look, r)` knows what each role wears on its head: a helmet with a plume, a space helmet, the mirror of a doctor, goggles, a wig. `S.gear(look)` says which one, from `look.gear`, the clothes and the extras. A scheme draws the shapes in `hat` with its own brush, and `mask` (an eye patch, a burglar's mask) over the face. A new role gets its shape there once, and every style can draw it. The clothes of a role (a wedding dress, a wet suit) keep their colours through `S.coat`, whatever the palette of the style.

**Who lies on the ground.** `s.down` names the animals that fell over: `{"opossum": ["falls", "drops"]}`, with the word at which it happens, and then `lies` and `rises`. `S.deed` turns them onto their backs and `S.put` shuts their eyes, so a scheme that uses these two has nothing to do. Look at it with `scripts/look_at_style.py STYLE PICTURE --thing opossum --down`.
**Who does something is seen.** `schemes.DOER` knows lines that tell what somebody does. They get a scene with people, and no scene that shows only a thing.
**Night.** The colours of `S.scenery` are those of the night by themselves, with a moon and stars among its shapes; `moonlit: 1` is for a style that has a moon of its own, and
`moonx` puts it elsewhere. A style that does not paint its sky from there says `dusk` (the colour that everything gets at night) and `moon(path, big)`, which makes the moon and the
stars in its own material. A lamp, a candle or a fire then lights its surroundings by itself. No sun at night.
**Walls and floors.** A room's blueprint look says what they are made of: brick, planks, tiles, flowered paper, a checkered floor. `S.walls(q, y, fill, line)` and `S.floors(q, y, fill, line)`
give a style the shapes, and it brings its own two brushes; `S.laid(q, y, wallColour, floorColour)` does it in two tones of the colour that is there. A new kind goes into `WALLS` or `FLOORS`
in `scheme.js` (and into `world.js` for the 3D stage), and then every style has it.
**A way through the country needs country.** `"land": true` marks scenes with hills, trees or a railway. Nobody runs through them aboard a ship or in a kitchen.

**A picture for every word.** `"each": true` gives a scene `q.s.shows`, the thing that each of its words names, as every scene for steps has it.
`"words"` and `"phrases"` say by which words of a line the place is known, `"seasons"` and `"times"` when it can be (no snow in the desert), and `"grass"` gives the ground another green.
What a place `must` have is drawn first, also in the flat styles, which have room for three to six pieces. `"own": 1` is for the sea, space, the car,
the bus, the cave, the inside of the body and of a machine, and under the ground: every style, and the 3D stage, keeps its own picture of them, and the blueprint only says what stands in it (`S.own(set)` in `scheme.js`, `o.set` in `world.js`).

## Art styles: schemes (`stage/schemes.json`, `schemes.py`, `stage/scheme.js`, `stage/scheme_ID.js`)

A filter lies over a film that was shot anyway. A scheme makes the film itself. It has

- its own scenes, that only this style can have (a tarot card is turned, a boss has a life bar, a neon sign switches from red to green),
- its own people, and its own way to move,
- its own way to get from one scene to the next (a page turns, we walk on along the board, a curtain falls),
- its own lettering.

`schemes.json` tells Spedicus in words what the scenes are and when they fit (`needs`). For each line he chooses one, and up to four words of
that line which are seen in it (`Film.staging`). The rules in `schemes.py` keep it honest: only scenes that fit, not the two that were just
seen, and only words that the voice says. `scheme.js` is what all schemes share: flat cut-outs of the 3D things, their lines as strokes, poses
of people as angles. `scheme_ID.js` draws one of them.

A line may be about people and name no thing at all: "dozens of people danced with her". `"alone": true` marks the scenes that are a picture
even then. Who else is there comes with the shot (`folk`, and `folk_does`); the person of a scheme calls `S.company` first, which draws them
around whoever plays the main part. `S.num` is the number of a line to count up to, and 0 for a year. `S.herd` draws as many of a thing as the
line tells of (`many`).

**Hands and states.** `S.HELD` are the deeds with something in the hand. `S.fills(s)` says that there is something below it: what the milk is poured into, or what the pencil writes on.
`STATES` in `explain.py` reads what a thing is like after its name ("your plate is empty"), and `Film.exact` sees to it that the picture is the one this line means.
What somebody does comes from the line too: `tic(say)` finds what the body does (cries, claps, looks up), `hand(say, own)` what is in the hand and how it is used (an onion is cut with a knife, a floor is mopped with a mop), and `gait(say)` how somebody gets somewhere (walks, climbs, falls). `Film.hands` puts all three into the shots at the end, so that nothing changes them afterwards.
A new deed needs a pose in `act.js`, in `scheme.js` and in `scheme_pixel.js`; the tests name the one that is missing.

`later` keeps a scene out of the first picture, where the title is, and `becomes` marks the one that shows what turns into what.

A scene with `"acts": true` can show something happening to the thing. A line in which something happens only gets one of those.

Styles without a `scheme_ID.js` still paint over the usual 3D film with a filter from `looks.js`.

To add one, write its scenes into `schemes.json` and draw them in `scheme_ID.js`, with `end`, `turn`, `caption` and `cover`. If a scene would
work just as well in another style, it is not finished. `tests/test_places_and_schemes.py` checks that nothing is missing.

What a new scheme does not have to invent again is in `scheme.js`: `S.scenery` (walls, floor, hills and sky of any place as plain shapes),
`S.cast` (where somebody, the thing and a second thing stand, and who holds what), `S.actor` with `S.joints` (every deed as the angles of arms
and legs), `S.act` (what happens to a thing), `S.hair` (hair, beards and hats as shapes). How a person is *drawn* is never shared: clay rolls
thick limbs, paper pins strips of card together, a hand puppet has no legs at all.

To see a whole style on one picture, without a story or a model:

```bash
python scripts/look_at_style.py neon neon.jpg
```

`--place forest`, `--who kid` and `--thing bear` choose what is in the pictures, `--seed 4` builds the place anew, `--only a,b` shows two scenes larger.
With `--deeds` it shows everything that can happen to a thing instead: it cracks open, rolls, goes dark. Look at both before a style is finished.

## The storyboard (`storyboard.py`)

A small model that looks for pictures afterwards takes a word of the line and shows that. So the pictures come first:

1. **Plan.** Before he writes, he plans the scenes: who does what, and what is new in it. One of the three tries is told freely, two follow the plan.
2. **Storyboard.** When the lines are finished, he says for all of them at once what each talks about and what one sees. That is how "it" gets a picture.
3. **Read.** The program reads from the words of a line what happens to which thing: "the egg is heavy enough to roll" is an egg that rolls.
   What another line tells belongs to that line.
4. **Check.** Each picture is laid next to its line. What the line does not talk about is taken out, what it names is put in, and no two pictures
   in a row are the same. What was changed is in `how-it-was-written.txt`.

To teach him something new that can happen, add its words to `DEEDS` and its name to `NEW` and `SOUNDS`, and draw it in `scheme.js` (`S.deed`, `S.effect`) and in
`act.js`. `tests/test_storyboard.py` checks that nothing is missing.

## Stories without words (`silent.py`, `stage/tale.js`)

`silent.py` holds the shapes of the stories, the menus he casts them from, and `ACTS`: how long each performance takes and what is heard in it.
`tale.js` performs them. It remembers where everybody stands from one performance to the next. The scheme draws the place and paints the animals. For
that it exports one more line, and then `styles.py` knows that the style can tell such a story:

```js
return {scenes, tale: {scene: 'scenery', y: FLOOR, put: (cut, tall) => S.put(cut, painted(cut), tall)}, ...};
```

`scene` is the plainest scene of the scheme, which is drawn without anybody in it, `y` is the floor, and `put` paints one thing as tall as it is told.
A new performance needs a function in `tale.js` and a line in `ACTS`; `tests/test_silent.py` checks that both are there.

`stage/eyes.json` says where the eyes are in each animal's picture: x, y and size, as parts of its width and height. `tale.js` draws living eyes there,
which look at what matters, blink, cry and glare. Whoever is to act needs an entry, and the same test checks that.

Animals are seen as their painted pictures in `stage/real`, in every style with a scheme: the solid ones of the 3D film all look a bit like a horse.
134 animals and creatures, from the alien to the zombie, are painted by `stage/wild.js`, `stage/wild_more.js` and `stage/wild_rare.js`, each with a build and marks of its own. To change one or add one, paint it there and run
`python scripts/draw_wild.py NAME`, which also writes where its eyes are into `stage/wild_eyes.json`. In a scheme such a cut-out has `cut.beast`: it runs on its own legs, so draw none under it.

They are alive in every art style. `S.put` bends the picture a little before it is drawn: feet step one after the other when the animal goes somewhere, wings at both sides beat, what swims or crawls waves,
everybody breathes, and the lids close over the eyes every few seconds. Which animal moves in which way stands in `AIR`, `HOVER`, `WATER` and `CRAWL` of `ALIVE` in `solid.js`; all others walk. A bird seen from the side must not stand in `AIR`.
A scheme that draws lines or its own sprites instead of `S.put` asks `S.bend(cut)` how the animal is bent just now and puts each point through `S.bent(cut, b, x, y)`. Nobody moves while frozen, melting or cut open.
"Studio 3D" has no scheme. There the picture is blown up into a soft body (`cushion` in `solid.js`), which bends in the same way.

More than 600 things, from the acorn to the x-ray, are painted the same way by `stage/wild_things.js`. Those a line can be searched for stand in `stage/painted.json`, and other words for them in `stage/real/also.json`.
