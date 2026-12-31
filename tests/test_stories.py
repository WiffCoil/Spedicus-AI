import json
import random
import re
import tempfile
import unittest
from pathlib import Path

from spedicus.agent import stories, tools

TOLD = ("Ada was a mail carrier, and she wanted to bring a letter to Mr. Holm, because it was forty years late. She wore an old key around her neck, which she had once found in the mail bag. "
        "But the bridge was closed, so she walked. Because she walked through the mud, she lost a shoe. When she came to the house at last, it was locked and it got dark. Then she saw that the "
        "key fits the door. So she opened it, and he read the letter.")
PARTS = ["Ada wanted to bring the letter to Mr. Holm.", "The old key hung around her neck.", "The bridge was closed, so she took off her cap and walked along the river.",
         "She stepped into the mud and it kept her shoe.", "The house was locked, and nobody answered.", "\"Is anybody there?\" she called.", "Then she looked down at the key.",
         "She opened the door, and Mr. Holm read the letter."]
STORY = "\n\n".join(PARTS)
FILM = """Ada pushed her bicycle through the mud. The letter in her bag was forty years late.
"I have to find Mr. Holm today," she said.
The bridge was closed. "Go back," said the guard.
Ada carried the bicycle through the river, and the mud kept her left shoe.
The house was locked, and it got dark.
"Is anybody there?" called Ada. Nobody answered.
Then she looked at the old key around her neck.
She had found it in the mail bag years ago. It fitted.
Mr. Holm sat at the table and read the letter twice.
"You lost a shoe," he said, and he gave her one of his."""
# Plain stories without any great art, in which nothing is wrong. A check that complains about one of them costs a question and helps nobody.
PLAIN = ["""Tim wanted to buy a birthday present for his sister. He had only three coins.
He walked to the market. "How much is the blue kite?" he asked.
"Ten coins," said the seller.
Tim looked at his coins. Then he saw that the seller had dropped a box of apples.
Tim picked up all the apples. It took a long time.
"You are quick," said the seller. "Do you want to help me until noon?"
Tim carried boxes. His arms hurt.
At noon the seller gave him the kite.
Tim ran home. "Happy birthday!" he called.
His sister opened the paper. "Now we need wind," she said.""",
         """The farmer woke up because the cow was in the kitchen.
"Out," said the farmer. The cow ate the curtain.
He pushed her. She did not move. He pulled her. She sat down.
His wife came in with a bucket of oats. "Did you ask her nicely?" she said.
"I have to be at the market at eight," said the farmer.
He tried a rope. The rope broke, and he fell into the sink.
Then he saw the open stable through the window. The roof had come down in the night.
"She has no bed," he said.
He took his hammer and climbed onto the stable.
In the evening the cow walked out by herself. She took the other curtain with her.""",
         """Captain Bo had a ship, but he had no crew. Everybody was afraid of his parrot.
"Your cooking is bad," said the parrot to everyone who came on board.
Bo needed a cook before Friday, or the ship would be sold.
The first cook left after one hour. The second one jumped into the harbor.
On Thursday a small woman came with a pan. Her name was Ulla.
"Your cooking is bad," said the parrot.
"Then you cook," said Ulla, and she gave the parrot the spoon.
The parrot looked at the spoon. It had never thought about that.
On Friday the ship sailed. The soup was terrible.
"Delicious," said Ulla and Bo.""",
         """Nobody in the office knew who ate the sandwiches.
Mr. Pohl put his bread in the fridge at nine. At ten it was gone.
"This is the fourth time," he said. "I will find out who it is."
He tied a thread to the next sandwich and waited under his desk.
The thread moved. It went along the hallway, down the stairs and out of the door.
Mr. Pohl crawled behind it. He lost a shoe.
In the garden sat the boss. He was in the grass with five small hedgehogs.
"They don't like cheese," said the boss. "Could you bring ham tomorrow?" """,
         """The ghost of the castle was tired of tourists. They took pictures of him and ate chips.
He rattled his chains. "Cute," said a woman.
He took off his head. A boy threw it back to him like a ball.
The ghost flew up to the tower and sat in the dark.
A small girl was sitting there. "I lost my class," she said. She had been crying.
"Are you scared of me?" he asked.
"A little," said the girl.
The ghost was happy. He gave her his hand, and it went through hers.
So he rattled his chains all the way down the stairs, and she followed the sound.
"Look, she found the ghost," said the teacher. "Come back tomorrow," said the ghost.""", """Two brothers shared one pair of good shoes. On Saturday there was a dance.
"I am older," said Karl. "My feet are nicer," said Franz.
They pulled at the shoes until the left one tore.
Karl glued it. Franz sat on it. Now it was stuck to the chair.
The music began on the other side of the river.
"We could go barefoot," said Franz.
"In front of everybody?" said Karl.
They went anyway, and they stood behind a tree.
A girl came by with her shoes in her hand. "They hurt," she said.
At midnight there were forty pairs of shoes under the tree."""]
DULL = """Lina was a young girl who lived in a small village. She was very happy.
One day she decided to go into the forest. She was curious and excited.
Along the way, she faced many challenges. She was scared, but she was brave.
She met a talking owl named Oliver. "Never give up," said Oliver.
"Thank you so much," said Lina. "We can do it together!"
They worked together and became good friends. After many adventures, they found the glowing stone.
Lina was proud. The village was happy too.
"I am so proud of you," said her mother."""
WEAK = {"is a lesson": """Otto wanted to win the race. His bicycle was old, and the wheel was loose.
"You will lose," said Ruth. "My bicycle is new."
Otto worked all night. In the morning the wheel fell off.
So he ran next to his bicycle and carried it over the line.
Ruth stopped and waited for him. "Why did you not stop?" she asked.
"Winning is not about speed, but about heart," said Otto. "Sometimes, true friendship is the greatest treasure." """,
        "nothing goes wrong": """Lina walked to the park with Ben. The sun shone on the grass.
They sat down on a bench and ate bread. A bird sang.
"The bread is good," said Ben. "Yes," said Lina.
They walked to the lake. The water was blue.
A duck swam by. Ben threw it some bread.
"It is hungry," said Lina.
They walked home and drank tea.
Their mother smiled at them. "Have you had a good day?" she said.""",
        "is new at the end": """Otto wanted to sell his boat, because he needed a roof. Nobody came.
"It is too old," said Ruth.
Otto painted it red. The paint ran in the rain.
"Now it is old and ugly," said Ruth.
Otto sat down on the pier and counted his coins. It got dark.
"I have to sell it today," he said.
Then along the beach came Konrad, and with Konrad a bag of money.
Otto gave the boat to Konrad.""",
        "only sums it up": DULL,
        "only names a feeling": DULL,
        "could be said by anybody": DULL,
        "hardly talk": """Otto wanted to win the race, because the prize was a cow. He got up at five and oiled his bicycle. He ate two eggs. He rode to the start, where all the others were waiting with their new bicycles.
The race began, and he was the last one from the first hill on, because the chain was loose and jumped off again and again. He stopped and put it back with a stick that he had found on the road. Then the rain came, and the others slid into the ditch one after the other on their thin new tires, while his fat old ones held on to the mud. He crossed the line alone, and the cow looked at him.""",
        'begin with "He"': """He wanted a dog. He had no money. He went to the farm. He asked the farmer for work. He carried hay for a week. He fell from the ladder and broke his arm. He could not work any more, and he lost the job. He sat by the gate at night. He heard a small dog cry in the well. "Is there somebody?" he asked. "Come up here." He threw down a rope. "Hold on," he said. He pulled the dog out with one arm."""}


