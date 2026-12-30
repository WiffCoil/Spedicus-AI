"""How Spedicus writes a story that hangs together.

A small model that is simply told to write a story strings sentences together: each one fits the last, and nothing fits the
beginning. So he works the way writers do. First he tells what happens, in a few sentences that lead from one to the next up to
the end, as one tells it to a friend. Then he makes scenes of that, and then he reads it like a stranger would. What a program can check is checked by the program.
"""
import json
import re

from . import cartoon, shorts, web

NOTHING = "NOTHING USEFUL"  # What the reader of a web page says; see tools.py.

form, rows = cartoon.form, cartoon.rows
ROLE = "You are a storyteller. You write plain, clear stories in which everything has a reason. You do each task by filling in a form."
# What he knows about the craft. Each is one thing to do, with the reason, because a small model does little with "be coherent".
CRAFT = [
    "One person wants one thing, badly, and the reader knows why. Say it early and in plain words.",
    "Join what happens with BECAUSE OF THAT or BUT, never with AND THEN. If a part could be left out and nothing would change, leave it out.",
    "Every try makes things worse or different, because of exactly what was done.",
    "What saves the day was there from the start. Nothing helpful falls from the sky at the end.",
    "The ending answers the question of the beginning: do they get it, and what did it cost or change?",
    "Few people, few places. Nobody new comes in after the middle.",
    "Show it: what they do, what they say, what is in their hands. Not what they feel about life in general.",
]
# A story as you would tell it to a friend. He makes one like it first: told in one breath, one thing leads to the next. A plan with a
# field for every step did not work, because each field was a new idea of its own.
EXAMPLE = ("a baker in the snow", "Mara was a baker in a mountain village, and she had promised to bake the bread for her sister's wedding at noon. Every night she fed her grandmother's old "
           "jar of sour dough, though nobody had baked with it for years. But in the morning the snow was up to the windows, and the yeast had not been delivered. So she ran to the shop, "
           "but it was closed because of the snow. And while she was gone, her oven went out. So she burned her two kitchen chairs to get it hot again, but without yeast the dough stayed as "
           "flat as a plate. Then she saw that the jar on the shelf had pushed its own lid off: it was alive, and it could lift bread. So she kneaded it into the dough, pulled the loaves "
           "over on her sled, and the guests ate them warm.")
# How a step of it becomes a piece of the story. Without this he copied it word for word, and nobody ever said anything.
SCENE = """In the story of the baker, "So she ran to the shop, but it was closed because of the snow. And while she was gone, her oven went out." became this:
Mara tied two scarves around her head and pushed the door open with her shoulder. It took her ten minutes to get across the square.
The shop was dark. She knocked anyway, until a window opened above her.
"No delivery today," old Tom called down. "The road is gone."
"I only need one packet."
"I'd give you ten if I had them."
When she came home, the kitchen was quiet, and that was wrong. The oven always hummed. She put her hand on the door. It was cold, because nobody had been there to feed it."""
# The same story as it has to be when it is filmed: everything can be seen or is said by somebody, and one hears who. A program can take this apart.
FILMED = """Mara the baker fed her grandmother's old jar of dough, as she did every night.
"Nobody bakes with that," said her sister Nell. "Throw it away."
"Tomorrow I bake for your wedding," said Mara. "The jar stays."
In the morning the snow stood up to the windows, and no yeast had come.
Mara ran to the shop and knocked.
"The road is gone," said Tom from his window. "No yeast today."
When she came home, the oven was cold, because nobody had fed the fire.
So she chopped up her two chairs and burned them.
But without yeast, the dough stayed as flat as a plate.
Then a lid fell off the shelf. The old jar had pushed it off by itself.
"You are alive," said Mara, and she stirred it into the dough.
At noon she pulled a sled full of warm bread through the snow.
Nell took a bite. "Never throw that jar away," she said."""
# How two people of one story come to talk differently: each wants something from the other, and has a way of their own to get it. Without this
# everybody spoke in whole, friendly sentences, and one could not tell who said what.
VOICES = """- Mara. Wants from the others: one packet of yeast, now. Talks: asks for less and less until one cannot say no. Says: "I only need one packet."
- Tom. Wants from the others: to go back to bed. Talks: makes a dry joke out of every bad news. Says: "I'd give you ten if I had them.\""""
AT_ONCE = 1000  # Words that fit into one answer.
TRIES, MOST_RULES = 3, 8
# What he goes through when he practises: what it is about, what to look up, and something to try it on.
LESSONS = [
    ("cause and effect", "writing advice therefore but instead of and then story", "a girl who has to bring a cake across a city during a parade"),
    ("a goal that matters", "how to give a character a clear goal in a short story", "a retired bus driver who wants to drive his old route one last time"),
    ("setup and payoff", "setup and payoff in short stories how to plant", "two brothers who are locked in their grandfather's workshop"),
    ("obstacles that grow", "raising the stakes in a short story how to", "a boy who hides a goat in an apartment house"),
    ("an ending that answers the beginning", "how to write a satisfying ending short story", "a mail carrier with a letter that is forty years late"),
    ("beginnings", "how to begin a short story first paragraph in the middle of the action", "a swimmer who loses her ring on the day of the race"),
    ("dialogue", "how to write dialogue that moves the story forward", "a daughter who has to tell her father that she sold his boat"),
    ("showing instead of telling", "show do not tell examples concrete details", "a night guard in a museum who hears music"),
    ("one place, few people", "short story few characters one setting advice", "three strangers in an elevator that has stopped"),
    ("clear order in time", "how to make time clear in a story transitions", "a farmer who has one night to save the harvest"),
    ("characters who decide", "how to write active characters who make choices", "a shy cook who has to replace the chef for one evening"),
    ("cutting what is not needed", "how to cut unnecessary scenes from a story", "a man who builds a ladder to look over his neighbor's wall"),
]


