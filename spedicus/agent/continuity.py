"""The script supervisor: whoever sits beside the camera and sees that the cup was in the other hand.

A small model directs one line at a time, and forgets. Then somebody speaks who is not in the picture, a person who left is back, the kitchen
is a park for one line, and night turns to day. Here every shot is laid next to its line and next to the shots before it, and put right. There
is no model in it, because a story is filmed while it is told, and nobody looks at the storyboard before the viewer does.

A good shot that is changed is worse than a slip that stays. So each rule needs a reason that stands in the line or in the shots before, and
where the words can be read in two ways, the shot stays as it was directed.

    mend(lines, shots, cast, people)       a whole storyboard: the shots, put right, and what was changed in words
    faults(lines, shots, cast, people)     the same without changing anything: [(number, kind, text)]
    Supervisor(cast, people).mend(...)     one shot after the other, for a film that is played while it is made
    mend_next(line, shot, lines, shots, cast, people)      the same for one shot, from nothing but what came before it
"""
import re
from functools import lru_cache

from . import cartoon

CLOSE = ("close on face", "close on thing", "close on with")
CAMERAS = (*cartoon.CAMERAS, "close on with", "still")
CUTS, MOODS = ("", "fade", "wipe"), ("calm", "curious", "upbeat", "tense", "sad")
KINDS = {"speaker": "who speaks is not seen, or a wrong mouth moves", "missing": "who or what the line is about is not in the picture", "left": "somebody is there who left", "ghost": "somebody is there who is not in the story",
         "side": "two people changed places", "place": "the place jumps", "night": "day and night jump", "cut": "a new scene without a cut, or a cut without a new scene", "thing": "a thing is missing or changes",
         "deed": "somebody does what the line does not say", "feeling": "the face says something else than the line", "camera": "the camera repeats itself or is too close", "drawn": "the stage cannot draw it that way",
         "mood": "the music jumps"}

# ---- what the stage can draw (see play.js) ----
TOGETHER = ("climbs on", "opens the door", "knocks at the door", "grabs", "hides behind", "follows", "sits in your chair", "waves", "chases", "hits")  # Then the second person has no room.
WITH_THING = ("stands", "points", "cries", "laughs", "shakes", "thinks", "calls", "cheers", "looks closely", "jumps", "digs")  # What somebody can do beside a thing and a second person.
NOT_WITH = ("walks", "runs", "falls", "throws", "climbs", "locks the door", "knocks", "pushes", "pulls", "panics", "digs")
IN_ARMS = ("holds", "eats", "throws", "gives", "hugs")
WHOLE = ("pushes", "pulls", "locks the door", "knocks", "gives", "climbs", "digs", "sits down", "hugs", "is stuck", "falls", "throws", "hides", "runs", "jumps")  # A face alone does not show it.
QUIET = ("stands", "points", "thinks", "cheers", "laughs", "cries", "shakes", "looks closely", "")  # What also fits to the one on the right.
FURNITURE = ("sleeps", "locks the door", "knocks", "climbs", "digs", "is stuck")  # These bring a bed, a door or a ladder along that nobody spoke of.

# ---- how a line is read ----
HE, SHE = set("dad grandpa king boy man brother uncle prince wizard son".split()), set("mom grandma queen girl woman sister aunt princess witch daughter".split())
ALIAS = {"mom": "mother mommy mum mama", "dad": "father daddy papa", "grandma": "grandmother granny nana", "grandpa": "grandfather granddad", "kid": "child"}
LEAD = r"(?:(?:then|now|and|but|so|suddenly|finally|at last|still|also|even|only|just|soon|today|tonight|once|here|there|again|when|while|because|until|as|later|that night|one day|one night|one morning|every day|the next (?:day|morning|night)|at first|at once|together)[ ,]+)*"
BEFORE = r"(?:(?:in|on|at|under|behind|near|after|before|from|inside|outside|by|during|over|with|of)(?: (?!(?:he|she|it|they|you|i|we)\b)[\w'-]+){1,4} )?"
ARTICLE = r"(?:(?:the|an?|his|her|their|your|my|our|its|this|that|two|three|both|[\w-]+'s) )?(?:(?:little|old|young|small|big|poor|brave|tiny|great|tired|hungry|good|bad|kind|angry|sad|happy|huge|giant|white|black|red|blue|green|brown|golden|sleepy|scared|proud|lonely|whole|new|dear|friend|brother|sister|cousin|neighbou?r|uncle|aunt) )*"
COMES = r"(?:here|there|in|out|up|down|away|along|back) (?:comes?|came|stands?|sits?|goes|runs|flies|is|are) "
PREPOSITION = r"\b(?:with|without|of|behind|under|over|near|to|for|at|by|from|like|about|than|beside|beyond|between|after|before) (?:[\w']+ )?$"
MEETS = r"\b(?:hug(?:s|ged)?|kiss(?:es|ed)?|ask(?:s|ed)?|tells?|told|gives?|gave|show(?:s|ed)?|help(?:s|ed)?|meets?|met|greet(?:s|ed)?|thank(?:s|ed)?|followed|chased|caught|carried|found|visited|rescued|saved|follows?|chases?|catch(?:es)?|carr(?:y|ies)|push(?:es)?|pulls?|feeds?|wakes?|finds?|joins?|visits?|rescues?|saves?|tickles?|scares?|offers?|hands?|brings?|takes?|(?:walk|run|go|goe|sit|stand|play|talk|speak|dance|wave|say|laugh|look|smile|shout|bow|nod|whisper|sing|point|goodbye|talk|play|danc|smil|wav)(?:s|ed)?(?: \w+)? (?:to|with|at|beside|next to))\b"
ABSENT = r"\b(?:not|never|no|nothing|nobody|nowhere|without|lost|loses?|gone|missing|miss(?:es)?|forg[eo]ts?|remembers?|dreams?|imagines?|wish(?:es)?|wants?|needs?|look(?:s|ing)? for|search(?:es)?(?: for)?|waits? for|hop(?:es|ing) for|thinks? (?:of|about)|about|instead of|like an?|as \w+ as|if|afraid of|scared of|left|empty)\b|n't\b"
LEAVES = (r"\b(?:goes|go|went|walk(?:s|ed)?|runs?|ran|flies|flew|drives?|drove|rides?|rode|sail(?:s|ed)?|swims?|swam|sneak(?:s|ed)?|storm(?:s|ed)?|march(?:es|ed)|hurr(?:ies|ied)|rush(?:es|ed)|slip(?:s|ped)?|crawl(?:s|ed)?|jump(?:s|ed)?) (?:\w+ )?(?:home|away|off|out|outside)\b(?! of (?:bed|breath|the (?:box|water|bed)))|\b(?:disappear(?:s|ed)?|vanish(?:es|ed)?|is gone|are gone|says? goodbye and)\b"
          r"|\b(?:leaves?|left)(?=\W*$| (?:for|without|through|again|forever|quietly|quickly|slowly|him|her|them|us|me|town)\b| (?:the|her|his|their) (?:house|room|party|town|castle|village|cave|kitchen|bedroom|school|office|shop|park|farm|forest|hospital|restaurant|garden|classroom)\b)")