class Base(unittest.TestCase):
    sound = False  # Whether he gives a usable answer to what leads to what.

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.box = tools.Toolbox(self.root / "work", self.root / "home", online=False)
        self.asked, self.roles = [], []

    def teller(self, answer):
        def ask(role, request, shape, **more):
            if shape and "rows" in shape["properties"]:  # Whether one thing leads to the next. Here it always does; see test_chain.py.
                self.looked = getattr(self, "looked", 0) + 1
                return {"rows": [{"a_from": n, "b_why": "", "c_link": "BUT"} for n in range(1, shape["properties"]["rows"]["minItems"] + 1)]} if self.sound else {"rows": []}
            if shape and {"steps", "ends"} & {*shape["properties"]}:  # See test_chain.py and test_ending.py.
                return {key: [] for key in shape["properties"]}
            self.asked.append(request)
            self.roles.append(role)
            made = json.loads(json.dumps(answer(request, shape)))
            self.assertTrue(isinstance(made, str) if shape is None else set(shape["required"]) <= set(made))
            return made
        self.box.asker = ask
        return stories.Teller(self.box, ask)

    def writer(self, told=TOLD, gaps=None, text="# The Key\n\n" + STORY, people=()):
        """A model that knows this story."""
        def answer(request, shape):
            if not shape:
                return told if "tell a friend" in request else text
            asked = shape["properties"]
            if "a_wants" in asked:
                return {**dict.fromkeys(asked, PARTS[2]), "a_wants": PARTS[0], **(gaps or {})}
            if "numbers" in asked:
                return {"numbers": [2]}
            if "people" in asked:
                return {"people": list(people)}
            if "paragraph" in asked:
                return {"paragraph": "[2] The old key hung around her neck, because it was his."}
            return {"title": "The Old Key."}
        return self.teller(answer)