# Names that a small model gives to everybody. Which of them are for a woman and which for a man, and names that can stand in for them.
STOCK = [(set("Elara Eliana Elena Lyra Lila Lily Luna Aria Emily Sarah Mia Seraphina Isabella Evelyn Amelia Maya Clara".split()), "Wilma Ines Greta Nadia Ruth Tilda Rosa Maud Pia Jolanda".split()),
         (set("Elias Elian Kael Kai Finn Leo Liam Ethan Timmy Tommy Theo Jasper Silas Orion Lucas".split()), "Otto Hugo Anton Samir Walter Henk Ivan Cyril Matteo Knut".split())]
# Help that falls from the sky. It is only wrong near the end: bad luck and chance may well begin a story.
LUCK = re.compile(r"\b(luckily|fortunately|by (?:(?:pure|sheer|happy|lucky|a stroke of) )*(?:luck|chance|coincidence|miracle)|as luck would have it|miraculously|magically|(?:only|all|just|been) a dream)\b", re.I)
COMES = re.compile(r"\ban? ((?:[a-z'-]+ ){1,3}?)(?:who |that |had |just |suddenly |happened to )*(?:appear|arrive|c[ao]me |turn(?:ed|s) up|show(?:ed|s) up|pass(?:ed|es) by|walked in|drove up)")
HELPS = re.compile(r"\b(sav|rescu|help|repair|fix|free|solv)(e|es|ed|d|ing)?\b|\b(lent|pulled|carried|drove) (him|her|them)\b")
WISH = re.compile(r"\b(want|wish|need|hop|promis|decid|dream|plann?|swor|swear)(e|s|es|ed|ing)?\b|\blonged\b|\bha[sd] to\b|\bmust\b", re.I)
TURN = re.compile(r"\b(but|yet|however|until|only to|except|instead)\b", re.I)
# Sentences that could stand in any story: feelings that are told, and pictures that everybody has seen a thousand times.
FEELING = "joy|fear|sadness|happiness|relief|dread|determination|hope|excitement|anxiety|nostalgia|peace|calm|pride|guilt|unease|wonder|warmth|accomplishment|belonging|loss|longing|urgency|anger|panic|sorrow|grief|love"
WORN = re.compile(rf"""\b(?:(?:a|the) (?:\w+ )?(?:sense|feeling|wave|surge|rush|mix|mixture|pang|flicker|glimmer|twinge) of (?:\w+ )?(?:{FEELING})|(?:filled|overcome|overwhelmed|swelled|swelling|bursting) with (?:\w+ )?(?:{FEELING})
|heart (?:was )?(?:pound|rac|hammer|swell|swelled|sank|skipped|thudd|ache)(?:ing|ed|d)?\b|(?:shivers?|chills?) (?:ran |run |went |running )?(?:down|up) (?:his|her|their|my) spine|little did (?:he|she|they|I) know
|(?:let out|released|took) a (?:deep )?breath (?:he|she|they|I) (?:had not|hadn['\u2019]t|did not|didn['\u2019]t)|a testament to|could(?: not|n['\u2019]t) help but|(?:tears|tear) (?:streamed|rolled|welled|streaming|welling|rolling)|time seemed to st\w+|deafening silence|silence was deafening
|(?:he|she|they|I) (?:felt|was|were) (?:very |so |really |suddenly )?(?:sad|happy|afraid|scared|nervous|angry|excited|proud|relieved|anxious|worried|lonely|overjoyed)(?=[.,;!])
|eyes (?:sparkl|twinkl|glisten)\w+|barely (?:above )?a whisper|butterflies)""".replace("\n", ""), re.I)
OPENING = re.compile(r"(?:once upon a time|(?:long ago|one day),? (?:in|there)|it was an? (?:\w+,? (?:and )?){1,3}(?:night|day|morning|evening|afternoon)(?: in \w+(?: \w+)?)?[.]|(?:nestled )?in (?:the heart of|an? (?:\w+,? ){0,2}(?:town|village|city|kingdom|land)\b)"
                     r"|there (?:once )?(?:was|lived) an?\b|the sun (?:was (?:just |slowly )?(?:setting|rising|shining)|cast|dipped|had (?:just )?(?:set|risen)|hung low|shone))", re.I)
# The lesson after the end: "She learned that true friendship is worth more than gold." What goes on with "so she" still tells what happens.
LESSON = re.compile(r"(?!.*, (?:so|and|but) (?:he|she|they|I)\b)(?:(?:.*\b(?:learn|realiz|realis|understood|understand|knew|know|discover|remind|taught)\w*\b.*|.*\b(?:testament to|power of|reminder)\b.*)\b(?:sometimes,? (?:the|even the|it is the) (?:small|simpl|best|great|little|hard|most)\w*|kindness|friendship|courage|perseverance|togetherness|hope|(?:that|of) (?:true )?love|what (?:truly|really) matter\w*"
                    r"|(?:real|true|greatest|most (?:important|valuable|precious)) (?:treasures?|gifts?|magic|meaning|value|strength|wealth|happiness|friends?|things?(?: in life)?)|anything (?:is|was) possible)\b|.*\bnot about [^,]+, but about\b|(?:and |because |for )?sometimes,? (?!(?:he|she|they|I)\b)[^\"\u201c]*\b(?:is|are|can|takes?|needs?|has|have|you|we)\b)", re.I)