ENTERS = r"\b(?:comes?|came|walk(?:s|ed)?|runs?|ran|bursts?|storm(?:s|ed)?|step(?:s|ped)?|rush(?:es|ed)|hurr(?:ies|ied)|flies|flew|sneak(?:s|ed)?|jump(?:s|ed)?|look(?:s|ed)?) (?:\w+ )?(?:in|into|inside|back|over|along|by|up to|through the door)\b|\b(?:enter(?:s|ed)?|arrive[sd]?|appear(?:s|ed)?|return(?:s|ed)?|join(?:s|ed)?|show(?:s|ed)? up|turn(?:s|ed)? up|knock(?:s|ed)?)\b"
MOVES = LEAVES + "|" + ENTERS + r"|\b(?:goes|go|went|walks?|runs?|flies|follows?|drives?|leaves?|left|bye|goodbye|way|off|away|out)\b"
PHONE = r"\b(?:tele)?phones?\b|\bdials?\b|\bhangs? up\b|\bradio\b|\bon the line\b|\bvideo call\b|\bcalls? (?:home|for help)\b|\b(?:answers|takes) the call\b"
VOICE = r"\bvoices?\b|\b(?:from|calls?|shouts?|yells?|cries) (?:\w+ )?(?:outside|behind|upstairs|downstairs|below|above|inside|far away|somewhere|the other side)\b|\bthrough the (?:door|wall|window)\b|\bloudspeaker\b|\bon (?:the )?(?:tv|television)\b|\bbehind the (?:door|wall|curtain)\b|\bknocks?\b|\bdoorbell\b"
POINTS = r"\b(?:look at|here(?:'s| is| are)|see|this|that|these|there(?:'s| is| are)|take|hold|catch|your|give me)\b"
NIGHT = r"\b(?:midnight|(?:that|one|at|by|late at|in the middle of the|the next|the same) night|it (?:is|was|gets|got|grows|grew|becomes|became|turns) (?:\w+ )?(?:dark|night)|night (?:falls|comes|fell|came)|the moon (?:rises|shines|rose|shone|is (?:up|out|full))|the sun (?:sets|goes down|went down|is gone)|under the stars|(?:one|two|three|four) (?:o'clock )?in the morning)\b"
DAY = r"\b(?:(?:next|following|one|in the|by|this|that|early|sunny|same) (?:morning|afternoon)|the next day|at (?:dawn|sunrise|noon|lunch)|sunrise|the sun (?:rises|comes up|shines|rose|came up|is (?:up|out))|broad daylight|morning (?:comes|came))\b"
DUSK = r"\b(?:dark|darkness|moon(?:light)?|stars?|shadows?|lantern|candle|torch|asleep|evening|bedtime|night)\b"
JUMPS = r"\b(?:the )?next (?:day|morning|night|evening|week|year)\b|\b(?:hours|days|weeks|months|years|a (?:day|week|month|year)|an hour|minutes) (?:later|after|pass(?:es)?|go(?:es)? by)\b|\b(?:later|that (?:night|evening|morning|afternoon)|(?:^|[.,;] )in the morning|at (?:dawn|sunrise|noon|midnight)|when (?:spring|summer|autumn|winter|morning|night) comes)\b"
THINKS = r"\b(?:thinks?|thought|dreams?|dreamed|imagines?|idea|remembers?|wonders?|wish(?:es)?)\b"
TOGO = r"(?:walk|run|goe?|went|ran|com|came|arriv|step|sail|driv|drov|fl[yie]|flew|rid|rode|climb|travel|hurr|sneak|get|got|bring|brought|return|land|move|rush|march|head|follow|crawl|jump)\w*"
# Words that name a place without a doubt. HINTS in cartoon.py has more, but a tree is in a park as well as in a forest. The sea of the stage is under water.
STRONG = {"bedroom": "bedroom", "kitchen": "kitchen", "bathroom": "bathroom", "living room": "living room", "street": "street|road", "laundry room": "laundry room", "park": "park", "school": "school|classroom", "office": "office",
          "shop": "shop|store|supermarket", "space": "outer space|moon", "sea": "bottom of the sea|ocean floor|sea floor", "forest": "forest|woods|jungle", "beach": "beach|shore|seaside", "farm": "farm|barn", "restaurant": "restaurant|cafe",
          "hospital": "hospital", "garden": "garden|backyard", "bus": "bus", "roof": "roof|rooftop", "hallway": "hallway", "car": "car"}
HOME = ("bedroom", "kitchen", "bathroom", "living room", "laundry room", "hallway", "garden", "roof")
DEEDS = {"cries": r"cr(?:y|ies|ied)\b(?! out)|weeps?|sobs?", "laughs": r"laugh(?:s|ed)?|giggles?", "falls": r"falls?(?! asleep)|fell(?! asleep)|trips|tripped|slips|stumbles", "runs": r"runs?|ran|rush(?:es)?|hurr(?:y|ies)|races?|flees?", "sleeps": r"asleep|sleeps?|slept|naps?|snores?",
         "jumps": r"jumps?|jumped|hops?|leaps?", "cheers": r"cheers?|claps?|danc(?:es?|ed)|celebrates?", "climbs": r"climbs?|climbed", "digs": r"digs?|dug", "eats": r"eats?|ate|drinks?|drank|bites?|swallows?|tastes?", "throws": r"throws?|threw|toss(?:es)?",
         "hugs": r"hugs?|hugged", "pushes": r"push(?:es|ed)?|shoves?", "pulls": r"pulls?(?! out)|pulled|drags?|tugs?", "holds": r"holds?|(?:pulls|takes|took|pulled) out|held|carr(?:y|ies|ied)|picks? up|picked up|takes?|took|grabs?|lifts?|catch(?:es)?|caught|puts? on", "gives": r"gives?|gave|offers?|hands",
         "knocks": r"knocks?|knocked", "hides": r"hides?|hid", "sits down": r"sits? down|sat down|sits?|sat", "thinks": r"thinks?|thought|wonders?", "shakes": r"trembles?|shivers?|shakes?|shook", "walks": r"walks?|walked|goes|went|strolls?", "points": r"points?"}
LETS_GO = r"\b(?:drops?|dropped|loses?|lost|gives?|gave|throws?|threw|puts? (?:\w+ ){0,3}(?:down|back|away|on|in|into)|eats?|ate|leaves?|hands?|breaks?|sells?|hides?|plants?|burns?|lets? go|away)\b"
# What a face has to say. First what the line says itself, then what only sounds like it: that is enough to stop a laugh, and never to start one.
SAYS = {"happy": r"happy|happily|smil(?:es?|ed|ing)|laugh(?:s|ed|ing)?|giggl(?:es?|ed|ing)|grin(?:s|ned)?|cheer(?:s|ed)?|joy|glad|cheerful|delighted|danc(?:es?|ing)|celebrates?", "sad": r"sad|sadly|cr(?:y|ies|ied|ying)(?! out)|weeps?|sob(?:s|bing)?|tears?|unhappy|heartbroken|lonely",
        "scared": r"scared|afraid|frightened|terrified|trembl(?:es?|ed|ing)|shiver(?:s|ed)? with fear|fear|panics?|horrified", "angry": r"angry|angrily|furious|rage|growls?|mad at|stamps? (?:his|her) foot", "surprised": r"surprised|amazed|astonished|cannot believe|gasps?|stunned",
        "tired": r"tired|yawns?|sleepy|exhausted", "proud": r"proud|proudly", "embarrassed": r"embarrassed|ashamed|blush(?:es)?", "disgusted": r"disgusted|yuck"}
SPOKEN = {"happy": r"hoo?ray|hurray|yay|yippee|wonderful|i love|i(?:'m| am) (?:so )?(?:happy|glad)|thank you so much", "sad": r"i(?:'m| am) (?:so )?(?:sad|lonely)|i miss|i(?:'m| am) all alone", "scared": r"i(?:'m| am) (?:so )?(?:scared|afraid)|help(?: me)?!|there is a monster",
          "angry": r"i(?:'m| am) (?:so )?(?:angry|furious)|how dare", "tired": r"i(?:'m| am) (?:so )?tired", "proud": r"i(?:'m| am) (?:so )?proud"}
SOUNDS_SAD = r"\b(?:alone|dies|died|dead|goodbye|gone forever|lost|nobody came|too late|miss(?:es)?|funeral|broken heart)\b"
FITS = {"happy": ("happy", "proud", "surprised"), "sad": ("sad", "tired", "embarrassed", "scared"), "scared": ("scared", "surprised", "sad"), "angry": ("angry", "disgusted"), "surprised": ("surprised", "scared", "happy", "embarrassed"), "tired": ("tired", "sad", "calm"),
        "proud": ("proud", "happy"), "embarrassed": ("embarrassed", "sad", "scared"), "disgusted": ("disgusted", "angry", "scared")}
GLAD, GLOOMY = ("happy", "proud"), ("sad", "scared", "angry", "disgusted", "embarrassed")
GOOD_NEWS = r"\b(?:finds?|found|finally|at last|safe|saved|hugs?|home|gift|present|opens?|helps?|suddenly|but|comes?|sees?|back|friends?|wins?|won|free|it is only|just)\b"
NOT = r"\b(?:not|never|no|stops?|no longer|without|nobody|if|pretends?|instead|tries)\b|n't\b"


def word(text):
    """Any value as a plain word, because a small model also fills in null, a number or a list."""
    return " ".join(text.split()) if isinstance(text, str) else ""


def about(text):
    """What the narrator tells, without what is spoken inside it: in 'Mia asks, "Where is Tom?"' Tom is not there."""
    return re.sub(r"[\"“][^\"”]*[\"”]|(?<!\w)['‘](?=\w)[^'’]{3,}[,.!?]['’](?!\w)", " , ", text)


