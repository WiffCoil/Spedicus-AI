"""The preparation of training: examples, text, what counts, checks. None of it needs PyTorch, a card or the internet."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import train_agent as t
from spedicus.agent.loop import CHECK, CONNECTED, FIND_OUT, LOOK_ONLINE, MISSING
from spedicus.agent.tools import LIBRARY_SPECS, SPECS, WEB_SPECS

CARD = {"name": "RTX", "brand": "NVIDIA", "memory": 24, "free": 23, "heat": 40, "driver": "600"}


def user(text):
    return {"role": "user", "content": text}


def said(text, *calls):
    return {"role": "assistant", "content": text,
            **({"tool_calls": [{"function": {"name": n, "arguments": a}} for n, a in calls]} if calls else {})}


def result(text):
    return {"role": "tool", "tool_name": "x", "content": text}


def chat(n):
    return [user(f"Question {n}"), said(f"Answer {n}")]


class TextTests(unittest.TestCase):
    """The expected text is what Ollama's own renderer (model/renderers/qwen35.go) makes of the same messages."""

    def test_one_step_with_tools(self):
        spec = {"type": "function", "function": {"name": "add", "description": "a < b & c", "parameters": {
            "type": "object", "required": [], "properties": {"n": {"type": "array", "description": "All.", "items": {"type": "object", "required": ["b"], "properties": {}}}}}}}
        text = t.render(" Be good. ", [spec], [
            user(" hi\n"), said("", ("add", {"n": [{"b": 1, "a": "<"}], "yes": True, "how": "a < b"}), ("add", {})), result("3"), result(" 4 ")])
        self.assertTrue(text.startswith(
            "<|im_start|>system\n# Tools\n\nYou have access to the following functions:\n\n<tools>\n"
            '{"type": "function", "function": {"name": "add", "description": "a \\u003c b \\u0026 c", "parameters": {"type": "object", "properties": '
            '{"n": {"type": "array", "items": {"properties": {}, "required": ["b"], "type": "object"}, "description": "All."}}}}}\n</tools>\n\nIf you choose'))
        self.assertTrue(text.endswith(
            "</IMPORTANT>\n\nBe good.<|im_end|>\n<|im_start|>user\nhi<|im_end|>\n<|im_start|>assistant\n"
            '<tool_call>\n<function=add>\n<parameter=n>\n[{"a":"\\u003c","b":1}]\n</parameter>\n<parameter=yes>\ntrue\n</parameter>\n'
            "<parameter=how>\na < b\n</parameter>\n</function>\n</tool_call>\n<tool_call>\n<function=add>\n</function>\n</tool_call><|im_end|>\n"
            "<|im_start|>user\n<tool_response>\n3\n</tool_response>\n<tool_response>\n4\n</tool_response><|im_end|>\n"
            "<|im_start|>assistant\n<think>\n\n</think>\n\n"), text[-900:])

    def test_what_it_learns_has_the_natural_spelling(self):
        reply = t.written(said("Moving.", ("move_files", {"moves": [{"to": "<b>", "from": "é"}]})), own=True)
        self.assertEqual(reply, 'Moving.\n\n<tool_call>\n<function=move_files>\n<parameter=moves>\n[{"to": "<b>", "from": "é"}]\n</parameter>\n</function>\n</tool_call>')

    def test_every_tool_that_spedicus_sends_is_there(self):
        setting = t.Setting()
        text = t.render(setting.system(), setting.tools, [user("hi")])
        for spec in SPECS + LIBRARY_SPECS + WEB_SPECS:
            self.assertIn(f'{{"type": "function", "function": {{"name": "{spec["function"]["name"]}", ', text)
        self.assertIn("You are Spedicus", text)
        self.assertIn(str(Path.home() / "Spedicus-Workspace"), text)
        self.assertNotIn('"web_search"', t.render("", t.Setting(online=False).tools, []))

    def test_what_it_remembers_about_the_user_stays_out(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.object(Path, "home", return_value=Path(home)):
            (Path(home) / ".spedicus").mkdir()
            (Path(home) / ".spedicus/memory.json").write_text('["Has a secret boat"]')
            self.assertNotIn("What you remember about the user", t.Setting().system())
            self.assertEqual([p.name for p in Path(home).iterdir()], [".spedicus"])  # And no folders are made.


class ExampleTests(unittest.TestCase):
    def test_load_counts_what_it_cannot_read(self):
        good = {"messages": chat(1)}
        bad = ["{", "{}", "[]", '{"messages": []}', json.dumps({"messages": [user("a")]}), json.dumps({"messages": [said("a")]}),
               json.dumps({"messages": [user("a"), {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "x", "arguments": "no"}}]}]})]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "e.jsonl"
            path.write_text("\n".join([json.dumps(good), "", *bad]), encoding="utf-8")
            self.assertEqual(t.load(path), ([chat(1)], len(bad)))

    def test_beginnings_of_other_examples_count_once(self):
        self.assertEqual(t.longest_only([chat(1), chat(1) + chat(2), chat(1), chat(3)]), [chat(1) + chat(2), chat(3)])

    def test_split_keeps_families_together(self):
        shared = said("A long answer that appears in both halves of one long chat.")
        halves = [[user("One"), shared, *chat(98)], [user("Two"), shared, *chat(99)]]
        for seed in range(30):
            learn, held = t.split([chat(n) for n in range(18)] + halves, seed=seed)
            self.assertEqual(len(learn) + len(held), 20)
            self.assertEqual(len(held), 2)
            self.assertEqual(halves[0] in held, halves[1] in held)

    def test_split_is_the_same_each_time_and_never_empty(self):
        chats = [chat(n) for n in range(50)]
        self.assertEqual(t.split(chats), t.split(chats))
        learn, held = t.split(chats[:2])
        self.assertEqual((len(learn), len(held)), (1, 1))
        same = [[user("Hello"), said(str(n))] for n in range(4)]
        learn, held = t.split(same + [chat(1), chat(1)[:1] + [said("Other")]])  # Only large families.
        self.assertEqual((len(learn), len(held)), (4, 2))
        with self.assertRaises(ValueError):
            t.split(same)

    def test_slips_are_not_learned(self):
        messages = [user("a"), said("I made x.txt"), user(CHECK), said("", ("write_file", {})), result("Error: no path"),
                    said("", ("write_file", {"path": "x"}), ("math", {})), result("ok"), result("4"), said("(left out)"), user("b"), said(" "), user("c"), said("Done.")]
        self.assertEqual(t.worth_learning(messages), [5, 12])
        for text in (CHECK, MISSING, LOOK_ONLINE, CONNECTED, FIND_OUT):  # If loop.py words them otherwise, this has to follow.
            self.assertTrue(text.startswith(t.CHECKED), text)


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.setting = mock.Mock(tools=SPECS[:1], **{"system.return_value": "SYSTEM"})

    def test_one_for_each_reply_and_only_the_reply_counts(self):
        messages = [user("Look"), said("", ("list_files", {})), result("cat.jpg"), said("A cat.")]
        lessons, left_out = t.lessons([messages], self.setting, len, 10 ** 6)
        self.assertEqual(left_out, 0)
        self.assertEqual([reply for _, reply in lessons], ["<tool_call>\n<function=list_files>\n</function>\n</tool_call><|im_end|>", "A cat.<|im_end|>"])
        self.assertNotIn("cat.jpg", lessons[0][0])
        self.assertTrue(lessons[1][0].endswith("cat.jpg\n</tool_response><|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"))
        for lesson in lessons:
            ids, begin = t.tokens(lesson, lambda text: [ord(c) for c in text])
            self.assertEqual("".join(map(chr, ids[begin:])), lesson[1])  # What is learned.
            self.assertEqual("".join(map(chr, ids[:begin])), lesson[0])  # What is not.

    def test_long_ones_lose_their_oldest_steps_or_are_left_out(self):
        messages = [user("Go"), said("First " + "x" * 3000, ("list_files", {})), result("y" * 3000), said("Second", ("list_files", {})), result("end"), said("Done.")]
        fixed = len(t.render("SYSTEM", SPECS[:1], []))
        lessons, left_out = t.lessons([messages], self.setting, len, fixed + 1000)
        self.assertEqual(left_out, 2)  # The first reply is too long itself, and the second needs the long result.
        self.assertEqual([r for _, r in lessons], ["Done.<|im_end|>"])
        self.assertIn("Go<|im_end|>", lessons[0][0])
        self.assertNotIn("First", lessons[0][0])

    def test_the_same_lesson_counts_once(self):
        start = [user("Hello there"), said("Hi.")]
        lessons, _ = t.lessons([start + chat(1), start + chat(2)], self.setting, len, 10 ** 6)
        self.assertEqual(len(lessons), 3)