VAGUE = set("idea plan courage bravery love hope help hand hands voice luck truth time nothing friend friends friendship kindness patience determination strength trust memory mind heart eyes teamwork cleverness honesty it him her them "
            "himself herself themselves told something someone everyone".split())


class StoryError(Exception):
    """Something the user should know about."""


def names(text):
    """The names in a text: words with a capital that do not begin a sentence, and no days, months or feasts."""
    return {n for n in re.findall(r"(?<=[a-z,;] )[A-Z][a-z]{2,}", text) if not re.fullmatch(
        r"\w+day|January|February|March|April|May|June|July|August|September|October|November|December|Christmas|Easter|Halloween|English|Mrs|Miss|God", n)}


def capitals(text):
    return set(re.findall(r"\b[A-Z][a-z]{2,}", text))


def body(text):
    """A saved story without the title in its first line."""
    first, _, rest = text.strip().partition("\n")
    return rest.strip() if rest.strip() and len(first) < 90 and not re.search(r"[.!?\"\u201d]$", first.strip()) else text.strip()


def learned(home):
    """The rules that practice has shown to help; see practise()."""
    return craft(home)["rules"][-MOST_RULES:]


def craft(home):
    try:
        known = json.loads((home / "craft.json").read_text(encoding="utf-8"))
        if isinstance(known["rules"], list) and isinstance(known["done"], list):
            return known
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"rules": [], "done": []}


def whole(text):
    """Without a last sentence that was cut off in the middle, unless there is no other."""
    text = " ".join(text.split())
    return (re.match(r".*[.!?][\"'\u201d]?(?= |$)", text) or [text])[0]


def clean(text, told=""):
    """What he wrote, without headings, what was said already, sentences that were cut off, and the notes that a small model writes to itself."""
    known, kept, short = {shorts.bare(s) for s in shorts.split_script(told)}, [], {}
    for paragraph in re.split(r"\n+", text):
        sentences = []
        if re.match(r"\W*(part|scene|chapter|title|the end)\b[^.!?]*$|\s*#|\W*$|\*\*[^.!?]*\*\*$", paragraph.strip(), re.I):
            continue
        for sentence in shorts.split_script(whole(paragraph.split("{")[0].replace("**", ""))):
            same = shorts.bare(sentence)
            if len(same.split()) < 5 and not re.search(r'["\u201c\u201d]', sentence):  # "He sat down." may happen twice, not six times.
                short[same] = short.get(same, 0) + 1
            if same and short.get(same, 0) < 3 and (len(same.split()) < 5 or same not in known):
                sentences.append(sentence)
            known.add(same)
        if sentences:
            kept.append(" ".join(sentences))
    return "\n\n".join(kept)


def circling(text):
    """Whether he goes round in circles, or strings together "He did this. He did that.", which is how that begins."""
    said = [shorts.bare(s) for s in shorts.split_script(re.sub(r'["\u201c][^"\u201d]*["\u201d]', "", text))]
    said = [s for s in said if len(s.split()) > 1]
    stubs = sum(len(s.split()) < 7 and s.split()[0] in ("he", "she", "they", "it") for s in said)
    return len(said) > 9 and (len(set(said)) < .9 * len(said) or stubs > .4 * len(said))


def telling(word):
    return {shorts.stem(w) for w in shorts.bare(word).split() if w not in cartoon.COMMON and len(w) > 2}


LITTLE = telling("because while when until who she her hers his him himself herself they their who which that only even still then than about after before could would should had was were")


