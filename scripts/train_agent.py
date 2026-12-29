"""Train a copy of the model that Spedicus chats with on the answers you marked as good.

    python scripts/export_training.py           # first: collect the examples, then read through them
    python scripts/train_agent.py --check       # look at everything, train nothing, download nothing
    python scripts/train_agent.py               # the same, and then train after you type yes

Only you start this; Spedicus never does. The model you use now is not touched: the result is a new model
with a name of its own, and docs/LEARNING.md says how to find out whether it is any better. The examples stay on
this computer. Only the original model is fetched from the internet.
"""
import argparse
import gc
import json
import math
import os
import random
import re
import shutil
import sys
import tempfile
import time
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.export_training import ENOUGH
from spedicus.agent import hardware, personality
from spedicus.agent.graphics import BIG, HUGE, SMALL, TINY, Graphics
from spedicus.agent.llm import ModelError, Ollama
from spedicus.agent.loop import Agent, fit
from spedicus.agent.tools import Toolbox

# Ollama's own copy of a model is squeezed to about 4 bits a number and cannot be trained. The original is on
# Hugging Face. (its name there, GB to download). The sizes of the two large ones are reckoned at 2 GB per billion numbers.
ORIGINALS = {TINY: ("Qwen/Qwen3.5-2B", 4.6), SMALL: ("Qwen/Qwen3.5-4B", 9.3),
             BIG: ("Qwen/Qwen3.5-9B", 19), HUGE: ("Qwen/Qwen3.5-27B", 55)}
# GB on the graphics card for training (in 16 bits, squeezed to 4 bits). Careful guesses, not measured: the tool list
# alone is thousands of tokens, so these are above the figures that others give for short texts.
NEEDS = {TINY: (8, 6), SMALL: (14, 9), BIG: (26, 14), HUGE: (64, 30)}
# The versions that this script was tried with, or the oldest that those accept.
PACKAGES = {"torch": "2.6", "transformers": "5.27", "peft": "0.22", "accelerate": "1.12", "bitsandbytes": "0.51"}
TORCH = "https://download.pytorch.org/whl/cu132"  # The same as in hardware_check.py.
# The parts that get a small trainable addition (LoRA): those that read, think and write text. The part that sees pictures
# has other names and stays as it is.
PARTS = ["q_proj", "k_proj", "v_proj", "o_proj", "in_proj_qkv", "in_proj_z", "out_proj", "gate_proj", "up_proj", "down_proj"]
CHECKED = "[Automatic check, not from the user:"  # How loop.py begins when an answer was not true.

# ---------------------------------------------------------------------------------------------------------------------
# The text that the model really sees. Ollama makes it from the messages and the tool list, and a model that is trained
# on another text learns something it never meets again. This follows Ollama's model/renderers/qwen35.go with thinking off,
# which is how Spedicus asks unless something went wrong.

AFTER_TOOLS = """
</tools>

If you choose to call a function ONLY reply in the following format with NO suffix:

<tool_call>
<function=example_function_name>
<parameter=example_parameter_1>
value_1
</parameter>
<parameter=example_parameter_2>
This is the value for the second parameter
that can span
multiple lines
</parameter>
</function>
</tool_call>

<IMPORTANT>
Reminder:
- Function calls MUST follow the specified format: an inner <function=...></function> block must be nested within <tool_call></tool_call> XML tags
- Required parameters MUST be specified
- You may provide optional reasoning for your function call in natural language BEFORE the function call, but NOT after
- If there is no function call available, answer the question like normal with your current knowledge and do not tell the user about function calls
</IMPORTANT>"""
START, END = "<|im_start|>", "<|im_end|>"
ANSWER = f"{START}assistant\n<think>\n\n</think>\n\n"  # Where the model takes over.


def as_go(value, spaces=False):
    """JSON the way Go writes it, which is what Ollama is made of."""
    text = json.dumps(value, ensure_ascii=False, separators=(", ", ": ") if spaces else (",", ":"))
    for sign in "<>&\u2028\u2029":
        text = text.replace(sign, f"\\u{ord(sign):04x}")
    return text


def _sorted(value):
    """Go sorts the names in what it has no fixed form for."""
    if isinstance(value, dict):
        return {k: _sorted(value[k]) for k in sorted(value)}
    return [_sorted(v) for v in value] if isinstance(value, list) else value