class StoryTests(Base):
    def test_a_short_story_is_told_to_a_friend_first_and_then_written_in_one_go(self):
        self.assertEqual(self.writer().make("a mail carrier with a key", 150), ("The Old Key", STORY))
        first, _, third, second = self.asked[:4]
        self.assertEqual(first, third)
        self.assertTrue(first.endswith("a mail carrier with a key"))  # What it is about comes last, or he forgets it.
        self.assertIn(TOLD, second)

    def test_a_long_one_is_written_in_parts(self):
        def answer(request, shape):
            part = re.search(r'part (.) of', request)[1]
            return f"This is what happened to Ada in part {part}, and so on. " + " ".join(f"In street {part}{n} Ada looked for the house, because of the letter." for n in range(30))
        teller = self.teller(answer)
        story = teller.write("a mail carrier", TOLD, 1300)
        written = self.asked
        self.assertEqual(len(written), 3)
        self.assertIn("happened to Ada in part 1", written[1])  # Every part sees what is there already,
        self.assertIn("Stop before this happens: But the bridge was closed", written[0])  # what is still to come,
        self.assertIn("This is the end", written[2])
        self.assertEqual(sum(sentence in w.split("Only this happens in it:")[1].split("\n")[0] for sentence in stories.shorts.split_script(TOLD) for w in written), 7)  # and its own piece.
        self.assertEqual(story.count("This is what happened"), 3)

    def test_what_is_said_twice_or_cut_off_is_left_out(self):
        self.assertEqual(stories.clean("**The House**\n\nShe ran to the old house. The door was\nThe radio was silent. {\"reasons\": 1}\n\n---\nShe ran to the old house. It was dark.", "The radio was silent."),
                         "She ran to the old house.\n\nThe radio was silent.\n\nIt was dark.")  # Four words may come back.
        self.assertEqual(stories.whole("She ran. The door was"), "She ran.")

    def test_going_round_in_circles_is_noticed_and_written_again(self):
        loop = "Elias held the needle against the lamp until it was warm. " + "He sat down. He dropped the needle. He opened the door. He closed the door. " * 5
        self.assertTrue(stories.circling(loop))
        self.assertTrue(stories.circling("He looked at the lamp. He took the cap. He saw a boat. He heard it creak. He went to bed. She called his name. He got up. She laughed. He laughed. They ate."))
        for fine in (STORY, stories.SCENE, stories.EXAMPLE[1]):
            self.assertFalse(stories.circling(fine))
        self.assertEqual(stories.clean(loop).count("He sat down."), 2)
        good = " ".join(f"On day {n} Ada waited at the bridge, because the letter was late." for n in range(12))
        tries = iter([loop * 3, good])
        self.assertEqual(self.teller(lambda request, shape: next(tries)).draft("Write.", 100, "", TOLD, ""), good)
        self.assertIn("round in circles", self.asked[1])
        tries = iter([loop * 3, "Ada ran, because it was late.", loop * 2])  # Never the longest circle.
        self.assertEqual(self.teller(lambda request, shape: next(tries)).draft("Write.", 100, "", TOLD, ""), "Ada ran, because it was late.")

    def test_the_next_chapter_does_not_begin_with_the_end_of_the_last_one(self):
        text = "Ada closed the door behind her and went home. " + " ".join(f"On day {n} Ada waited at the bridge, because the letter was late." for n in range(8))
        teller = self.teller(lambda request, shape: text)
        teller.past = "It rained. Ada closed the door behind her and went home."
        self.assertTrue(teller.draft("Write.", 80, "", TOLD, "People: Ada").startswith("On day 0"))

    def test_a_telling_with_a_hole_is_made_again(self):
        teller = self.writer()
        self.assertEqual(teller.astray(TOLD, "a mail carrier with an old key"), "")
        self.assertIn("copies the example", teller.astray(stories.EXAMPLE[1], "a baker in the snow"))
        self.assertIn("Nothing is said about: bottle", teller.astray(TOLD, "somebody who finds a bottle"))
        self.assertEqual(teller.astray(TOLD, "Chapter 2: a mail carrier walks to a locked house with her key and is surprised by thunder, wolves and pirates"), "")
        self.assertIn("Bruno comes out of nowhere", teller.astray(TOLD + " And then came Bruno.", "a mail carrier"))
        self.assertEqual(teller.astray(TOLD + " And then came Bruno.", "a mail carrier", "People: Bruno, her dog"), "")
        self.assertRaises(stories.StoryError, self.writer(told="Too short.").outline, "a mail carrier", 300)  # Five times, and then no story is better than that one.
        self.assertIn("Tell all of it", self.asked[-1])

    def test_of_three_tellings_the_one_that_hangs_together_is_taken(self):
        loose = ("Ada was a mail carrier. It rained in Rome. Bakers like bread. A dog slept under the bridge. Nobody had milk. The moon was full of cheese. Then a trumpet played, and the circus came to town. Seven ships were painted green for a "
                 "parade. Some cook burned his thumb on Tuesday. Snow covered every roof in Norway. Children sang loudly. Grandpa bought eleven hats. An owl ate cake.")
        tries = iter([loose, TOLD, loose])
        self.assertEqual(self.teller(lambda request, shape: next(tries)).outline("a mail carrier", 300), TOLD)
        self.assertGreater(stories.soundness(stories.EXAMPLE[1]), 2 * stories.soundness(loose))
        self.assertEqual(stories.soundness("One. Two."), 0)

    def test_somebody_new_and_repetitions_are_noticed(self):
        teller = self.writer()
        self.assertIn("Bruno was never introduced", teller.slips("Then she saw Bruno at the door.", 5, STORY, TOLD))
        self.assertEqual(teller.slips("On Monday she saw Ada.", 5, STORY, TOLD), "")
        self.assertIn("too short", teller.slips("On Monday she saw Ada.", 100, STORY, TOLD))
        self.assertIn("only copies", teller.slips(TOLD, 60, "", TOLD))
        self.assertEqual(teller.late("One came. Two came. Three came. Four came. And then came Bruno."), ["Bruno turns up near the end and was never introduced."])

    def test_what_is_not_told_is_put_right(self):
        teller = self.writer(gaps={"b_why": "NOT TOLD", "d_cause": "Because the moon fell into the sea."})  # The second is no sentence of the story.
        story = teller.make("a mail carrier", 150)[1]
        self.assertIn("because it was his", story)
        fixed = [r for r in self.asked if "Something is wrong with this story" in r]
        self.assertIn("why they need it", fixed[0])
        self.assertIn("why it goes wrong", fixed[1])

    def test_a_story_that_is_there_already_is_changed_only_where_it_must_be(self):
        text = "The Key\n\n" + STORY
        title, story, found = self.writer().mend(text, "she should be happier")
        self.assertEqual((title, found), ("The Key", ["she should be happier"]))
        self.assertTrue(story.startswith(PARTS[0]) and story.endswith(PARTS[-1]))
        self.assertEqual(self.writer().mend(text)[2], [])  # Nothing to do is an answer, too.
        self.assertEqual(stories.body("No title here.\nMore."), "No title here.\nMore.")

    def test_the_tool_shows_the_story_and_saves_it(self):
        self.writer()
        worked, text = self.box.run("write_story", {"idea": "a mail carrier"})
        self.assertTrue(worked, text)
        self.assertIn("do not repeat it", text)
        self.assertEqual(self.box.said, ["**The Old Key**\n\n" + STORY])
        saved = self.box.folder / "The Old Key.txt"
        self.assertTrue(saved.read_text(encoding="utf-8").startswith("The Old Key\n\nAda wanted"))

    def test_the_next_chapter_knows_the_first(self):
        first = self.writer()
        known = first.ask
        later = lambda request, shape: known("", request, None) if not shape else {"a_people": ["Ada, a mail carrier"], "b_happened": ["She found him.", "He read it."], "c_now": "In his house.", "d_open": "Who wrote it?"} \
            if "a_people" in shape["properties"] else {"people": []} if "people" in shape["properties"] else known("", request, shape)
        teller = self.teller(later)
        teller.make("she goes home with her letter", 150, STORY)
        self.assertTrue(any("Not settled yet: Who wrote it?" in r and "Now write the story of" in r for r in self.asked))

    def test_he_keeps_a_rule_only_if_it_helped(self):
        for good in (True, False):
            rule = "Every try fails because of the try before it." if good else "Use big words."
            self.teller(lambda request, shape: {"rule": rule} if shape else TOLD if (rule in self.roles[-1]) == good else "It rained. A cow ate. Bob ran. Tom sat. Mice hid. Kim fell. A bell rang.")
            text = stories.practise(self.box, self.box.asker, 1)
            self.assertIn("so it is kept" if good else "not kept", text)
        self.assertEqual(stories.learned(self.box.home), ["Every try fails because of the try before it."])
        self.assertIn("Every try fails because", stories.Teller(self.box, None).role())
        self.assertEqual(len({d["lesson"] for d in stories.craft(self.box.home)["done"]}), 2)  # Another lesson each time.

    # Better as stories

    def test_a_telling_in_which_luck_or_a_stranger_settles_it_is_made_again(self):
        begins = "Ada wanted to open the bakery on time, because the inspector was coming. The oven was cold. She lit it, but it went out. She looked into the pipe. "
        for rescue in ("Luckily, the oven lit itself.", "Then a kind stranger appeared. He repaired the oven.", "It had only been a dream.", "Suddenly a helicopter arrived and saved her."):
            self.assertTrue(stories.rescued(begins + rescue), rescue)
        for fine in ("There was the glove she had lost in March. So she pulled it out.", "Unfortunately it was Sunday. She waited.", "A month later a letter came from her sister.",
                     "When a customer came in, she gave him the burned one.", "So the inspector came, and he helped her out of her coat."):
            self.assertEqual(stories.rescued(begins + fine), "", fine)
        self.assertEqual(stories.rescued("By chance Ada took the wrong bag. She wanted hers back. But the train left. So she ran. She fell. She got up and pulled the brake."), "")  # Luck may begin a story.
        for told in (TOLD, stories.EXAMPLE[1]):
            self.assertEqual(stories.rescued(told), "")
        lucky = TOLD.replace("Then she saw that the key fits the door.", "Luckily, the door fell open.")
        tries = iter([lucky, TOLD, TOLD, TOLD])
        self.assertEqual(self.teller(lambda request, shape: next(tries)).outline("a mail carrier", 300), TOLD)
        self.assertIn("help from outside", self.asked[1])
        self.assertIn("Luckily, the door fell open.", self.asked[1])  # He sees which sentence it was.
        self.assertEqual(self.teller(None).astray(lucky, "a mail carrier who has luck with a door"), "")  # Who asks for it gets it.

    def test_somebody_who_wants_something_and_acts_beats_a_row_of_events(self):
        flat = ("Ada was a mail carrier. She had a letter for Mr. Holm. The rain fell on the road. Ada walked along the river to an old mill. The miller waved from his window. She ate an apple under a tree. "
                "A train passed the station. Ada saw children with a red kite. The evening was warm and quiet. Birds sang over the fields. The mail carrier came to the house of Mr. Holm. Ada gave him the letter.")
        self.assertGreater(stories.soundness(flat), stories.soundness(TOLD))  # It hangs together, but it is no story.
        self.assertGreater(stories.drive(TOLD), stories.drive(flat) + .5)
        self.assertEqual(stories.drive("One. Two."), 0)
        tries = iter([flat, TOLD, flat])
        self.assertEqual(self.teller(lambda request, shape: next(tries)).outline("a mail carrier", 300), TOLD)

    def test_what_helps_in_the_end_was_there_before(self):
        story = "\n\n".join([*PARTS[:1], "She had slept badly.", *PARTS[2:6], "It was dark.", "She sat down on the step.", "Then she found a ladder.", "She climbed the ladder, and Mr. Holm read the letter."])
        self.assertEqual(stories.unplanted("ladder", story), "ladder")
        for fine in ("NOTHING", "", "shoe", "courage", "her hands", "bridges", "sword"):  # The last one is not in the story at all.
            self.assertEqual(stories.unplanted(fine, story), "", fine)
        self.assertEqual(stories.unplanted("knives", "She had a knife. " + "It rained on. " * 8 + "She took both knives."), "")
        for new, kept in (("She had slept badly, because the ladder had banged against the wall all night.", True), ("She had slept badly, and it rained.", False)):
            def answer(request, shape):
                asked = shape["properties"]
                if "a_wants" in asked:
                    return {**dict.fromkeys(asked, PARTS[0]), "f_thing": "the ladder"}
                return {"numbers": [2, 9]} if "numbers" in asked else {"paragraph": new}
            teller = self.teller(answer)
            faults = teller.gaps(story)
            self.assertEqual(len(faults), 1)
            self.assertIn("The ladder helps in the end, but nobody has heard of it before", faults[0])
            better = teller.repair(story, faults)
            self.assertEqual(new in better, kept)  # A paragraph that does not bring it in is not taken.
            self.assertIn("Then she found a ladder.", better)  # It belongs in the first half, whatever he says.
            self.assertIn("one of the first 5", self.asked[-2])

    def test_everybody_talks_in_a_way_of_their_own(self):
        person = lambda name, talks, says="Forty years. I can wait another minute.": {"a_name": name, "b_wants": "to be left alone", "c_talks": talks, "d_says": says}
        people = [person("Mr. Holm", "answers every question with a question"), person("Ada", "in half sentences, always on her way out", "Ask Bruno."), person("Bruno", "loudly"),
                  person("mail carrier", "Answers every question with a question."), {"a_name": "Ada"}, "Ada"]
        self.writer(people=people).make("a mail carrier with a key", 150)
        written = next(r for r in self.asked if "Now write the story of" in r)
        self.assertIn('- Mr. Holm. Wants from the others: to be left alone. Talks: answers every question with a question. Says: "Forty years. I can wait another minute"', written)
        self.assertIn("- Ada. Wants from the others: to be left alone. Talks: in half sentences, always on her way out.\n", written)  # Not what she says: nobody knows Bruno.
        self.assertEqual(written.count("Wants from the others"), 2)  # Nobody who is not in the story, and no two alike.
        self.assertEqual(sum('"c_talks"' in r for r in self.asked), 1)

    def test_an_answer_that_cannot_be_used_does_not_cost_the_story(self):
        teller = self.writer()
        good = teller.ask
        def ask(role, request, shape, **more):
            if shape:
                raise RuntimeError("The model did not give a usable answer.")
            return good(role, request, shape, **more)
        teller.ask = ask
        self.assertEqual(teller.make("a mail carrier with a key", 150), ("A story", STORY))
        self.assertEqual(teller.repair(STORY, ["Something."]), STORY)
        self.box.stopping.set()
        with self.assertRaisesRegex(RuntimeError, "Stopped"):
            teller.reads("", "", {"required": []})

    def test_names_that_everybody_gets_are_replaced(self):
        text = stories.rename("Elara ran. Then Elara's brother Elias met Ada.")
        self.assertRegex(text, r"^(\w+) ran\. Then \1's brother \w+ met Ada\.$")
        self.assertNotRegex(text, "Elara|Elias")
        self.assertEqual(stories.rename("Lily met Elias.", "a girl called Lily, and her uncle Elias"), "Lily met Elias.")
        told = self.writer(told=TOLD.replace("Ada", "Elara")).outline("a mail carrier", 300)
        self.assertNotIn("Elara", told)
        self.assertIn("Elara", self.writer(told=TOLD.replace("Ada", "Elara")).outline("Elara, a mail carrier", 300))

    def test_the_lesson_after_the_end_is_left_out(self):
        for lesson in ("And from that day on, she knew that kindness was the greatest gift of all.", "Sometimes, all you need is a little courage.", "It was a reminder of the power of friendship."):
            self.assertEqual(stories.unpreached(f"{STORY}\n\n{lesson}"), STORY)
            self.assertEqual(stories.unpreached(f"{STORY} {lesson} {lesson}"), STORY)
            self.assertIn(lesson, stories.unpreached(f"{STORY} {lesson}", "a fable about a fox"))
        for fine in ("From that day on, he left the lamp burning.", "She knew that he would never come back.", "Sometimes he still rang the bell.", "She knew it took courage, so she jumped.", '"Sometimes you need courage," he said.'):
            self.assertEqual(stories.unpreached(f"{STORY} {fine}"), f"{STORY} {fine}")
        self.assertEqual(self.writer(text=f"{STORY}\n\nShe had learned that hope never dies.").make("a mail carrier", 150)[1], STORY)

    def test_what_could_stand_in_any_story_is_said_in_other_words(self):
        self.assertEqual(stories.worn("Her heart pounded, and she felt a wave of relief. She was sad."), ["heart pounded", "a wave of relief", "She was sad"])
        self.assertEqual(stories.worn('"I was so scared," he said. He was proud of his boots. A wave threw the boat about. She was afraid of the dog, so she ran.'), [])
        teller = self.writer()
        self.assertEqual(teller.stale(STORY + "\n\nHer heart pounded."), [])  # Once is no fault.
        worse = STORY.replace(PARTS[3], "Her heart pounded. She was filled with fear.")
        for new, kept in (("She counted the planks of the bridge, and one was missing.", True), ("Her heart raced. She was filled with panic.", False), ("Mara counted the loaves again.", False)):
            teller = self.teller(lambda request, shape: {"paragraph": new})
            better = teller.repair(worse, teller.stale(worse))
            self.assertEqual(new in better, kept, new)
            self.assertEqual(len(self.asked), 1)  # Where it is, he need not be asked.
            self.assertIn("“heart pounded” and “filled with fear” could stand in any story", self.asked.pop())
        flat = "It was a dark and stormy night. Ada was awake.\n\n" + STORY
        self.assertIn("could begin any story", teller.stale(flat)[0])
        self.assertEqual(teller.where[teller.stale(flat)[0]][:2], (1, 1))
        self.assertEqual(teller.stale("Once upon a time there was a fox.\n\n" + STORY, "a fairy tale"), [])
        self.assertEqual(teller.stale("It was a dark cellar that Ada fell into.\n\n" + STORY), [])

    def test_it_takes_one_question_more_and_never_more_than_three_repairs(self):
        self.writer().make("a mail carrier", 150)
        self.assertEqual(len(self.asked), 7)  # Three tellings, how they talk, the story, reading it, the title.
        self.asked.clear()
        bad = STORY.replace(PARTS[0], "It was a dark night. " + PARTS[0]) + "\n\nOn the stairs she met Bruno."
        self.writer(gaps=dict.fromkeys(("a_wants", "b_why", "c_trouble", "d_cause", "e_solves"), "NOT TOLD"), text=bad).make("a mail carrier", 150)
        self.assertEqual(sum(r.count("so that this is put right") for r in self.asked), 3)

    # Stories for films

    def test_every_example_is_what_it_teaches(self):
        self.assertGreaterEqual(len({tale["kind"] for tale in stories.TALES}), 8)
        self.assertEqual({tale["kind"] for tale in stories.TALES}, set(stories.KINDS))
        for tale in stories.TALES:
            story, others = tale["filmed"], [t for t in stories.TALES if t is not tale]
            self.assertTrue(100 <= len(story.split()) <= 170, tale["of"])
            self.assertLessEqual(max(len(s.split()) for s in stories.shorts.split_script(story)), 15, tale["of"])
            self.assertTrue(4 <= len(stories.SAID.findall(story)) <= 10, tale["of"])
            self.assertEqual((stories.weak(story), stories.circling(story), stories.rescued(story), stories.rescued(tale["told"])), ([], False, "", ""), tale["of"])
            self.assertEqual(stories.unpreached(story), story)
            self.assertFalse(stories.copied(story, others) or stories.copied(tale["told"], others), tale["of"])
            self.assertTrue(stories.copied(story, [tale]) and stories.copied(tale["told"], [tale]))
            self.assertTrue(set(f"{tale['she']} {tale['he']}".split()) <= stories.capitals(story))
            self.assertTrue(stories.telling(tale["things"]) <= stories.telling(story + tale["told"]), tale["of"])

    def test_the_example_is_of_the_same_kind_but_about_something_else(self):
        first = lambda idea, seed=0: stories.fitting(idea, random.Random(seed))[0]
        for idea, kind in (("somebody looks for a stolen crown", "mystery"), ("two knights in a storm", "adventure"), ("a haunted hotel", "spooky"), ("a funny mayor", "funny"), ("a duck and a pig", "animal")):
            self.assertEqual(first(idea)["kind"], kind)
        for seed in range(9):
            self.assertNotEqual(first("a toaster haunted by a manager", seed)["kind"], "spooky")  # He would tell that one again.
            self.assertNotEqual(first("a dog and a cat", seed)["kind"], "animal")
        self.assertGreater(len({first("a mayor paints a wall", seed)["of"] for seed in range(20)}), 4)

    def test_what_he_takes_from_an_example_does_not_stay(self):
        burglar, lunch = stories.TALES[0], stories.TALES[-1]
        self.assertTrue(stories.copied("Otto was a burglar. He took off his boots. The clock hung over the sink.", [burglar]))
        self.assertFalse(stories.copied("Otto was a burglar. He took off his boots. The clock hung over the sink.", [burglar], "a burglar loses his boots in a clock shop"))  # That was asked for.
        self.assertFalse(stories.copied("Ada took off her boots. The clock struck nine.", [burglar]))
        self.assertEqual(stories.unborrowed("Ada ran home.\nWhoever screams is the thief, she told Lou.\nShe slept.", [lunch]), "Ada ran home.\n\nShe slept.")
        renamed = stories.rename("Dana met Lou. Dana ran.", "", [lunch])
        self.assertRegex(renamed, r"^(\w+) met \w+\. \1 ran\.$")
        self.assertNotRegex(renamed, "Dana|Lou")
        self.assertEqual(stories.rename("Dana ran.", "Dana, my sister", [lunch]), "Dana ran.")
        def answer(request, shape):  # Whatever example he is shown, he tells that one again, twice.
            tale = next(t for t in stories.TALES if t["told"] in request or t["filmed"] in request)
            return FILM if len(self.asked) in (3, 5) and "tell a friend" not in request else TOLD if len(self.asked) == 3 else tale["told"] if "tell a friend" in request else tale["filmed"]
        self.assertEqual(self.teller(answer).film("a mail carrier with a letter", 90), FILM.replace("\n", "\n\n"))
        shown = [next(t["of"] for t in stories.TALES if t["told"] in r or t["filmed"] in r) for r in self.asked]
        self.assertEqual(len(set(shown[:3])), 3)  # Another one each time.
        self.assertIn("copies the example", self.asked[1])

    def test_what_is_weak_is_named(self):
        for fault, story in WEAK.items():
            self.assertTrue(any(fault in f for f in stories.weak(story)), (fault, stories.weak(story)))
        for fine in (FILM, STORY, *PLAIN):
            self.assertEqual((stories.weak(fine), stories.circling(fine), stories.copied(fine, stories.TALES)), ([], False, False), fine)
        self.assertEqual(stories.weak(WEAK["is a lesson"], "a fable about a race"), [])

    def test_a_slow_beginning_and_a_sweet_end_are_weak(self):
        for first in ("Ada was a mail carrier.", "Ada lived in a small house.", "Old Ada loved letters.", "Once upon a time there was a village.", "There was a girl."):
            story = f"{first}\nShe had many letters in her bag.\n{FILM}"
            self.assertTrue(any("only says who or where" in f for f in stories.weak(story)), first)
            self.assertEqual(stories.weak(story, "a bedtime story"), [])  # There it may begin slowly.
        for last in ("They hugged each other.", "Mr. Holm smiled.", "They laughed together.", "Now they were friends."):
            self.assertTrue(any("nice end" in f for f in stories.weak(f"{FILM}\n{last}")), last)
            self.assertFalse(any("nice end" in f for f in stories.weak(f"{FILM}\n{last}", "a sweet story")), last)
        for first in ("Ada was a mail carrier, but nobody wrote letters.", "The cow was in the kitchen again.", "Ada was on fire."):
            self.assertEqual(stories.weak(f"{first}\n{FILM}"), [], first)

    def test_a_film_is_asked_for_a_hook_and_a_turn_unless_it_shall_be_gentle(self):
        seen = []
        def film(idea):
            seen.clear()
            teller = self.teller(lambda request, shape: TOLD if "tell a friend" in request else FILM)
            ask = teller.ask
            teller.ask = lambda role, *more, **how: (seen.append(role), ask(role, *more, **how))[1]
            teller.film(idea, 90)
            return [stories.HOOK[0] in role for role in seen if "editor" not in role and "guess right" not in role]
        self.assertEqual(film("a mail carrier with a letter"), [True, True])
        self.assertEqual(film("a bedtime story about a mail carrier with a letter"), [False, False])
        self.assertNotIn(stories.HOOK[0], self.teller(lambda request, shape: "").role())  # Long stories to read are told as before.

    def test_a_happy_end_after_the_end_is_left_out(self):
        for end in ("And they all lived happily ever after.", "From that day on, they were best friends.", "Everyone was very happy.", "Ada and Bruno were best friends forever."):
            self.assertEqual(stories.unpreached(f"{STORY} {end}"), STORY, end)
        self.assertIn("happily", stories.unpreached(f"{STORY} They lived happily ever after.", "a fairy tale"))
        for fine in ("The goat was happy with the hat.", "They were happy to sit down.", "Everybody was wet."):
            self.assertEqual(stories.unpreached(f"{STORY} {fine}"), f"{STORY} {fine}")

    def test_a_weak_film_story_is_mended_once_and_only_if_that_helps(self):
        dull = FILM.replace("Ada pushed her bicycle", "Ada was very sad, and she was scared. Ada was worried. She pushed her bicycle")
        lost = " ".join(f"On day {n} the wind blew, but nobody saw house {n}. " for n in range(9)) + '"No," said Bo.'
        for new, kept in ((FILM, True), (dull, False), ("Too short.", False), (lost, False), (None, False)):
            self.asked = []
            def answer(request, shape):
                if "This is not good in it" in request and new is None:
                    raise RuntimeError("The model did not give a usable answer.")
                return TOLD if "tell a friend" in request else new if "This is not good in it" in request else dull
            self.assertEqual(self.teller(answer).film("a mail carrier with a letter", 90), (FILM if kept else dull).replace("\n", "\n\n"))
            self.assertEqual(len(self.asked), 3)
            self.assertIn("“was very sad”", self.asked[2])
        self.asked = []
        self.teller(lambda request, shape: TOLD if "tell a friend" in request else FILM).film("a mail carrier with a letter", 90)
        self.assertEqual(len(self.asked), 2)  # A good one costs nothing more.

    def test_without_an_idea_he_has_one_and_another_one_each_time(self):
        for wish in ("a story", "Animate a story", "something funny", "a spooky story for kids", "surprise me", ""):
            self.assertTrue(stories.open_wish(wish), wish)
        for wish in ("a goat", "a story about friendship", "a girl who flies a kite", "a funny story about a mayor"):
            self.assertFalse(stories.open_wish(wish), wish)
        self.box.home.mkdir(parents=True, exist_ok=True)
        made = [stories.invent(self.box.home) for _ in range(30)]
        self.assertGreater(len(set(made)), 20)
        for one, two in zip(made, made[1:]):
            for some in (stories.WHO, stories.WANTS, stories.SNAGS):
                self.assertFalse([p for p in some if p in one and p in two])
        self.assertTrue(stories.invent(self.box.home, "a spooky story for kids").endswith("It is a spooky story"))
        kept = (self.box.home / "story-ideas.json").read_text(encoding="utf-8")
        self.assertEqual(len(json.loads(kept)), stories.IDEAS_KEPT)
        (self.box.home / "story-ideas.json").write_text("{", encoding="utf-8")
        self.assertIn(", but ", stories.invent(self.box.home))
        before = (self.box.home / "story-ideas.json").read_text(encoding="utf-8")
        self.box.start_private()
        self.teller(lambda request, shape: "").film("a story", 90)
        self.assertRegex(self.asked[0], r"(who|and) (wants|has) .*, but ")
        self.assertEqual((self.box.home / "story-ideas.json").read_text(encoding="utf-8"), before)  # A private chat leaves nothing behind.

    def test_nothing_is_practised_in_a_private_chat(self):
        self.box.start_private()
        self.assertNotIn("practise_writing", [s["function"]["name"] for s in self.box.specs])
        self.assertIn("write_story", [s["function"]["name"] for s in self.box.specs])


if __name__ == "__main__":
    unittest.main()