def soundness(told):
    """How well a telling hangs together, from 0 to 1: how much of each sentence was heard of before, and how much of the end was
    there at the beginning. Counted, because he cannot judge it: he liked a muddle better than the baker's story above."""
    said = [telling(s) - LITTLE for s in shorts.split_script(told)]
    if len(said) < 4:
        return 0
    links, known = [], set(said[0])
    for words in said[1:]:
        links.append(len(words & known) / max(1, len(words)))
        known |= words
    start, end = set().union(*said[:max(2, len(said) // 3)]), set().union(*said[-2:])
    return (sum(links) / len(links) + len(start & end) / max(1, len(end))) / 2


def rescued(told, before=""):
    """The place near the end at which luck or a stranger settles it, or ""."""
    said = shorts.split_script(told)
    first = len(said) * 3 // 5
    for n, sentence in enumerate(said[first:], first):
        if LUCK.search(sentence):
            return sentence
        for who in COMES.findall(sentence):  # Somebody new, and what they do is what saves the day. A letter that comes afterwards is no rescue.
            if who.split()[-1] not in f"{before} {' '.join(said[:n])}".lower() and HELPS.search(" ".join(said[n:n + 2])):
                return sentence
    return ""


def drive(told):
    """How much of a story there is in a telling, from 0 to 1: somebody wants something from the start, it turns against them more than once,
    and in the end they do something themselves. Only for choosing between tellings: as a complaint it would be wrong too often."""
    said = shorts.split_script(told)
    if len(said) < 4:
        return 0
    hero = "|".join(["he", "she", "they", "I", "we", *sorted(capitals(said[0]) & capitals(" ".join(said[1:])))])
    return (any(WISH.search(s) for s in said[:max(2, len(said) // 3)]) + min(3, sum(bool(TURN.search(s)) for s in said[1:])) / 3
            + any(re.search(rf"\b(?:so|then|and|but) (?:{hero}) (?!was|were|had|got|felt|knew)\w+", s, re.I) for s in said[-3:])) / 3


def rename(text, known=""):
    """Another name for everybody who got the one that a small model gives to everybody, unless it was asked for. The same everywhere in the text."""
    for stock, fresh in STOCK:
        for old in sorted(stock & capitals(text) - capitals(known)):
            free = [n for n in fresh if n not in capitals(f"{text} {known}")]
            if free:
                text = re.sub(rf"\b{old}\b(?! (?:pads?|of the)\b)", free[sum(map(ord, text)) % len(free)], text)
    return text


def unpreached(story, idea=""):
    """Without the lesson after the end. The story has shown it already. Somebody who asks for a fable gets it."""
    if re.search(r"\b(moral|lessons?|fables?|parables?|teach\w*|learns?)\b", idea, re.I):
        return story
    paragraphs, cut = [shorts.split_script(p) for p in re.split(r"\n\s*\n", story.strip())], False
    for _ in range(2):  # Seldom more than two sentences of it.
        if sum(map(len, paragraphs)) > 5 and not re.search(r'["\u201c\u201d]', paragraphs[-1][-1]) and LESSON.match(paragraphs[-1][-1]):
            paragraphs[-1].pop()
            paragraphs, cut = [p for p in paragraphs if p], True
    return "\n\n".join(map(" ".join, paragraphs)) if cut else story


def worn(text):
    """The phrases in it that could stand in any story. What people say does not count: people do talk like that."""
    return [" ".join(m[0].split()) for m in WORN.finditer(re.sub(r'["\u201c][^"\u201d]*["\u201d]', '""', text))]


def unplanted(thing, story):
    """The word for what helps in the end, if it is heard of for the first time in the last quarter, or "". The words are compared generously ("knives" is there if
    there was a knife), because a wrong complaint costs more than one that is missed."""
    words = shorts.bare(re.split(r"\b(?:of|on|in|from|with|that|which|for|to)\b", thing.strip(), maxsplit=1)[0]).split()
    if not words or len(words) > 3 or words[-1] in VAGUE or len(words[-1]) < 3:
        return ""
    said = shorts.split_script(story)
    cut, word = max(1, len(said) * 3 // 4), re.sub(r"ves$", "", words[-1])[:4]
    early, late = (shorts.bare(" ".join(part)) for part in (said[:cut], said[cut:]))
    return words[-1] if word in late and word not in early else ""


class Teller:
    def __init__(self, box, ask):
        self.box, self.ask, self.notes, self.tip, self.past = box, ask, [], "", ""
        self.where = {}  # For a fault whose place a program knows: the first and last paragraph it can be, and how one sees that it is put right.
        # The past is the story so far, if this is a next chapter.

    def _go_on(self):
        if self.box.stopping.is_set():
            raise RuntimeError("Stopped by the user.")

    def reads(self, *question, **more):
        """What he fills in while he looks at a story that is there already, or None. An answer that cannot be used must not cost the user the story."""
        try:
            return self.ask(*question, **more)
        except RuntimeError:
            self._go_on()  # It was not the user who stopped him.
            return None

    def role(self, tip=""):
        """Who he is while he writes: the craft, what practice has taught him, and what the user said about stories."""
        wishes = [f for f in self.box.facts() if re.search(r"\b(stor(y|ies)|tales?|chapters?|writ(e|es|ing)|characters?|endings?)\b", f, re.I)][:8]
        return (f"{ROLE}\n\nWhat you know about stories:\n" + "\n".join(f"- {rule}" for rule in [*CRAFT, *learned(self.box.home), *([tip] if tip else [])])
                + ("\nWhat the user told you to keep to:\n" + "\n".join(f"- {f}" for f in wishes) if wishes else ""))

    def outline(self, idea, words, before=""):
        """What happens, told in one breath: three times, and the one that hangs together best is taken. The story cannot be better than this.
        The idea comes last in the question. At the beginning of it, he had forgotten it by the end."""
        fault, good, told = "", [], ""
        for _ in range(TRIES + 2):
            self._go_on()
            told = self.tell_once(idea, words, before, fault)
            if wrong := self.astray(told, idea, before):
                fault = f"\nYour last one was not good: {wrong}"
                continue
            fault = ""
            good.append(told)
            if len(good) == TRIES:
                break
        return rename(max(good, key=lambda t: soundness(t) + .3 * drive(t), default=told), f"{idea} {before} {self.past} {' '.join(self.box.facts())}")

    def tell_once(self, idea, words=500, before="", fault=""):
        return clean(self.ask(self.role(self.tip), f"Before you write a story, you tell a friend what happens in it, in {max(7, min(14, words // 70))} or so sentences, in the past tense. "
                              "Who is it about, what do they want, and why? What goes wrong, what do they do about it, and what does that lead to? One thing happens because of the other, "
                              "it gets worse, and then they see what they can do with something small that was there from the beginning, and they do it themselves, though it costs them something. Few people, few things. Nothing magical, unless it is asked for.\n\n"
                              f"You told the story of {EXAMPLE[0]} like this:\n{EXAMPLE[1]}\n\n{before}Now tell another one, with other people and other things. This is what it has to be about: "
                              f"{idea}{fault}", None, steady=False)).replace("\n\n", " ")

    def astray(self, told, idea, before=""):
        """What a program can see is wrong with it, or ""."""
        if "Mara" in told and "Mara" not in idea + before or shorts.bare(EXAMPLE[1])[:60] in shorts.bare(told):
            return "It copies the example."
        if len(told.split()) < 60:
            return "It is too short. Tell all of it, to the end."
        asked = telling(idea) - telling("who that which find about story someone somebody mood tone sad happy funny short long kid child children word words chapter next ending end")
        missing = [w for w in dict.fromkeys(shorts.bare(idea).split()) if telling(w) & asked - telling(told)]
        if len(asked & telling(told)) < max(min(3, len(asked) * .6), len(asked) * .4):  # Of a long wish, not every word has to turn up.
            return f"It is not about this: {idea}. Nothing is said about: {', '.join(missing)}."
        said = shorts.split_script(told)
        if late := names(" ".join(said[-2:])) - capitals(before + " ".join(said[:-2])):
            return f"{', '.join(sorted(late))} comes out of nowhere at the end."
        if not re.search(r"\b(luck\w*|chance|miracles?|magic\w*|dreams?|rescue\w*|saved)\b", idea, re.I) and (help_ := rescued(told, f"{idea} {before}")):
            return f'"{help_}" That is help from outside. The main person has to do it, with something that was there from the beginning.'
        return ""

    def film(self, idea, words, wishes=""):
        """A short story to be filmed at once: told to a friend first like every other, and then written so that all of it can be seen or heard. Two questions if
        both answers are good; the long way of make() would take longer than the filming."""
        fault, told = "", ""
        for _ in range(TRIES):
            self._go_on()
            try:
                last = self.tell_once(idea, 490, "", fault)
            except RuntimeError:  # No usable answer. The next one may be better.
                self._go_on()
                continue
            told = told or last
            if not (wrong := self.astray(last, idea)):
                told = last
                break
            fault = f"\nYour last one was not good: {wrong}"
        told, best, fault = rename(told, f"{idea} {wishes} {' '.join(self.box.facts())}"), "", ""
        self.box.tell("1. Writing the story.")
        for _ in range(TRIES - 1):
            self._go_on()
            raw = self.reads(self.role(self.tip), f"You write a story that is filmed as an animated film at once. The story of {EXAMPLE[0]} was filmed like this:\n\n{FILMED}\n\nNow another one, with other people. The idea: {idea}\n"
                           f"What happens in it:\n{told}\n{wishes}\nWrite it the same way:\n- About {words} words, not more. Every sentence has at most 14 words, and one can see what happens in it.\n- At most 4 people or animals, each with a "
                           "short name or one plain word. Two to four places. Say where they are when they go somewhere.\n- They talk to each other: 4 to 8 spoken sentences of at most 10 words, in quotation marks, and always with who says it.\n"
                           "- What helps in the end is seen at the beginning. The main person does the last deed themselves.\n- The last sentence can be seen or is said by somebody. It is no lesson.\nWrite only the story, without a title." + fault, None, steady=False) or ""
            text = unpreached(clean(raw), idea)
            text = re.sub(r"^.*\bMara\b.*$\n*", "", text, flags=re.M) if "Mara" not in f"{idea} {told}" and "Mara" in text else text
            size = len(text.split())
            wrong = ("It copies the example." if shorts.bare(FILMED)[60:140] in shorts.bare(raw) else 'You went round in circles with "He did this. He did that."' if circling(raw) else f"It has only {size} words. Tell all of it, to the end." if size < words * .5
                     else f"It has {size} words. Tell it in {words}." if size > words * 1.6 else "Nobody says anything. Let them talk to each other, in quotation marks." if not re.search(r'["\u201c]', text)
                     else f'"{help_}" That is help from outside.' if (help_ := rescued(text, f"{idea} {told}")) and not rescued(told) else "")
            if not wrong:
                return rename(text, f"{idea} {told}")
            best = max(best, text, key=lambda t: (min(len(t.split()), words), '"' in t))
            fault = f"\nYour last try was not good: {wrong}"
        return rename(best if len(best.split()) >= 40 else told, f"{idea} {told}")

    def voices(self, outline, before=""):
        """Who is in it, what they want from each other, and how each of them talks. He writes without it if nothing useful comes of it."""
        self.box.tell("2. Listening to how they talk.")
        text = {"type": "string", "maxLength": 120}
        made = self.reads(self.role(self.tip), f"In a story, two people never talk alike. In the story of {EXAMPLE[0]}, it was like this:\n{VOICES}\n\n{before}Now this story:\n{outline}\n\n"
                          'Who speaks in it? For each of them, at most 4:\n- "a_name": the name, or who they are, as it is written there.\n- "b_wants": what they want from the others. No two want the same.\n'
                          '- "c_talks": how they talk, so that one knows who it is without a name.\n- "d_says": one short sentence that only this person would say.',
                          form(people=rows(form(a_name=text, b_wants=text, c_talks=text, d_says=text), 1, 4)), steady=False)
        lines, ways = [], {shorts.bare(way) for way in re.findall("Talks: (.*?) Says", VOICES)}
        for person in (made or {}).get("people") or []:
            name, wants, talks, says = (" ".join(str(person.get(k) or "").split()).strip(' ."\u201c\u201d') for k in ("a_name", "b_wants", "c_talks", "d_says")) if isinstance(person, dict) else [""] * 4
            if not (name and wants and talks) or not telling(name) & telling(f"{outline} {before}") or shorts.bare(talks) in ways:  # Nobody who is not in the story, and no two alike.
                continue
            ways.add(shorts.bare(talks))
            fits = says and shorts.bare(says) not in shorts.bare(VOICES) and not names(says) - capitals(f"{outline} {before}")
            lines.append(f"- {name}. Wants from the others: {wants}. Talks: {talks}." + (f' Says: "{says}"' if fits else ""))
        return "\n".join(lines[:4])

    def write(self, idea, outline, words, details="", before="", voices=""):
        """In one go if it is short: written piece by piece, a small model tells the last piece all over again. A long one does
        not fit into one answer, so there every part sees what is written already, and which part of the outline is its own."""
        base = f"{before}The story: {idea}\nWhat happens in it:\n{outline}\n" + (f"True details that you may use:\n{details}\n" if details else "") + (
            f"How they talk. One hears who it is, and each wants something else:\n{voices}\n" if voices else "")
        how = ("Make scenes of it, moment by moment: what they do with their hands, what they see and hear, what they say to each other, and why. What is broken, lost or faded stays so. Do not copy the sentences above. Past tense, plain "
               f"words. Long and short sentences take turns, and say why: because, so, until, when. {SCENE}\n\n")
        if words <= AT_ONCE:
            self.box.tell("3. Writing it.")
            return self.draft(f"{base}\n{how}Now write the story of {idea}, the whole of it, in about {words} words and {max(4, words // 50)} or more paragraphs. The first sentence puts somebody somewhere, "
                              "doing something that makes one ask why. The last one is something that can be seen, not a lesson. Write only the story, without a title.", words, "", outline, before)
        said, count, story = shorts.split_script(outline), min(8, -(-words // 450)), ""
        for number in range(1, count + 1):
            self.box.tell(f"3. Writing part {number} of {count}.")
            mine, later = (" ".join(said[len(said) * n // count:len(said) * (n + 1) // count][:most]) for n, most in ((number - 1, 99), (number, 1)))
            story += "\n\n" * bool(story) + self.draft(
                f"{base}\n{how}" + (f"The story so far:\n{story[-6000:]}\n\n" if story else "") + f"Now write part {number} of {count}, about {words // count} words. Only this happens in it: {mine}\n"
                + ("It goes on right after the last sentence. " if story else "The first sentence puts somebody somewhere, doing something that makes one ask why. ")
                + (f"Stop before this happens: {later}" if later else "This is the end. The last sentence is something that can be seen, not a lesson.") + " Write only the story, without a title.",
                words // count, story, outline, before)
        return story

    def draft(self, request, words, told, outline, before):
        """What he writes, again if something is wrong with it, and without what is said twice. A longer try is only better if it does not go round in circles."""
        fault, tries = "", []
        for _ in range(TRIES):
            self._go_on()
            raw = self.ask(self.role(self.tip), request + fault, None, steady=False)
            text = clean(raw, f"{self.past}\n{told}")
            if not (wrong := circling(raw) and 'You went round in circles with "He did this. He did that." Something new happens in every sentence, and sentences are joined with why.'
                    or self.slips(text, words, told, outline, before)):
                return text
            tries.append((not circling(raw), len(text), text))
            fault = f"\nYour last try was not good: {wrong}"
        return max(tries)[-1]

    def slips(self, text, words, told, outline, before=""):
        """What does not fit, as far as a program can see it."""
        if new := names(text) - capitals(f"{before} {told} {outline}"):
            if told or before:
                return f"{', '.join(sorted(new))} was never introduced. Use only the people who are in the story."
        if len(text.split()) < words * .4:
            return "It is far too short. Take your time, and tell it moment by moment."
        steps = shorts.bare(outline)
        if sum(len(s.split()) > 5 and shorts.bare(s) in steps for s in shorts.split_script(text)) > 3:
            return "It only copies what happens. Tell it as scenes."
        return ""

    # What is true about it

    def details(self, idea):
        """A few true things from the internet, so that the story takes place somewhere real. A story does without them if that fails."""
        if not self.box.online or self.box.private:
            return ""
        self.box.tell("1. Finding out what is true about it.")
        try:
            what = self.ask(ROLE, f"Somebody wants this story: {idea}\nA good writer looks up how the work, the place or the animal in it really is. What would you search the internet for? "
                            "2 to 5 words, without made-up names.", form(search={"type": "string", "maxLength": 60}))["search"]
            for _, address, _ in web.search(what)[1][:3]:
                self._go_on()
                try:
                    _, _, answer = self.box._ask_page(address, f"Name 4 things that somebody would see, hear, touch or do there, for a story about: {what}. Short notes.")
                except web.WebError:
                    continue
                if answer.strip() and NOTHING not in answer.upper():
                    return answer.strip()[:900]
        except (web.WebError, KeyError):
            pass
        return ""

    # Reading it

    def gaps(self, story):
        """What a stranger would not understand. He has to show the place in the story that answers each question, and a program looks
        whether that place exists. Asked "is it good?", a small model says yes to everything."""
        found = []
        made = self.reads("You read a story carefully and answer only from what it says.", f"{story}\n\nCopy from the story, word for word, the one sentence that tells:\n"
                        '- "a_wants": what the main person wants.\n- "b_why": why they need it.\n- "c_trouble": what goes wrong.\n- "d_cause": why it goes wrong.\n'
                        '- "e_solves": what they do that settles it in the end.\nWrite NOT TOLD if no sentence tells it.\n'
                        '- "f_thing": the thing that they use for that, in one or two words as the story calls it, such as "jar". Write NOTHING if there is none.', form(
                            f_thing={"type": "string", "maxLength": 40}, **dict.fromkeys(("a_wants", "b_why", "c_trouble", "d_cause", "e_solves"), {"type": "string", "maxLength": 300})))
        if not made:
            return found
        thing = re.sub(r"^(the|an?|his|her|their|my) ", "", " ".join(made["f_thing"].split()).strip(' ."\u201c\u201d'), flags=re.I)
        if word := unplanted(thing, story):
            found.append(f"The {thing} helps in the end, but nobody has heard of it before. Early in the story somebody has the {thing}, sees it or uses it, for another reason, and thinks nothing of it.")
            self.where[found[-1]] = 1, max(1, len(re.split(r"\n\s*\n", story.strip())) // 2), lambda new, old: word[:4] in shorts.bare(new)
        for key, about in (("a_wants", "what the main person wants"), ("b_why", "why they need it"), ("c_trouble", "what goes wrong"),
                           ("d_cause", "why it goes wrong"), ("e_solves", "what settles it in the end")):
            if "NOT TOLD" in made[key].upper() or not shorts.quote(made[key], story):
                found.append(f"The story does not say {about}.")
        return found

    def late(self, story):
        """People who turn up in the last third and were never heard of."""
        said = shorts.split_script(story)
        cut = max(1, len(said) * 2 // 3)
        new = {n for n in names(" ".join(said[cut:])) if n not in " ".join(said[:cut])}
        return [f"{name} turns up near the end and was never introduced." for name in sorted(new)][:2]

    def stale(self, story, idea=""):
        """The paragraph that most needs words of its own: a first sentence that could begin any story, or phrases that everybody uses. One of
        them now and then is no fault, so it takes two in the story."""
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", story) if p.strip()]
        fairy = re.search(r"\b(fairy|fables?|bedtime|once upon|legends?)\b", idea, re.I)
        if paragraphs and not fairy and (flat := OPENING.match(paragraphs[0])):
            first = shorts.split_script(paragraphs[0])[0]
            fault, at = f'"{first}" could begin any story. Begin with somebody who is in the middle of doing something that makes one ask why.', 1
            better = lambda new, old: not OPENING.match(new) and flat[0].lower() not in new.lower()
        else:
            found = [worn(p) for p in paragraphs]
            if sum(map(len, found)) < 2:
                return []
            at = max(range(len(found)), key=lambda n: len(found[n])) + 1
            fault = (f"{' and '.join(f'“{w}”' for w in dict.fromkeys(found[at - 1][:3]))} could stand in any story. Leave it out, and show what this person does then, with something that is there. "
                     'Not "Mara was very nervous", but "Mara counted the loaves again. There were still six."')
            better = lambda new, old: len(worn(new)) < len(worn(old)) and ("Mara" in old or not re.search(r"\bMara\b|\bloaves\b", new))
        self.where[fault] = at, at, better
        return [fault]

    def repair(self, story, faults, wish=""):
        """Writes the paragraphs again where something is missing, and leaves all others as they are."""
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", story) if p.strip()]
        for number, fault in enumerate(faults, 1):
            self._go_on()
            self.box.tell(f"{self.step}. Putting it right: {number} of {len(faults)}.")
            shown = "\n\n".join(f"[{n}] {p}" for n, p in enumerate(paragraphs, 1))
            first, last, better = self.where.get(fault, (1, len(paragraphs), None))
            last = min(last, len(paragraphs))
            some = {"type": "array", "items": {"type": "integer", "minimum": first, "maximum": last}, "minItems": 1, "maxItems": 4 if fault == wish else 1}
            at = {"numbers": [first]} if first == last else self.reads(self.role(self.tip), f"{shown}\n\n" + (f"The user wants this changed: {fault}\nWhich paragraphs have to be written again for that? As few as possible."
                          if fault == wish else f"Something is wrong with this story: {fault}\nIn which paragraph does it belong?" + f" It is one of the first {last}." * bool(better)), form(numbers=some))
            for n in sorted({n for n in (at or {}).get("numbers", []) if first <= n <= last}):
                self._go_on()
                made = self.reads(self.role(self.tip), "\n\n".join(f"[{k}] {p}" for k, p in enumerate(paragraphs, 1)) + f"\n\nWrite paragraph {n} again, so that this is put right: "
                               f"{fault}\nKeep everything else that happens in it, the same people, the same tense and about the same length. It has to lead to the next paragraph.",
                               form(paragraph={"type": "string", "maxLength": 1200}), steady=False)
                new = clean(re.sub(r"^\[\d+\] *", "", " ".join((made or {"paragraph": ""})["paragraph"].split())), "\n\n".join(p for k, p in enumerate(paragraphs, 1) if k != n))
                if re.search(r"\w", new) and not any(shorts.bare(new) == shorts.bare(p) for p in paragraphs) and (not better or better(new, paragraphs[n - 1])):
                    paragraphs[n - 1] = new
        return "\n\n".join(paragraphs)

    # The whole way

    step = 4

    def make(self, idea, words, before=""):
        """(title, story). With the story so far, it is the next chapter."""
        self.past, known = before, self.so_far(before) if before else ""
        facts = self.details(idea)
        self.box.tell("2. Planning it.")
        told = self.outline(idea, words, known)
        story = self.write(idea, told, words, facts, known, self.voices(told, known))
        story = rename(unpreached(story, idea), f"{idea} {before} {told} {' '.join(self.box.facts())}")
        self.box.tell("4. Reading it through.")
        if faults := [*self.gaps(story)[:2], *self.late(story)[:1], *self.stale(story, idea)][:3]:
            story = self.repair(story, faults)
        title = (self.reads(ROLE, f"{story}\n\nGive this {'chapter' if before else 'story'} a title of 2 to 6 words, about something that is in it.", form(title={"type": "string", "maxLength": 60})) or {"title": ""})["title"]
        return " ".join(title.split()).strip('".') or "A story", story

    def so_far(self, story):
        """What the next chapter has to know."""
        text = {"type": "string", "maxLength": 160}
        made = self.ask("You read a story carefully and answer only from what it says.", f"{shorten(story)}\n\nFill in:\n- \"a_people\": every person: the name, who they are, and what they are "
                        'like.\n- "b_happened": what happened, in order, one short sentence each.\n- "c_now": where everybody is at the end.\n- "d_open": what is not settled yet.',
                        form(a_people=rows(text, 1, 6), b_happened=rows(text, 2, 8), c_now=text, d_open=text))
        return ("This is the next chapter of a story. The same people, and it goes on where the story stopped. Nothing of it may be contradicted.\nPeople: " + "; ".join(made["a_people"])
                + "\nWhat happened: " + " ".join(made["b_happened"]) + f"\nNow: {made['c_now']}\nNot settled yet: {made['d_open']}\nIts last words, which the reader knows: {' '.join(shorts.split_script(story)[-6:])}\n\n")

    def mend(self, text, wish=""):
        """(title, the better story, what was wrong with the old one)."""
        story = body(text)
        title = text.strip().partition("\n")[0].strip() if story != text.strip() else "The story"
        if len(story) > 20000:
            raise StoryError("That is too long to work on at once. Save one chapter in a file of its own.")
        self.step = 3
        self.box.tell("1. Reading it.")
        faults = [wish] if wish else []
        if not wish or re.search(r"coheren|sense|together|confus|logic|better|improve|fix", wish, re.I):
            self.box.tell("2. Finding what does not fit.")
            faults = [*self.gaps(story), *self.late(story)] or faults
        return title, self.repair(story, faults, wish) if faults else story, faults


def shorten(story, most=14000):
    """The middle is what a next chapter can do without."""
    return story if len(story) <= most else f"{story[:most // 3]}\n[...]\n{story[-most * 2 // 3:]}"


def practise(box, ask, rounds, about=""):
    """He reads advice, makes up the same story three times without and three times with it, and keeps the advice only if the stories hang together better."""
    lines = []
    for number in range(1, rounds + 1):
        if box.stopping.is_set():
            break
        known = craft(box.home)
        done = [d["lesson"] for d in known["done"]]
        name, search, idea = min(LESSONS, key=lambda l: done.count(l[0])) if not about else (about, f"how to write stories advice {about}", LESSONS[len(done) % len(LESSONS)][2])
        box.tell(f"Round {number} of {rounds}, {name}: reading about it.")
        tip = advice(box, ask, name, search)
        sound = []
        for go, rule in enumerate(("", tip), 1):
            box.tell(f"Round {number} of {rounds}, {name}: three stories {'without' if go == 1 else 'with'} the new rule.")
            teller = Teller(box, ask)
            teller.tip = rule
            sound.append(sum(soundness(teller.tell_once(idea)) for _ in range(3)) / 3)
        won = sound[1] > sound[0] + .02
        known["done"].append({"lesson": name, "rule": tip, "helped": won})
        if won and tip not in known["rules"]:
            known["rules"].append(tip)
        draft = box.home / "craft.tmp"
        draft.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding="utf-8")
        draft.replace(box.home / "craft.json")
        lines.append(f"- {name}: \"{tip}\" " + (f"made the stories hang together better ({sound[0]:.2f} before, {sound[1]:.2f} with it), so it is kept." if won else
                                                    f"did not make them better ({sound[0]:.2f} before, {sound[1]:.2f} with it), so it is not kept."))
    kept = learned(box.home)
    return (f"Practised {len(lines)} round{'s' * (len(lines) != 1)}.\n" + "\n".join(lines) + f"\nRules learned from practice so far: {len(kept)}.\n"
            "Tell the user plainly what helped and what did not.")


def advice(box, ask, name, search):
    """One rule about the craft, from the internet if there is one."""
    read = ""
    if box.online:
        try:
            for _, address, _ in web.search(search)[1][:3]:
                try:
                    _, _, answer = box._ask_page(address, f"What exactly should a writer do about {name}? Give the 3 most useful pieces of advice.")
                except web.WebError:
                    continue
                if answer.strip() and NOTHING not in answer.upper():
                    read = f"This is what a writing teacher says:\n{answer[:1200]}\n\n"
                    break
        except web.WebError:
            pass
    return " ".join(ask(ROLE, f"{read}Write one rule for yourself about {name}: what exactly you will do while you write, in one sentence of at most 25 words. Something that can be "
                        "seen in the finished story.", form(rule={"type": "string", "maxLength": 200}))["rule"].split())
