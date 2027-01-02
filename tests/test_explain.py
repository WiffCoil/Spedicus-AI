import http.client
import json
import os
import re
import shutil
import subprocess
import unicodedata
import urllib.request
from unittest import mock, skipUnless
from urllib.parse import urlsplit

from spedicus.agent import art, cartoon, explain, folk, shorts, stage_worker, storyboard, web
from tests.test_agent import Base

LINES = [{"say": "Your chocolate begins on a tree.", "show": "cocoa tree"}, {"say": "A farmer dries the beans for 7 days.", "show": "beans"},
         {"say": "Then it melts.", "show": "chocolate"}]
SHOT = {"a_picture": "It happens.", "b_place": "farm", "c_night": False, "d_who": "farmer", "e_does": "holds", "f_feels": "happy", "g_thing": "nothing",
        "h_thing_does": "sits", "i_thing_feels": "calm", "j_size": "big", "k_camera": "push in", "l_word": "beans", "m_shout": "WOW"}


class ExplainTests(Base):
    def film(self, props=(["\U0001f36b", "\U0001f968"], ["\U0001fad8", "\U0001f468"], ["\U0001f36b"])):
        self.asked = []

        def ask(role, request, shape, **more):
            self.asked.append((role, request))
            if shape is explain.PROPS:
                return {"lines": [list(p) for p in props]}
            if shape is explain.KIND:
                return {"kind": explain.FILMS["body"]["kind"]}
            if shape in (explain.LIVES, explain.LIVED):
                return {"b_home": "kitchen"}
            self.assertNotIn("hugs", shape["properties"]["e_does"]["enum"])
            self.assertNotIn("talks", shape["properties"]["h_thing_does"]["enum"])
            return dict(SHOT)
        temp = self.root / "temp"
        temp.mkdir(exist_ok=True)
        film = explain.Film(self.box, ask, None, temp)
        film.drawn, film.topic, film.named, film.words, film.box.tell = {}, "chocolate", set(), mock.Mock(learn=lambda word, about: None), lambda text: None
        self.box.online = True
        return film

    def test_where_something_goes_in_the_body_is_seen(self):
        """"Gravity pulls the blood into your legs" showed blood, and no leg."""
        for line, things in {"Gravity pulls the blood into your legs.": ["blood cell", "leg"], "Blood flows to your feet.": ["blood cell", "foot"], "Food slides down your throat into your stomach.": ["throat", "stomach"],
                             "The blood goes to your head.": ["blood cell", "human head"], "So your arm falls asleep.": ["arm"], "In the heat you sweat.": ["sun with rays"],
                             "A crane stands on one leg.": [], "The head of the company left.": [], "The arms race began.": [], "The table leg broke.": ["table"]}.items():
            self.assertEqual([thing for _, _, thing in explain.standing(line)], things, line)

    def test_a_word_in_passing_counts_if_there_is_nothing_else(self):
        """"That can hurt the battery" brought a soda can, and "you sit on a swing" nothing at all."""
        for line, things in {"That can hurt the battery.": ["battery"], "A can rolls away.": ["soda can"], "You sit on a swing.": ["swing"], "Kids love the slide.": ["playground slide"], "You slide on the floor.": [], "The bread is on the table.": ["bread"],
                             "Behind her is the hive.": ["beehive"], "You break out in hives.": [], "Stick. Peel. Stick.": [], "He throws a stick.": ["tree branch"], "It hangs there like laundry.": ["laundry pile"]}.items():
            self.assertEqual([thing for _, _, thing in explain.standing(line)], things, line)

    def test_real_things_are_the_props(self):
        film, lines = self.film(), [{**l, "who": "narrator"} for l in LINES]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            cast = film.props(lines)
        self.assertEqual(list(cast), ["chocolate bar", "deciduous tree", "cocoa pod", "beans"])  # The tree is named, too. People act, so they are no props. No line says pretzel.
        self.assertEqual(list(film.drawn), [])  # All of them stand on the stage in 3D.
        shots = film.direct(lines, cast)
        self.assertEqual([s["thing"] for s in shots], ["chocolate bar", "beans", "chocolate bar"])  # What the line is about, whatever was chosen.
        self.assertEqual([s["shout"] for s in shots], ["", "7", ""])  # Numbers can be read as well.
        self.assertEqual(shots[2]["thing_does"], "melts")
        self.assertEqual({s["who"] for s in shots}, {"farmer"})
        self.assertIn("explain something true", self.asked[-1][0])

    def test_a_film_about_a_griffin_egg_shows_the_egg(self):
        """The griffin stood beside its egg in the church, a globe beside "the rarest thing in the world", and the egg that hangs there on the floor."""
        told = (("You walk into a church, and a griffin egg as big as your head hangs there.", ["egg"]), ("So how did people get hold of a griffin egg?", ["egg"]),
                ("The griffin guards its young.", ["griffin"]), ("That made a griffin egg the rarest thing in the world.", ["egg"]),
                ("Those griffin eggs were real eggs, but an ostrich had laid them.", ["egg", "ostrich"]), ("So the egg over your head was real. Only the griffin was missing.", ["egg"]))
        film = self.film([[]] * len(told))
        film.topic = film.question = "How did people get hold of a griffin egg?"
        lines = [{"say": say, "show": "", "who": "narrator", "board": {"about": "", "also": ["griffin", "egg"][:n % 3]}} for n, (say, _) in enumerate(told)]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            film.props(lines)
        self.assertEqual([line["named"] for line in lines], [names for _, names in told])
        self.assertEqual([lines[0]["plan"], lines[-1]["plan"]], [("hangs", "egg", "")] * 2)

    def test_a_line_has_no_clever_tail_and_things_stay_out_of_the_body(self):
        """Bread turned into a stone, "even though the fridge is still warm", in a film without a fridge, and its crystals grew in somebody's belly."""
        film = self.film()
        film.question, film.topic, film.steps = "Why does bread get hard?", "stale bread", "- Starch forms crystals"
        self.assertEqual([film.tidy(s, "You forget the bread.") for s in ("So the bread turns into a stone, even though the fridge is still warm.", "Case closed. Next time, toast it.", "Starch lets go, while the bread gets hard.", "You ate it all up, even though you were full.")],
                         ["So the bread turns into a stone.", "Next time, toast it.", "Starch lets go, while the bread gets hard.", "You ate it all up, even though you were full."])
        for say, place in (("They make crystals inside.", "kitchen"), ("They make crystals inside your stomach.", "inside the body")):
            shots = [dict(place=p, night=False, thing="bread", size="big", also="", who="you", does="points", thing_does="sits", camera="zoom in") for p in ("kitchen", "inside the body")]
            self.assertEqual(film.steady(shots, [{"say": "You wait."}, {"say": say}])[1]["place"], place)
        self.assertEqual((explain.built("the oven"), explain.built("a microwave")), ("oven", "microwave oven"))

    def test_words_are_not_cut_down_to_other_words(self):
        """A film about numbers had a seedling in every picture, because somebody "sees" something in the first line, and a tire, because somebody was tired."""
        self.assertEqual([explain.built(s) for s in ("You see a teacher write on the board.", "They stop feeling tired.", "Two fridges and a car", "The cherries", "Sharp knives")],
                         ["", "", "refrigerator", "cherries", "knife"])
        for name in set(explain.BUILT) - {"books"}:  # Many of them are the open book.
            self.assertEqual(explain.built(name), name)
        film = self.film(([], [], []))
        film.topic, film.question = "a math lesson", "Why do numbers hide secrets?"
        lines = [{"say": s, "show": show, "who": "narrator"} for s, show in (("You see a teacher write on the board.", "teacher"), ("You think it is just for tests.", ""), ("Now they are not tired.", "clues"))]
        cast = film.props(lines)
        self.assertEqual((cast, film.star), ({}, ""))
        film.star = "gear"
        self.assertEqual([film.shot(dict(SHOT, g_thing="gear"), {**l, "props": ["gear"]}, {"gear": {"alive": False}}, None)["label"] for l in lines], ["", "", ""])

    def test_a_question_of_the_storybook_is_told_from_its_card(self):
        """A small model made up that ammonia in the nose hides the smell of a house. What he may choose from has its facts written down."""
        self.assertEqual(set(explain.CARDS), {q for q, _ in explain.BOOK["ideas"]})
        for q, card in explain.CARDS.items():
            self.assertGreaterEqual(len(card["steps"]), 4, q)
            self.assertTrue(card["moment"] and card["surprise"], q)
            self.assertTrue(not card["thing"] or card["thing"] in explain.BUILT or art.by_name(card["thing"]), q)
            self.assertEqual(explain.card_of(q), q)
        for topic, q in (("why onions make you cry", "Why do onions make you cry?"), ("who ruined my battery overnight", "Who ruined your battery overnight?"), ("cats", ""), ("why is the sky blue", ""), ("a math lesson", "")):
            self.assertEqual(explain.card_of(topic), q, topic)
        film = self.film()
        with mock.patch.object(shorts.Line, "research", side_effect=AssertionError("It needs no research.")):
            facts = film.research("why does popcorn pop")
        self.assertIn("tiny drop of water", facts)
        self.assertEqual(film.sources[0][0], explain.STORYBOOK)

    def test_he_takes_an_idea_of_his_own_if_the_user_names_nothing(self):
        for asked, his in (("Make a 30 second video about a education prompt you choose", True), ("surprise me with a video", True), ("make a video about whatever you want", True),
                           ("make a short about volcanoes, you choose the style", False), ("Make a video about any animal", False), ("Make a video on why popcorn pops", False), ("make it", False)):
            self.assertEqual(explain.left_to_him(asked), his, asked)

    def test_a_lost_picture_is_sent_again(self):
        """Filming is more than a thousand pictures. One lost connection used to end it: "TypeError: Failed to fetch"."""
        job, films, rounds = self.root / "job.json", [], []
        job.write_text(json.dumps({"timeline": [{"start": 0, "end": 1}], "rate": 10, "parts": 2, "solid": True}))

        def send(page, path, body=b""):
            place = urlsplit(page)
            conn = http.client.HTTPConnection(place.netloc, timeout=5)
            conn.request("POST", place.path.replace("index.html", path), body)
            status = conn.getresponse().status
            conn.close()
            return status

        def draw(program, way, parts, page, trouble, finished, came=()):
            frames = json.loads(urllib.request.urlopen(page.replace("index.html", "job")).read())["frames"]
            rounds.append(frames)
            for part, numbers in enumerate(frames):
                for n in numbers[:3]:
                    for _ in range(2):  # The answer to the first got lost.
                        self.assertEqual(send(page, f"frame?part={part}&n={n}", b"<%d>" % n), 200)
            if any(len(numbers) > 3 for numbers in frames):
                trouble.append("the drawing browser stopped by itself")

        class Film:
            def __init__(self, *args, **more):
                films.append(self)
                self.stdin, self.got = mock.Mock(write=lambda body: self.got.append(body)), []

            def wait(self):
                return 0
        chrome = self.root / "chrome-headless-shell"
        chrome.mkdir()
        (chrome / "chrome-headless-shell").write_text("")
        with mock.patch.object(stage_worker, "draw", draw), mock.patch.object(stage_worker.subprocess, "Popen", Film):
            stage_worker.main(self.root, job, "ffmpeg", self.root)
            self.assertEqual(rounds, [[[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]], [[3, 4], [8, 9]]])
            self.assertEqual([b"".join(f.got) for f in films], [b"<0><1><2><3><4>", b"<5><6><7><8><9>"])
            with mock.patch.object(Film, "wait", lambda self: 1), self.assertRaises(SystemExit):
                stage_worker.main(self.root, job, "ffmpeg", self.root)
            with mock.patch.object(stage_worker, "draw", lambda *a: a[4].append("it did not start")), self.assertRaisesRegex(SystemExit, "0 pictures.*did not start"):
                stage_worker.main(self.root, job, "ffmpeg", self.root)

    def test_the_films_to_learn_from_fit_the_form(self):
        shape = cartoon.shot_form(["thing"], people=explain.PEOPLE, acts=explain.ACTS, moves=explain.MOVES, places=explain.PLACES)
        for film in explain.FILMS.values():
            for say, *row in film["lines"]:
                made = dict(zip(shape["required"], row, strict=True))
                self.assertIn(made["l_word"], say.lower())
                for name, choice in shape["properties"].items():
                    self.assertTrue(name == "g_thing" or "enum" not in choice or made[name] in choice["enum"], (say, name, made[name]))
                self.assertTrue(made["g_thing"] == "nothing" or unicodedata.lookup(made["g_thing"].upper()))

    def test_the_film_that_is_most_like_it_is_the_example(self):
        film = self.film()
        with mock.patch.object(shorts.Line, "script", lambda self, *args: {"title": "Hiccups", "lines": [{"say": self.like}]}), mock.patch.object(film, "covered"):
            self.assertIn("goes off like a whale", film.script("why we hiccup", 30)["lines"][0]["say"])
        self.assertEqual(film.shown, explain.FILMS["body"]["lines"])

    def story(self, says, fine, again="Workers roast them until they smell sweet and turn brown.", steps=("The beans dry.",) * 4):
        """A film that is told, where only the lines in `fine` hold up. Returns the script and what was asked."""
        film, asked = self.film(), []
        film.sources = film.whole = [("Cocoa, https://example.org", "Farmers dry the beans in the sun for seven days. Then they are packed in bags and shipped.")]

        def ask(role, request, shape, **more):
            asked.append(request)
            if shape is None:
                return "\n".join(f"{n}. {say}" for n, say in enumerate(says, 1))
            if "scenes" in shape["properties"]:
                return {"scenes": [{"a_who": "You", "b_does": "bite.", "c_new": "It is bitter."}] * 6}  # Six times the same is no plan.
            if "kind" in shape["properties"]:
                return {"kind": "invention"}
            if "b_steps" in shape["properties"]:
                return {"a_question": "How is chocolate made?", "b_steps": list(steps), "c_surprise": "The beans are bitter.", "d_moment": "You bite into a cocoa bean, and it is bitter."}
            if "a_shows" in shape["properties"]:
                return {"a_shows": ["beans"] * shape["properties"]["a_shows"]["maxItems"], "d_title": "A sweet lie", "e_post": "Made up.", "f_hashtags": ["a"] * 3}
            if shape is shorts.LINE:
                return {"say": again, "show": "beans"}
            line = request.split('Sentence: "')[1].split('"\n')[0]
            return {"a_how": line if line in fine else "it is not so", "b_true": "yes" if line in fine else "no"}
        film.ask = ask
        return film, film.tell("chocolate", 25, film.sources), asked

    def test_every_line_of_the_story_is_checked(self):
        says = ["If you bite into a cocoa bean, you spit it out at once.", "So farmers dry the beans in the sun for seven days.", "The beans are blue inside.",
                "Then a machine grinds them into a paste.", "And that's how a bitter bean becomes chocolate."]
        again = "Workers roast them until they smell sweet and turn brown."
        film, script, asked = self.story(says, {says[0], says[1], says[3], says[4], again})
        self.assertEqual([l["say"] for l in script["lines"]], [says[0], "So how is chocolate made?", "Farmers" + says[1][10:], again, says[3], says[4]])  # The question comes in any case.
        self.assertIn("it is not so", next(a for a in asked if "Write that line again" in a))
        self.assertEqual((script["title"], script["caption"]), (says[0].rstrip("."), f"{says[0]} How is chocolate made?"))  # What was made up is not posted.
        report = film.report()
        self.assertTrue(film.sure and report.startswith(explain.CHECKED))
        self.assertIn("OK: Farmers dry the beans in the sun for seven days.\n    Cocoa, https://example.org: Farmers dry", report)
        self.assertIn(f"OK: {says[3]}\n    {explain.COMMON}: ", report)

    def test_the_story_is_made_of_steps_that_are_true(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "Who would eat that?", "But farmers dry the beans in the sun for seven days.", "Now the beans go into bags and are shipped.",
                "So a bitter bean becomes your chocolate."]
        film, script, asked = self.story(says, {*says}, steps=("The beans dry in blue bags.",) * 4)
        self.assertEqual([l["say"] for l in script["lines"]], says)  # It asks already, so nothing is added.
        told = next(a for a in asked if a.startswith("You explain things so well"))
        self.assertIn("- it is not so\n", told)  # What was wrong goes into the story the right way.
        self.assertNotIn("blue", told.split("Now another one")[1])

    def test_the_end_gives_the_reason_that_the_film_gave(self):
        """"So the egg hatches because a griffin never existed to do it" fits every single fact, and it is nonsense."""
        film = explain.Film.__new__(explain.Film)
        film.question = "Why does a griffin egg hatch?"
        film.steps = "\n".join(("- In the old stories, a griffin guards the egg.", "- The griffin sits on the nest and keeps it warm.", "- Then the egg cracks open.", "- Griffins do not exist."))
        for end in ("So now we know the egg hatches because a griffin never existed to do it.", "So the egg hatches because stories made it true.", "So the real answer is that the egg never hatches alone."):
            self.assertTrue(film.astray(end), end)
        for end in ("So the egg cracks because a griffin kept it warm the whole time.", "So that griffin is just a very big, very grumpy heater.", "So don't wake the griffin."):
            self.assertFalse(film.astray(end), end)

    def test_an_end_that_answers_something_else_is_told_again(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "So how is chocolate made?", "Workers roast them until they smell sweet and turn brown.", "Then a mill grinds them.", "So chocolate is made because the moon shines."]
        film, script, _ = self.story(says, set(says))
        self.assertNotIn(says[-1], [l["say"] for l in script["lines"]])
        self.assertTrue(any("does not answer the question" in d for d in film.diary))

    def test_the_surprise_and_the_end(self):
        steps = "\n".join(["- In the heat the water turns to steam.", "- The steam wants out and pushes harder and harder against the shell.",
                           "- The shell bursts, and the white part blows up like foam.", "- A corn with a tiny crack never pops, because its steam gets out."])
        says = ["You put a bag of corn in the microwave, and it starts shooting.", "So why does popcorn pop?", "The water inside turns to steam.",
                "The steam pushes hard against the shell.", "Then the shell bursts."]
        self.assertEqual(explain.untold(says, steps, "why does popcorn pop"), "A corn with a tiny crack never pops, because its steam gets out.")
        self.assertEqual(explain.untold([*says, "So if there is a crack, nothing happens."], steps, "why does popcorn pop"), "")
        self.assertTrue(explain.retells("So the steam pushes and pops the shell, and now it is popcorn.", says, steps, "why does popcorn pop"))
        for end in ("So your microwave is not shooting at all.", "So that bag in the microwave is full of tiny steam engines with a shell.", "So now it is white and fluffy."):
            self.assertFalse(explain.retells(end, says, steps, "why does popcorn pop"), end)
        for shape in explain.SHAPES.values():
            self.assertFalse(explain.retells(shape["lines"][-1], shape["lines"][:-1], "\n".join(shape["lines"]), shape["question"]))

    def test_what_nobody_thought_of_is_not_denied(self):
        known = "Why does popcorn pop? You put a bag of corn in the microwave, and it starts shooting. The shell bursts like a balloon."
        for say, left in (("So now it looks like a funny party, not a falling lizard.", "So now it looks like a funny party."), ("So it is steam that did it, not the microwave.", "So it is steam that did it, not the microwave."),
                          ("It is a tiny steam engine, not a balloon.", "It is a tiny steam engine, not a balloon."), ("That is not a trick.", "That is not a trick.")):
            self.assertEqual(explain.stray(say, known), left)

    def test_a_story_always_has_a_beginning(self):
        """"You touch the tube, and it burns" was not true and went out, and then the film began with "But the glass itself is not glowing"."""
        says = ["You burn your hand on a cocoa bean.", "But the beans dry in the sun.", "Then a machine grinds them into a paste.", "So the paste becomes smooth.", "Now it is mixed with sugar.", "So that is how a bean becomes chocolate."]
        new = "You open a chocolate bar, and it smells like a flower."
        film, script, asked = self.story(says, {*says[1:], new}, again=new)
        self.assertEqual([l["say"] for l in script["lines"]][:2], [new, "So how is chocolate made?"])
        film, script, asked = self.story(says, set(says[1:]), again="You burn all the beans again.")
        self.assertIn("You burn your hand", next(a for a in asked if "Its first line is missing" in a))
        self.assertIn(script["lines"][0]["say"], explain.OPENINGS)
        self.assertFalse(any(l["say"].startswith("But the beans") for l in script["lines"][:1]))
        self.assertTrue(explain.meets("When you flip the switch, the tube glows."))
        self.assertFalse(explain.meets("Electricity flows through the tube when you switch it on."))

    def test_a_story_of_the_storybook_keeps_its_facts(self):
        """The pig on trial wore a coat, was executed and walked free, all in one film."""
        card = explain.CARDS["Why did a French court put a pig on trial?"]
        story = " ".join([*card["steps"], card["surprise"], card["moment"]])
        for new, old, good in (("The judge says the pig must wear a coat and carry a gavel.", card["steps"][3], False), ("And yes, the pig was found guilty.", card["steps"][3], True), ("The pig was not found guilty.", card["steps"][3], False),
                               ("In 1475 a pig in a French village was charged with a killing.", card["steps"][0], False), ("So her six piglets were charged as well.", card["steps"][2], True), ("Watch her six piglets get charged too.", card["steps"][2], False),
                               ("Her six piglets and a goat were charged too.", card["steps"][2], False)):
            self.assertEqual(explain.faithful(new, old, story), good, new)
        for question, card in explain.CARDS.items():
            self.assertGreater(len(card.get("end", "").split()), 6, question)
            self.assertRegex(card["end"], r"^(So|Case closed)\b")
            self.assertNotIn(card["end"], card["steps"])
        film = self.film()
        film.topic, film.card, asked = "a pig on trial", explain.CARDS["Why did a French court put a pig on trial?"], []

        def ask(role, request, form, *_, **__):
            asked.append(request)
            if "lines" in form["properties"]:
                return {"lines": ["You wear a wig.", "Why?", "In 1457 somebody charged a pig in a French village with a killing.", "She got a coat.", "Her six piglets were charged too."]}
            return {"a_shows": ["pig"], "d_title": "The dragon in court", "e_post": "A pig in court.", "f_hashtags": ["#pig"]}
        film.ask, film.question = ask, "Why did a French court put a pig on trial?"
        script = film.from_the_book([*film.card["steps"], film.card["surprise"]])
        says = [l["say"] for l in script["lines"]]
        self.assertEqual(says[0], film.card["moment"])
        self.assertEqual(says[1], "So why did a French court put a pig on trial?")
        self.assertEqual(says[2], "In 1457 somebody charged a pig in a French village with a killing.")
        self.assertEqual(says[3], film.card["steps"][1])  # The coat stays out of it.
        self.assertEqual(says[-1], film.card["end"])
        self.assertEqual(script["title"], film.question)  # There was no dragon.
        self.assertIn("As it is written. He had said: She got a coat.", "\n".join(film.diary))

    def test_a_creature_of_legend_is_told_as_the_stories_tell_it(self):
        """The griffin broke its egg and flew off, and in the next line the egg was "just a drawing"."""
        for topic, about in (("how a griffin egg hatches", "griffin"), ("how does a griffin egg work", "griffin"), ("dragons", "dragon"), ("a video about mermaids", "mermaid"), ("is the kraken real", "kraken")):
            self.assertIn(about, explain.card_of(topic).lower(), topic)
        for topic in ("how dragons fly", "why dragonflies are so fast", "how a griffin sleeps"):
            self.assertEqual(explain.card_of(topic), "", topic)
        for said, is_one in (("how dragons fly", True), ("dragonflies", False), ("the komodo dragon", False), ("dragon fruit", False), ("vampire bats", False), ("a werewolf", True), ("cats", False)):
            self.assertEqual(bool(explain.LEGEND.search(said)), is_one, said)
        for topic, about in (("why do I hate my own voice on recordings", "voice"), ("why are mosquitoes biting me", "mosquito"), ("why do bees die when they sting", "honeybee"), ("the great emu war", "australia"), ("why does time fly when you get older", "years")):
            self.assertIn(about, explain.card_of(topic).lower(), topic)
        for topic in ("how phones work", "a video about pigs", "how bees make honey", "why do cats bite", "why does the sky turn black at night", "how chess was invented"):
            self.assertEqual(explain.card_of(topic), "", topic)
        for say in ("It's just a drawing.", "Griffins do not exist.", "The shell is just flat paper.", "The old stories were made up.", "So now you know dragons are fake and never flew."):
            self.assertTrue(explain.NOT_REAL.search(say), say)
        for card in explain.CARDS.values():
            for step in (*card["steps"], card["surprise"], card["moment"]):
                self.assertFalse(card.get("about") and explain.NOT_REAL.search(step), step)
            self.assertTrue(not card.get("about") or card["home"] in explain.FABLED)
        self.assertEqual(explain.built("But the griffin tears the thief to pieces."), "griffin")  # Nobody cries there.
        self.assertEqual([explain.cartoon.place_of(say, explain.HINTS) for say in ("You walk into a church.", "Up on the mountain peak, it builds a nest.", "Far away, in a cave.")], ["church", "mountain", "mountain"])
        film = self.film()
        film.topic, film.question = "how dragons fly", "How do dragons fly?"
        self.assertEqual(film.kind(["They flap."]), "legend")
        lines = [{"say": say, "who": "narrator"} for say in ("You walk into a church, and a griffin egg hangs there.", "So how did people get hold of a griffin egg?", "Up in the mountains, a griffin guards its gold.", "Then a thief wants the gold.")]
        film = self.film()
        film.topic, film.question = "griffin eggs", "How did people get hold of a griffin egg?"
        film.card = explain.CARDS[film.question]
        shots = film.direct(lines, film.props(lines))
        self.assertEqual([s["place"] for s in shots], ["church", "church", "mountain", "mountain"])
        lines = [{"say": say, "who": "narrator"} for say in ("A griffin egg hangs there.", "The old book shows a half-eagle, half-lion creature.")]
        film.props(lines)
        self.assertEqual([n for n in lines[1]["named"] if n in ("griffin", "eagle", "lion")], ["griffin"])
        self.assertTrue(explain.MIXED.search("It is a half-eagle, half-lion creature.") and explain.MIXED.search("A griffin is half eagle and half lion.") and not explain.MIXED.search("Half of the eagles left."))
        self.assertNotIn("snow-capped mountain", [s[k] for s in shots for k in ("thing", "also")])
        self.assertEqual(explain.built("It lines the nest with shiny gold."), "nest")
        self.assertEqual(explain.built("shiny gold"), "pile of gold")

    def test_he_tells_what_happens_and_not_where_to_look(self):
        """Three lines of the griffin film began with "But look at", "Now see" and "Then watch"."""
        for say, better in (("But look at the old book, and it shows a griffin in the mountains.", "But the old book shows a griffin in the mountains."),
                            ("Now see the mountain peak, where the griffin builds a nest.", "Now, at the mountain peak, the griffin builds a nest."), ("Watch the pot, and it boils over.", "The pot boils over."),
                            ("You see a church, and it is dark.", "You see a church, and it is dark."), ("The gas glows.", "The gas glows.")):
            self.assertEqual(explain.unpointed(say), better)
        self.assertTrue(explain.LOOK_THERE.match("Then watch the thief climb up at night."))
        self.assertFalse(explain.LOOK_THERE.match("The thief looks at the gold."))

    def test_a_film_does_not_take_back_its_question(self):
        """"How do dragons fly in the old stories?" was answered with: "So they cannot fly." """
        for question, say, is_so in (("How do dragons fly in the old stories?", "So they cannot fly.", True), ("Why does bread go stale?", "Bread does not go stale.", True),
                                     ("Why does bread go stale?", "It is not the bread.", False), ("Why do owls turn their heads?", "Owls cannot move their eyes.", False), ("How do penguins sleep?", "They never sleep for more than ten seconds.", False),
                                     ("Why don't birds on a wire get a shock?", "The birds do not get a shock.", False), ("Why does bread go stale?", "Then why doesn't it go stale?", False)):
            self.assertEqual(explain.takes_back(question, say), is_so, say)

    def test_a_line_is_not_wrong_because_it_is_right(self):
        """Not right: "But the dragon breathes fire to warm its big body." Because: "The dragon breathes fire to warm its big body." And out it went."""
        for say, how, same in (("But the dragon breathes fire to warm its big body.", "The dragon breathes fire to warm its big body.", True),
                               ("This gas gets hot.", "This gas gets hot when electricity runs through it.", True),
                               ("The beans are green inside.", "The beans are brown inside.", False), ("The glass gets hot.", "The glass does not get hot.", False),
                               ("The dog bites the man.", "The man bites the dog.", False), ("It has 3 legs.", "It has 4 legs.", False)):
            self.assertEqual(explain.agrees(say, how), same, say)

    def test_the_twist_is_told_once(self):
        """The gas gets hot in one line, and so the twist that it is the gas and not the glass counted as told."""
        steps = "- A glass tube holds a gas inside.\n- The gas gets hot and glows.\n- The light shines through the glass.\n- Most people think the glass itself glows, but it is the gas inside that lights up."
        says = ["You see a neon sign.", "The gas inside gets so hot it starts to glow.", "Now the light shines through the glass wall."]
        self.assertTrue(explain.untold(says, steps, "why neon signs glow").startswith("Most people think"))
        self.assertEqual(explain.untold([*says, "But the glass itself is not glowing."], steps, "why neon signs glow"), "")
        card = explain.CARDS["How did people get hold of a griffin egg?"]
        legend = "\n".join(f"- {s}" for s in [*card["steps"], card["surprise"]])
        self.assertEqual(explain.untold([card["moment"], "So the egg in the church is just an ostrich egg."], legend, "griffin egg"), "")

    def test_nothing_comes_out_of_nowhere(self):
        steps = "\n".join(["- In every corn there is a tiny drop of water.", "- Around it is a hard shell that lets nothing out.", "- In the heat the water turns to steam.",
                           "- The steam wants out and pushes harder and harder against the shell."])
        says = ["You hold a bag of corn and hear a sudden pop.", "So why does that little kernel explode?", "But we look closer at the hard shell inside.",
                "The steam pushes out, but the shell holds it tight."]
        self.assertEqual(explain.unheard(says, steps), [(3, "In the heat the water turns to steam.")])
        says.insert(3, "In the heat the water turns to steam.")
        self.assertEqual(explain.unheard(says, steps), [(3, "In every corn there is a tiny drop of water.")])  # And no steam without water.
        says.insert(3, "In every corn there is a tiny drop of water.")
        self.assertEqual(explain.unheard(says, steps), [])
        egg = "- Heat from the griffin's body helps the egg grow.\n- Eventually, the egg cracks open.\n- A baby griffin comes out to fly.\n- Griffins are not real."
        self.assertEqual(explain.unheard(["You look for an egg.", "Then the egg cracks open so the baby can come out."], egg, "griffin egg"), [])  # It does not fly before it hatches.
        for shape in explain.SHAPES.values():  # His own examples need nothing.
            self.assertEqual(explain.unheard(shape["lines"], "\n".join(shape["lines"])), [])

    def test_a_fact_is_not_told_of_the_wrong_thing(self):
        steps = "- The steam pushes against the shell.\n- A corn with a tiny crack never pops, because its steam gets out."
        fact = "A corn with a tiny crack never pops, because its steam gets out."
        self.assertEqual(explain.mixed_up("So the crack never pops because the steam escapes, but now it's all jelly.", steps), fact)
        for say in ("So a corn with a crack never pops.", "The corn never pops.", "The crack lets the steam out.", "The shell never pops.", "It never pops."):
            self.assertEqual(explain.mixed_up(say, steps), "", say)
        says = ["You put a bag of corn in the microwave, and it shoots.", "So why does popcorn pop?", "The water in the corn turns to steam.", "The steam pushes against the shell.", "So the crack never pops because the steam escapes."]
        film, script, _ = self.story(says, set(says), steps=["Water in the corn turns to steam", "The steam pushes against the shell", "The shell bursts", fact.rstrip(".")])
        self.assertIn("So a corn with a tiny crack never pops, because its steam gets out", script["lines"][-1]["say"])

    def test_what_a_line_denies_is_asked_plainly(self):
        """"Everyone thought it was magic, because lions and eagles don't lay eggs" went through. He knows that eagles lay eggs, if one only asks."""
        for say, asked in (("Everyone thought it was magic, because lions and eagles don't lay eggs.", ["Do lions lay eggs?", "Do eagles lay eggs?"]), ("It turns out that bats never sleep at night.", ["Do bats ever sleep at night?"]),
                           ("A neon sign doesn't glow without power.", ["Does a neon sign glow without power?"]), ("Penguins can't fly, so they swim.", ["Can penguins fly?"]),
                           ("You don't see it, but the egg never hatches.", []), ("Eagles lay eggs.", [])):
            self.assertEqual(explain.denials(say), asked, say)
        film, heard = self.film(), []
        def ask(role, request, shape, **more):
            if "b_answer" not in json.dumps(shape):
                return {"a_how": "It is so.", "b_true": "yes"}
            heard.append(request)
            return {"a_fact": "Eagles lay eggs." if "eagles" in request else "Lions have live young.", "b_answer": "yes" if "eagles" in request else "no"}
        film.ask = ask
        self.assertEqual(film.holds("Everyone thought it was magic, because lions and eagles don't lay eggs."), (None, "Eagles lay eggs."))
        self.assertEqual(len(heard), 2)
        self.assertTrue(film.holds("Magic, because lions don't lay eggs.")[0])

    def test_what_something_is_not_makes_no_new_line(self):
        film = self.film()
        self.assertTrue(film.same("Some eggs were real ostrich eggs, not bird eggs pretending to be griffins.", "But look at the story; they glued real ostrich eggs to the gold."))
        self.assertFalse(film.same("The steam pushes on the shell, not on the water.", "But look at the story; they glued real ostrich eggs to the gold."))

    def test_two_lines_in_a_row_do_not_begin_the_same(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "So how is chocolate made?", "So workers roast them until they smell sweet and turn brown.", "Then a mill grinds them.", "And that's how a bitter bean becomes chocolate."]
        told = [l["say"] for l in self.story(says, set(says))[1]["lines"]]
        self.assertIn("Workers roast them until they smell sweet and turn brown.", told)

    def test_popcorn_does_not_burst_by_its_name(self):
        """ "You drop your popcorn" blew it up, because "pop" stands in popcorn."""
        loud = lambda say: bool(re.search(explain.LOUD["explodes"], say, re.I))
        for say in ("You drop your popcorn in the dark.", "A popular song.", "The wind blows.", "She has bangs."):
            self.assertFalse(loud(say), say)
        for say in ("The balloon pops.", "The kernel popped.", "The star explodes.", "It blew up.", "A pipe burst."):
            self.assertTrue(loud(say), say)

    def test_a_film_plays_where_its_question_plays(self):
        """ "Why does everybody eat popcorn at the movies?" played in a kitchen, because popcorn belongs there."""
        self.assertEqual(explain.where("Why does everybody eat popcorn at the movies?"), "cinema")
        self.assertEqual(explain.where("Why do we get bored at school?"), "school")

    def test_words_that_brought_something_else(self):
        """A rib cage was a bird cage, a rubber duck a balloon, a black box a parcel, and flour a loaf of bread."""
        for say, name in (("The rib cage opens.", "rib cage"), ("The rubber duck floats.", "rubber duck"), ("The black box survives the crash.", "flight recorder"), ("You measure flour.", "bag of flour"), ("Why do cats have whiskers?", "cat whiskers"),
                          ("The ship falls into a whirlpool.", "whirlpool"), ("The jack-o'-lantern glows.", "carved pumpkin"), ("You press the gas pedal.", "gas pedal"), ("Your shoulders hurt.", "shoulder"), ("The sun gives you freckles.", "freckles")):
            self.assertIn(name, [n for _, _, n in explain.standing(say)], say)
        self.assertEqual(explain.standing("She taps you on the shoulder."), [])

    def test_a_part_of_the_body_is_shown_when_the_line_is_about_it(self):
        """He had no picture for a nose that runs, because lines so often name a nose in passing."""
        names = lambda say: [name for _, _, name in sorted(explain.standing(say))]
        for say, name in (("Why does your nose run?", "nose"), ("Your stomach growls.", "stomach"), ("Your foot falls asleep.", "foot"), ("When your throat is dry, you cough.", "throat"), ("So your hands shake.", "hand"),
                          ("Your mouth waters.", "mouth"), ("Cold air hits your throat.", "throat"), ("It dries out your nose.", "nose"), ("Goosebumps rise on your skin.", "goosebumps")):
            self.assertEqual(names(say)[0], name, say)
        for say, name in (("Dust tickles your nose.", "nose"), ("You hold a fork in your hand.", "hand"), ("The foot of the mountain is cold.", "foot"), ("The hand cream is cold.", "hand")):
            self.assertNotIn(name, names(say), say)
        self.assertEqual([names(s) for s in ("The pirate rolls a barrel.", "A barrel of oil is heavy.", "An alien lands.", "She writes on the whiteboard.")], [["wooden barrel"], ["oil drum"], ["alien"], ["whiteboard"]])

    def test_in_a_film_about_a_storm_it_rains(self):
        """A film about lightning had the moon in a clear sky."""
        self.assertEqual([explain.weather(s) for s in ("How does a storm make lightning?", "It is raining again.", "The snow falls.", "You sleep.")], ["rain", "rain", "snow", ""])
        self.assertEqual(explain.weather("Warm air rises.", "rain"), "rain")  # It goes on.
        for say in ("After the rain it smells.", "It never rains here.", "Then the sun comes out.", "No snow in the desert."):
            self.assertEqual(explain.weather(say, "rain"), "", say)
        for say in ("A snow globe.", "He wears rain boots.", "The train is late.", "A snow leopard sleeps."):
            self.assertEqual(explain.weather(say), "", say)
        film = self.film()
        film.question, film.ask = "", lambda role, request, shape, **more: {"a_whose": "a lonely one", "b_special": [], "c_season": "summer", "d_time": "sunset"}
        shots = [{"place": p, "thing": "", "also": "", "weather": w} for p, w in (("street", "snow"), ("park", "rain"), ("garden", ""))]
        made = film.design(shots, [{"say": "x"}] * 3)
        self.assertEqual([(made[s["place"]]["season"], made[s["place"]]["time"]) for s in shots], [("winter", "grey day"), ("summer", "grey day"), ("summer", "sunset")])

    def test_a_film_has_its_home_in_a_place_that_is_spoken_of(self):
        """The same film about lightning had its home in an ancient city."""
        film = self.film()
        film.spots = []
        self.assertEqual([film.goes(p, None) for p in ("ancient city", "kitchen")], ["street", "kitchen"])
        film.spots = ["ancient city"]
        self.assertEqual(film.goes("ancient city", None), "ancient city")

    def test_the_ground_is_no_thing_to_draw(self):
        """For a line about an egg in the dirt he painted "dirt", which took ten minutes and lay beside the egg."""
        film, asked, ask = self.film(), [], None
        film.words, ask = mock.Mock(learn=lambda word, about: asked.append(word)), film.ask
        film.ask = lambda role, request, shape, **more: {"a_things": [["dirt", "rusty anvil"]], "lines": [[]]} if shape is explain.PROPS else ask(role, request, shape, **more)
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            film.props([{"say": "The egg lies in the dirt beside a rusty anvil.", "who": "narrator"}])
        self.assertIn("rusty anvil", asked)
        self.assertNotIn("dirt", asked)

    def test_a_guess_may_be_wrong_if_the_next_line_says_so(self):
        """"A baby lion with wings" was left out as not true, and then "that guess is wrong" meant nothing."""
        for say in ("But nobody has ever seen one, so that guess is wrong.", "Nope. It is the steam.", "But that isn't true.", "That's not it."):
            self.assertTrue(explain.REFUTED.search(say), say)
        for say in ("That is right where the steam hides.", "This is true for bread, too.", "The gas is right there.", "Now the toast is done."):
            self.assertFalse(explain.REFUTED.search(say), say)
        says = ["You bite into a cocoa bean, and it is bitter.", "Everybody thinks that a cocoa bean is full of sugar.", "Nope, a cocoa bean is full of fat.", "Workers roast them until they smell sweet.", "And that's how a bitter bean becomes chocolate."]
        script = self.story(says, {says[0], *says[2:]})[1]
        self.assertIn(says[1], [l["say"] for l in script["lines"]])
        script = self.story(says, {says[0], *says[3:]})[1]  # Nobody puts it right any more: then it is not said either.
        self.assertNotIn(says[1], [l["say"] for l in script["lines"]])

    def test_a_story_has_a_whole_question_and_an_end(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "Why?", "But farmers dry the beans in the sun for seven days.", "Then the beans go into bags and are shipped."]
        end = "So your chocolate began as something nobody would eat."
        film, script, asked = self.story(says, {*says, end}, again=end)
        self.assertEqual([l["say"] for l in script["lines"]], [says[0], "So how is chocolate made?", *says[2:], end])
        copied = "So the lizard is not going to fall into your soup."  # The end of another film is no end.
        film, script, asked = self.story(says, {*says, copied}, again=copied)
        self.assertEqual([l["say"] for l in script["lines"]], [says[0], "So how is chocolate made?", *says[2:]])
        self.assertFalse(film.ends([{"say": s} for s in ("You cut an onion, and your eyes water.", "Now the gas flies up.")]))
        self.assertTrue(film.ends([{"say": s} for s in ("You cut an onion, and your eyes water.", "Now the onion stops screaming, and your eyes stop crying.")]))

    def test_it_is_a_story_without_sources_too(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "Who would eat that?", "But farmers dry the beans in the sun.", "Now the beans go into bags.", "So a bitter bean becomes your chocolate."]
        film, _, _ = self.story(says, {*says})
        film.sources = film.whole = []
        with mock.patch.object(film, "research", lambda *args: ""), mock.patch.object(film, "write", side_effect=AssertionError("the old way")):
            self.assertEqual([l["say"] for l in shorts.Line.script(film, "chocolate", 25)["lines"]], says)

    def test_the_storybook_can_be_learned_from(self):
        film = self.film()
        for name, shape in explain.SHAPES.items():
            says = [{"say": s} for s in shape["lines"]]
            self.assertTrue(re.search(r"\byou", shape["lines"][0], re.I) or "your" in shape["lines"][0], name)
            self.assertTrue(any("?" in s for s in shape["lines"]) and film.ends(says), name)
            self.assertTrue(all(len(s) <= 130 for s in shape["lines"]) and 6 < len(shape["beats"]) <= len(shape["lines"]), name)
            self.assertFalse([a for n, a in enumerate(shape["lines"]) for b in shape["lines"][:n] if film.same(a, b)], name)
        ideas = explain.BOOK["ideas"]
        self.assertEqual({kind for _, kind in ideas}, {*explain.SHAPES})
        self.assertEqual(len({q for q, _ in ideas}), len(ideas))

    def test_he_has_ideas_of_his_own(self):
        kinds, used = dict(explain.BOOK["ideas"]), []
        for _ in kinds:
            used.append(explain.own_idea(self.root))
        self.assertEqual({*used}, {*kinds})  # Each of them once, before one comes again.
        self.assertTrue(all(kinds[a] != kinds[b] for a, b in zip(used[:12], used[1:12])))
        self.assertIn(explain.own_idea(self.root), kinds)
        before = (self.root / "ideas-used.json").read_text(encoding="utf-8")
        explain.own_idea(self.root, keep=False)
        self.assertEqual((self.root / "ideas-used.json").read_text(encoding="utf-8"), before)
        for said in ("your idea", "", "surprise me", "anything you like", "Your choice!"):
            self.assertTrue(explain.UP_TO_YOU.fullmatch(said), said)
        for said in ("cats", "why popcorn pops", "a new idea for a cat bed", "ideas in physics"):
            self.assertFalse(explain.UP_TO_YOU.fullmatch(said), said)

    def test_the_question_decides_how_it_is_told(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "Who would eat that?", "But farmers dry the beans in the sun.", "Now the beans go into bags.", "So a bitter bean becomes your chocolate."]
        _, _, asked = self.story(says, {*says})
        told = [a for a in asked if a.startswith("You explain things so well")]
        self.assertEqual(len(told), explain.DRAFTS)
        self.assertIn("So let's look under his toe.", told[0])
        self.assertNotIn("Suspect number one", told[0])
        film, offered = self.film(), []
        film.ask = lambda role, request, shape: offered.append(shape["properties"]["kind"]["enum"]) or {"kind": "riddle"}
        for topic, question in (("onions", "Why do onions make you cry?"), ("the plague", "Why did doctors in the plague wear a beak?")):
            film.topic, film.question = topic, question
            film.kind(["It is so."])
        self.assertEqual((len(offered), offered[0]), (1, ["riddle", "mystery"]))  # An onion is only a riddle: nobody invented it, and it has one culprit.
        film.topic, film.question = "your battery is empty every morning", "Why does a battery run down overnight?"
        film.kind(["It is so."])
        self.assertIn("case", offered.pop())
        film.topic, film.question = "pen caps", "Why do pen caps have a hole in the top?"
        film.kind(["It is so."])
        self.assertIn("invention", offered.pop())
        film.question = "Who ruined your phone battery overnight?"
        film.topic = "phone"
        self.assertEqual((film.kind([]), len(offered)), ("case", 1))
        film.topic = "Why do jeans have tiny metal rivets?"
        self.assertEqual((film.kind([]), len(offered)), ("invention", 1))

    def test_the_telling_that_hangs_together_is_taken(self):
        film = self.film()
        film.question, film.steps = "Why does popcorn pop?", "- Water sits inside the corn.\n- The water turns to steam.\n- The steam breaks the shell."
        good = ["You heat a pan of corn, and suddenly it shoots at you.", "So why does corn explode?", "Because there is a drop of water inside every corn.", "Now the pan heats that water, and it turns to steam.",
                "But the shell of the corn is hard, so the steam can't get out.", "So the steam pushes and pushes, until the shell breaks. Pop!", "So your corn never wanted to shoot at you. It just had to let off steam."]
        facts = ["Popcorn is a snack.", "Many farms grow maize in summer.", "Butter tastes good on it.", "Cinemas sell large buckets.", "Some machines are red.", "People enjoy movies."]
        copied = ["You see a gecko on the ceiling above your soup.", "So why doesn't the gecko fall?", "But his feet are dry, no glue, no suction cups.", "Now look under the toe, at the tiny hairs.", "So he peels his toes like tape.",
                  "So relax, he won't fall into your soup."]
        self.assertGreater(film.grip(good), max(film.grip(facts), film.grip(copied)) + .3)
        self.assertGreater(film.grip(good), film.grip([*good[:-1], "Now look under his toe. " + good[-1]]) - .01)
        self.assertGreater(film.grip(good), film.grip([*good[:3], good[3].replace("steam", "poly-vinyl-steam"), *good[4:]]) + .1)
        self.assertGreater(film.grip(good), film.grip([*good[:3], "The water turns to steam.", *good[4:]]) + .1)  # A step, word for word.
        self.assertEqual([w for w in "alliinase syn-propanethial-S-oxide release staircase increase inside noise-cancelling machine because".split() if explain.HARD.search(w)], ["alliinase", "syn-propanethial-S-oxide"])
        self.assertGreater(film.grip(good), film.grip([s.rstrip(".") + ", like a dog in a hat." for s in good]))

    def test_a_line_that_comes_out_of_nowhere_is_tied_to_the_story(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "Who would eat that?", "But farmers dry the beans in the sun.", "Large ships cross the ocean.", "So a bitter bean becomes your chocolate."]
        tied = "And when the beans are dry, ships carry them across the ocean."
        film, script, asked = self.story(says, {*says, tied}, again=tied)
        self.assertEqual([l["say"] for l in script["lines"]], [*says[:3], tied, says[4]])
        self.assertIn("Line 4 comes out of nowhere", next(a for a in asked if "out of nowhere" in a))
        self.assertIn(tied, film.report())
        film, script, _ = self.story(says, {*says}, again="And then a dragon eats all the beans.")  # Rather loose than wrong.
        self.assertEqual([l["say"] for l in script["lines"]], says)

    def test_a_joke_is_not_checked_like_a_fact(self):
        film = self.film()
        film.topic, film.question, film.steps = "onions", "Why do onions make you cry?", "- The knife cuts the cells open.\n- A gas floats up.\n- It touches the water on your eye."
        film.ask = lambda *args: {"a_how": "The gas does it.", "b_true": "no"}
        for joke in ("Lucky for you, I'm a detective, and I've got one suspect.", "He says he was in the fridge all night.", "So relax. The onion isn't angry with you.", "Everyone says the sharp gas makes you cry."):
            self.assertEqual(film.holds(joke)[0]["where"], explain.JOKE, joke)
        for claim in ("He sprays water right into your eye.", "The gas goes into your nose.", "He is 900 years old.", "You'd think the gas does it. Nope! The cells on your eye do it.", "Bananas grow on trees."):
            self.assertIsNone(film.holds(claim)[0], claim)
        film.steps = ""  # Before anything is known, everything is checked.
        self.assertIsNone(film.holds("Lucky for you, I'm a detective.")[0])

    def test_he_shows_how_he_wrote_it(self):
        says = ["You bite into a cocoa bean, and it is bitter.", "Who would eat that?", "But farmers dry the beans in the sun.", "The bean is blue.", "Now ships carry the bags across the ocean.", "So a bitter bean becomes your chocolate."]
        film, script, _ = self.story(says, {s for s in says if "blue" not in s}, again="It is green.")
        notes = film.notebook()
        for part in ("Kind of story: riddle", "TAKEN", "Try 3", "- Not right: The bean is blue.\n  Because: it is not so", "Left out. This was no better: It is green."):
            self.assertIn(part, notes)
        film.sure = True
        with mock.patch.object(explain, "Film", lambda *args: film), mock.patch.object(film, "script", lambda *args: script), \
                mock.patch.object(film, "make", side_effect=AssertionError("no video was asked for")):
            text = self.ok("make_short", topic="chocolate", only_script=True)
        saved = next(self.box.folder.glob("Script *.txt")).read_text(encoding="utf-8")
        self.assertTrue(all(l["say"] in saved and l["say"] in text and l["say"] in self.box.said[-1] for l in script["lines"]))
        self.assertIn("The bean is blue.", saved)
        self.assertNotIn("The bean is blue.", self.box.said[-1])

    def test_the_end_is_not_told_in_the_middle(self):
        film = self.film()
        gas = "The gas flies up and meets the water in your eyes."
        self.assertTrue(film.same("In your eyes the gas meets water.", gas))
        self.assertFalse(film.same("Your eyes make tears to wash it away.", gas))
        says = ["You bite into a cocoa bean, and it is bitter.", "Who would eat that?", "But farmers dry the beans in the sun.", "The bean is blue.", "Now ships carry the bags across the ocean.", "So a bitter bean becomes your chocolate."]
        film, script, asked = self.story(says, {s for s in says if "blue" not in s}, again="Ships carry bags over the ocean.")
        self.assertEqual([l["say"] for l in script["lines"]], [s for s in says if "blue" not in s])
        self.assertIn(f"After that it says: {says[4]}", next(a for a in asked if "Write that line again" in a))
        twice = [*says[:3], "Farmers dry the beans in the sun, so they dry.", *says[4:]]
        film, script, _ = self.story(twice, {*twice})
        self.assertEqual([l["say"] for l in script["lines"]], [*says[:3], *says[4:]])

    def test_the_lines_of_a_story_are_told_apart(self):
        film = self.film()
        long = "The warm milk goes into a round copper kettle, where a farmer stirs it slowly for an hour. Then the curds sink to the bottom, and somebody cuts them with a wire harp."
        self.assertEqual(film.spoken_lines("**1. You open the cheese.**\n\nLine 2: Who made the holes?\n- You open the cheese.\n" + long, 9), ["You open the cheese.", "Who made the holes?", *shorts.split_script(long)])
        self.assertEqual(film.spoken_lines("\n".join(f"Word{n} thing{n} place{n}." for n in range(9)), 4)[-1], "Word8 thing8 place8.")  # The end is always told.

    def test_a_number_that_no_source_gives_is_not_told(self):
        film = self.film()
        film.question = "How hot is the sun?"
        film.ask = lambda *args: {"a_how": "It is hot.", "b_true": "yes"}
        self.assertEqual(film.holds("It gets 900 degrees hot."), (None, "No source gives this number. Say it without a number."))
        self.assertEqual(film.holds("It gets very hot.")[0]["where"], explain.COMMON)
        film.whole = [("Wind", "The wind pushes the big blades of the turbine around.")]
        self.assertEqual(film.holds("The wind pushes the blades.")[0]["where"], "Wind")
        film.ask = lambda *args: {"a_how": "The wind pushes the blades.", "b_true": "no"}
        self.assertEqual(film.holds("The blades push the wind."), (None, "The wind pushes the blades."))  # The same words, the wrong way round.

    def test_a_story_that_does_not_hold_up_is_not_told(self):
        with mock.patch.object(shorts.Line, "tell", lambda self, *args: "from the sources alone"):
            film, script, asked = self.story([f"The bean number {n} sings a new song." for n in "abcde"], set())
        self.assertEqual((script, film.question), ("from the sources alone", ""))

    def test_the_sources_that_have_to_do_with_a_line(self):
        film = self.film()
        film.whole = [("A", "The beans come from far away. " * 3 + "A float shuts off the water in the tank. The beans are also shipped in large bags.")]
        self.assertEqual(film.near("Then a float closes and the water stops.", 1), "A float shuts off the water in the tank.")
        self.assertEqual(film.near("People like water."), "")

    def test_the_words_on_the_first_picture_come_from_the_film(self):
        film = self.film()
        itself = ["WHY SHOULD NOBODY", "EAT A RAW BEAN?"]
        for made, shown in ((("never", "eat the bean!"), ["NEVER", "EAT THE BEAN"]), (("deadly", "bean"), itself), (("", "bean"), itself), (("bean " * 5, "bean"), itself)):
            film.ask = lambda *args, made=made: dict(zip(("a_top", "b_bottom"), made))
            self.assertEqual(film.covered("Why should nobody really eat a raw bean?", "It is bitter."), shown)
        self.assertIsNone(film.covered("Why should absolutely nobody in the whole wide world eat a raw bean?", "It is bitter."))

    def test_what_is_inside_is_cut_open_and_gets_its_name(self):
        film = self.film()
        cast = {"chestnut": {"alive": False, "looks": "chestnut"}}
        line = {"say": "Inside the pod are forty beans under the soil.", "show": "pod", "who": "narrator", "props": ["chestnut"]}
        shot = film.shot({**SHOT, "g_thing": "chestnut", "m_shout": ""}, line, cast, None)
        self.assertEqual([shot[k] for k in ("thing_does", "does", "label", "place")], [explain.CUT, "points", "pod", "under the ground"])
        self.assertEqual(film.shot({**SHOT, "g_thing": "chestnut", "m_shout": ""}, line, cast, None)["label"], "")  # Once is enough.

    def test_the_picture_does_not_contradict_the_line(self):
        film, cast, before = self.film(), {"house": {"alive": False, "looks": "house"}}, None
        for say, who, does in (("If you stand outside, the wind pushes you.", "you", "sits"), ("The power goes to your home.", "nobody", "sits"), ("Then the house floats up.", "nobody", "floats away")):
            before = film.shot({**SHOT, "d_who": "nobody", "g_thing": "house", "h_thing_does": "floats away", "m_shout": ""}, {"say": say, "who": "narrator", "props": ["house"]}, cast, before)
            self.assertEqual((before["who"], before["thing_does"]), (who, does), say)

    def test_a_house_does_not_splash_and_you_are_seen(self):
        film, cast, before, seen = self.film(), {"house": {"alive": False, "looks": "house"}}, None, []
        for say, show in (("The smell stays in the house.", "smell for weeks"), ("So you think it is gone.", ""), ("You feel nothing.", ""), ("Now the rain hits the house.", "")):
            before = film.shot({**SHOT, "d_who": "nobody", "g_thing": "house", "h_thing_does": "splashes", "m_shout": ""}, {"say": say, "show": show, "who": "narrator", "props": ["house"]}, cast, before)
            seen.append((before["who"], before["thing_does"], before["label"]))
        self.assertEqual(seen, [("nobody", "sits", ""), ("you", "sits", ""), ("you", "sits", ""), ("nobody", "splashes", "")])  # "You feel nothing": no third house.

    def test_he_runs_and_not_the_eye_and_the_dark_is_dark(self):
        film = self.film()
        lines = [{"say": "A pirate stands on the deck in the bright sun."}, {"say": "But below deck it is as dark as a cave."}, {"say": "Then he runs down the stairs and moves the patch to the other eye.", "named": ["eye", "stairs"]}]
        film.happens(lines, {"eye": {}, "stairs": {}, "sun with rays": {}})
        self.assertNotEqual((lines[2].get("plan") or ("",))[0], "runs")
        shot = {"place": "ship deck", "night": False, "who": "pirate", "does": "stands", "thing": "sun with rays", "thing_does": "sits", "also": "", "size": "big", "camera": "still"}
        shots = film.steady([dict(shot), dict(shot, who="nobody"), dict(shot, thing="eye", also="stairs", does="runs")], lines)
        self.assertEqual([s["night"] for s in shots], [False, True, False])
        self.assertEqual((shots[1]["who"], shots[1]["thing"]), ("pirate", ""))
        self.assertEqual(shots[2]["who"], "pirate")
        for say in ("The film is black and white.", "Some bears are black bears."):
            self.assertFalse(explain.DARK.search(say), say)

    def test_one_thing_does_not_fill_the_whole_film(self):
        # In a film about pirates, eight of eleven pictures showed an eye, and nobody ran when "he" ran.
        film, cast, before, seen = self.film(), {"eye": {"alive": False, "looks": "eye"}}, None, []
        for say, named in (("A pirate covers one eye.", ["eye"]), ("His eyes are fine.", ["eye"]), ("In a fight, nobody has twenty minutes.", []), ("Then he runs down the stairs and moves the patch to the other eye.", ["eye"])):
            before = film.shot({**SHOT, "b_place": "ship deck", "d_who": "nobody", "g_thing": "eye", "h_thing_does": "sits", "m_shout": ""}, {"say": say, "who": "narrator", "props": ["eye"], "named": named}, cast, before)
            seen.append((before["who"], before["does"], before["thing"]))
        self.assertEqual([s[2] for s in seen], ["eye", "eye", "", "eye"])
        self.assertEqual(seen[2][0], "pirate")
        self.assertEqual(seen[3][:2], ("pirate", "runs"))

    def test_a_line_shows_what_it_is_about(self):
        film, cast = self.film(), {"socks": {"alive": False, "looks": "socks"}, "washing machine": {"alive": False, "looks": "washing machine"}}
        line = {"say": "The dryer is the third suspect, and the sock hides in it.", "show": "dryer", "who": "narrator", "props": ["socks", "washing machine"]}
        self.assertEqual(film.shot({**SHOT, "g_thing": "socks", "m_shout": ""}, line, cast, None)["thing"], "washing machine")
        bread = {"bread": {"alive": False, "looks": "bread"}}
        for say, thing, does in (("The fridge makes that even faster, so keep your bread out of it.", "refrigerator", "points"), ("So put your bread in the fridge.", "bread", "holds"), ("The heat dries it out.", "bread", "holds")):
            shot = film.shot({**SHOT, "e_does": "holds", "g_thing": "bread", "h_thing_does": "melts", "m_shout": ""}, {"say": say, "who": "narrator", "props": ["bread"]}, bread, None)
            self.assertEqual((shot["thing"], shot["does"], shot["thing_does"]), (thing, does, "sits"), say)

    def test_a_place_stays_as_it_was(self):
        """In a bedroom, a dog, a candle and a tower came and went beside a phone, which was small, then big, by day, then by night."""
        film = self.film()
        film.star = "phone"
        says = ["You wake up, and your phone is dead.", "So who ruined the battery?", "The screen glowed all night.", "The apps kept running.", "You walk down the street.", "The signal looks for a tower.", "At night it goes on.", "Your phone sleeps."]
        rows = [("bedroom", True, "phone", "small", ""), ("bedroom", False, "phone", "giant", "battery"), ("bedroom", True, "phone", "big", "candle"), ("bedroom", True, "battery", "big", "phone"), ("street", True, "phone", "giant", ""),
                ("street", True, "phone", "big", "tower"), ("street", False, "phone", "big", ""), ("bedroom", False, "phone", "big", "dog")]
        shots = film.steady([dict(place=p, night=n, thing=t, size=s, also=a, who="nobody" if n else "mom", does="holds", thing_does="sits", camera="zoom in") for p, n, t, s, a in rows], [{"say": s} for s in says])
        self.assertEqual([s["night"] for s in shots], [False] * 6 + [True] * 2)  # Only a line can turn day into night, and then it is night everywhere.
        self.assertEqual({s["size"] for s in shots if s["thing"] == "phone"}, {"small"})
        self.assertEqual([s["also"] for s in shots], ["", "battery", "battery", "", "", "tower", "tower", "battery"])  # What has come stays there.
        self.assertEqual([s["who"] for s in shots], ["nobody", "mom", "nobody", "nobody", "you", "nobody", "mom", "mom"])  # Somebody is seen in every third picture at least.
        shots[1]["does"] = "points"  # Now the battery would hide the phone in one of the pictures.
        self.assertEqual([s["also"] for s in film.steady(shots, [{"say": s} for s in says])], ["", "", "", "", "", "tower", "tower", ""])

    def test_a_film_about_a_fridge_shows_the_fridge(self):
        film = self.film((["\U0001f43b"], [], ["\U0001f388"], ["\U0001f525"], []))
        film.topic, ask = "how a fridge gets cold", film.ask
        says = ["You turn the knob, and it hums like a bear.", "How does it get cold?", "The gas gets squeezed like a balloon.", "So the farmer lets the heat out.", "So the cold is only heat that left."]
        lines = [{"say": s, "show": "bear" if not n else "", "who": "narrator"} for n, s in enumerate(says)]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            shots = film.direct(lines, film.props(lines))
        self.assertEqual([s["thing"] for s in shots], ["refrigerator", "refrigerator", "gas", "refrigerator", "refrigerator"])  # The line about the gas shows the gas.
        self.assertEqual([s["also"] for s in shots], ["", "", "", "", ""])  # Heat is no campfire. A bear that it is only compared with does not stand in the kitchen.
        self.assertEqual([s["place"] for s in shots], ["kitchen"] * 3 + ["farm", "kitchen"])  # It stays there until a line goes somewhere else.
        self.assertEqual([s["who"] for s in shots], ["you", "you", "you", "farmer", "you"])  # Somebody else only if the line says so.
        self.assertEqual(explain.plain("It goes up, like a slide, and stops."), ("It goes up, and stops.", ", like a slide"))
        self.assertEqual(explain.plain("Cats like milk."), ("Cats like milk.", ""))
        self.assertEqual(explain.plain("An egg as big as your head hangs there."), ("An egg hangs there.", " as big as your head"))

    def test_a_painted_thing_leads_its_film_and_it_means_that_thing(self):
        """A film about a tick showed grass, lungs and blood where it said "it". Painted things could not have the leading part."""
        says = ["You find a tick on your ankle.", "So how did it get there?", "It climbs to the tip of the grass.", "Then it drinks your blood for days and swells like a balloon.",
                "It crawls up to warm skin, like your armpit.", "Pull it out with tweezers.", "It takes two days."]
        film = self.film([[]] * len(says))
        film.topic = "how a tick gets on you"
        lines = [{"say": s, "show": "", "who": "narrator"} for s in says]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            shots = film.direct(lines, film.props(lines))
        self.assertEqual(film.star, "deer tick")
        self.assertEqual({s["thing"] for s in shots[:6]}, {"deer tick"})
        self.assertEqual(lines[3]["plan"][:2], ("grows", "deer tick"))  # The blood does not swell.
        self.assertIn("armpit", lines[4]["named"])  # It goes there. That is no comparison.
        self.assertEqual([bool(explain.MEANT.search(t)) for t in ("It climbs up.", "Pull it out.", "It is cold outside.", "It turns out he was right.", "It took 3 days.")], [True, True, False, False, False])

    def test_an_airship_is_no_ship_at_sea(self):
        says = ["A giant airship comes in to land.", "On board there are beds and a piano.", "The whole ship burned in half a minute.", "Most of the people on board got out alive."]
        film = self.film([[]] * len(says))
        film.topic = "the Hindenburg airship"
        lines = [{"say": s, "show": "", "who": "narrator"} for s in says]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            shots = film.direct(lines, film.props(lines))
        self.assertEqual((film.star, film.home), ("zeppelin", "airport"))
        self.assertNotIn("ship deck", {s["place"] for s in shots})
        self.assertNotIn("ship", {n for l in lines for n in l["props"]})
        self.assertEqual((shots[2]["thing"], shots[2]["thing_does"]), ("zeppelin", "burns"))

    def test_every_line_shows_what_it_names(self):
        """A film about a griffin egg talked of a nest and an ostrich, and showed nothing but the egg. In one about neon signs, the gas was a rain cloud."""
        says = ["You hold a griffin egg, and it cracks.", "So how does a griffin egg really work?", "Look at the big nest where a real ostrich lays her egg.", "The nest is huge, and a feather lies in it.", "Some say it was a joke."]
        film = self.film([["\U0001f95a"]] * 5)
        film.topic, ask = "how a griffin egg works", film.ask
        film.ask = lambda role, request, shape, **more: {**ask(role, request, shape, **more), **({"a_things": [["griffin egg"], [], ["nest", "ostrich"], ["nest", "feather", "light"], ["joke"]]} if shape is explain.PROPS else {})}
        lines = [{"say": s, "show": "", "who": "narrator"} for s in says]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            shots = film.direct(lines, film.props(lines))
        self.assertEqual(film.star, "egg")  # A griffin egg is an egg.
        self.assertEqual([set(l["named"]) for l in lines], [{"egg"}, {"egg"}, {"nest", "ostrich", "egg"}, {"nest", "feather"}, set()])  # The egg of a griffin, and no griffin beside it.
        self.assertIn(shots[2]["thing"], ("nest", "ostrich"))
        self.assertEqual(shots[3]["thing"], "nest")
        self.assertEqual([explain.built(s) for s in ("a red sign inside a glass tube", "The clear gas glows.", "You flip a switch.", "They switch sides.", "Look through the glass.")], ["neon sign", "gas", "light switch", "", ""])

    def test_ostrich_eggs_are_eggs_and_all_that_is_named_is_there(self):
        """"They glued ostrich eggs to the gold" showed an ostrich and no egg, "fossils dug from the mountains" a mountain and nothing else, and of "lions and eagles" there was one."""
        says = ["You hold a heavy golden egg.", "So why did old stories say that a griffin laid it?", "But they glued real ostrich eggs to the gold.", "And some eggs were dinosaur fossils dug from the mountains.",
                "Lions and eagles never looked like that.", "So it is a shiny egg with a dinosaur inside."]
        film = self.film([["\U0001f95a"]] * 6)
        film.topic, ask = "how a griffin egg works", film.ask
        film.ask = lambda role, request, shape, **more: {**ask(role, request, shape, **more), **({"a_things": [["egg"], ["griffin"], ["ostrich"], ["mountain"], ["lion"], ["dinosaur"]]} if shape is explain.PROPS else {})}
        lines = [{"say": s, "show": "", "who": "narrator"} for s in says]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            shots = film.direct(lines, film.props(lines))
        self.assertEqual((shots[2]["thing"], shots[2]["also"]), ("egg", "ostrich"))
        self.assertEqual({shots[3]["thing"], shots[3]["also"]}, {"egg", "dinosaur bones"})
        self.assertEqual({shots[4]["thing"], shots[4]["also"]}, {"lion", "eagle"})
        self.assertEqual(explain.headed([(0, 1, "ostrich"), (1, 2, "egg"), (3, 4, "nest")]), {"ostrich": "egg"})
        self.assertTrue(explain.at_place("fossils dug from the mountains", "snow-capped mountain"))
        self.assertFalse(explain.at_place("the mountain is high", "snow-capped mountain"))

    def test_a_film_does_not_stop_with_a_question(self):
        """ "So now it pops, but what if the shell had a tiny crack?" was the end of the popcorn film."""
        steps = ("The beans lie in the sun.", "The beans get dry.", "A mill grinds them.", "Sugar goes in.")
        says = ["You bite into a cocoa bean, and you spit it out.", "So how is chocolate made?", "Farmers put the beans in the sun.", "The beans get dry there.", "Then a mill grinds them.", "But what if the beans stay bitter?"]
        film, script, _ = self.story(says, {*steps, *says, "The beans are bitter."}, steps=steps)
        self.assertEqual([l["say"] for l in script["lines"]][-2:], [says[-1], film.steps.splitlines()[-1].lstrip("- ")])
        says[-1] = "But what would you do?"
        film, script, _ = self.story(says, {*steps, *says, "The beans are bitter."}, steps=steps)
        self.assertNotIn("?", script["lines"][-1]["say"])

    def test_nothing_points_at_what_nobody_has_heard_of(self):
        steps = "- In every corn there is a tiny drop of water.\n- In the heat the water turns to steam."
        self.assertEqual(explain.pointed("Because the heat makes that water turn into steam.", "Why does popcorn pop?", steps), "Because the heat makes the water turn into steam.")
        self.assertEqual(explain.pointed("The heat makes that water hot.", "There is water inside.", steps), "The heat makes that water hot.")
        self.assertEqual(explain.pointed("You think that it pops.", "", steps), "You think that it pops.")

    def test_a_line_that_tells_more_takes_the_place_of_the_one_before(self):
        """The line that said why the egg gets warm was left out, because the line before had said that the griffin sits on it."""
        says = ["You bite into a cocoa bean, and it is bitter.", "So how is chocolate made?", "But farmers put the beans in the sun.", "Because the sun is inside the beans.", "Then a mill grinds them.", "And that's how a bitter bean becomes chocolate."]
        again = "Farmers put the beans in the sun until they are dry."
        steps = ("The beans lie in the sun.", "The beans get dry.", "A mill grinds them.", "Sugar goes in.")
        film, script, _ = self.story(says, {*steps, says[0], says[2], says[4], says[5], again, f"But farmers{again[7:]}"}, again, steps)
        told = [l["say"] for l in script["lines"]]
        self.assertIn(f"But farmers{again[7:]}", told)
        self.assertNotIn(says[2], told)
        self.assertIn(f"But farmers{again[7:]}", [s for s, _ in film.checked])

    def test_what_a_line_tells_happens_to_the_right_thing(self):
        film, props = self.film(), ["nest", "egg", "light switch", "neon sign", "gas", "candle"]
        cast = {name: {"alive": False, "looks": name} for name in props}
        for say, thing, does, shown in (("The nest is huge and the egg is heavy enough to roll.", "nest", "runs", "sits"), ("The egg starts to roll.", "egg", "runs", "runs"),
                                        ("You flip a switch and a red sign lights up inside a glass tube.", "light switch", "sits", "sits"), ("There is a chick inside the egg.", "egg", "sits", explain.CUT)):
            shot = film.shot({**SHOT, "g_thing": thing, "h_thing_does": does, "m_shout": ""}, {"say": say, "who": "narrator", "props": [thing]}, cast, None)
            self.assertEqual((shot["thing"], shot["thing_does"]), (thing, shown), say)
        self.assertEqual(explain.plain("You'd think it burns like a candle.")[1], "")  # What somebody believes is seen, too.

    def test_nothing_is_said_twice_or_without_telling_anything(self):
        film = self.film()
        film.question, film.topic, film.steps = "How does a griffin egg work?", "griffin egg", ""
        self.assertEqual(film.tidy("So much of it there. The nest is huge.", ""), "The nest is huge.")
        self.assertEqual(film.tidy("Nope. It is an egg.", ""), "Nope. It is an egg.")
        self.assertTrue(explain.echoes("So the egg is just a big joke about a fake egg all along.", "Some say the story was a joke about a fake egg all along."))
        self.assertFalse(explain.echoes("So now your bread is hard again.", "Your bread was soft yesterday."))
        film.ask = lambda *args: {"a_top": "why red", "b_bottom": "glow gas"}
        self.assertEqual(film.covered("Why does the clear gas glow?", "A red sign lights up."), ["WHY DOES THE", "CLEAR GAS GLOW?"])

    def test_a_word_that_says_no_place_moves_nobody(self):
        for say, place in (("You stand outside, and the wind blows.", ""), ("How does it work?", ""), ("A motor drives the wheel.", "inside a machine"), ("You walk down the street.", "street")):
            self.assertEqual(cartoon.place_of(say, explain.HINTS), place, say)

    def test_nothing_is_shown_that_could_not_be_fetched(self):
        film = self.film(([], ["\U0001f968"], ["\U0001f36b"]))
        film.topic = "old things"
        lines = [{"say": s, "show": "", "who": "narrator"} for s in ("It is old.", "People like it.", "So chocolate is made every day.")]
        with mock.patch.object(web, "download", side_effect=web.WebError("no")):
            cast = film.props(lines)
        self.assertEqual((list(cast), film.drawn), (["chocolate bar"], {}))  # That one needs no picture.
        self.assertEqual([s["thing"] for s in film.direct(lines, cast)], ["", "", "chocolate bar"])  # No line says pretzel.

    def test_a_line_tells_where_it_happens(self):
        """A ship is a thing, but on a ship is a place. And in 1518 there are no cars in the street."""
        for say, now, then in (("You have been on a ship for months.", "ship deck", "ship deck"), ("A ship is wide and hollow.", "", ""), ("The sailors steer toward her.", "ship deck", "ship deck"),
                               ("You sit in court, and a pig sits beside you.", "courtroom", "courtroom"), ("He plays on the tennis court.", "", ""), ("The pig was found guilty.", "courtroom", "courtroom"),
                               ("You look out of the plane.", "plane cabin", "plane cabin"), ("An airplane flies over the sea.", "sea", "sea"), ("One woman began to dance in the street.", "street", "old town"),
                               ("The old village was afraid.", "old town", "old town"), ("You cross the street today.", "street", "street")):
            self.assertEqual((explain.where(say), explain.where(say, True)), (now, then), say)
        for card in explain.BOOK["cards"].values():
            self.assertIn(card.get("home", "street"), explain.PLACES)

    def test_whom_the_line_names_is_seen(self):
        """There was a trial without a judge."""
        for say, who in (("She got a judge, and witnesses were heard.", "judge"), ("The doctors said that they had to dance.", "doctor"), ("You are a king, and you are afraid.", "king"), ("In 1932 the army sent soldiers.", "soldier"),
                         ("One woman began to dance in the street.", "mom"), ("The empress in Vienna heard of it.", "queen"), ("Thieves cut a thin bit off the edge.", "burglar"), ("You are sick in bed, and your doctor comes in.", ""),
                         ("People cook the meat.", ""), ("Never judge a book by its cover.", ""), ("The water is hot.", "")):
            self.assertEqual(explain.role(say), who, say)
        ready = {*folk.ready(), *explain.CREW}
        self.assertLessEqual(set(explain.ROLES), ready)
        for look in explain.CREW.values():
            self.assertTrue({"age", "build", "hair", "cut", "top", "wear"} <= set(look))

    def test_six_piglets_are_six_small_pigs(self):
        for say, thing, count in (("Her six piglets were charged too.", "piglet", 6), ("About twenty thousand big birds walked in.", "emu", 10), ("Thousands of tiny drops hang there.", "droplet", 0), ("You put ten socks in.", "sock", 10),
                                  ("In 1457 a pig was charged.", "pig", 0), ("Two kinds of keys are there.", "key", 0), ("The pig sleeps.", "pig", 0), ("Nothing.", "", 0)):
            self.assertEqual(explain.many(say, thing), count, say)
        self.assertEqual([explain.young(n) for n in ("piglets", "puppies", "kitten", "calves", "pig", "")], ["pig", "dog", "cat", "cow", "", ""])

    def test_a_line_about_people_shows_people(self):
        """A story about a dancing town had a red sun in every picture, because of "in the summer of 1518"."""
        def seen(say, own=()):
            shot = {"who": "nobody", "does": "stands", "thing": "sun with rays", "thing_does": "glows"}
            return explain.people(shot, say, own), shot
        there, shot = seen("Within a week, dozens of people danced with her.")
        self.assertTrue(there and len(shot["folk"]) >= 4 and shot["who"] != "nobody")
        self.assertEqual((shot["does"], shot["folk_does"], shot["thing"]), ("dances", "dances", ""))
        shot = seen("The doctors said that they had to dance it out of their bodies.")[1]
        self.assertEqual((shot["who"], shot["does"], shot["folk_does"]), ("doctor", "points", "dances"))
        shot = seen("You live in Strasbourg, and your neighbour will not stop dancing.")[1]
        self.assertEqual((shot["who"], shot["does"], shot["folk"]), ("friend", "dances", ["you"]))
        self.assertEqual(seen("The soldiers put a gun on a truck.", ["truck"])[1]["thing"], "sun with rays")
        for say in ("The water is hot.", "Many people think that it was the bread.", "The machine beat almost everyone.", "You open the fridge."):
            self.assertFalse(seen(say)[0], say)
        self.assertEqual(explain.deed("You are a farmer, and big birds walk into your wheat."), "")
        self.assertTrue(explain.SEASON.match("summer") and not explain.SEASON.match("sun"))
        self.assertIn("dances", explain.ACTS)

    def test_what_came_to_his_mind_stays_out_of_a_picture_of_people(self):
        """The check of the pictures put a sun back into "In the summer of 1518, one woman began to dance"."""
        say = "In the summer of 1518, one woman began to dance in the street."
        shot = {**{k: "" for k in ("thing", "also", "when")}, "thing_does": "sits", "who": "nobody", "does": "stands"}
        explain.people(shot, say)
        storyboard.check([shot], [{"say": say, "named": [], "props": ["sun with rays"], "may": {"sun with rays"}}])
        self.assertEqual((shot["thing"], shot["who"], shot["does"]), ("", "mom", "dances"))
        shot = {**{k: "" for k in ("thing", "also", "when")}, "thing_does": "sits", "who": "nobody", "does": "stands"}
        storyboard.check([shot], [{"say": "It gets hot.", "named": [], "props": ["sun with rays"], "may": {"sun with rays"}}])
        self.assertEqual(shot["thing"], "sun with rays")  # Without people the picture would be empty.

    def test_what_is_there_at_the_beginning_is_told_at_the_beginning(self):
        says = ["You stand on the cliff.", "So how does a lighthouse warn ships?", "But the beam spins fast.", "Now the horn blows.", "So you look back at the tower."]
        steps = "- A tall tower stands on a rocky coast.\n- Inside, a light shines.\n- A fog horn sounds."
        self.assertEqual(explain.goes_before(4, "A tall tower stands on a rocky coast.", says, steps), 2)
        self.assertEqual(explain.goes_before(4, "A fog horn sounds.", says, steps), 4)
        self.assertEqual(explain.goes_before(1, "A tall tower stands on a rocky coast.", says, steps), 1)
        self.assertEqual(explain.goes_before(3, "A tall tower stands on a rocky coast.", ["No question here."] * 4, steps), 3)

    def test_no_thing_follows_a_story_about_people(self):
        """The drum of the musicians was in every picture, also before there were any."""
        says = ["Your neighbour will not stop dancing.", "One woman began to dance in the street.", "Within a week, dozens of people danced with her.", "So the town paid musicians.", "In the end they were taken to a holy place."]
        film = self.film(([], [], [], ["\U0001f941"], []))
        film.topic, lines = "a town that danced", [{"say": s, "show": "", "who": "narrator"} for s in says]
        with mock.patch.object(web, "download", lambda address, kinds: b"<svg/>"):
            shots = film.direct(lines, film.props(lines))
        self.assertEqual(film.star, "")
        self.assertEqual([s["thing"] for s in shots], ["", "", "", "drum", ""])
        self.assertEqual([s["who"] for s in shots[:2]] + [shots[3]["who"]], ["friend", "mom", "musician"])
        self.assertEqual([s["does"] for s in shots], ["dances", "dances", "dances", "knocks", "walks"])
        self.assertTrue(shots[2]["folk"] and shots[4]["folk"])

    def test_an_animal_does_not_vanish_because_he_drew_it_so(self):
        self.assertTrue(explain.alive("pig") and explain.alive("griffin"))
        self.assertFalse(explain.alive("coin") or explain.alive(""))

    def test_things_are_found_by_what_people_call_them(self):
        for text, thing in (("The turbine turns in the wind.", "wind turbine"), ("It plugs up your nose.", "nose"), ("You watch it fall.", ""), ("You water your plant every day.", "potted plant"), ("cocoa beans", "beans"), ("Your car's tires", "automobile"), ("toilet paper", "roll of paper"),
                            ("copper wires", "wires"), ("It melts.", "")):
            self.assertEqual(explain.built(text), thing)

    def test_everything_that_can_be_chosen_is_on_the_stage(self):
        def code(name):
            return (explain.Path(explain.__file__).with_name("stage") / f"{name}.js").read_text(encoding="utf-8")
        for file, start, names in (("act", "const POSES =", explain.ACTS), ("act", "const DEEDS =", explain.MOVES), ("world", "const WORLD =", [p for p in explain.PLACES if p not in explain.DESIGNED]),
                                   ("things", "const THINGS =", explain.BUILT)):
            text = code(file).split(start)[1]
            self.assertEqual([n for n in names if not re.search(rf"(?<![\w'])'?{re.escape(n)}'?\s*[(:]", text)], [], file)

    @skipUnless(shutil.which("node"), "needs Node to run the code of the stage")
    def test_the_backdrop_goes_from_the_holes_too(self):
        """A ring on loud green, with a green speck on it, and the same ring on white, where a hole might be a part of the thing."""
        code = (explain.Path(explain.__file__).with_name("stage") / "solid.js").read_text(encoding="utf-8")
        cut = code[code.index("function cutOut("):code.index("// A picture of anything, blown up")]
        ran = subprocess.run([shutil.which("node"), "-e", cut + """
            const look = back => { const N = 200, a = new Uint8ClampedArray(N * N * 4), g = {getImageData: () => ({data: a}), putImageData() {}};
              for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const r = Math.hypot(x - 100, y - 100), speck = Math.hypot(x - 100, y - 45) < 1.2; a.set([...(r > 30 && r < 70 && !speck ? [150, 60, 40] : back), 255], (y * N + x) * 4); }
              cutOut(g, N, 0, 0); return [[5, 5], [100, 100], [100, 50], [100, 45]].map(([x, y]) => a[(y * N + x) * 4 + 3] > 0); };
            console.log(JSON.stringify([look([40, 240, 20]), look([250, 250, 250])]));"""], capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(ran.stdout or "0"), [[False, False, True, True], [False, True, True, True]], ran.stderr[-600:])

    def test_the_real_thing(self):
        """Installs the stage, the voice and the editor, so it needs the internet, and films three lines."""
        answers = {id(shorts.CLAIM): {"copied": "Tea is old. People drink it hot, or cold.", "extra": "nothing", "right": True},
                   id(shorts.SHOTS): {"title": "Tea", "caption": "Cap.", "hashtags": ["tea time"], "show": ["tea"]},
                   id(explain.KIND): {"kind": explain.FILMS["making"]["kind"]},
                   id(explain.PROPS): {"lines": [["\u2615"], ["\U0001f375", "\U0001f9ca"]]}}
        self.film()
        self.box.library.add("Tea", "Tea is old. People drink it hot, or cold.")
        self.box.rest = lambda: None

        def ask(role, request, shape, **more):
            if id(shape) in answers:
                return json.loads(json.dumps(answers[id(shape)]))
            return dict(SHOT) if "a_picture" in shape["required"] else {**dict.fromkeys(shape["required"], "tea"), "fits": True, "yes": False, "people": []}
        self.box.asker, self.box.judge = ask, None
        with mock.patch.object(web, "search", side_effect=web.WebError("no")), mock.patch.object(web, "read", side_effect=web.WebError("no")):
            text = self.ok("make_short", topic="tea", script="Tea is old. People drink it hot, or cold.")
        folder = self.box.folder / "Shorts" / "Tea"
        self.assertGreater((folder / "video.mp4").stat().st_size, 200_000)
        if os.environ.get("SPEDICUS_SAMPLE"):  # So that a person can look at it.
            shutil.copy(folder / "video.mp4", os.environ["SPEDICUS_SAMPLE"])
        post = (folder / "post.txt").read_text(encoding="utf-8")
        self.assertIn(cartoon.MADE_BY, post)
        self.assertIn(art.CREDIT, post)
        self.assertEqual((folder / "script.txt").read_text(encoding="utf-8").splitlines()[-1], cartoon.ENDING)
        self.assertNotIn("could not be reached", text)