class CheckTests(unittest.TestCase):
    def test_card(self):
        def look(memory, model="qwen3.5:4b", free=None, asked="auto"):
            return t.look_at_card([dict(CARD, memory=memory, free=memory if free is None else free)], "", model, asked)
        self.assertEqual((look(24)[0], look(24)[1]), (16, []))
        bits, wrong, notes = look(12)
        self.assertEqual((bits, wrong), (4, []))
        self.assertIn("advise against", " ".join(notes))
        self.assertIn("--model qwen3.5:4b", look(12, "qwen3.5:9b")[1][0])
        self.assertEqual(look(4)[0], None)
        self.assertIn("too large", look(4)[1][0])
        self.assertIn("too large", look(12, asked="16")[1][0])
        self.assertIn("ollama stop", look(24, free=3)[1][0])

    def test_no_nvidia_card(self):
        self.assertIn("NVIDIA", t.look_at_card([], "", "qwen3.5:4b")[1][0])
        self.assertIn("Found: Radeon", t.look_at_card([dict(CARD, name="Radeon", brand="AMD")], "", "qwen3.5:4b")[1][0])

    def test_packages(self):
        self.assertEqual(set(t.missing_packages(4, lambda name: None)), set(t.PACKAGES))
        self.assertNotIn("bitsandbytes", t.missing_packages(16, lambda name: None))
        has = {"torch": "2.16.0+cu132", "transformers": "4.57.6", "peft": "0.22.0", "accelerate": "1.16.0"}
        self.assertEqual(list(t.missing_packages(16, has.get)), ["transformers"])
        text = t.how_to_install(t.PACKAGES)
        self.assertIn(f"--index-url {t.TORCH}", text)
        self.assertEqual(text.count("--index-url"), 1)  # The others are not there.

    def args(self, *more):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return t.options(["--model", "qwen3.5:4b", "--output", str(Path(folder.name) / "new"), *more])

    def look(self, args, installed=False):
        with mock.patch.object(t.Ollama, "installed", return_value=installed), mock.patch.object(t.shutil, "disk_usage", return_value=mock.Mock(free=9e11)):
            return t.look_over(args, ([CARD], ""), 32, lambda name: "99.0")

    def test_all_well(self):
        found = self.look(self.args())
        self.assertEqual((found["wrong"], found["bits"], found["source"]), ([], 16, "Qwen/Qwen3.5-4B"))

    def test_the_old_model_is_safe(self):
        for name in ("qwen3.5:4b", "qwen3.5", "qwen3.5:mine", "Bad Name", "a:b:c", "../x"):
            self.assertIn("no good as a name", " ".join(self.look(self.args("--name", name))["wrong"]), name)
        self.assertIn("already has a model", self.look(self.args(), installed=True)["wrong"][0])

    def test_other_families_are_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "config.json").write_text('{"model_type": "llama"}')
            self.assertIn("is llama", t.originals("qwen3.5:4b", temp)[2])
            (Path(temp) / "config.json").write_text('{"model_type": "qwen3_5"}')
            self.assertEqual(t.originals("anything", temp), (temp, 0, ""))
        self.assertIn("not that of llama3.2", t.originals("llama3.2", None)[2])

    def test_patience(self):
        patience = t.Patience(2.0)
        self.assertEqual([patience.see(x) for x in (1.5, 1.6, 1.4, 1.4)], [True, False, True, False])
        self.assertFalse(patience.over)
        self.assertFalse(patience.see(float("nan")))
        self.assertTrue(patience.over)
        self.assertEqual(patience.best, 1.4)
        never = t.Patience(1.0)
        never.see(1.2)
        self.assertFalse(never.improved)

    def test_next_steps(self):
        for windows in (True, False):
            text = t.next_steps(Path("out"), "spedicus-own-4b", "qwen3.5:4b", True, windows)
            for part in ("--no-mtp", "--mmproj", "ollama create spedicus-own-4b -f Modelfile", "--model qwen3.5:4b --repeat 3", "--model spedicus-own-4b --repeat 3"):
                self.assertIn(part, text)
        self.assertNotIn("--mmproj", t.next_steps(Path("out"), "n", "o", False))
        self.assertEqual(t.modelfile(True), "FROM ./model.gguf\nFROM ./mmproj.gguf\nRENDERER qwen3.5\nPARSER qwen3.5\n")
        self.assertNotIn("ADAPTER", t.modelfile(False))