def tool_line(spec):
    """One tool as Ollama writes it: names in its own order, and nothing that is empty."""
    does = spec["function"]
    takes = does["parameters"]
    properties = {name: {k: _sorted(p[k]) for k in ("type", "items", "description", "enum") if p.get(k)}
                  for name, p in takes["properties"].items()}
    return as_go({"type": spec["type"], "function": {
        "name": does["name"], "description": does["description"],
        "parameters": {"type": takes["type"], **({"required": takes["required"]} if takes.get("required") else {}),
                       "properties": properties}}}, spaces=True)


def written(message, own=False):
    """What the model wrote in one reply. own: as something to learn, where a list has its natural spelling. In what is only
    read again, Ollama writes < as \\u003c, and that should not become a habit."""
    text = (message.get("content") or "").strip()
    if "</think>" in text:  # Ollama leaves this out too.
        text = text.split("</think>", 1)[1].lstrip("\n")
    calls = []
    for call in message.get("tool_calls") or []:
        lines = [f"<tool_call>\n<function={call['function']['name']}>\n"]
        for name, value in (call["function"].get("arguments") or {}).items():
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False) if own else as_go(_sorted(value))
            elif not isinstance(value, str):
                value = json.dumps(value)
            lines.append(f"<parameter={name}>\n{value}\n</parameter>\n")
        calls.append("".join(lines) + "</function>\n</tool_call>")
    return text + ("\n\n" if text.strip() and calls else "") + "\n".join(calls)


def render(system, tools, messages):
    """Everything up to the place where the model takes over."""
    text = [f"{START}system\n# Tools\n\nYou have access to the following functions:\n\n<tools>",
            *(f"\n{tool_line(t)}" for t in tools), f"{AFTER_TOOLS}\n\n{system.strip()}{END}\n"]
    for n, message in enumerate(messages):
        if message["role"] == "assistant":
            text.append(f"{START}assistant\n{written(message)}{END}\n")
        elif message["role"] == "tool":  # Results that belong together are one message.
            first = n == 0 or messages[n - 1]["role"] != "tool"
            last = n == len(messages) - 1 or messages[n + 1]["role"] != "tool"
            text.append((f"{START}user" if first else "") + f"\n<tool_response>\n{(message.get('content') or '').strip()}\n</tool_response>"
                        + (f"{END}\n" if last else ""))
        else:
            text.append(f"{START}{message['role']}\n{(message.get('content') or '').strip()}{END}\n")
    return "".join(text) + ANSWER


class Setting:
    """The instructions and tools that Spedicus sends along, made by its own code so that they cannot drift apart. What it
    remembers about the user is left out: it changes, and it has no place in a model."""

    def __init__(self, online=True):
        with tempfile.TemporaryDirectory(prefix="train_", ignore_cleanup_errors=True) as temp:  # A toolbox makes folders.
            box = Toolbox(Path(temp) / "work", Path(temp) / "home", online=online)
            self.agent = Agent(Ollama(SMALL), box)
        box.folder = Path.home() / "Spedicus-Workspace"
        self.agent.manner, self.tools = personality.load(Path.home() / ".spedicus"), box.specs
        box.facts = lambda: []

    def system(self):
        self.agent.reset()  # Something else is on its mind in every chat.
        return self.agent._system()["content"]


# ---------------------------------------------------------------------------------------------------------------------
# The examples

def load(path):
    """(the conversations in the file, how many lines could not be used)."""
    found, broken = [], 0
    with open(path, encoding="utf-8") as lines:
        for line in filter(str.strip, lines):
            try:
                messages = json.loads(line)["messages"]
                for m in messages:
                    if m["role"] not in ("user", "assistant", "tool") or not isinstance(m.get("content") or "", str):
                        raise ValueError("unknown kind of message")
                    for call in m.get("tool_calls") or []:
                        if not isinstance(call["function"]["name"], str) or not isinstance(call["function"].get("arguments") or {}, dict):
                            raise ValueError("unknown kind of tool call")
                if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
                    raise ValueError("not a whole conversation")
                found.append(messages)
            except (ValueError, KeyError, IndexError, TypeError, AttributeError):
                broken += 1
    return found, broken


def longest_only(conversations):
    """Without those that another one contains whole. Pressing "Good answer" twice in one chat saves its beginning twice."""
    kept = []
    for messages in sorted(conversations, key=len, reverse=True):
        if not any(k[:len(messages)] == messages for k in kept):
            kept.append(messages)
    return kept


