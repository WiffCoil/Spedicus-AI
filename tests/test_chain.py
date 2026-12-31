import json
import tempfile
import threading
import unittest
from pathlib import Path

from spedicus.agent import chain, shorts, stories, tools

STEPS = ["Otto promised the mayor a cake for noon.", "He put the cake on the balcony so that it would cool.", "But a gull ate the cake.", "Otto bought a new hat.",
         "So he stuffed the gull into the cake box.", "The mayor opened the box, and the gull took his wig.", "But everybody clapped, because they had always wondered about that wig."]
BETTER = "He ran after the gull and caught it in the empty cake box."


def row(start, why="", link="THEREFORE"):
    return {"a_from": start, "b_why": why, "c_link": link}


ROWS = [row(1, "the cake has to be ready"), row(2, "the cake stood outside", "BUT"), row(0, "", "AND THEN"), row(3, "the gull ate the cake"), row(5, "the gull is in the box"), row(6, "the wig is gone", "BUT")]


class ChainTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.box = tools.Toolbox(Path(temp.name) / "work", Path(temp.name) / "home", online=False)
        self.asked = []

    def teller(self, rows=ROWS, step=BETTER, steps=(), paragraph=""):
        news = [step] if isinstance(step, str) else list(step)

        def ask(role, request, shape, **more):
            self.asked.append(request)
            asked = shape["properties"]
            made = ({"rows": rows} if "rows" in asked else {"a_because": "", "b_link": asked["b_link"]["enum"][0], "c_step": news.pop(0) if len(news) > 1 else news[0]} if "c_step" in asked
                    else {"steps": list(steps)} if "steps" in asked else {"paragraph": paragraph} if "paragraph" in asked else None)
            if made is None:
                raise RuntimeError("The model did not give a usable answer.")
            return json.loads(json.dumps(made))
        self.box.asker = ask
        return stories.Teller(self.box, ask)

    def tighten(self, steps=STEPS, **answers):
        return chain.tighten(self.teller(**answers), " ".join(steps))

    def test_what_only_comes_and_then_is_thought_up_anew(self):
        told, made = self.tighten()
        self.assertEqual(shorts.split_script(told), [*STEPS[:3], "So he ran after the gull and caught it in the empty cake box.", *STEPS[4:]])
        self.assertEqual(made.changed, [(STEPS[3], BETTER)])
        self.assertEqual(len(self.asked), 2)
        self.assertIn(f'After it comes: "{STEPS[4]}"', self.asked[1])
        self.assertIn(f"THEREFORE  {BETTER}", made.board())

    def test_a_good_story_stays_word_for_word(self):
        good = [r if r["a_from"] else row(3, "the gull ate the cake", "BUT") for r in ROWS]
        self.assertEqual(self.tighten([*STEPS[:3], BETTER, *STEPS[4:]], rows=good)[0], " ".join([*STEPS[:3], BETTER, *STEPS[4:]]))
        self.assertEqual(len(self.asked), 1)

    def test_he_is_not_believed_when_two_things_have_nothing_in_common(self):
        liar = [row(n) for n in range(1, 7)]
        made = chain.Chain(self.teller(rows=liar), STEPS)
        self.assertTrue(made.look())
        self.assertIn(4, made.loose())  # Otto's hat, though he says that the gull is the reason for it.
        self.assertNotIn(3, made.loose())

    def test_a_new_step_that_is_no_better_is_not_taken(self):
        for bad in ("Then he caught the gull in the box.", "Luckily the gull came back.", "He played the piano all day.", "Konrad caught the gull in the box.", STEPS[2], "Box.", ""):
            told, made = self.tighten(step=bad)
            self.assertEqual(shorts.split_script(told), [*STEPS[:3], *STEPS[4:]], bad)  # Nobody misses the hat, so it goes.
            self.assertEqual(made.changed, [(STEPS[3], "")])
            self.assertTrue(all(start < n for n, (start, _, _) in enumerate(made.links, 1)))

    def test_what_is_needed_later_is_neither_lost_nor_left_out(self):
        steps = [*STEPS[:3], "Otto bought a net.", STEPS[4], "Otto threw the net over the mayor, because the gull sat on his wig.", STEPS[6]]
        told, _ = self.tighten(steps)
        self.assertIn("Otto bought a net.", told)
        self.assertIn("needed later: net", self.asked[1])
        told, _ = self.tighten(steps, step="He ran after the gull with a net.")
        self.assertIn("So he ran after the gull with a net.", told)

    def test_where_everything_works_something_goes_wrong(self):
        plan = ["Otto wanted the biggest cake in town.", "So he bought a bath to mix the cake.", "So he filled the bath with dough.", "So he carried the dough to the oven.", "So he baked the dough all night.", "So the cake was ready at noon.", "So Otto won with his cake."]
        told, made = self.tighten(plan, rows=[row(n, "the cake and the dough") for n in range(1, 7)], step="But the oven was smaller than the bath, and the dough climbed out of it.")
        self.assertEqual(len(made.changed), 1)
        self.assertIn("But the oven was smaller", told)

    def test_without_a_usable_answer_the_telling_stays(self):
        for rows in ([], ROWS[:3], ["no"] * 6, None, [{}] * 6):
            told, _ = self.tighten(rows=rows, step="")
            if rows != [{}] * 6:
                self.assertEqual((told, _), (" ".join(STEPS), None))
        odd = chain.Chain(self.teller(rows=[row("3"), row(99), row(True), row(5), row(None), row(2, None, "MAYBE")]), STEPS)
        self.assertTrue(odd.look())
        self.assertEqual({start for start, _, _ in odd.links}, {0, 2})
        self.assertTrue(odd.board())

    def test_it_is_still_the_story_that_was_asked_for(self):
        self.assertEqual(chain.tighten(self.teller(), " ".join(STEPS), right=lambda new: False), (" ".join(STEPS), None))

    def test_every_example_would_pass(self):
        for tale in [*stories.TALES, {"of": "baker", "told": stories.EXAMPLE[1]}]:
            steps = shorts.split_script(tale["told"])
            made = chain.Chain(self.teller(rows=[row(n, before, "BUT" if stories.TURN.search(step) else "THEREFORE") for n, (before, step) in enumerate(zip(steps, steps[1:]), 1)]), steps)
            self.assertTrue(made.look())
            self.assertEqual((made.loose(), chain.strung(steps)), ([], []), tale["of"])

    def test_a_story_that_is_there_is_mended_where_one_can_only_say_and_then(self):
        story = "Otto baked a cake for the mayor.\n\nBut a gull ate the cake on the balcony.\n\nOtto bought a new hat.\n\nOtto caught the gull in a box.\n\nThe mayor opened the box, and the gull took his wig."
        steps = [{"a_paragraph": n, "b_happens": p} for n, p in enumerate(story.split("\n\n"), 1)]
        rows = [row(1, "the cake", "BUT"), row(0, "", "AND THEN"), row(2, "the gull ate it"), row(4, "the gull in the box")]
        (self.box.folder / "cake.txt").parent.mkdir(parents=True, exist_ok=True)
        (self.box.folder / "cake.txt").write_text("The Cake\n\n" + story, encoding="utf-8")
        better = "Otto was so angry at the gull that he bought a hat with a net in it."
        for wish in ("make it make more sense", "it is boring", "use therefore and but"):
            self.box.said = []
            self.teller(rows=rows, steps=steps, paragraph=better)
            said = self.box.mend_story("cake.txt", wish)
            self.assertIn('one can only say "and then"', said)
            self.assertNotIn(f"- {wish}", said)
            self.assertIn(story.replace("Otto bought a new hat.", better), self.box.said[0])
        self.box.said = []
        self.teller(rows=rows, steps=steps, paragraph="Otto liked hats.")  # No better, so the old one stays.
        self.box.mend_story("cake.txt", "make it make more sense")
        self.assertIn("Otto bought a new hat.", self.box.said[0])

    def test_a_wish_of_its_own_is_not_forgotten(self):
        self.teller(rows=ROWS, steps=[], paragraph="")
        _, _, found = stories.Teller(self.box, self.box.asker).mend("Otto baked a cake.\n\nA gull ate it.", "make the gull more interesting, it shall sing")
        self.assertEqual(found[0], "make the gull more interesting, it shall sing")

    def test_a_row_of_thens_is_weak(self):
        flat = "Otto lost his cake. Then he sat down. Then he bought a hat. Later he went home. Then the gull came. \"No,\" said Otto. \"Yes,\" said Ada. But the cake was gone."
        self.assertTrue(any("something comes next" in f for f in stories.weak(flat)))
        self.assertEqual(chain.strung(["Then he saw that the hat was his.", "Then she understood it.", "Then they found out why."]), [])

    def test_stopping_stops(self):
        teller = self.teller()
        self.box.stopping = threading.Event()
        self.box.stopping.set()
        self.assertRaises(RuntimeError, chain.tighten, teller, " ".join(STEPS))


if __name__ == "__main__":
    unittest.main()
