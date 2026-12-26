# How the people and things of the cartoons are made

A step-by-step guide for everybody who works on Spedicus, people and AI helpers.

## The idea

A cartoon has two styles of people:

- **super toon** (the default): drawn by the stage itself, with thick lines and huge eyes. They are also the reference for the painting.
- **painted film**: painted once, then cut into parts that a small program moves. Their faces look almost real, so they are only used when
  somebody asks for them: *"in the painted film style"*.

## One video, one art style

People, things and places of a video look as if the same hand had drawn them. A bread that looks like a photo, in the hand of a cartoon person,
looks clipped in.

- Nothing is photorealistic. The words that things are painted from (`PROMPT` in `realistic.py`, `DRAW` in `wordbook.py`, `STYLE` in `puppets.py`) ask for a
  cartoon prop of an animated film, and take out words such as "realistic".
- The pictures in `stage/real/` are cartoon props. Most of them are taken from the 3D things of the films.
- Beside super toon people, things get the same thick lines.
- The main things of a story (`fresh` in `cartoon.py`, 4 a film) are painted from scratch for that film, the way the story describes them, if the computer has the
  picture model. A look that the user chose with `change_look` stays.
- **Every art style has a title of its own**, in `stage/styles.json`. Whoever adds a style adds a title, a few words about it and other names for it there,
  and a tile in `stage/styles.jpg`. A test makes sure that no two styles share a name.

Everything is painted on the user's own computer with the picture model of `paint.py` (FLUX.2 klein 4B). Its license
(Apache 2.0) allows using the pictures. Nothing is taken from the internet, and nobody real is copied.

| Part | File |
|---|---|
| Looks of the 25 ready people, and what each word means | `spedicus/agent/stage/people.js` |
| Spedicus's own people, the choice of people for a story, lessons | `spedicus/agent/folk.py` |
| Painting a person | `spedicus/agent/puppets.py` |
| Checking, cutting out, finding the joints | the `puppet` job in `spedicus/agent/picture_worker.py` |
| Moving the painted parts | `spedicus/agent/stage/puppet.js` |
| Finished people: pictures and `puppet.json` | `spedicus/agent/stage/folk/NAME/` |
| Things | `spedicus/agent/realistic.py`, `spedicus/agent/stage/real/` |

## A person, step by step

1. **Write the look down.** Age, build, haircut, clothes, hat, up to two extras and the colors, all chosen from fixed
   lists. That way the same look works for the drawing, the painting and the 3D films.
2. **Draw it.** The stage draws the person with the arms stretched out to the sides, and the head alone. Hair and hat
   are left out of the body picture, so that they do not cover the clothes.
3. **Choose the background.** Plain blue, or plain green if the person wears blue or purple. It is taken away later,
   so its color must not be in the person.
4. **Paint the body.** The drawing goes along as the reference picture, so pose, size and colors stay the same. The
   words name every piece of clothing.
5. **Paint the clothes alone.** The same picture without head and neck, as in photos of clothes in a shop. This gives
   a whole collar that a neck can disappear into.
6. **Paint the head**, calm and with the mouth closed, from the drawn head.
7. **Paint the faces from that head.** Nine more feelings, one with closed eyes and one speaking. The calm head is
   the reference each time, so it stays the same person.
8. **Check every painting by program.** Is the background plain? Does the shape match the reference? Are the arms
   stretched out? Is the head really gone? Has every eye a pupil? What fails is painted again, three times at most.
9. **Look at it.** Programs do not notice that a pirate wears a modern jacket. Somebody who is not told who it should
   be says what they see. If that is wrong, the words get better and it is painted again.
10. **Cut it out.** Take away the background, its light on the edges, shadows and specks. Give the hands the color of
    the face.
11. **Find the joints**: neck, shoulders, elbows, wrists, hips, knees and ankles. They go into `puppet.json`.
12. **Move it.** Arms and legs are strips of the picture that are bent in thin slices, so nothing tears. Faces fade
    into each other. Eyes and mouth are laid on top for blinking and speaking.