def families(conversations):
    """Groups of conversations that share a piece, such as two halves of one long chat. A family stays together, or the
    model would be tested on what it has just learned by heart."""
    groups = []  # [marks, conversations]
    for messages in conversations:
        marks = {("first", messages[0]["content"])} | {
            (m["role"], m["content"]) for m in messages if m["role"] != "tool" and len(m.get("content") or "") >= 40}
        same = [g for g in groups if g[0] & marks]
        groups = [g for g in groups if not g[0] & marks]
        groups.append([marks.union(*(g[0] for g in same)), [c for g in same for c in g[1]] + [messages]])
    return [g[1] for g in groups]


def split(conversations, share=0.1, seed=1):
    """(to learn from, held back to test with). Held back is about the given share, and at least one."""
    groups = families(conversations)
    if len(groups) < 2:
        raise ValueError("All examples come from one conversation, so none can be held back to test with.")
    random.Random(seed).shuffle(groups)
    goal, held, learn = max(1, round(len(conversations) * share)), [], []
    for group in groups:
        if len(held) + len(group) <= goal:
            held += group
        else:
            learn.append(group)
    if not held:  # Every family is larger than that.
        held = learn.pop(min(range(len(learn)), key=lambda n: len(learn[n])))
    return [c for g in learn for c in g], held


def worth_learning(messages):
    """The places of the replies to learn from. An approved conversation can still have slips in it that were put right
    later: a claim that Spedicus itself caught, and an action that failed. Those are read, but not learned."""
    places = []
    for n, message in enumerate(messages):
        if message["role"] != "assistant" or not n or not written(message).strip() or message.get("content") == "(left out)":
            continue
        after = messages[n + 1:]
        if after and after[0]["role"] == "user" and after[0]["content"].startswith(CHECKED):
            continue
        results = []
        for m in after:
            if m["role"] != "tool":
                break
            results.append(m.get("content") or "")
        if any(r.startswith(("Error:", "Not run:")) for r in results):
            continue
        places.append(n)
    return places


def lessons(conversations, setting, count, longest):
    """([(what the model reads, what it should write)], how many replies were too long). One for each reply, because at each
    step Ollama writes the earlier ones a little differently from the one that is being made."""
    made, too_long = {}, 0
    for messages in conversations:
        system = setting.system()
        fixed = len(json.dumps(system, ensure_ascii=False))
        for n in worth_learning(messages):
            reply = written(messages[n], own=True) + END
            budget = int(16384 * 0.7) * 3 - fixed  # As in loop.py. Then the oldest steps go, also as there.
            while budget > 200:
                before = render(system, setting.tools, fit(messages[:n], budget))
                if count(before) + count(reply) <= longest:
                    made[json.dumps([messages[:n], reply])] = before, reply
                    break
                budget = int(budget * 0.8)
            else:
                too_long += 1
    return list(made.values()), too_long


def tokens(lesson, encode):
    """(all tokens, where the reply begins). Nothing before that place counts as something to learn."""
    before, reply = (encode(text) for text in lesson)
    return before + reply, len(before)


# ---------------------------------------------------------------------------------------------------------------------
# Looking before anything is started