def clauses(text):
    return [c.strip().lower() for c in re.split(r"[.,;:!?()—–]+|\b(?:and then|but|while|because|until|so that|when|where|as soon as)\b", about(text), flags=re.I) if c and c.strip()]


@lru_cache(maxsize=64)
def dictionary(people, cast, names=()):
    """How everybody and everything may be called in a line: (the pattern that finds a name, {word: name}). names: ((name in the film, name in the story), ...), because the bear is Bolo there."""
    calls = {n.lower(): n for n in (*cast, *people) if n and n != "nobody"}
    for name, other in names:
        if name in calls.values():
            calls.setdefault(other.lower(), name)
    for name, others in ALIAS.items():
        if name in people:
            calls.update({o: name for o in others.split() if o not in calls})
    for name in cast:  # "The clock rings" is about the alarm clock, if there is no other clock.
        short = name.lower().split()[-1] if name.split() else ""
        if " " in name and short not in calls and sum(n.lower().endswith(" " + short) for n in cast) == 1:
            calls[short] = name
    calls.pop("you", None)  # Who that is depends on who speaks.
    longest = sorted(calls, key=len, reverse=True)
    return re.compile(r"(?<![\w'-])(" + "|".join(re.escape(c) for c in longest) + r")(?:e?s)?(?![\w-])", re.I) if longest else None, calls


def place_in(text, given=STRONG):
    """The place where a line goes to, or where it begins: "They walk to the kitchen", "In the forest it is quiet". "" if it only talks of one."""
    for place, names in given.items():
        if re.search(rf"\b{TOGO}(?: [\w']+){{0,5}}? (?:to|into|in|at|through|inside|on|onto|towards?) (?:(?:the|an?|his|her|their|your|my) )(?:\w+ )?(?:{names})\b(?!')"
                     rf"|\b(?:reach|enter)\w* (?:the|an?|his|her|their|your|my) (?:\w+ )?(?:{names})\b(?!')|^\W*(?:(?:then|now|so|and|later|meanwhile|back)\W+)?(?:in|at|on|inside) (?:the|an?|his|her|their|your|my) (?:\w+ )?(?:{names})\b(?!')", about(text), re.I):
            return place
    return ""


def clock(text):
    """True for night, False for day, None if the line does not say. The last one said counts."""
    found = [(m.start(), n) for n, look in ((True, NIGHT), (False, DAY)) for m in re.finditer(look, about(text), re.I)]
    if re.search(r"\b(?:one|two|three|four) (?:o'clock )?in the morning\b", text, re.I):
        return True
    return max(found)[1] if found else None


class Told:
    """What a line says: who does something in it (acts), whom they do it with (meets), who else and what is named (named), and who or what is only thought of (absent)."""

    def __init__(self):
        self.acts, self.meets, self.named, self.absent, self.maybe, self.leaves, self.comes, self.deeds, self.feels, self.rest, self.about = [], [], [], [], [], [], [], {}, {}, {}, []