class RunTests(unittest.TestCase):
    """The whole command, up to the place where training would begin."""

    def run_it(self, count, *more, answer=None):
        with tempfile.TemporaryDirectory() as temp:
            path, new = Path(temp) / "e.jsonl", Path(temp) / "new"
            path.write_text("".join(json.dumps({"messages": chat(n)}) + "\n" for n in range(count)), encoding="utf-8")
            out, code = io.StringIO(), None
            with contextlib.redirect_stdout(out), mock.patch.object(t.hardware, "cards", return_value=([CARD], "")), \
                    mock.patch.object(t.Ollama, "installed", side_effect=t.ModelError), mock.patch.object(t, "installed", lambda name: "99.0"), \
                    mock.patch.object(t.shutil, "disk_usage", return_value=mock.Mock(free=9e11)), mock.patch.object(t, "look_at_torch", return_value=""), \
                    mock.patch.object(t, "token_counter", return_value=(lambda text: len(text) // 3, False)), \
                    mock.patch.dict("sys.modules", torch=mock.Mock(), transformers=mock.Mock()), mock.patch.dict("os.environ"), mock.patch.object(t, "fetch", side_effect=AssertionError("fetched")), \
                    mock.patch.object(t.sys, "stdin", mock.Mock(isatty=lambda: answer is not None)), mock.patch("builtins.input", return_value=answer):
                try:
                    t.main(["--examples", str(path), "--output", str(new), "--model", "qwen3.5:4b", *more])
                except SystemExit as exc:
                    code = str(exc)
            self.assertFalse(new.exists())
            return out.getvalue(), code

    def test_check_changes_nothing(self):
        out, code = self.run_it(200, "--check")
        self.assertIsNone(code)
        self.assertIn("All is ready", out)
        self.assertIn("Learning from 180 of them (180 replies) and holding back 20 (20 replies)", out)

    def test_too_few(self):
        out, code = self.run_it(199)
        self.assertIn("199 examples are too few", out)
        self.assertIn("--anyway", code)
        self.assertIn("too few", self.run_it(5, "--check")[0])

    def test_only_a_person_starts_it(self):
        for answer in (None, "", "no"):
            self.assertEqual(self.run_it(200, answer=answer)[1], "Not started.")
        with self.assertRaisesRegex(AssertionError, "fetched"):  # The first thing after a yes.
            self.run_it(200, answer="yes")
        with self.assertRaisesRegex(AssertionError, "fetched"):
            self.run_it(5, "--anyway", answer="yes")

    def test_no_room_for_the_tools(self):
        self.assertIn("--longest has to be at least", self.run_it(200, "--longest", "2000")[1])


if __name__ == "__main__":
    unittest.main()