def installed(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def older(version, wanted):
    def numbers(text):
        return [int(n) for n in re.findall(r"\d+", text.split("+")[0])[:2]]
    return numbers(version) < numbers(wanted)


def missing_packages(bits, find=None):
    needed = {k: v for k, v in PACKAGES.items() if bits == 4 or k != "bitsandbytes"}
    return {k: v for k, v in needed.items() if not (has := (find or installed)(k)) or older(has, v)}


def how_to_install(missing):
    """The commands. They are shown and never run: this is several GB, and it is the user's computer."""
    pip, lines = f'"{sys.executable}" -m pip install', []
    if sys.prefix == sys.base_prefix:
        lines += ["They are large, so give them a place of their own first, and use that Python from then on:",
                  f'  "{sys.executable}" -m venv .venv-train']
        pip = r".\.venv-train\Scripts\python.exe -m pip install" if hardware.WINDOWS else ".venv-train/bin/python -m pip install"
    if "torch" in missing:  # Without this address Windows gets one that cannot use a graphics card.
        lines.append(f'  {pip} "torch>={PACKAGES["torch"]}" --index-url {TORCH}')
    rest = " ".join(f'"{k}>={v}"' for k, v in missing.items() if k != "torch")
    return "\n".join(lines + ([f"  {pip} {rest}"] if rest else []))


def choose_bits(card, model, asked="auto"):
    """(16 or 4, or None if neither fits; GB that this needs)."""
    full, squeezed = NEEDS[model]
    memory = card["memory"] or 0 if card else 0
    if asked != "auto":
        return int(asked), full if asked == "16" else squeezed
    return (16, full) if memory >= full else (4, squeezed) if memory >= squeezed else (None, squeezed)


def look_at_card(cards, trouble, model, asked="auto"):
    """(bits, what is wrong, what to know)."""
    card = next((c for c in cards if c["brand"] == "NVIDIA"), None)
    if not card:
        other = f" Found: {', '.join(c['name'] for c in cards)}." if cards else ""
        return None, [f"Training needs an NVIDIA graphics card.{other} {trouble}".strip() + " On the processor it would take days or weeks."], []
    bits, needs = choose_bits(card, model, asked)
    memory, free = card["memory"], card["free"]
    notes = [f"Graphics card: {card['name']}, {f'{memory:.0f} GB' if memory else 'memory unknown'}. "
             f"Training {model} is reckoned to take about {needs} GB. That is a guess, not measured."]
    wrong = []
    if not bits or memory and memory < needs:
        smaller = next((m for m in (BIG, SMALL, TINY) if NEEDS[m][1] < needs and (memory or 0) >= NEEDS[m][1]), None)
        wrong.append(f"{model} is too large to train on this card." + (
            f" {smaller} should fit: add --model {smaller}. It is a smaller model, so compare it with {smaller} and also with {model}." if smaller else ""))
    elif free is not None and free < needs:
        wrong.append(f"Only {free:.1f} GB of the card are free now. Close Spedicus, games and the browser, and run: ollama stop {model}")
    if bits == 4:
        notes.append("It does not fit in full, so it is squeezed to 4 bits while it learns. Makers of training tools advise against that for "
                     "Qwen3.5, because it differs more than usual from the full model. The result may be worse for it: the exam will tell.")
    return bits, wrong, notes


def originals(model, weights):
    """(where the original model is, GB, what is wrong)."""
    if weights and Path(weights).is_dir():
        try:
            kind = json.loads((Path(weights) / "config.json").read_text(encoding="utf-8")).get("model_type", "")
        except (OSError, ValueError, AttributeError):
            return weights, 0, f"{weights} has no readable config.json, so it is not a model from Hugging Face."
        if kind not in ("qwen3_5", "qwen3_5_text"):
            return weights, 0, f"This script only knows how to write text for Qwen3.5, and {weights} is {kind or 'something else'}."
        return weights, sum(f.stat().st_size for f in Path(weights).glob("*.safetensors")) / 1e9, ""
    if model not in ORIGINALS:
        return None, 0, (f"This script knows the originals of {', '.join(ORIGINALS)}, and not that of {model}. Other families want their "
                         "messages and tools written in another way, and training on the wrong one does harm.")
    return weights or ORIGINALS[model][0], ORIGINALS[model][1], ""


def look_over(args, cards=None, ram=None, find=None):
    """Check everything that can go wrong. Returns what training needs, with "wrong" (it should not start) and "notes"."""
    cards, trouble = cards or hardware.cards()
    ram = ram or hardware.ram()
    bits, wrong, notes = look_at_card(cards, trouble, args.model, args.bits) if args.model in NEEDS else (None, [], [])
    source, size, problem = originals(args.model, args.weights)
    wrong += [problem] if problem else []
    name, _, tag = args.name.partition(":")
    if args.name in (args.model, f"{args.model}:latest") or name == args.model.split(":")[0] or not re.fullmatch(r"[a-z0-9][\w.-]*", name) or tag and not re.fullmatch(r"[\w.-]+", tag):
        wrong.append(f"{args.name} is no good as a name. Choose one that is unlike that of the old model, in small letters, digits and hyphens.")
    else:
        try:
            if Ollama(args.name).installed():
                wrong.append(f"Ollama already has a model called {args.name}. Choose another with --name, so that it is not lost.")
        except ModelError:
            pass  # Not running now. The next steps say to look.
    # Python itself. The packages stopped supporting older ones.
    if sys.version_info < (3, 11):
        wrong.append("The packages for training need Python 3.11 or newer.")
    missing = missing_packages(bits, find)
    if missing:
        wrong.append(f"Not installed, or too old: {', '.join(missing)}. Nothing is installed for you. To do it:\n{how_to_install(missing)}")
    place = next(p for p in (args.output, *args.output.absolute().parents) if p.exists())
    free, needs = shutil.disk_usage(place).free / 1e9, size * 3.4  # The original, the new one, the same for Ollama, and squeezed.
    if free < needs:
        wrong.append(f"This needs about {needs:.0f} GB of disk space, and {place} has {free:.0f} GB free. Another disk: --output FOLDER. "
                     "The original goes to the folder that HF_HOME names, or else to your home folder.")
    if ram and ram < size + 2:
        notes.append(f"Putting the result together at the end takes about {size + 2:.0f} GB of memory and this computer has {ram:.0f}. "
                     "Windows will use the disk instead, which is very slow, or stop it. What was learned is saved before that.")
    return {"bits": bits, "source": source, "size": size, "wrong": wrong, "notes": notes, "missing": missing}


def look_at_torch(torch):
    """What is wrong with the installed PyTorch, or ""."""
    if not torch.cuda.is_available():
        return ("The installed PyTorch cannot use the graphics card. Put the right one in its place:\n"
                f'  "{sys.executable}" -m pip install --force-reinstall "torch>={PACKAGES["torch"]}" --index-url {TORCH}')
    if not torch.cuda.is_bf16_supported(including_emulation=False):
        return "This card is too old: it cannot count in the format (bfloat16) that this training uses. That takes an NVIDIA RTX 30 or newer."
    return ""


# ---------------------------------------------------------------------------------------------------------------------
# Training

class Patience:
    """When to stop. It watches the held back examples, which show whether the model learned a habit or only learned by heart."""

    def __init__(self, start, tries=2):
        self.best, self.left, self.tries, self.improved = start, tries, tries, False

    def see(self, loss):
        """True if this is the best so far."""
        if math.isfinite(loss) and loss < self.best:
            self.best, self.left, self.improved = loss, self.tries, True
            return True
        self.left -= 1
        return False

    @property
    def over(self):
        return self.left <= 0


def loss_of(model, ids, begin):
    """How badly the model foresees the reply, and only the reply. Only those places are worked out: for a whole text of ten
    thousand tokens the guesses alone would fill a graphics card."""
    import torch
    x = torch.tensor([ids], device=model.device)
    places = torch.arange(begin - 1, len(ids) - 1, device=model.device)  # Each place foresees the one after it.
    guesses = model(input_ids=x, attention_mask=torch.ones_like(x), use_cache=False, logits_to_keep=places).logits[0]
    return torch.nn.functional.cross_entropy(guesses.float(), x[0, begin:])


def average(model, samples):
    import torch
    model.eval()
    with torch.no_grad():
        total = sum(loss_of(model, *s).item() for s in samples) / len(samples)
    model.train()
    return total


def learn(model, samples, held, save, passes=3, rate=1e-4, together=4, checks=2, tell=print):
    """Teach the additions. Calls save() whenever the held back examples go better than ever. Returns the Patience."""
    import torch
    trainable = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=rate, weight_decay=0.01)
    steps = math.ceil(len(samples) / together) * passes
    every, warm = max(1, steps // (passes * checks)), max(1, steps // 20)
    patience, order, start = Patience(average(model, held)), random.Random(1), time.monotonic()
    tell(f"Before training, the error on the held back examples is {patience.best:.4f}. Lower is better.")
    step = 0
    for _ in range(passes):
        order.shuffle(samples)
        for first in range(0, len(samples), together):
            batch, step = samples[first:first + together], step + 1
            for group in optimizer.param_groups:  # Gently at first, and slower towards the end.
                group["lr"] = rate * min(step / warm, max(0.1, 1 - step / steps))
            for sample in batch:
                (loss_of(model, *sample) / len(batch)).backward()
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            if step % every and step != steps:
                continue
            loss = average(model, held)
            better = patience.see(loss)
            if better:
                save()
            left = (time.monotonic() - start) / step * (steps - step) / 60
            tell(f"Step {step} of {steps}: error {loss:.4f}{', the best so far, saved' if better else ', not better'}. At most {left:.0f} minutes left.")
            if patience.over:
                tell("Stopped early: it no longer gets better at the held back examples. Going on would mostly be learning by heart.")
                return patience
    return patience


def fetch(source):
    """The folder of the original model, downloaded if it is not there yet."""
    if Path(source).is_dir():
        return Path(source)
    from huggingface_hub import snapshot_download
    return Path(snapshot_download(source, allow_patterns=["*.json", "*.txt", "*.jinja", "*.safetensors", "LICENSE*"]))


def open_model(folder, bits, card):
    """The original model. With its eyes, if it has them, or the new one could not look at pictures."""
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForImageTextToText, BitsAndBytesConfig
    sees = getattr(AutoConfig.from_pretrained(folder), "vision_config", None)
    how = {"dtype": torch.bfloat16 if card or bits == 16 else torch.float32}
    if card:
        how["device_map"] = {"": 0}  # All of it on the card, or an error. Partly on the processor would take forever.
        if bits == 4:
            how["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                                                            bnb_4bit_compute_dtype=torch.bfloat16)
    return (AutoModelForImageTextToText if sees else AutoModelForCausalLM).from_pretrained(folder, **how)


def with_additions(model):
    """The model, with the small parts that learn. Everything else is frozen."""
    from peft import LoraConfig, get_peft_model
    for p in model.parameters():
        p.requires_grad = False
    # peft's prepare_model_for_kbit_training would also blow up everything unsqueezed to 32 bits. For the word list of
    # Qwen3.5 (248,000 entries) that costs GBs of the card.
    model.activation_checkpointing_enable({"use_reentrant": False})  # Half the memory or less, for more time.
    return get_peft_model(model, LoraConfig(r=16, lora_alpha=16, lora_dropout=0.05, bias="none", target_modules=PARTS, task_type="CAUSAL_LM"))


def merge(folder, output):
    """Work what was learned into a full copy of the original. Ollama no longer takes the additions by themselves."""
    from peft import PeftModel
    model = PeftModel.from_pretrained(open_model(folder, 16, False), output / "adapter").merge_and_unload(safe_merge=True)
    draft = output / "merged.unfinished"  # So that half a model never looks like a whole one.
    shutil.rmtree(draft, ignore_errors=True)
    model.save_pretrained(draft)
    for file in folder.iterdir():  # The word list, and how to prepare pictures, exactly as they were.
        if file.suffix in (".json", ".txt", ".jinja") and not file.name.endswith(".index.json") and not (draft / file.name).exists():
            shutil.copyfile(file, draft / file.name)
    draft.rename(output / "merged")
    return bool(getattr(model.config, "vision_config", None))


def modelfile(sees):
    """Ollama does not recognise by itself how to write messages and tools for this family, so it is told."""
    return ("FROM ./model.gguf\n" + ("FROM ./mmproj.gguf\n" if sees else "") + "RENDERER qwen3.5\nPARSER qwen3.5\n")


def next_steps(output, name, old, sees, windows=hardware.WINDOWS):
    python = r".\convert\Scripts\python.exe" if windows else "convert/bin/python"
    exam, start = Path(__file__).resolve().parent / "exam.py", Path(__file__).resolve().parents[1] / "Spedicus.py"
    python_now = f'& "{sys.executable}"' if windows else f'"{sys.executable}"'
    quantize = "winget install llama.cpp" if windows else "brew install llama.cpp   (or another way from llama.cpp's docs/install.md)"
    lines = [
        f"What to do next{', in PowerShell' if windows else ''}. The old model {old} stays as it is.", "",
        "1. Go to the folder and fetch llama.cpp, which turns the model into a file for Ollama. Its packages get a",
        "   place of their own, because they would replace the ones for training. This needs Git.",
        f'     cd "{output}"',
        "     git clone --depth 1 https://github.com/ggml-org/llama.cpp",
        f"     {'python' if windows else 'python3'} -m venv convert",
        f"     {python} -m pip install -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt",
        f"     {python} -m pip install -U transformers",
        "2. Convert it. --no-mtp leaves out a part for quicker answers that is not in the copy.",
        f"     {python} llama.cpp/convert_hf_to_gguf.py merged --outfile full.gguf --outtype bf16 --no-mtp",
        *([f"     {python} llama.cpp/convert_hf_to_gguf.py merged --outfile mmproj.gguf --outtype f16 --mmproj"] if sees else []),
        "3. Squeeze it to the size Ollama's models usually have. Open a new window after the first line.",
        f"     {quantize}",
        "     llama-quantize full.gguf model.gguf Q4_K_M",
        "4. Give it to Ollama under its new name. First look that the name is not in the list yet.",
        "     ollama list",
        f"     ollama create {name} -f Modelfile",
        "5. Compare. Same jobs, three times each, the old one first.",
        f'     {python_now} "{exam}" --model {old} --repeat 3',
        f'     {python_now} "{exam}" --model {name} --repeat 3',
        "",
        "Use the new one only if it passes at least as many. One or two jobs more can be chance.",
        f'     Try it:      {python_now} "{start}" --model {name}',
        "     Go back:     start Spedicus as always, without --model.",
        f"     Throw away:  ollama rm {name}",
        "Once Ollama has it, the folders merged and llama.cpp and the file full.gguf can be deleted.",
        "The new model can repeat things from your examples. Do not give it to others if they were private.",
    ]
    return "\n".join(lines) + "\n"


def finish(folder, output, name, old):
    print("Putting it together. This takes a few minutes and a lot of memory...", flush=True)
    sees = merge(folder, output)
    (output / "Modelfile").write_text(modelfile(sees), encoding="utf-8")
    steps = next_steps(output, name, old, sees)
    (output / "NEXT-STEPS.txt").write_text(steps, encoding="utf-8")
    print(f"\n{steps}\nThis is also in {output / 'NEXT-STEPS.txt'}")


def options(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--examples", type=Path, default=Path("training-examples.jsonl"), help="what export_training.py wrote")
    parser.add_argument("--model", help="the Ollama model to start from (default: the one Spedicus uses on this computer)")
    parser.add_argument("--name", help="what to call the new one in Ollama")
    parser.add_argument("--output", type=Path, help="a new folder for the result (default: in Spedicus-Training in your home folder)")
    parser.add_argument("--weights", help="the original model, if you already have it in a folder")
    parser.add_argument("--bits", choices=("auto", "16", "4"), default="auto", help="4 needs less of the card, and may learn worse")
    parser.add_argument("--longest", type=int, default=12288, help="tokens in one example, with the instructions and tools; less needs less of the card")
    parser.add_argument("--passes", type=int, default=3, help="how often to go through the examples at most")
    parser.add_argument("--offline", action="store_true", help="if you use Spedicus with --offline: train without the internet tools")
    parser.add_argument("--check", action="store_true", help="look at everything, but train and download nothing")
    parser.add_argument("--anyway", action="store_true", help="go on although there are too few examples or the card does not suit")
    parser.add_argument("--merge", action="store_true", help="training is done, but putting it together failed: only do that")
    args = parser.parse_args(argv)
    if args.passes < 1 or args.longest < 1:
        parser.error("--passes and --longest have to be at least 1")
    args.model = args.model or Graphics(Ollama(SMALL), Path.home() / ".spedicus").wanted()[0]
    args.name = args.name or f"spedicus-own-{re.sub(r'[^a-z0-9.]+', '-', args.model.lower().split(':')[-1])}"
    args.output = (args.output or Path.home() / "Spedicus-Training" / re.sub(r"[^\w.-]", "-", args.name)).expanduser().absolute()
    return args


def token_counter(source):
    """(how to count tokens, whether that is exact). Exact if the model's word list is on this computer already."""
    try:
        from transformers import AutoTokenizer
        encode = AutoTokenizer.from_pretrained(source, local_files_only=True)
        return lambda text: len(encode(text, add_special_tokens=False)["input_ids"]), True
    except Exception:  # Not installed, or not downloaded. Many kinds of errors, and a guess will do for a check.
        return lambda text: len(text) // 3 + 1, False  # As loop.py reckons.


def main(argv=None):
    args = options(argv)
    if args.check:  # Or the packages ask Hugging Face for news, even about files that are here.
        os.environ["HF_HUB_OFFLINE"] = "1"
    if args.merge:
        source, _, problem = originals(args.model, args.weights)
        if problem or not (args.output / "adapter").is_dir() or (args.output / "merged").exists():
            sys.exit(problem or f"{args.output} has no finished training that still has to be put together.")
        return finish(fetch(source), args.output, args.name, args.model)
    if not args.examples.is_file():
        sys.exit(f"There is no {args.examples}. Run: python scripts/export_training.py\nThen read through what it wrote, and delete lines you do not want learned.")
    print(f"Model to start from: {args.model}. The new one will be called {args.name}. The old one is not changed.")
    everything, broken = load(args.examples)
    conversations = longest_only(everything)
    print(f"Examples: {len(conversations)} different conversations"
          + (f", {len(everything) - len(conversations)} more were repeats" if len(everything) > len(conversations) else "")
          + (f", {broken} lines could not be read" if broken else "") + ".")
    found = look_over(args)
    few = len(conversations) < ENOUGH
    if few:
        found["wrong"].append(f"{len(conversations)} examples are too few. Aim for at least {ENOUGH}: training on a handful usually makes a model worse.")
    if args.output.exists() and any(args.output.iterdir()):
        sys.exit(f"{args.output} is not empty. Choose a new folder with --output, so that nothing is lost.")
    train, held = [], []
    try:
        train, held = split(conversations)
        setting = Setting(online=not args.offline)
        count, exact = token_counter(found["source"])
        fixed = count(render(setting.system(), setting.tools, []))
        if fixed + 500 > args.longest:
            sys.exit(f"The instructions and tools alone are {fixed} tokens. --longest has to be at least {fixed + 500}.")
        (learning, long1), (testing, long2) = (lessons(c, setting, count, args.longest) for c in (train, held))
        about = "" if exact else "about "
        print(f"Learning from {len(train)} of them ({len(learning)} replies) and holding back {len(held)} ({len(testing)} replies) to test with.\n"
              f"The instructions and {len(setting.tools)} tools are {about}{fixed} tokens in each example, as Spedicus sends them. Only the model's own replies count as "
              "something to learn." + (f"\nLeft out: {long1 + long2} replies that are longer than {args.longest} tokens in all." if long1 + long2 else ""))
        if not learning or not testing:
            raise ValueError("No usable replies are left to learn from, or none to test with.")
    except ValueError as exc:
        sys.exit(f"{exc} Collect more examples first.")
    if "torch" not in found["missing"] and found["bits"]:
        import torch
        if problem := look_at_torch(torch):
            found["wrong"].append(problem)
    if found["notes"]:
        print("\n".join(found["notes"]))
    if found["wrong"]:
        print("\nWhat is in the way:\n" + "\n".join(f"- {w}" for w in found["wrong"]))
    if args.check:
        print("\nThis was only a check. Nothing was trained, downloaded or changed." + ("" if found["wrong"] else " All is ready: run it again without --check."))
        return
    if not found["source"] or found["missing"]:
        sys.exit("\nNot started.")  # Nothing can be done about those with --anyway.
    if found["wrong"] and not args.anyway:
        sys.exit("\nNot started. If you know better, add --anyway.")
    if not Path(found["source"]).is_dir():
        print(f"\nIt first downloads the original model {found['source']}, about {found['size']:.0f} GB, unless it is here already.")
    print("Training takes hours. The computer is slow meanwhile, and the card gets warm. Ctrl+C stops it and keeps the best so far.")
    # Asked at the keyboard, so that no program starts this, Spedicus included.
    try:
        agreed = sys.stdin.isatty() and input("Type yes to start: ").strip().lower() == "yes"
    except EOFError:
        agreed = False
    if not agreed:
        sys.exit("Not started.")

    import torch
    from transformers import AutoTokenizer
    folder = fetch(found["source"])
    encode = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    count = lambda text: len(encode(text, add_special_tokens=False)["input_ids"])
    if not exact:  # Now it can be done properly.
        learning, testing = (lessons(c, setting, count, args.longest)[0] for c in (train, held))
        if not learning or not testing:
            sys.exit("Counted exactly, no replies are short enough. Try a larger --longest.")
    learning, testing = ([tokens(l, lambda text: encode(text, add_special_tokens=False)["input_ids"]) for l in s] for s in (learning, testing))
    args.output.mkdir(parents=True, exist_ok=True)
    card, improved = torch.cuda.is_available(), False

    def save():
        nonlocal improved
        model.save_pretrained(args.output / "adapter")
        improved = True
    try:
        torch.manual_seed(1)
        model = with_additions(open_model(folder, found["bits"], card))
        learn(model, learning, testing, save, args.passes, tell=lambda text: print(text, flush=True))
    except KeyboardInterrupt:
        print("\nStopped by you.")
    except torch.cuda.OutOfMemoryError:
        sys.exit("The graphics card is full. Close other programs, or try a smaller --longest, --bits 4 or a smaller --model."
                 + (" What was learned until then is saved: add --merge to use it." if improved else ""))
    if not improved:
        sys.exit("Training did not make it any better on the held back examples, so there is no new model. More and more varied examples may help.")
    model = None
    gc.collect()
    if card:
        torch.cuda.empty_cache()
    try:
        finish(folder, args.output, args.name, args.model)
    except (MemoryError, OSError, RuntimeError) as exc:
        sys.exit(f"Putting it together failed: {exc}\nWhat was learned is safe in {args.output / 'adapter'}. Close other programs, and run the same command with --merge.")


if __name__ == "__main__":
    main()