13. **Look at it in a film**, in all actions and all feelings, before it counts as finished.

## A thing, step by step

1. Describe it in one sentence: its whole shape, parts and colors.
2. Paint it on plain blue or green, complete, with space around it.
3. Cut it out and check that something sensible is left.
4. Ask somebody who was not told what it is. If they cannot name it, describe it better and paint it again.
5. Keep the picture and the words that worked.

## What Spedicus does by himself

- A story needs a person or thing that he does not have: he makes it with the same steps and keeps it.
- "Make the otter fluffier" or "give mom pink hair": `change_look` makes the new look and keeps it. For a person only
  the part that the wish is about is painted again, over the old painting: the head, or the clothes. If that fails, the
  old look stays. The ready people have their paintings for this in `folk/NAME/paintings`.
- A person from a photo: he describes what he sees, and makes a cartoon figure from the words. The photo itself is not
  painted over.
- "Make up a dentist for the cartoons": `change_look` makes a new person.
- What he learns while looking at his people is kept in `folk/lessons.json` in his home, and helps with the next one.
- His own people are in `people.json`, the wording for things in `real/notes.json`. In a private chat nothing is kept.
- If any of this fails, the film is made without it.

## Lessons learned the hard way

- What is not named becomes modern everyday clothes.
- Without "a neck and nothing below it", heads come with a whole chest.
- Hats, masks and full beards belong to the head picture, never to the body.
- "Remove the head" fails most with robes, armor and beards. Say exactly what stays.
- Animals sometimes get two heads or tails. Look at every picture.
- Two or three paintings at once are the most for a card with 24 GB. With six and the chat model everything crawled.
- The picture model ignores "backwards" for a cap. Say what one sees from the front: the round back, the strap, no peak.
- A small model answers simple yes and no questions about a picture well, but compares badly. So it is asked "Is the hair
  pink?", and the program compares the answers.
- A small model also changes the user's words: a red jacket became a black one. The user's own words come first.

## What a line says is what one sees

`cartoon.py` checks every scene against its line, because small models choose actions at random:

- `DOING` and `moving` turn the words of a line into the action: "slap" pushes, "steals" grabs, "sings" speaks.
- `NEEDS` lists actions that bring a bed, a door or a ladder along. Without a word for it in the line, they are replaced.
- Whoever sings has notes coming out.
- `realistic.heard` finds the things of a line that there is a finished picture of, so they are shown.

## "In this town, everybody ..."

`town.py` makes these: one strange rule, a whole town that follows it, and one who does not. `make_cartoon` uses it when the
idea says "in this town". Code settles the frame, because small models lose the thread: what everybody has, what the hero takes
instead, "Except me", and the rule that turns around at the end. The model writes the jokes in between, one line at a time.
Each line gets its own place (`SCENES`), people whom a line names stand in front, and `towns.json` in his home remembers what
he had already, so that the next town is new. On the stage, `crowd` in a shot is the town: who, how they move, and what all of them have on the head or in the hands.

## Paint the ready people again

This needs the picture model and a graphics card. It paints only what is missing in the folder for the paintings, so
delete one painting to get just that one again.

```bash
python -m spedicus.agent.puppets OUT_FOLDER FOLDER_FOR_THE_PAINTINGS mom dad
```

Then look at the result in a film, and copy the good ones to `spedicus/agent/stage/folk`.

```bash
python -m unittest tests.test_realistic tests.test_cartoon -v
```

## Working on this together

These files belong together, so please say so before you change them: `folk.py`, `puppets.py`, `realistic.py`, the
`cut` and `puppet` jobs in `picture_worker.py`, and `people.js`, `hair.js`, `face.js`, `body.js` and `puppet.js`. New
words for looks have to be added to `folk.py` and `people.js`; a test compares the two.