class Supervisor:
    """Remembers the film so far. mend() puts one shot right, and then it is a part of what is remembered."""

    def __init__(self, cast=None, people=None, names=None):
        self.given_cast, self.given_people = cast, people
        self.aliases = tuple((key, name) for key, others in (names or {}).items() for name in others)  # {name in the film: [names in the story]}
        self.lines, self.shots = [], []
        self.kind, self.recent, self.known, self.you = {}, [], set(), False  # Who is he or she; who did something, the last one last; who was in the story; whether it is told to "you".
        self.scene, self.place, self.night, self.told_before = None, "", False, Told()
        self.new_scene()

    def new_scene(self):
        self.there, self.gone, self.sides, self.held, self.phone, self.heard, self.talk, self.felt = {}, set(), {}, {}, False, False, [], {}

    # ---- who there is ----

    @property
    def cast(self):
        """{name: whether it is alive}. It is read again each time, because the cast of a film that is played live still grows."""
        given = self.given_cast
        if isinstance(given, dict):
            return {n: bool(isinstance(t, dict) and t.get("alive") is True) for n, t in given.items() if isinstance(n, str) and n.strip()}
        rows = given if isinstance(given, (list, tuple, set)) else ()
        return {(r.get("name") if isinstance(r, dict) else r): isinstance(r, dict) and r.get("alive") is True for r in rows if isinstance(r, str) and r.strip() or isinstance(r, dict) and isinstance(r.get("name"), str) and r["name"].strip()}

    @property
    def people(self):
        given = self.given_people
        return tuple(p for p in given if isinstance(p, str) and p.strip() and p != "nobody") if isinstance(given, (list, tuple, set, dict)) else ()

    def called(self, name):
        """The name as the film writes it: "Mia" is "mia" if that is who there is."""
        name = word(name)
        return next((n for n in (*self.people, *self.cast) if n == name), "") or next((n for n in (*self.people, *self.cast) if n.lower() == name.lower()), name)

    def is_thing(self, name):
        return name in self.cast and name not in self.people

    # ---- reading a line ----

    def pronoun(self, said, before):
        """Who "he", "she" or "it" is: (the last one of that kind, everybody it could be)."""
        if said == "it":  # "They lift the pumpkin. It rolls away."
            things = [n for n in dict.fromkeys((*self.told_before.acts, *self.told_before.named)) if self.is_thing(n)]
            if not before and len(things) == 1:
                return things[0], things
        kinds, able = {"he": ("he",), "she": ("she",), "it": ("it", "")}.get(said, ()), []
        for name in reversed([*self.recent, *before]):
            kind = self.kind.get(name) or ("he" if name in HE else "she" if name in SHE else "")
            alive = self.cast.get(name) if self.is_thing(name) else True
            if name not in able and (said == "it" and self.is_thing(name) and kind in kinds or said != "it" and alive and kind in (*kinds, "")):
                able.append(name)
        able = [n for n in able if n not in self.gone or n in self.told_before.acts] or able
        able.sort(key=lambda n: n not in self.there)  # Who was seen just now, before somebody who is only on the phone.
        if said != "it" and len(able) == 1:  # From now on it is known.
            self.kind.setdefault(able[0], said)
        sure = [n for n in able if (self.kind.get(n) or ("he" if n in HE else "she" if n in SHE else "")) == said]
        return (sure or able or [""])[0], [*sure, *(n for n in able if n not in sure and (n in self.there or not sure))][:3]

    def read(self, line):
        told, say = Told(), word(line.get("say"))
        find, calls = dictionary(self.people, tuple(self.cast), self.aliases)
        subject = ""
        for clause in clauses(say):
            hits = [(m.start(), m.end(), calls[m[1].lower()]) for m in find.finditer(clause)] if find else []
            hits = [h for n, h in enumerate(hits) if not (n + 1 < len(hits) and re.fullmatch(r" ", clause[h[1]:hits[n + 1][0]]) and not self.is_thing(h[2]))]  # "Her friend Ben" is Ben.
            owned = {h for h in hits if re.match(r"['’]s?\b", clause[h[1]:])}
            absent = re.search(ABSENT, clause)
            acts = []
            for start, end, name in hits:
                if (start, end, name) in owned:
                    continue
                ahead = clause[:start]
                first = re.fullmatch(LEAD + BEFORE + ARTICLE, ahead) and not re.search(PREPOSITION, re.sub(ARTICLE + "$", "", ahead)) or re.fullmatch(LEAD + COMES + ARTICLE, ahead) or re.fullmatch(LEAD + BEFORE + COMES.replace("(?:here|there|in|out|up|down|away|along|back) ", "") + ARTICLE, ahead)
                joined = acts and re.fullmatch(r",? ?(?:and|,) " + ARTICLE, clause[acts[-1][1]:start])
                if re.match(r" (?:is|are|was|has|have) (?:\w+ )?(?:gone|missing|sick at home|far away|left)\b", clause[end:]):
                    told.absent.append(name)
                    continue
                if first and not acts or joined:
                    acts.append((start, end, name))
                    continue
                if absent and absent.start() < start or name in told.absent:
                    told.absent.append(name)
                elif not self.is_thing(name) and re.search(MEETS + r"(?: (?:and|to|with|at|up|down|over))? " + ARTICLE + "$", ahead):
                    told.meets.append(name)
                told.named.append(name)
            names = [name for _, _, name in acts]
            if not names:
                spoken = re.match(LEAD + BEFORE + r"(he|she|it|they|you|everybody|everyone)\b(?! (?:is|was|rains?|snows?|gets?|got|takes|took|feels?|seems?|smells?|grows?|becomes?) (?:\w+ )?(?:dark|late|early|cold|warm|hot|night|day|morning|midnight|noon|quiet|silent|time|raining|snowing|hours?|days?|winter|summer|spring|autumn|over)\b)", clause)
                if spoken and spoken[1] in ("he", "she", "it"):
                    best, able = self.pronoun(spoken[1], [*told.acts, *([subject] if subject else [])])
                    names, told.maybe = [best] if best else [], [*told.maybe, *able]
                elif spoken and spoken[1] == "they" and not told.acts:
                    before = self.told_before.acts if len(self.told_before.acts) > 1 else [*self.told_before.acts, *self.told_before.meets]
                    names = before if len(before) == 2 else list(self.pair()) if not before else []
                elif spoken and spoken[1] == "you" and "you" in self.people:
                    names = ["you"]
                elif not spoken and subject and re.match(r"(?:and |then )*(?:\w+ly )?\w+(?:s|ed)\b", clause) and not re.match(LEAD + r"(?:the|an?|his|her|their|its|this|two|three)\b", clause):
                    names = [subject]  # "Mia takes the lamp, runs outside".
            elif find and (hers := re.search(r"\b(her|his|he|she|herself|himself)\b", clause[acts[0][1]:])) and len(acts) == 1 and not find.search(clause[acts[0][1]:acts[0][1] + hers.start()]):
                self.kind.setdefault(names[0], {"her": "she", "herself": "she", "his": "he", "himself": "he"}.get(hers[1], hers[1]))
            rest = clause[acts[-1][1]:] if acts else clause
            for name in names:
                told.rest[name] = f"{told.rest.get(name, '')} {rest}"
                told.named += [] if name in told.named else [name]
                told.acts += [] if name in told.acts else [name]
                if re.search(LEAVES, rest):
                    told.leaves.append(name)
                elif re.search(ENTERS, rest):
                    told.comes.append(name)
                if not re.search(NOT, clause):
                    told.deeds.setdefault(name, []).extend(d for d, look in DEEDS.items() if re.search(rf"\b(?:{look})\b", rest))
                    if feels := next((f for f, look in SAYS.items() if re.search(rf"\b(?:{look})\b", rest)), ""):
                        told.feels.setdefault(name, feels)
            subject = names[-1] if names else subject
            for said in re.findall(r"\b(?:its?|his|him|her)\b", clause):  # "You sit on its face": so it is there.
                told.about += self.pronoun({"its": "it", "his": "he", "him": "he", "her": "she"}.get(said, said), told.acts)[1]
        for name in told.absent:  # Who is only missed is not there, unless the line has him do something as well.
            if name in told.named and name not in told.acts:
                told.named = [n for n in told.named if n != name]
        return told

    def pair(self):
        """The two that are together now, or ()."""
        both = [n for n in self.there if n not in self.gone and not self.is_thing(n)]
        return tuple(both) if len(both) == 2 else ()

    # ---- one shot ----

    def mend(self, line, shot, last=False):
        """(the shot, put right, [(kind, text)]). last: it is the last picture of the story, which may stay as calm as it is."""
        line, given = line if isinstance(line, dict) else {}, shot if isinstance(shot, dict) else {}
        self.shot, self.found = dict(given), []
        if not self.shot.get("end") and self.shot:  # The goodbye at the end belongs to no story.
            who = self.called(line.get("who")) or "narrator"
            self.say, self.told, self.speech = word(line.get("say")), Told(), who if who in self.people or who in self.cast else ""
            self.clean()
            if who == "narrator":
                self.told = self.read(line)
            for _ in range(4):  # What one rule changes may be a matter for another one, but seldom more than once.
                done = len(self.found)
                self.where(line)
                self.persons(who)
                self.things()
                self.doing()
                self.doors()
                self.feelings()
                self.camera(last)
                if len(self.found) == done:
                    break
        self.saw(line, self.shot)
        return self.shot, self.found

    def fix(self, kind, text, **changes):
        """Changes the shot, if that is a change at all, and writes down why."""
        if any(self.shot.get(k, "") != v for k, v in changes.items()):
            self.shot.update(changes)
            self.found.append((kind, text))

    def get(self, name):
        return self.shot.get(name) or ""

    def seen(self):
        """The persons in the picture."""
        crowd = self.shot.get("crowd")
        crowd = crowd.get("who") if isinstance(crowd, dict) else ()
        return [n for n in (self.get("who"), self.get("with"), *(crowd if isinstance(crowd, (list, tuple)) else ())) if n and n != "nobody"]

    def shown(self):
        """The things in the picture."""
        crowd = self.shot.get("crowd") if isinstance(self.shot.get("crowd"), dict) else {}
        return [n for n in (self.get("thing"), self.get("also"), crowd.get("thing"), crowd.get("lead")) if isinstance(n, str) and n]

    def clean(self):
        """A shot with holes in it, or with names in the wrong place, is brought into a form that the stage can draw."""
        shot = self.shot
        for name in ("place", "who", "does", "feels", "thing", "thing_does", "thing_feels", "size", "camera", "when", "shout", "speaker", "also", "with", "with_feels", "with_does", "enters", "leaves", "cut", "caption", "mood"):
            if name in shot and not isinstance(shot[name], str):
                shot[name] = {"who": "nobody", "does": "stands", "feels": "calm", "camera": "push in"}.get(name, "")
        for name in ("who", "with", "thing", "also"):
            if shot.get(name):
                shot[name] = self.called(shot[name])
        if shot.get("with") == "nobody" or shot.get("with") and shot["with"] == shot.get("who"):
            shot["with"] = ""
        if "who" in shot and not shot["who"]:
            shot["who"] = "nobody"
        for name, options in (("feels", cartoon.FEELINGS), ("with_feels", ("", *cartoon.FEELINGS)), ("thing_feels", ("", *cartoon.FEELINGS)), ("cut", CUTS), ("mood", ("", *MOODS)), ("enters", ("", "who", "with", "both")), ("leaves", ("", "who", "with", "both"))):
            if name in shot and shot[name] not in options:
                shot[name] = "calm" if name == "feels" else ""
        if shot.get("camera") and shot["camera"] not in CAMERAS:
            self.fix("camera", f"The camera cannot do \"{shot['camera'][:30]}\"", camera="push in")
        for slot in ("who", "with"):  # A fox that is a drawing cannot stand there as a person: the stage would put somebody else in its place.
            if self.is_thing(name := self.get(slot)):
                old = self.get("thing")
                self.fix("drawn", f"The {name} is a drawing and no person", **{slot: "nobody" if slot == "who" else ""})
                if old != name:
                    self.shot.update(self.put(name, "talks" if name == self.speech else None), also=old if old and old != self.get("also") and not self.get("also") else self.get("also") if self.get("also") != name else "")
        if (name := self.get("thing")) in self.people and name not in self.cast:
            if self.get("who") in ("", "nobody"):
                self.fix("drawn", f"{name} is a person and no thing", who=name, thing="")
            else:
                self.fix("drawn", f"{name} is a person and no thing", thing="", **({"with": name} if not self.get("with") and self.get("who") != name else {}))
        if (name := self.get("thing")) in self.cast and "alive" in shot and shot["alive"] is not self.cast[name] and self.get("speaker") != "thing":
            self.fix("thing", f"The {name} has {'a' if self.cast[name] else 'no'} face, as everywhere else", alive=self.cast[name])
        if self.get("also") and self.get("also") == self.get("thing"):
            shot["also"] = ""

    def put(self, name, does=None):
        """What makes this the thing of the shot."""
        was = next((s for s in reversed(self.shots) if s.get("thing") == name), {})
        done = next((d for d, look in (("breaks", "breaks?|broke|smash(?:es)?"), ("shakes", "shakes?"), ("spins", "spins?|turns?"), ("falls", "drops?|dropped")) if re.search(rf"\b(?:{look}) (?:\w+ )?{re.escape(name)}\b", self.say, re.I)), "")
        return {"thing": name, "alive": self.cast.get(name, False), "thing_does": does or cartoon.moving(self.say, name) or done or self.moves(name) or "sits", "thing_feels": was.get("thing_feels") or "calm"}

    def moves(self, name):
        """What a thing does in this line, if it is the one that does something."""
        said = self.told.rest.get(name, "")
        if re.search(r"\b(?:rings?|rang|buzz(?:es)?|squeaks?|rattles?)\b", said) and name in self.told.acts:
            return "shakes"
        return next((move for move, look in cartoon.MOVING.items() if move in cartoon.MOVES and re.search(look, said) and not re.search(NOT, said)), "") if name in self.told.acts else ""

    # ---- where and when ----

    def where(self, line):
        """The place and the light stay as they are until a line goes somewhere else, and then there is a cut."""
        shot, first = self.shot, not self.shots
        number = line.get("scene", shot.get("scene"))
        number = number if isinstance(number, (int, str)) else None
        numbered, same = number is not None and self.scene is not None, number is not None and number == self.scene
        given, goes, dreams, later = word(line.get("place")).lower(), place_in(self.say), re.search(THINKS, self.say, re.I), re.search(JUMPS, about(self.say), re.I)
        given = given if given in cartoon.PLACES or given == self.get("place") else cartoon.place_of(given) if given else ""
        place = self.get("place")
        if self.speech:
            goes, later = "", None  # Who speaks of the beach is not there yet.
        # Without numbers nobody knows where a scene ends. Then a word that belongs to the new place is enough, and from room to room in a house needs none.
        roams = number is None and place and not dreams and (cartoon.place_of(self.say) == place or not self.speech and place in HOME and self.place in HOME)
        reason = given or goes or roams
        self.fresh = not first and (numbered and not same or not numbered and bool(reason and (given or goes or place) != self.place) or bool(re.search(r"\bnext (?:day|morning|night)\b", self.say, re.I)) and not self.speech)
        if given or first or self.fresh:
            want = given or ("" if dreams else goes) or place or self.place
        elif dreams and place in ("nowhere", "inside the body", "space"):
            want = place  # A thought may be anywhere.
        else:
            want = goes if goes and goes == place else self.place or place
        if place and want and want != place:
            self.fix("place", f"The place is the {want}, not the {place}, because " + ("the line says so" if given or goes else "nobody went anywhere"), place=want)
        night, told = shot.get("night") is True, None if self.speech else clock(self.say)
        dusk = night and not self.speech and re.search(DUSK, self.say, re.I)  # "They walk through the dark forest."
        want = told if told is not None else night if first or later or dusk else self.night
        if night != want:
            self.fix("night", f"It is {'night' if want else 'day'} here" + (", as the line says" if told is not None else " as in the shot before"), night=want)
        cut = self.get("cut")
        if self.fresh and not cut and (number is not None or given or goes or later):
            kind = "fade" if later or want != self.night or self.get("place") == self.place else "wipe"
            self.fix("cut", f"A new scene begins, so there is a cut ({kind})", cut=kind)
        elif cut and not first and not self.fresh and not later and self.get("place") == self.place and want == self.night:
            self.fix("cut", "The scene goes on, so there is no cut", cut="")
        if self.get("mood") and not first and not self.fresh and len(self.shots) > 1 and self.get("mood") != (had := self.shots[-1].get("mood")) and had and had != self.shots[-2].get("mood") and self.shots[-2].get("mood"):
            self.fix("mood", f"The music stays {had}, because it just changed", mood=had)

    # ---- who is in the picture ----

    def persons(self, who):
        here = {} if self.fresh else self.there
        gone = set() if self.fresh else self.gone
        told, shot = self.told, self.shot
        self.sided = {} if self.fresh else self.sides
        if who == "narrator":
            if self.get("speaker") not in ("narrator", ""):
                self.fix("speaker", "The narrator says this, so no mouth moves", speaker="narrator")
        elif self.speech:
            self.fix("speaker", f"{who} says this", speaker="thing" if self.is_thing(who) else who)
        # Whoever left in this scene stays away until a line brings them back.
        wanted = {self.speech, *told.acts, *told.meets, *told.named, *told.maybe, *told.about}
        if gone and not re.search(r"\b(?:back|returns?|again|everybody|everyone|all)\b", self.say, re.I):
            stay = [n for n in here if n not in gone and not self.is_thing(n)]
            if self.get("with") in gone - wanted:
                self.fix("left", f"{self.get('with')} is not here any more", **{"with": "", "with_feels": ""})
            if self.get("who") in gone - wanted and (other := self.get("with") or next((n for n in (*told.acts, *reversed(stay)) if n in self.people), "")):
                self.fix("left", f"{self.get('who')} is not here any more, but {other} is", who=other, **({"with": "", "with_feels": ""} if self.get("with") else {}))
            if self.get("thing") in gone - wanted and self.is_thing(self.get("thing")) and self.seen():
                self.fix("left", f"The {self.get('thing')} is not here any more", thing="", thing_does="sits", alive=False)
        self.no_strangers(who, here)
        if self.speech in self.people:
            self.speaks(self.speech, here, gone)
        elif self.speech:
            self.thing_speaks(self.speech, here, gone)
        elif not isinstance(shot.get("crowd"), dict) or not self.seen():
            self.acting()
        self.keep_sides()

    def no_strangers(self, who, here):
        """"you" is who a small model shows when it does not know better. In a story about somebody else that is a stranger."""
        told = self.told
        others = [n for n in reversed(self.recent) if n in self.people and n != "you" and n not in self.gone and (n in here or not here)]
        if self.get("who") == "you" and not self.you and who != "you" and (self.known - {"you"} or [a for a in told.acts if a in self.people]) and not re.search(r"\b(?:you|your|i|my|me|we|our|us)\b", self.say if not self.speech else "", re.I):
            hero = next((n for n in (*([self.speech] if self.speech in self.people else []), *told.acts, *others) if n in self.people and n != self.get("with")), "")
            if hero:
                self.fix("ghost", f"This story has no \"you\", so it is {hero}", who=hero)
            elif self.get("thing") or self.speech:
                self.fix("ghost", "This story has no \"you\"", who=self.get("with") or "nobody", **({"with": ""} if self.get("with") else {}))
        if self.get("with") == "you" and self.get("who") != "you" and not self.you and who != "you" and len(self.known - {"you"}) and (self.speech or not re.search(r"\b(?:you|your|i|my|me|we|our|us)\b", self.say, re.I)):
            self.fix("ghost", "This story has no \"you\"", **{"with": "", "with_feels": ""})
        extra = self.get("with")
        plural = re.search(r"\b(?:they|both|together|everybody|everyone|all|family|friends|people|children|two|we|each other|somebody|someone)\b", self.say, re.I)
        if extra and self.shots and not self.fresh and not self.speech and extra not in (*self.known, *told.named, *told.maybe, self.speech, "you" if self.you else "") and not plural and not self.get("enters"):
            self.fix("ghost", f"Nobody spoke of {extra} yet", **{"with": "", "with_feels": ""})

    def partner(self, name, here, gone):
        """Whom somebody talks to: who is spoken to by name, who spoke last, or who else is in the picture."""
        find, calls = dictionary(self.people, tuple(self.cast), self.aliases)
        named = [calls[m[1].lower()] for m in find.finditer(self.say) if re.search(r"(?:^|[,.!?] ?)$", self.say[:m.start()]) and re.match(r" ?[,.!?]", self.say[m.end():])] if find else []
        spoke = [w for w in reversed(self.talk) if w != name][:1]
        return next((n for n in (*(n for n in named if n in here), *(n for n in (self.get("who"), self.get("with")) if n in self.people and n in here), *spoke) if n != name and n not in gone and (n in here or n in spoke and not self.phone and not self.heard)), "")

    def speaks(self, name, here, gone):
        """Who speaks has to be seen, and so has the one who is spoken to. Only a voice on the phone or from outside has no face."""
        outside = self.lines and re.search(r"\boutside\b", word(self.lines[-1].get("say")), re.I)  # He is out there, and the others are in here.
        far = self.phone or self.heard or re.search(VOICE, self.say, re.I) or self.get("does") == "calls" and self.get("who") != name
        if name not in self.seen():
            if far and name not in here:
                return
            other = self.partner(name, here, gone)
            old = self.get("who")
            if self.get("place") == "car":
                left, right = name, ""  # Only one has room behind the wheel.
            elif other:
                left, right = self.order(name, other, self.sided)
            elif old in here and old not in gone and old != "nobody" and not self.get("with"):
                left, right = self.order(name, old, self.sided)
            else:
                left, right = name, ""
            self.seat(left, right, "speaker", f"{name} speaks, so {name} is in the picture", heir=name)
        elif not self.get("with") and self.get("who") == name and self.get("camera") not in CLOSE and not self.get("also") and self.get("place") != "car" and not far and not outside and not self.fresh and self.talk and (other := self.partner(name, here, gone)) in self.people and other in here:
            left, right = self.order(name, other, self.sided)
            self.seat(left, right, "missing", f"{name} talks to {other}, so both are there", heir=name)
        if name == self.get("with") and self.get("camera") not in CLOSE and self.get("place") == "car":
            self.seat(name, "", "drawn", f"In the car only one is seen, and that is {name}, who speaks")
        if name == self.get("with") and self.get("camera") not in CLOSE and not self.room():
            deed = self.get("does")
            fine = deed in QUIET or deed in (*IN_ARMS, "sits down", "sleeps") and (deed != "sleeps")
            self.fix("drawn", f"{name} speaks and needs room beside {self.get('who')}", also="", **({"size": "big"} if self.get("size") == "giant" else {}), **({} if fine else {"does": "stands"}),
                     **({"thing_does": "sits"} if self.get("thing_does") in (*TOGETHER, "swallows") else {}))
        camera = self.get("camera")
        if name in (self.get("who"), self.get("with")) and camera in CLOSE:
            right = "close on with" if name == self.get("with") else "close on face"
            if camera != right and not (camera == "close on thing" and self.get("thing") and self.names(self.get("thing"))):
                self.fix("speaker", f"The camera is on {name}, who speaks", camera=right)

    def names(self, thing):
        """Whether the line says the name of this thing."""
        find, calls = dictionary(self.people, tuple(self.cast), self.aliases)
        return bool(find) and any(calls[m[1].lower()] == thing for m in find.finditer(self.say))

    def room(self):
        """Whether the stage draws a second person beside the first in this shot."""
        thing, does = self.get("thing"), self.get("does") or "stands"
        held = thing and self.get("size") != "giant" and (does in ("holds", "eats", "throws", "hugs") or does == "gives" and not self.shot.get("alive"))
        if self.get("also") or thing and self.get("size") == "giant" or self.get("place") == "car" or self.get("thing_does") in TOGETHER and thing:
            return False
        return does in WITH_THING and self.get("thing_does") != "swallows" if thing and not held else does not in NOT_WITH

    def order(self, one, other, sides):
        """Who of two stands on the left. Whoever was seen on a side stays there, or the viewer thinks that they turned round."""
        if sides.get(one) != sides.get(other) or one not in sides:
            left = one if sides.get(one) == "who" or sides.get(other) == "with" else other if sides.get(one) == "with" or sides.get(other) == "who" else ""
            if left:
                return left, other if left == one else one
        if self.get("with") in (one, other) or self.get("who") in (one, other):
            left = self.get("who") if self.get("who") in (one, other) else one if self.get("with") == other else other
            return left, other if left == one else one
        return one, other

    def seat(self, left, right, kind, text, heir=""):
        """Puts these two into the picture, each with what they did and felt before. heir gets what the one did who has to go, because that was meant for the line."""
        old = {self.get(w): (self.get(d), self.get(f)) for w, d, f in (("with", "with_does", "with_feels"), ("who", "does", "feels")) if self.get(w) not in ("", "nobody")}
        spare = [v for n, v in old.items() if n not in (left, right)] or ([(self.get("does"), self.get("feels"))] if self.get("who") in ("", "nobody") else [])
        moved = {w: n for n, w in ((left, "who"), (right, "with"))}

        def part(name):
            if name in old:
                return old[name]
            if name == heir and spare:
                return spare[-1]
            return "", self.felt.get(name, "calm") if not self.fresh else "calm"
        changes = {"who": left, "does": part(left)[0] or "stands", "feels": part(left)[1] or "calm", "with": right}
        if right:
            does = part(right)[0] if part(right)[0] in QUIET else ""
            changes.update(with_feels=part(right)[1] or "calm", **({"with_does": does} if does not in ("", "stands") or self.get("with_does") else {}))
        else:
            changes.update({k: "" for k in ("with_feels", "with_does") if self.get(k)})
        for door in ("enters", "leaves"):
            if self.get(door) in ("who", "with"):
                changes[door] = next((slot for slot, n in moved.items() if n and n == self.get(self.get(door))), "")
        if self.get("camera") in ("close on face", "close on with") and (looked := self.get("who" if self.get("camera") == "close on face" else "with")) in (left, right):
            changes["camera"] = "close on with" if looked == right else "close on face"
        elif self.get("camera") == "close on with":
            changes["camera"] = "close on face"
        self.fix(kind, text, **changes)

    def thing_speaks(self, name, here, gone):
        """An animal or a thing speaks. Its mouth is only there if it is the thing of the shot."""
        old, other = self.get("thing"), next((w for w in reversed(self.talk) if w != name and w not in gone), "")
        if old != name:
            keep = old if old and not self.get("with") and (self.names(old) or old == other or self.cast.get(old)) else self.get("also") if self.get("also") != name else ""
            self.fix("speaker", f"The {name} speaks, so the {name} is in the picture", **{**self.put(name, "talks"), "alive": True, "also": keep, "thing_feels": self.get("thing_feels") or "calm"})
        elif self.shot.get("alive") is not True:
            self.fix("speaker", f"The {name} speaks, so it has a face", alive=True)
        if self.get("camera") in ("close on face", "close on with"):
            self.fix("speaker", f"The camera is on the {name}, who speaks", camera="close on thing")
        if other and self.get("camera") not in CLOSE and other in here:
            if self.is_thing(other) and not self.get("also") and not self.get("with") and self.get("who") in ("", "nobody"):
                self.fix("missing", f"The {name} talks to the {other}, so both are there", also=other)
            elif other in self.people and other not in self.seen() and self.get("who") in ("", "nobody"):
                self.fix("missing", f"The {name} talks to {other}, so both are there", who=other, does="stands", feels=self.felt.get(other, "calm"))

    def acting(self):
        """Whoever does something in the line is in the picture."""
        told, seen = self.told, self.seen()
        acts, things = [n for n in told.acts if n in self.people], [n for n in told.acts if self.is_thing(n)]
        if self.get("camera") == "close on thing" and self.get("thing") and (self.names(self.get("thing")) or not acts):
            return  # The letter alone, while somebody opens it: that is a picture that films are made of.
        stated = [n for n in acts if self.names(n)]
        if acts and not set(acts) & set(seen) and not (not stated and set(told.maybe) & {*seen, *self.shown()}):
            name, old = acts[0], self.get("who")
            strange = name not in self.known and name in cartoon.PEOPLE and old not in ("", "nobody", "you") and old not in told.named
            if not strange:  # "The kid" may be another word for Mia, as long as no kid was in the story.
                if old in (*told.meets, *told.named) and not self.is_thing(old) and old != "nobody":
                    left, right = self.order(name, old, self.sided)
                    self.seat(left, right, "missing", f"{name} does something in this line, so {name} is in the picture", heir=name)
                else:
                    self.seat(name, self.get("with") if self.get("with") in told.named else "", "missing", f"{name} does something in this line, so {name} is in the picture", heir=name)
                deeds = [d for d in told.deeds.get(name, ()) if d not in IN_ARMS]
                if deeds and self.get("who") == name and self.get("does") not in told.deeds[name]:
                    self.fix("missing", f"{name} {deeds[0]}", does=deeds[0])  # What stood there was meant for somebody else.
        elif len(acts) > 1 and self.get("with") == "" and self.get("who") in acts and self.get("camera") not in CLOSE and not isinstance(self.shot.get("crowd"), dict) and not self.get("also"):
            other = next(n for n in acts if n != self.get("who"))
            left, right = self.order(self.get("who"), other, self.sided)
            self.seat(left, right, "missing", f"{other} does it too", heir="")
        met = next((n for n in told.meets if n not in self.seen()), "")
        if met and self.get("who") not in ("", "nobody", met) and self.get("camera") not in CLOSE and self.get("with") not in told.named and not self.phone and not re.search(PHONE, self.say, re.I):
            left, right = self.order(self.get("who"), met, self.sided)
            self.seat(left, right, "missing", f"The line needs {met} as well", heir="")
        for name in things:
            if name not in self.shown() and not (not self.names(name) and set(told.maybe) & {*self.shown(), *self.seen()}):
                old = self.get("thing")
                named = old and old in told.named and self.names(old)
                if not old or not named or not self.cast.get(old) and self.cast.get(name) and not self.get("also") and not self.get("with"):
                    its = old and not self.get("also") and not self.get("with") and (named or re.search(r"\b(?:it|them)\b", told.rest.get(name, "")) and old in self.told_before.named)
                    self.fix("missing", f"The {name} does something in this line, so it is in the picture", **self.put(name), **({"also": old} if its else {}))
                elif not self.get("also"):
                    self.fix("missing", f"The {name} is in this line too", also=name)
        if len(things) == 1 and self.cast.get(things[0]) and self.get("thing") == things[0]:  # "The fox meets the owl", "the fox and the owl eat".
            other = next((n for n in told.named if self.cast.get(n) and n != things[0] and self.is_thing(n) and n not in self.shown()), "")
            if other and not self.get("also") and not self.get("with"):
                self.fix("missing", f"The {other} is in this line too", also=other)
        elif len(things) > 1 and not self.get("also") and not self.get("with") and self.get("camera") not in CLOSE and (other := next((n for n in things if n not in self.shown()), "")):
            self.fix("missing", f"The {other} does it too", also=other)

    def keep_sides(self):
        """The 180-degree rule: through a conversation the one on the left stays on the left."""
        left, right = self.get("who"), self.get("with")
        if not left or not right or left == "nobody" or self.sided.get(left) != "with" or self.sided.get(right) != "who":
            return
        if self.speech or self.get("does") in QUIET:
            if self.get("does") in QUIET or self.get("does") not in IN_ARMS:
                self.seat(right, left, "side", f"{right} stays on the left and {left} on the right")
                return
        if right not in self.told.named:  # He holds something, or falls: that can only be shown on the left. Alone he does not jump.
            self.fix("side", f"{left} would jump to the other side, so {left} is alone in this picture", **{"with": "", "with_feels": ""})

    # ---- things ----

    def things(self):
        """What the line talks about is there, and what somebody has in the hands stays there."""
        told, line = self.told, about(self.say)
        find, calls = dictionary(self.people, tuple(self.cast), self.aliases)
        if self.speech:
            pointed = re.search(POINTS, line, re.I)
            named = [calls[m[1].lower()] for m in find.finditer(line)] if find and pointed and not re.search(ABSENT, line, re.I) and not line.rstrip().endswith("?") else []
        else:
            named = [n for n in told.named if n not in told.absent]
        named = [n for n in dict.fromkeys(named) if self.is_thing(n) and n not in cartoon.HINTS.get(self.get("place"), "").split()]
        away = [n for n in named if re.search(rf"\bputs? (?:\w+ )?{re.escape(n)} (?:down|away|back)\b", line, re.I)]
        named = [n for n in named if n not in away] or named
        grip = "|".join(DEEDS[d] for d in ("holds", "eats", "throws", "gives", "hugs", "pushes", "pulls"))
        named.sort(key=lambda n: not re.search(rf"\b(?:{grip}) (?:[\w']+ )?{re.escape(n)}\b", line, re.I))  # "Behind the curtain she holds her violin": the violin first.
        close = self.get("camera") in ("close on face", "close on with")
        if named and not set(named) & set(self.shown()) and not (close and (self.speech or told.feels)):
            old, name = self.get("thing"), named[0]
            if old and self.names(old):
                if not self.get("also") and not self.get("with"):
                    self.fix("thing", f"The {name} is in this line", also=name)
            elif not (old and self.is_thing(old) and self.speech and "thing" == self.get("speaker")):
                does = next((d for d in told.deeds.get(self.get("who"), ()) if d in IN_ARMS), "")
                hold = {"does": does, "size": "big" if self.get("size") == "giant" else self.get("size")} if does and not self.cast[name] and self.get("does") in ("stands", "points", "", *FURNITURE) else {}
                self.fix("thing", f"The line is about the {name}, so it is in the picture", **{**self.put(name, "sits" if hold else None), **hold})
        holder = self.get("who")
        thing, since = self.held.get(holder, ("", 0)) if not self.fresh else ("", 0)
        if thing and since == len(self.shots) - 1 and holder in (*told.acts, self.speech) and not self.get("with") and not self.get("thing") and self.get("does") in ("stands", "") and self.get("camera") not in CLOSE and not re.search(LETS_GO, line, re.I) and thing in self.cast:
            self.fix("thing", f"{holder} still has the {thing}", **{**self.put(thing, "sits"), "does": "holds", "size": "big" if self.get("size") == "giant" else self.get("size") or "big"})
        if self.get("does") in ("holds", "eats", "throws") and not self.get("thing") and not self.get("also"):
            self.fix("drawn", f"There is nothing that {holder} {self.get('does')}", does="stands")

    # ---- what they do ----

    def doing(self):
        """Nobody goes to bed or climbs a ladder without a reason in the line or in the one before."""
        does, said = self.get("does"), f"{word(self.lines[-1].get('say')) if self.lines and not self.fresh else ''} {self.say}"
        if does in FURNITURE and self.get("who") not in ("", "nobody"):
            wrong = not re.search(cartoon.NEEDS[does], said, re.I) and not (self.shots and self.shots[-1].get("does") == does and not self.fresh)
            wrong = wrong and not (does == "sleeps" and self.shot.get("night") is True and re.search(r"\b(?:bed|night|hears?|noise|quiet|dark)\b", said, re.I))
            wrong = wrong and not (does == "sleeps" and not self.speech and self.get("place") in ("bedroom", "hospital") and not self.told.deeds.get(self.get("who")))
            if wrong or does == "sleeps" and self.speech and self.speech == self.get("who"):
                named = [d for d in self.told.deeds.get(self.get("who"), ()) if d not in FURNITURE and (d not in IN_ARMS or self.get("thing"))]
                self.fix("deed", f"Nothing in the line says that {self.get('who')} {does}", does=(named or ["stands"])[0])

    def doors(self):
        """Who is there already does not come in once more, and nobody goes out whom the line keeps here."""
        told, before = self.told, self.shots[-1] if self.shots and not self.fresh else {}
        was = [before.get(k) for k in ("who", "with")]
        if self.get("enters") and not re.search(ENTERS, self.say, re.I):
            slots = [s for s in ("who", "with") if self.get("enters") in (s, "both")]
            still = [s for s in slots if self.get(s) and self.get(s) not in was]
            self.fix("cut", "Nobody comes in who was there already", enters="" if not still else "both" if len(still) == 2 else still[0])
        if self.get("leaves") and not re.search(MOVES, self.say, re.I):
            self.fix("cut", "Nobody goes away in this line", leaves="")
        for door, names in (("leaves", told.leaves), ("enters", [n for n in told.comes if n not in was and n not in self.there])):
            slots = [s for s in ("who", "with") if self.get(s) in names]
            alone = not any(n not in names for n in (*self.there, *self.seen()))  # If the only one runs away, the film runs along.
            if slots and not self.get(door) and self.get("camera") not in CLOSE and not alone and not self.fresh and self.shots and self.get("does") not in ("runs", "walks"):
                self.fix("cut", f"{self.get(slots[0])} {'goes away' if door == 'leaves' else 'comes in'} here", **{door: "both" if len(slots) == 2 else slots[0]})

    # ---- faces ----

    def feelings(self):
        """A face follows from the line. Without a word about it, it does not turn from tears to a grin at once."""
        spoken = next((f for f, look in SPOKEN.items() if re.search(rf"\b(?:{look})", self.say, re.I)), "") if self.speech and not re.search(r"\bnot\b|n't\b", self.say, re.I) else ""
        for slot, feels, does in (("who", "feels", "does"), ("with", "with_feels", "with_does"), ("thing", "thing_feels", "")):
            name, face = self.get(slot), self.get(feels)
            if not name or name == "nobody" or slot == "thing" and self.shot.get("alive") is not True:
                continue
            told = spoken if name == self.speech else self.told.feels.get(name, "")
            if told and face not in FITS[told]:
                self.fix("feeling", f"{name} is {told} in this line, not {face or 'calm'}", **{feels: told})
            elif not told and face in GLAD and (name == self.speech or name in self.told.acts) and re.search(SOUNDS_SAD, self.say, re.I) and not re.search(NOT, self.say, re.I) and self.felt.get(name, "calm") not in GLAD:
                self.fix("feeling", f"This is a sad line, and {name} looks {face}", **{feels: "sad"})
            elif not told and not self.fresh and face in GLAD and self.said_gloomy(name) and not re.search(GOOD_NEWS, self.say, re.I) and not self.speech:
                self.fix("feeling", f"{name} was {self.felt[name]} just now, so {name} is not {face} at once", **{feels: "calm"})
            if does and (deed := self.get(does)) in ("laughs", "cheers", "cries"):
                face = self.get(feels)
                if (deed in ("laughs", "cheers")) != (face not in GLOOMY) and deed not in self.told.deeds.get(name, ()):
                    self.fix("feeling", f"{name} is {face}, so {name} does not {deed[:-1] if deed != 'cries' else 'cry'}", **{does: next((d for d in self.told.deeds.get(name, ()) if d in ("laughs", "cheers", "cries")), "") or "cries" if face == "sad" and told == "sad" else "cheers" if face == "happy" and told == "happy" else "stands"})

    def said_gloomy(self, name):
        """Whether the line before this one said that this person is sad. Anger and fear may be over at once."""
        return bool(self.shots) and self.told_before.feels.get(name) == "sad" and self.felt.get(name) == "sad"

    # ---- the camera ----

    def framing(self, shot):
        camera = word(shot.get("camera"))
        return camera, word(shot.get({"close on face": "who", "close on thing": "thing", "close on with": "with"}.get(camera, "-")))

    def camera(self, last):
        """Wide when a scene begins, near for a face, and never the same framing three times."""
        camera, before = self.get("camera"), [self.framing(s) for s in self.shots[-2:]]
        if camera == "close on face" and self.get("who") in ("", "nobody") or camera == "close on thing" and not self.get("thing") or camera == "close on with" and not self.get("with"):
            self.fix("drawn", "The camera is close to somebody who is not there", camera="close on thing" if self.get("thing") and self.get("who") in ("", "nobody") else "zoom in")
        if self.get("camera") in ("close on face", "close on with") and (self.fresh or not self.shots):
            self.fix("camera", "A scene begins with a wide picture, so that one sees where it is", camera="zoom out" if not before or before[-1][0] != "zoom out" else "push in")
        if last and self.get("camera") not in CLOSE:
            return  # The last picture may be as calm and wide as the one before.
        speaker = {self.get("who"): "close on face", self.get("with"): "close on with"}.get(self.speech, "") if self.speech in self.people else "close on thing" if self.speech and self.get("thing") == self.speech else ""
        near = speaker if speaker and self.get("does") not in WHOLE and not self.fresh and (speaker, self.speech) not in before[-1:] else ""
        if len(before) == 2 and before[0] == before[1] == self.framing(self.shot):
            feels = self.told.feels.get(self.get("who"))
            wide = [c for c in ("zoom out", "push in", "zoom in") if c not in {b[0] for b in before}]
            self.fix("camera", "The third picture in a row would look the same", camera=near or ("close on face" if feels and self.get("does") not in WHOLE and before[-1][0] not in CLOSE else wide[0]))
        elif self.speech and not self.fresh and len(self.talk) >= 3 and len(set(self.talk[-3:])) > 1 and len(self.shots) >= 3:
            far = [s for s in self.shots[-3:] if word(s.get("camera")) in CLOSE]
            if near and not far and self.get("camera") not in (*CLOSE, "shake") and not (self.get("thing") and self.names(self.get("thing"))):
                self.fix("camera", f"After so many wide pictures of them, {self.speech} is seen close", camera=near)
            elif len(far) == 3 and self.get("camera") in CLOSE and (self.get("with") or self.get("also")):
                self.fix("camera", "After so many faces, both are seen again", camera="push in")

    # ---- what is remembered ----

    def saw(self, line, shot):
        """Remembers a shot that is good as it is, so that the next one can follow it."""
        line, shot = line if isinstance(line, dict) else {}, shot if isinstance(shot, dict) else {}
        number, say = line.get("scene", shot.get("scene")), word(line.get("say"))
        number = number if isinstance(number, (int, str)) else None
        if shot.get("end") or not shot:
            self.lines.append(line)
            self.shots.append(shot)
            self.told_before = Told()
            return
        who = self.called(line.get("who")) or "narrator"
        told = self.read(line) if who == "narrator" else Told()
        place, moved = word(shot.get("place")), False
        if self.shots:
            moved = number != self.scene if number is not None and self.scene is not None else place != self.place and not re.search(THINKS, say, re.I)
            if moved or word(shot.get("cut")):
                self.new_scene()
        self.scene = number if number is not None else self.scene
        if not self.place or moved or word(shot.get("cut")) or not re.search(THINKS, say, re.I):
            self.place = place or self.place
        self.night = shot.get("night") is True
        n = len(self.shots)
        seen = [w for w in (word(shot.get("who")), word(shot.get("with"))) if w and w != "nobody"]
        things = [t for t in (word(shot.get("thing")), word(shot.get("also"))) if self.cast.get(t)]
        for name in (*seen, *things, *(a for a in told.acts)):
            self.there[name] = n
            self.gone.discard(name)
        crowd = shot.get("crowd").get("who") if isinstance(shot.get("crowd"), dict) else ()
        self.known.update(seen, told.acts, [who] if who != "narrator" else [], [c for c in crowd if isinstance(c, str)] if isinstance(crowd, (list, tuple)) else [])
        if who == "narrator" and re.search(r"\b(?:you|your|i|my|me|we|our)\b", about(say), re.I) or who == "you":
            self.you = True
        if len(seen) == 2:
            self.sides.update({seen[0]: "who", seen[1]: "with"})
        for slot, feels in (("who", "feels"), ("with", "with_feels"), ("thing", "thing_feels")):
            if word(shot.get(slot)):
                self.felt[word(shot.get(slot))] = word(shot.get(feels)) or "calm"
        # Who goes away is gone if somebody stays behind. If the only one leaves, the film goes along.
        doors = {word(shot.get(s)) for s in ("who", "with") if word(shot.get("leaves")) in (s, "both")}
        for name in {*told.leaves, *doors} - {""}:
            if any(o not in {*told.leaves, *doors, *self.gone} for o in self.there):
                self.gone.add(name)
        self.phone = (self.phone or bool(re.search(PHONE, say, re.I)) or word(shot.get("does")) == "calls") and not re.search(r"\bhangs? up\b", say, re.I)
        self.heard = who == "narrator" and bool(re.search(VOICE, about(say), re.I))
        self.talk = [*self.talk, who][-6:] if who in self.people or who in self.cast else self.talk[-1:] if self.talk else []
        holder, thing = word(shot.get("who")), word(shot.get("thing"))
        if thing and holder and word(shot.get("does")) == "holds" and not self.cast.get(thing, True):
            self.held[holder] = (thing, n)
        elif re.search(LETS_GO, about(say), re.I) or holder in self.held and word(shot.get("does")) in ("throws", "gives", "eats"):
            self.held.pop(holder, None)
        latest = [*(m for m in told.meets if m not in told.acts), *told.acts]
        self.recent = [*(r for r in self.recent if r not in latest), *latest][-6:] if who == "narrator" else [*(r for r in self.recent if r != who), who]
        self.told_before = told
        self.lines.append(line)
        self.shots.append(shot)


