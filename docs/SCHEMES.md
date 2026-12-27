# Schemes and blueprints

How Spedicus makes films that do not all look like the same film with another filter.

## Places: blueprints (`stage/blueprints.json`, `places.py`, `stage/build.js`)

A blueprint says what makes a kitchen a kitchen: what has to be there, what may be there, where things go and what they can look like.
For every film Spedicus designs a new one from it (`Film.design` in `explain.py`), or chance does if he finds nothing. Within one film
a place stays the same. The last designs of a place are remembered, so that the next film gets another one.

To add a place: write its blueprint, and build parts that are new in `build.js`. The stage has fixed versions of space, the sea, inside
the body, under the ground, inside a machine, the car and the bus; those have no blueprint yet.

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

`later` keeps a scene out of the first picture, where the title is, and `becomes` marks the one that shows what turns into what.

Styles without a `scheme_ID.js` still paint over the usual 3D film with a filter from `looks.js`.

To add one, write its scenes into `schemes.json` and draw them in `scheme_ID.js`, with `end`, `turn`, `caption` and `cover`. If a scene would
work just as well in another style, it is not finished. `tests/test_places_and_schemes.py` checks that nothing is missing.