def each(lines, shots, cast, people, more=False):
    """Goes through the film once: (the shot put right, what was wrong) for every shot."""
    lines, shots = lines if isinstance(lines, (list, tuple)) else [], shots if isinstance(shots, (list, tuple)) else []
    film = Supervisor(cast, people)
    for n, shot in enumerate(shots):
        line = lines[n] if n < len(lines) else {}
        yield film.mend(line, shot, last=not more and n == len(shots) - 1 == len(lines) - 1)


def mend(lines, shots, cast, people, more=False):
    """The storyboard, put right, and [what was changed, in words]. more: the story is not at its end yet."""
    made, notes = [], []
    for n, (shot, found) in enumerate(each(lines, shots, cast, people, more), 1):
        made.append(shot)
        notes += [f"{n}. {text}." for _, text in found]
    return made, notes


def faults(lines, shots, cast, people, more=False):
    """[(number of the line, kind, text)]. A shot is held against the shots before it as they should have been, so that one slip is not told twice."""
    return [(n, kind, text) for n, (_, found) in enumerate(each(lines, shots, cast, people, more), 1) for kind, text in found]


def mend_next(line, shot, lines, shots, cast, people, last=False):
    """One shot of a film that is still growing: (the shot, put right, notes). lines and shots: only what came before, put right already."""
    film = Supervisor(cast, people)
    for before, seen in zip(lines, shots):
        film.saw(before, seen)
    made, found = film.mend(line, shot, last)
    return made, [f"{len(film.shots)}. {text}." for _, text in found]
