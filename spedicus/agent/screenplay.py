"""How a story becomes an animated film: any story, with its own people, and not the one formula of cartoon.py.

He writes the story himself, or takes one that is there. A program takes it apart into what is told and what somebody says, because
that can be counted out and costs nothing. The model does what needs understanding, in small tasks: who is in it and how they look, where
it happens, what of a long story goes into a short film, and what is seen during each line. Whatever it answers is checked, and
for everything that it answers badly there is a plain way without it, so that a film always comes out.
"""
import json
import re
import time
import traceback
import unicodedata

from . import cartoon, continuity, elements, folk, llm, realistic, shorts, silent, sound, stories, styles, voices

form, rows = cartoon.form, cartoon.rows
LONGEST = 3000  # Words of a story that he reads for one film. That is as much as he writes himself, and fits into what a small model sees at once.
PEOPLE, PARTS, PROPS = 4, 6, 5  # People with a name, everybody together, and things that somebody uses. More than that nobody can tell apart in a minute.
SAYS_MOST, TELLS_MOST = 14, 16  # Words in one line. A line is one picture, and nobody wants to look at one for ten seconds.
AT_ONCE = 10  # Lines that are directed with one question.
MOODS = ["calm", "curious", "upbeat", "tense", "sad"]
CAPTION = 24  # Letters on a card.
ASKED = {"people": "who is in it", "scenes": "where it happens", "lines": "the lines of a scene", "shots": "what is seen", "passages": "dreams, memories and the like", "a_title": "the title"}  # What a question was for, by a field of its form.
DEAF = 3  # After so many calls in a row without a connection to the model he stops asking, and finishes the film without it.
ROLE = "You make short animated films out of stories. You do each task by filling in a form, and you never change what happens in the story."

WHO = """Who plays in this story? At most {parts}, the most important first, and at most {people} of them people. Only those who do or say something in it.
- "a_name": the name, exactly as the story writes it. If there is no name, the word for them, such as "grandmother" or "fox".
- "b_is": man, woman, old man, old woman, boy, girl, animal, or thing (one that acts or talks like somebody).
- "c_what": what they are in one plain English word, such as baker, sister, mouse or teapot.
- "d_looks": for an animal or a thing, its colors and what is special, in at most 8 English words.
- the other fields: how a person looks. What the story says about it comes first. Give everybody other colors, so that one can tell them apart.
"things": up to {props} objects that somebody uses, wants or loses in the story, each in one or two plain words, such as "jar" or "sled". The most important first. No furniture, no rooms, no food that is only mentioned.

An example, from another story: Mara is a baker, her sister Nell gets married, and old Tom from the shop says that the road is closed. An old jar of dough pushes off its own lid.
Mara is a woman, baker, with a white apron. Nell is a woman, sister, with a red dress and long hair. Tom is an old man, shopkeeper, with a beard. The jar does something, but nobody talks to it, so it belongs to the "things": jar, sled."""

PLACE = """Cut this story into scenes for a film. A new scene begins when somebody goes to another place, or when time has passed. At most {most} scenes.
- "a_first": the number of the line with which the scene begins. The first scene begins with 1.
- "b_place": where it happens. Choose the place that comes closest. "sea" is under water, "car" and "bus" are inside.
- "c_night": true if it is dark outside then.
- "d_mood": calm, curious, upbeat, tense or sad.
- "e_caption": what stands on a card at the beginning of the scene, at most 24 letters, such as "The next morning". Only if time has passed or one has to know where it is. Otherwise empty.

An example, from another story:
1. Mara the baker fed the old jar of dough, as she did every night.
2. Nell: Throw it away.
3. In the morning the snow stood up to the windows.
4. Mara ran to the shop and knocked.
5. Tom: The road is gone.
6. When she came home, the oven was cold.
The scenes: 1 kitchen, night, calm. 3 kitchen, day, tense, "The next morning". 4 street, day, tense. 6 kitchen, day, sad."""

SCRIPT = """You write the script of a short animated film after a story. A narrator tells what happens, and the people say their own sentences. One line is one picture.
- Keep what happens, who does it, the order and the reasons. Leave out what the film can do without. Never add anything.
- What somebody says in the story is said in the film by the same one. Take the best of these sentences word for word. At most 12 words.
- The narrator says in at most 12 words what happens, about the people and by their names: "Mara runs", never "you run". No feelings that are only named, no descriptions.
- Where the narrator only says that somebody speaks, leave that out: one hears it.

An example. This passage:
1. Mara tied two scarves around her head and pushed the door open with her shoulder, and it took her ten minutes to get across the square.
2. The shop was dark, and she knocked anyway, until a window opened above her.
3. Tom: No delivery today. The road is gone.
4. Mara: I only need one packet.
5. Tom: I'd give you ten if I had them.
6. When she came home, the kitchen was quiet, and that was wrong, because the oven always hummed.
7. It was cold, because nobody had been there to feed it.
became these lines:
narrator: Mara fought her way across the square to the shop.
narrator: She knocked until a window opened.
Tom: No delivery today. The road is gone.
Mara: I only need one packet.
Tom: I'd give you ten if I had them.
narrator: When she came home, the oven was cold, because nobody had fed it."""

DIRECT = """You are the director of an animated film. For each line of a scene you choose what is seen while it is heard. Show exactly what the line says.
- "a_line": the number of the line.
- "b_who": who is seen in front: who does what the line says, or who says it. nobody if only a thing or the place matters.
- "c_does": what they do. "stands" only if nothing else fits.
- "d_feels": their face.
- "e_with": who else is seen, because they are spoken to or have a part in it. Otherwise nobody.
- "f_with_does": what that other one does meanwhile, mostly stands.
- "g_thing": the object that the line is about, or nothing.
- "h_thing_does": what that object does, or an animal if it is in front. sits if it does nothing.
- "i_camera": close on face for a feeling, close on with for the face of the other one, close on thing to look at it, shake for a shock, zoom out to show the place, zoom in for a surprise, otherwise push in.

An example, from another film:
1. narrator: She knocked until a window opened. -> Mara, knocks, tired, with nobody, nothing, push in
2. Tom: No delivery today. -> Tom, shakes, calm, with Mara, stands, nothing, zoom out
3. Mara: I only need one packet. -> Mara, points, scared, with Tom, stands, nothing, close on face
4. narrator: The old jar had pushed off its lid. -> nobody, jar, jumps, close on thing"""

SAYS = (r"(?:said|says|ask(?:s|ed)|call(?:s|ed)|cr(?:ies|ied)|shout(?:s|ed)|whisper(?:s|ed)|answer(?:s|ed)|repl(?:ies|ied)|mutter(?:s|ed)|mumbl(?:es|ed)|murmur(?:s|ed)|yell(?:s|ed)|sigh(?:s|ed)|begs|begged|scream(?:s|ed)|growl(?:s|ed)"
        r"|squeak(?:s|ed)|add(?:s|ed)|grumbl(?:es|ed)|snap(?:s|ped)|gasp(?:s|ed)|insist(?:s|ed)|agree(?:s|d)|explain(?:s|ed)|went on|goes on|continue(?:s|d)|warn(?:s|ed)|promise(?:s|d)|croak(?:s|ed)|chirp(?:s|ed)|purr(?:s|ed)|bark(?:s|ed)"
        r"|roar(?:s|ed)|sob(?:s|bed)|told|tells|thought|thinks|hiss(?:es|ed)|bellow(?:s|ed)|rumbl(?:es|ed)|repeat(?:s|ed)|laugh(?:s|ed)|hum(?:s|med)|sang|sings|wonder(?:s|ed)"
        r"|boom(?:s|ed)|inquire[sd]|enquire[sd]|stammer(?:s|ed)|stutter(?:s|ed)|admit(?:s|ted)|sniffle[sd]|venture[sd]|announce[sd]|declare[sd]|suggest(?:s|ed)|protest(?:s|ed)|plead(?:s|ed)|pled|demand(?:s|ed)|exclaim(?:s|ed)|remark(?:s|ed)|respond(?:s|ed)"
        r"|snort(?:s|ed)|groan(?:s|ed)|moan(?:s|ed)|wail(?:s|ed)|whine[sd]|whimper(?:s|ed)|shriek(?:s|ed)|holler(?:s|ed)|tease[sd]|joke[sd]|confess(?:es|ed)|grunt(?:s|ed)|sneer(?:s|ed)|scoff(?:s|ed)|urge[sd]|bleat(?:s|ed)|beep(?:s|ed)|chime[sd]|squeal(?:s|ed)"
        r"|(?<=\bI )(?:say|ask|call|cry|shout|whisper|answer|reply|yell|think|tell)|(?<=\b[Yy]ou )(?:say|ask|call|cry|shout|whisper|answer|reply|yell|think|tell)|(?<=\b[Tt]hey )(?:say|ask|call|cry|shout|whisper|answer|reply|yell))")
SHORTENED = r"\b(?:Mr|Mrs|Ms|Dr|St|Prof|Capt|Sr|Sra)\."  # The period in it ends no sentence.
TAG = re.compile(rf"((?:(?:{SHORTENED}|[\w'-]+),? ){{0,5}}?{SAYS}(?: (?!(?:and|but|as|while|then|when|until|because)\b)(?:{SHORTENED}|[\w'-]+)){{0,5}})[,;]?(?: (and|but|then|as|while) (.+?))?[.!?]*$", re.I)
HEAD = re.compile(rf"((?:{SHORTENED}|[^,;.!?])+?)(?:(?:[,;]? (and|but|then|as|while) |[,;] )(.+?))?[.!?]*$", re.I)  # The same if the verb is one that nobody thought of: "grinned the knight".
NO_TAG = re.compile(r"(?:and|but|or|so|in|on|with|from|at|of|to|was|were|is|are|had|has|as|when|then|while|for|by|until|because|if|that|which|who)\b", re.I)
JOIN = r"(?:and|but|so|because|until|while|when|then|before|where|which|though|although|as if)\b"
STOP = set("""The And But Then When She He They It His Her Their Its In On At So As If For From With Without Now There This That These Those What Who Why How Where Yes No Not One Two Three Every All Only Just Still
Once After Before Because Until While Nobody Everybody Somebody Nothing Everything Something Never Always Maybe Perhaps Please Oh Ah Well You Your We My Our Good Morning Night Tomorrow Today Yesterday Suddenly Finally Later Soon Outside
Inside Behind Under Over Above Below Next Another Again Even Down Up Out Off Back Here Very Too Let Look Come Go Stop Wait Hello Goodbye Thank Thanks Sorry Okay Mother Father God Christmas Easter
Mr Ms Dr St An Or By Is Am Do To Of Me Us Be Hi Ha Hm Ok""".split())
TITLES = {"mr", "mrs", "ms", "miss", "dr", "st", "prof", "professor", "sir", "lady", "lord", "madame", "madam", "monsieur", "herr", "frau", "se\u00f1or", "se\u00f1ora", "don", "do\u00f1a", "old", "little", "young", "poor", "big", "the", "a", "an", "and", "of", "captain", "capt", "doctor", "king", "queen",
          "prince", "princess", "aunt", "uncle", "detective", "officer", "chef", "general", "wizard", "witch"}
KIN = ["grandfather grandpa granddad gramps", "grandmother grandma granny nana", "mother mom mum mommy mummy mama", "father dad daddy papa"]  # Her grandfather Otto and Grandpa are one person.
MANY = r"(?:children|kids|people|villagers|twins|boys|girls|men|women|brothers|sisters|friends|neighbors|neighbours|animals|birds|mice|sailors|soldiers|pirates|students|guests|crowd|others)"
ABOUT_IT = r"characters?|cast|setting|genre|length|word count|theme|tone|format|duration"  # What stands above a script and is no part of the story.
EMOJI = re.compile("[\u2190-\u21ff\u2300-\u27bf\u2b00-\u2bff\ufe0e\ufe0f\u200d\U0001f000-\U0001faff]+")
SKY = re.compile(r"\bthe (?:sun|moon|sea|wind|storm|snow|rain|night|lights?|music|clock) (?:went|goes|came|comes|fell|falls|rose|rises|ran|runs|left)\b", re.I)  # "Until the sun went down": nobody walks.
TALKERS = "ghost|robot|monster|troll|goblin|fairy|snowman|scarecrow|shadow|mirror|teapot|clock|tree|moon|dinosaur|alien|puppet|doll|genie|dragon"
SAID_TOO = r"(?:ed|ing|ook|ave|ell|ent|ame)\b"  # Then something happens in it: "his hands shaking".
NOW = r"\b(?:says|asks|calls|cries|shouts|whispers|answers|replies|say|ask|call)\b"
HE, SHE_ = r"\b(?:he|his|himself)\b", r"\b(?:she|hers|herself|her(?= (?!(?:the|an?|to|and|but|with|in|on|at|some|his|for|from|up|down|back|that|if|how|who|what|away|again)\b)\w))\b"

# What a line says that somebody does, also in the past. The words that come first in a sentence count, and here the order only settles a tie.
ACTED = [("is stuck", r"(?:got|was|were|is|are) (?:stuck|trapped)"), ("hugs", r"hug(?:s|ged)|embrace[sd]|arms around"), ("dances with", r"danc(?:es|ed|ing) (?:\w+ ){0,3}(?:with|together)|waltz(?:es|ed)"), ("pulls away", r"tug[- ]of[- ]war|snatch(?:es|ed)|wrestl(?:es|ed)|fought over|fights? over"),
         ("argues", r"argue[sd]?|quarrel(?:s|l?ed)|bicker(?:s|ed)"), ("sneaks", r"sneak(?:s|ed)|snuck|crept|creeps|tiptoe[sd]"), ("whispers", r"whisper(?:s|ed)"), ("waves", r"wave[sd](?= (?:at|to|back|goodbye|from|with|until|and|\w+ (?:hand|arm|hat))\b)|said goodbye"), ("sleeps", r"slept|sleeps?|(?:fell|fallen|falls|was|were|lay) (?:fast )?asleep|snore[sd]?|in (?:his|her|their|the) beds?\b"),
         ("calls", r"phoned|(?:picked up|answered|called on) the (?:tele)?phone|dial(?:s|led)"), ("cries", r"cr(?:ied|ies|ying)(?! out)|wept|weeps|sobb?(?:s|ed)"), ("laughs", r"laugh(?:s|ed|ing)?|giggle[sd]|chuckle[sd]"),
         ("knocks", r"knock(?:s|ed|ing)?(?! (?:over|down|off|\w+ (?:over|down|off)))"), ("locks the door", r"(?:lock(?:s|ed)|bolt(?:s|ed)|slam(?:s|med)|shuts?|closed) (?:\w+ ){1,2}door"),
         ("throws", r"throws?|threw|toss(?:es|ed)|hurl(?:s|ed)|fl(?:ung|ings)"), ("climbs", r"climb(?:s|ed|ing)?|scrambled up"), ("digs", r"digs?|dug|shovel(?:s|ed|led)"), ("falls", r"f[ea]ll(?:s|en)?|tripp?(?:s|ed)|slipp?(?:s|ed)|stumble[sd]|tumble[sd]"),
         ("hides", r"hid(?:es|ing|den)?|ducked|crawl(?:s|ed) (?:under|behind|beneath)|crouche[sd]"), ("jumps", r"jump(?:s|ed|ing)?|leap(?:s|ed|t)?|hopp?(?:s|ed)"), ("panics", r"panic(?:s|ked)|scream(?:s|ed)|shriek(?:s|ed)"),
         ("runs", r"r[au]n(?:s|ning)?|race[sd]|rush(?:es|ed)|hurr(?:ies|ied)|dash(?:es|ed)|chase[sd]|fled|flees|rode|rides"), ("pushes", r"push(?:es|ed|ing)?|shov(?:es|ed)"), ("pulls", r"pull(?:s|ed|ing)?|drag(?:s|ged)|tugg?(?:s|ed)|heave[sd]"),
         ("gives", r"gives?|gave|handed|hands(?= (?:him|her|them|it|over|out|back|the|an?)\b)|offer(?:s|ed)|deliver(?:s|ed)"), ("eats", r"eats?|ate|took a (?:\w+ )?bite|bit(?:es)?(?= into)|bites? into|chew(?:s|ed)|drank|drinks|sipp?(?:s|ed)|tast(?:es|ed)"),
         ("cheers", r"cheer(?:s|ed|ing)?|danc(?:es|ed|ing)|clapp?(?:s|ed)|celebrate[sd]"), ("sits down", r"sat|sits(?: down)?"), ("points", r"point(?:s|ed)|switch(?:es|ed) (?:on|off)|show(?:s|ed)|press(?:es|ed)"),
         ("looks closely", r"search(?:es|ed|ing)?|examine[sd]|peer(?:s|ed)|stud(?:ies|ied)|inspect(?:s|ed)|look(?:s|ed)? (?:for|into|inside|under|behind|closely|through)|reads?|found"), ("shakes", r"shiver(?:s|ed|ing)?|trembl(?:es|ed|ing)|(?:shook|shakes|shaking)(?= with|[.,;]|$)"),
         ("thinks", r"thought|thinks|wonder(?:s|ed)|remember(?:s|ed)|decide[sd]|dream(?:s|ed|t)? of|planned"),
         ("holds", r"holds?|held|pick(?:s|ed) up|carr(?:ies|ied|ying)|grabb?(?:s|ed)|t(?:ook|akes)(?= (?:the|a|an|his|her|their|its|out|one)\b)|lift(?:s|ed)|fetch(?:es|ed)|stirr?(?:s|ed)|put(?:s)?|packed|raised|hung"),
         ("walks", r"walk(?:s|ed|ing)?|(?:went|goes)(?! (?:red|pale|white|green|dark|out|cold|quiet|black|wrong|mad|still|wild|by|bang)\b)|c[ao]mes?|stepp?(?:s|ed)|left|leaves|march(?:es|ed)|wander(?:s|ed)|cross(?:es|ed)|climbed out|set off|follow(?:s|ed)")]
# The same for an animal or a thing.
MOVED = [("knocks at the door", r"knock(?:s|ed) (?:at|on)|r[ai]ngs? the (?:door)?bell"), ("explodes", r"explod(?:es|ed)|bursts?|blew up|blows up"), ("flies in", r"fl(?:ew|ies|y|own|uttered|utters)|swoop(?:s|ed)|soar(?:s|ed)|landed"),
         ("floats away", r"rose|rises|float(?:s|ed)|drift(?:s|ed)|sail(?:s|ed)|sw(?:am|ims)|blew away"), ("grows", r"gr[eo]w(?:s|n)?|swell(?:s|ed)|bigger|widened"), ("shrinks", r"shr[aiu]nks?|smaller"), ("melts", r"melt(?:s|ed)"),
         ("breaks", r"br[eo](?:ak|ke)(?:s|n)?|crack(?:s|ed)|shatter(?:s|ed)|snapp(?:ed)|split|torn?|tore"), ("splashes", r"splash(?:es|ed)|spill(?:s|ed)|dripp?(?:s|ed)|leak(?:s|ed)|poured|rained"), ("burns", r"burn(?:s|ed|t)?|smoke[sd]?|caught fire"),
         ("glows", r"glow(?:s|ed)?|sh[io]n(?:e|es|ed)|lit|lights? up|flicker(?:s|ed)|sparkle[sd]|blink(?:s|ed)"), ("swallows", r"swallow(?:s|ed)|gobble[sd]|ate|eats|(?:took|takes) a bite"), ("climbs on", r"climb(?:s|ed)"), ("grabs", r"gr[ae]bb?(?:s|ed)|st[oe](?:le|als)|snatch(?:es|ed)|t(?:ook|akes)"),
         ("chases", r"chase[sd]"), ("follows", r"follow(?:s|ed)"), ("hides", r"hid(?:es|ing)?|crept|sneaks?|sneaked|disappeared"), ("falls", r"f[ea]ll(?:s|en)?(?! asleep)|dropp?(?:s|ed)|tumble[sd]|slid|slipped"), ("jumps", r"jump(?:s|ed)|leap(?:s|ed|t)|hopp?(?:s|ed)|sprang|pushed|bounce[sd]"),
         ("spins", r"sp[iu]ns?|turned round|danc(?:es|ed)|whirl(?:s|ed)|rolled"), ("shakes", r"shook|shakes|trembl(?:es|ed)|rattle[sd]|shiver(?:s|ed)|wobble[sd]|humm?(?:s|ed)|nodded|sneezed"), ("waves", r"wave[sd]"),
         ("runs", r"r[au]n(?:s|ning)?|r[ao]ce[sd]|r[ou]shed|hurried|came|went(?! (?:dark|out|cold|quiet|black))|walked|trotted|drove|limped|crawled|marched|wandered|left"), ("talks", rf"{SAYS}|barked|sang|howled|whistled|quacked")]
FELT = [("scared", r"afraid|scared|terrified|scream\w*|trembl\w*|frightened|fled|in the dark"), ("angry", r"angry|angrily|furious\w*|slammed|growled|shouted|yelled|stamped"), ("sad", r"cried|cry|crying|tears?|wept|sobbed|sad|sadly|lonely|sighed|missed"),
        ("happy", r"laugh\w*|smil\w+|grinn\w+|happy|happily|glad|cheered|danced|hugged|warm bread|at last"), ("surprised", r"suddenly|gasp\w*|stared|surpris\w+|could not believe|to (?:his|her|their) surprise"), ("tired", r"tired|yawn\w*|exhausted|asleep|slept"),
        ("proud", r"proud\w*|won|first prize"), ("embarrassed", r"blush\w*|ashamed|embarrass\w*|sorry"), ("disgusted", r"stank|disgust\w*|yuck")]
SETS_IN = {"calm": "calm", "curious": "surprised", "upbeat": "happy", "tense": "scared", "sad": "sad"}  # The face for a mood, if nothing else says how somebody feels.
ANSWERS = {"angry": "scared", "scared": "surprised", "sad": "sad", "happy": "happy", "proud": "happy", "embarrassed": "surprised", "surprised": "surprised"}  # How the other one looks then.
SOUNDS_LIKE = [("CRASH!", r"crash\w*|smash\w*|shatter\w*"), ("BANG!", r"bang\w*|slamm\w*"), ("BOOM!", r"boom\w*|thunder\w*|explod\w*|burst"), ("SPLASH!", r"splash\w*"), ("KNOCK!", r"knock(?:s|ed|ing)"), ("CRACK!", r"crack\w*|snapped"), ("RING!", r"rang")]
SCENERY = set("eye tear wing heart tooth brain bone world earth snow snowflake rain cloud wind sun moon door window water sea fire house cooking head hand foot finger ear nose hair leg arm".split())  # Named in passing in nearly every story. As a big picture in the middle of the room they only confuse.
LIKE = re.compile(r"\b(?:as \w+ as|like|than) (?:an?|the|his|her|two) (?:\w+ )?\w+", re.I)  # Flat as a plate: there is no plate.
KINDS = [("old woman", r"old woman|grandmother|grandma|granny"), ("old man", r"old man|grandfather|grandpa"), ("girl", r"girl|daughter|granddaughter"), ("boy", r"boy|son|grandson"), ("woman", r"sister|mother|mom|aunt|queen|woman|wife|witch|princess|lady|mrs|miss"),
         ("man", r"father|dad|uncle|king|man|husband|brother|prince|mr")]
OTHER = {"man": "woman", "old man": "old woman", "boy": "girl"}
COMES = re.compile(r"\b(?:c[ao]mes? (?:in|into|back|home|running|along|out|up|round|through|down)|enter(?:s|ed)|arriv(?:es|ed)|appear(?:s|ed)|(?:walk|stepp?|ran|run|rush|burst|hurri?|climb|crept|marche?)(?:s|es|ed)? (?:in|into|through the door|inside)|joined|turned up|showed up|returned)\b", re.I)
GOES = re.compile(r"\b(?:(?:left|leaves)(?= (?:the (?:house|room|village|shop|town|kitchen|castle|ship|cave|farm|school)|home|without|at (?:once|dawn|night)|for)\b| ?[.,;!]|$)|(?:went|goes|walk(?:s|ed)|r[au]ns?|hurried|rushed|drove|rode|flew|sailed|crept|limped|marched|stormed) (?:away|off|out|home)|set off|disappeared|fled)\b", re.I)
GONE = re.compile(r"\b(?:was|were|is|are|had) (?:\w+ )?(?:gone|missing|disappeared|vanished)\b", re.I)
LATER = re.compile(r"^\W*((?:the )?(?:next|following|same|that|one) (?:morning|day|night|evening|afternoon|week|year|spring|summer|autumn|winter)|(?:an hour|two hours|a week|days|weeks|years|a year|a month|months) later|at (?:noon|midnight|dawn|sunset|night)|in the (?:morning|evening|night)|by (?:morning|evening|noon|nightfall))\b", re.I)
TONES = [("tense", r"\b(storm|scream\w*|dark|fire|fell|broke\w*|gone|lost|stuck|run|ran|danger\w*|too late|shook|cold|afraid|closed|locked|crash\w*)\b"), ("sad", r"\b(cried|tears|alone|lonely|empty|sad\w*|wept|died|goodbye|nobody|missed)\b"),
         ("upbeat", r"\b(laugh\w*|smil\w*|danced?|cheer\w*|warm|together|sang|won|hug\w*|home|party|wedding|bright)\b"), ("curious", r"\b(found|strange|door|key|map|secret|wonder\w*|opened|light|letter|suddenly|heard|egg|what)\b")]
ONLY_THINGS = {"breaks", "burns", "melts", "explodes", "glows", "shrinks"}  # "The curtain tore, and he fell": the mouse does not break.
TALKING = {"stands", "points", "laughs", "cries", "cheers", "shakes", "thinks", "calls", "sits down", "gives", "is stuck", "hides", "panics"}  # What one can do and still be seen speaking.
PLAIN = {"stands", "points", "laughs", "cries", "cheers", "shakes", "thinks"}  # What needs nothing beside it.
GENTLE = {"sits", "glows", "shakes", "jumps"}  # What a thing may do although the line does not say so. A jar that explodes in the picture only is a mistake.
LIVELY = GENTLE | {"runs", "waves", "hides", "follows", "spins", "talks", "flies in"}


def cost(line):
    """Seconds that a line takes."""
    return len(line["say"].split()) / shorts.PACE + shorts.GAP


def first_of(table, text):
    """(what a table finds first in a text, the word that says so), or two empty texts. What is said not to happen does not count."""
    best = None
    for rank, (what, sign) in enumerate(table):
        for found in re.finditer(rf"\b(?:{sign})\b", text, re.I):
            if re.search(r"(?:\b(?:not|never|nobody|cannot)|n't)(?: \w+)? $", text[:found.start()], re.I):
                continue
            if best is None or (found.start(), rank) < best[0]:
                best = (found.start(), rank), what, found[0]
            break
    return best[1:] if best else ("", "")


def number(value):
    """A whole number however a small model writes it: 3, 3.0, "3" or "line 3". None if there is none."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)) or value != value or value in (float("inf"), float("-inf")):
        return None
    found = re.search(r"-?\d{1,6}", value) if isinstance(value, str) else None
    return int(found[0]) if found else None if isinstance(value, str) else int(value)


def numbered(values, count):
    """Which of count lines each answer belongs to, from 1, or 0 for none. Small models count from 0, leave a number out or write the same one again and again, and then the order says it."""
    found = [number(v) for v in values]
    if 0 in found and None not in found and len(set(found)) == len(found):
        found = [n + 1 for n in found]
    if None not in found and len(set(found)) == len(found) and all(1 <= n <= count for n in found):
        return found
    if len(found) == count or None in found:
        return [n if n <= count else 0 for n in range(1, len(found) + 1)]
    return [n if 1 <= n <= count and n not in found[:at] else 0 for at, n in enumerate(found)]


def one_from(value, options):
    """The option that is meant, also as "The Captain", "captain." or "looks_closely", or ""."""
    if not isinstance(value, str):
        return ""
    if value in options:
        return value
    bare = lambda text: re.sub(r"^(?:the|an?) ", "", " ".join(re.sub(r"[_\"*.]", " ", text).lower().split()))
    return next((o for o in options if bare(o) == bare(value)), "")


def written(value, *none):
    """What was filled into a field, or "" for the ways of filling in nothing."""
    value = " ".join(value.split()).strip(" *_") if isinstance(value, str) else ""
    return "" if value.lower().strip(" .-()[]\"'") in ("", "none", "null", "n/a", "na", "nil", "empty", "nothing", "no", "undefined", "unknown", "string", "tbd", *none) else value


def yes(value):
    return value is True or isinstance(value, str) and value.strip().lower() in ("true", "yes")


def letters(name):
    """Without accents, for the keys of the film: they are made of plain letters, and Zo\u00eb is not Zo."""
    name = name.translate({0xdf: "ss", 0xf8: "o", 0xd8: "O", 0x142: "l", 0x141: "L", 0xe6: "ae", 0xc6: "Ae", 0x153: "oe", 0x111: "d", 0x131: "i"})
    return "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))


def capitals(text):
    """Every word with a capital. stories.capitals knows only the letters from A to Z, and makes Jos out of Jos\u00e9."""
    return {w for w in re.findall(r"(?<![^\W\d_])[^\W\d_]{2,}", text) if w[0].isupper() and w[1:].islower()}


def names(text):
    """As stories.names, but for every alphabet."""
    found = {m[1] for m in re.finditer(r"(?<=[\w,;]) ([^\W\d_]{2,})", text) if m[1][0].isupper() and m[1][1:].islower() and (text[m.start() - 1] in ",;" or text[m.start() - 1].islower())}
    return {n for n in found if not n.isascii() or len(n) == 2 and n not in STOP or stories.names(f"a {n}")}


def played(text):
    """A story written as a script, "TILDA: Watch me!", as one that is told. Everybody else here only knows quotation marks."""
    row = re.compile(r"[ \t]*(?:[-\u2022] )?([^\W\d_][\w.' -]{0,28}?) ?(?:\([^)\n]*\))? ?: *(?:\([^)\n]*\))? *(\S.*)")
    found = [m for line in text.split("\n") if (m := row.fullmatch(line)) and len(m[1].split()) < 4 and all(w[0].isupper() for w in m[1].split()) and not re.fullmatch(ABOUT_IT, m[1], re.I)]
    lines = [line for line in text.split("\n") if re.search(r"\w", line)]
    if not (len(found) > 1 and (any(re.fullmatch("narrator|voice ?over", m[1], re.I) for m in found) or sum(m[1].isupper() for m in found) > 1 or len(found) > 2 and len(found) >= len(lines) / 2)):
        return text
    out = []
    for line in text.split("\n"):
        if re.match(r"\s*(?:(?:scene|act|int|ext)\b[^a-z]*(?:[:.].*)?$|[(\[] ?(?:music|sound|sfx|fade|cut|the end)\b)", line, re.I):
            continue
        if (m := row.fullmatch(line)) and any(m[1] == f[1] for f in found):
            name = " ".join(w.capitalize() for w in m[1].split()) if m[1].isupper() else m[1]
            say = re.sub(r"\([^)]*\)", "", m[2]).strip()
            if re.fullmatch("narrator|voice ?over", name, re.I):
                out.append(say)
            elif re.search(r"\w", say := " ".join(say.replace('"', "").split())):
                out.append(f'{name} said, "{say}"')
        else:
            out.append(re.sub(r"^\s*[(\[](.*)[)\]]\s*$", r"\1", line))
        out.append("")
    return "\n".join(out)


def tidy(text):
    """(title, paragraphs) of a story in any shape: from a file, from the chat, or written by a model."""
    text = re.sub(r"<think>.*?</think>|^[ \t]*```.*$", "", text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n"), flags=re.S | re.M if "<think>" in text else re.M)
    text = re.sub(r"^\s*(?:sure|certainly|of course|here(?:'s|\u2019s| is| are))\b[^\n]{0,120}:[ \t]*\n|\n[ \t]*(?:I hope (?:you|this)|let me know|would you like me|feel free)\b[^\n]*\s*$", "", text, flags=re.I)  # What a model says around a story.
    text = re.sub(r"^[ \t]*[\u2014\u2013] ?([^\u2014\n]+?)(?: ?\u2014 ?([^\u2014\n]*?)(?: ?\u2014 ?(.*))?)?$", lambda m: f'"{m[1]}"' + (f" {m[2]}" if m[2] else "") + (f' "{m[3]}"' if m[3] else ""), text, flags=re.M)  # In Spain and France, a dash begins what somebody says.
    text = EMOJI.sub("", text).translate({0x3002: ". ", 0xff01: "! ", 0xff1f: "? ", 0xff0c: ", ", 0x300c: '"', 0x300d: '"', 0x2013: ", " if " \u2013 " in text else "-", 0x201c: '"', 0x201d: '"', 0x201e: '"', 0xab: '"', 0xbb: '"', 0x201a: "'", 0x2018: "'", 0x2019: "'", 0x2014: ", ", 0xa0: " "})
    text = re.sub(r"\*\*|__|(?m:^\s*(?:#+|>|\* \* \*|---+)\s*)|(?<!\w)[*_]|[*_](?!\w)", "", text)
    if '"' not in text:  # The British way.
        inside = r"(?:[^'\n]|(?<=\w)'(?=\w)|(?<=[sn])'(?= [a-z]))*?"
        text = re.sub(rf"(?<![\w'])'([^\W_a-z]{inside}[.,!?\u2026])'(?!\w)", r'"\1"', text)
        text = re.sub(rf"(?<![\w'])'([^\W_a-z]{inside}\w)'(,?)(?= (?:(?:{SHORTENED}|[\w'-]+) ){{0,3}}?{SAYS}\b)", r'"\1,"', text)
        text = re.sub(rf"(?<=[,.!?] )'([^\W_]{inside}[.,!?\u2026])'(?!\w)", r'"\1"', text) if '"' in text else text
    text = re.sub(rf"(?<=\w)\",?(?= (?:(?:{SHORTENED}|[\w'-]+) ){{0,3}}?{SAYS}\b)", ',"', re.sub(r'^([ \t]*"[^"\n]*\w)",', r'\1,"', text, flags=re.M))  # "Come in", said Tom.
    text = re.sub(r'",(?: ?,)+', ',"', re.sub(r",(?: ?,)+", ",", text))
    paragraphs, title = [], ""
    if named := re.search(r"^[ \t]*title: *(.*\w.*)$", text, re.I | re.M):
        title, text = named[1].strip(' "'), text.replace(named[0], "", 1)
    text = played(re.sub(rf"^[ \t]*(?:{ABOUT_IT}): *(?:\S.*)?$", "", text, flags=re.I | re.M))
    text = re.sub(r"^[ \t]*(?:[-\u2022]|\d{1,3}[.)]) (.*)$", lambda m: m[1] if re.search(r"[.!?\"':,;\u2026]\s*$", m[1]) else "\n", text, flags=re.M)  # A list of names is no story.
    for block in re.split(r"\n\s*\n", text):
        for line in re.split(r"(?<=[.!?\"':])[ \t]*\n", block):  # A line that ends in the middle of a sentence goes on in the next one.
            line = " ".join(line.split()).replace(" , ", ", ")
            if not re.search(r"\w", line):
                continue
            if len(line.split()) < 10 and not re.search(r"[.!?\"':,;\u2026]$", line) or re.fullmatch(r"\W*(the end|(chapter|part|scene) \w+(: [^.!?\"]*)?)\W*", line, re.I):
                title = title or line if not paragraphs and not re.match(r"(chapter|part|scene) ", line, re.I) else title
                continue
            paragraphs.append(line)
    return title, paragraphs


def halves(say, most=TELLS_MOST):
    """A long sentence in two or more lines, cut where one takes a breath."""
    words = say.split()
    if len(words) <= most:
        return [say]
    cuts = []
    for found in re.finditer(rf"(?<=[,;:]) | (?={JOIN})", say):
        before, after = len(say[:found.start()].split()), len(say[found.end():].split())
        if before >= 4 and after >= 4:
            cuts.append((abs(before - after) - 3 * bool(re.match(JOIN, say[found.end():], re.I)) - 2 * (say[found.start() - 1] in ",;:"), found))
    if not cuts:
        if len(words) <= most * 1.6:
            return [say]
        middle = min(range(4, len(words) - 3), key=lambda n: abs(n - len(words) / 2) - 3 * bool(re.fullmatch(r"and|to|in|on|with|from|at|for|into|of|by|or", words[n], re.I)))  # Somebody who writes without any commas. Else one picture would stay for half a minute.
        return [*halves(" ".join(words[:middle]), most), *halves(" ".join(words[middle:]), most)]
    found = min(cuts, key=lambda c: c[0])[1]
    head, tail = say[:found.start()].rstrip(), say[found.end():]
    return [*halves(head if head[-1] in ",;:" else f"{head},", most), *halves(tail, most)]


def spoken(say):
    """What somebody says, in lines that are not too long."""
    out = []
    for sentence in shorts.split_script(say):
        if out and len(f"{out[-1]} {sentence}".split()) <= SAYS_MOST:
            out[-1] += f" {sentence}"
        else:
            out += halves(sentence, SAYS_MOST + 2)
    return out


class Play(cartoon.Cartoon):
    """Films one story. given is the story, if there is one already."""

    passages = ()  # Its dreams, memories and legends, each in a style of its own; see elements.py.
    foreign, part = False, None  # part: which part of a series this is, and how everybody in it looks and sounds; see series.py.
    given, title, ending, narrator, toon, fresh = "", "", "The end.", "heart", True, 0  # Drawn, and with the pictures that are there: painting everybody anew would take longer than all the rest.

    def __init__(self, box, ask, judge, temp):
        super().__init__(box, ask, judge, temp)
        self.model, self.ask, self.calls = ask, self.answer, 0  # calls: how often the model was asked.
        self.who, self.props, self.scenes, self.said, self.plans, self.text, self.there = {}, [], [], [], {}, "", {}
        self.turned = None
        self.board = None  # How one thing in his own story leads to the next; see chain.py.
        self.asked, self.odd, self.deaf, self.lost, self.mended, self.heard_so_far = [], [], 0, "", [], []  # For how-it-was-written.txt: every question, what was thrown away, and the connection to the model.

    def answer(self, role, request, shape=None, *more, **how):
        """Every question to the model comes through here. What is seen during a line is chosen for a whole scene at once, so Cartoon.direct, which
        asks line by line, gets its answers from that. The first line of a scene asks for the scene, so the film can be watched while it is made."""
        if shape and self.said and "a_picture" in shape["required"]:
            number = re.findall(r"^Line (\d+): ", request, re.M)
            return self.choice(min(int(number[-1]) if number else 1, len(self.said)) - 1)
        if self.deaf >= DEAF:  # Every try would only cost time.
            raise RuntimeError(self.lost)
        self.calls += 1
        began, what = time.monotonic(), next((w for sign, w in ASKED.items() if shape and sign in shape.get("properties", ())), "a drawing" if shape else "a text")
        try:
            made = self.model(role, request, shape, *more, **how)
        except (llm.ModelError, OSError) as exc:  # The engine broke off, or the graphics card is full. The rest of the film can do without.
            self.deaf, self.lost = self.deaf + 1, str(exc)
            self.asked.append((what, time.monotonic() - began, f"NO ANSWER. {exc}"))
            self._go_on()
            raise RuntimeError(self.lost) from exc
        except (RuntimeError, ValueError, LookupError, TypeError) as exc:
            self.asked.append((what, time.monotonic() - began, f"NOT USABLE. {exc}"))
            raise
        self.deaf = 0
        self.asked.append((what, time.monotonic() - began, " ".join((made if isinstance(made, str) else json.dumps(made, ensure_ascii=False, default=str)).split())))
        return made

    def fill(self, request, shape, role=ROLE, steady=True):
        """What the model fills in, or {} if nothing usable comes. Everything here goes on without it."""
        self._go_on()
        try:
            made = self.ask(role, request, shape, steady=steady)
        except (RuntimeError, ValueError, LookupError, TypeError):
            self._go_on()  # Stopped by the user is not the same as broken.
            return {}
        return made if isinstance(made, dict) else {}

    def make(self, idea, seconds, voice, *more, **other):
        self.known(voice, "auto")  # Now, and not when everything is written.
        self.narrator = voice  # Nobody in the story may sound like the one who tells it.
        try:
            return super().make(idea, seconds, voice, *more, **other)
        except Exception as exc:
            if self.box.stopping.is_set() or not self.asked or self.box.private:
                raise
            folder = self.box.folder / "Shorts"  # Else nobody could find out afterwards what went wrong.
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "how-it-was-written (no film).txt").write_text(self.report_of(self.heard_so_far, "".join(traceback.format_exception(exc)[-8:])), encoding="utf-8")
            raise shorts.ShortError(f"{str(exc).rstrip('. ') or type(exc).__name__}. What happened until then stands in {folder / 'how-it-was-written (no film).txt'}.") from exc

    # 1. The story

    def story(self, idea, seconds):
        self.box.tell("1. Reading the story." if self.given else "1. Thinking up a story.")
        self.crew()
        self.mended = []
        if self.box.private:
            self.book.file = self.temp / "sketchbook.json"
        given = self.given.strip()
        if given and len(given.split()) < 25 and len(shorts.split_script(given)) < 4:  # That is no story yet, but an idea.
            idea, given = f"{idea}. {given}" if idea.strip() and idea.strip() not in given else given, ""
        time = seconds - 3  # The end takes as long.
        if not given:
            teller = stories.Teller(self.box, self.ask)
            given = teller.film(idea, max(50, round(time * shorts.PACE * .92)), self.kept_wishes)
            self.board, self.turned = teller.chain, teller.turned
        self.title, paragraphs = tidy(given)
        if not paragraphs and self.lost and not self.given.strip():
            raise shorts.ShortError(f"The model did not answer, so there is no story: {self.lost}")
        if not paragraphs:
            raise shorts.ShortError("There is no story in that. Give a text with some sentences in it, or an idea for one.")
        if len(" ".join(paragraphs).split()) > LONGEST:
            kept = []
            while paragraphs and len(" ".join([*kept, paragraphs[0]]).split()) <= LONGEST:
                kept.append(paragraphs.pop(0))
            paragraphs = kept or [" ".join(paragraphs[0].split()[:LONGEST])]
            self.notes.append(f"The story is too long for one film, so only its first {LONGEST} words were used. For the rest, give me the next part in a file of its own.")
        self.text = "\n".join(paragraphs)
        words = re.findall(r"[^\W\d_]+", self.text.lower())
        self.foreign = len(words) > 20 and sum(w in ("the", "and", "a", "to", "was", "he", "she", "it", "of", "in", "is", "you", "i", "they", "on", "her", "his") for w in words) < .1 * len(words)
        if self.foreign:
            self.notes.append("The story does not seem to be in English. The voices read everything as if it were English, and he understands less of it. A translation into English makes a better film.")
        self.meet()
        units = self.turns(paragraphs)
        self.scenes = self.cut(units, max(2, min(8, round(seconds / 13))))
        if self.part and self.scenes:
            self.scenes[0]["caption"] = f"Part {self.part['number']}"
            if self.part["number"] < self.part["of"]:
                self.ending = "To be continued."
        self.topic = self.title or self.topic
        self.heard_so_far = self.script(units, time)
        if not self.overall:  # A film that is a watercolor from beginning to end has no other style for its dreams.
            own = {**{s["id"]: s for s in styles.own(self.box.home)}, **(self.part.get("own", {}) if self.part else {})}  # In a series also one that is forgotten by now.
            self.passages = elements.passages(self.heard_so_far, lambda request, row, most: self.fill(request, form(passages=rows(form(**row), 1, most))).get("passages"), self.part.get("looks") if self.part else None, own)
            self.kept = {p["style"]: own[p["style"]] for p in self.passages if p["style"] in own}
            if self.part:
                self.part.setdefault("own", {}).update(self.kept)
            for passage in self.passages:
                for line in self.heard_so_far[passage["first"]:passage["last"] + 1]:
                    line["look"] = passage["style"]
        return self.heard_so_far

    # Who is in it

    def names(self):
        """Those with a name in the story, the most frequent first. Also those whose name only ever begins a sentence."""
        found = names(self.text) | {n for n in capitals(self.text) if len(re.findall(rf"\b{n}\b", self.text)) > 1}
        good = [n for n in found if n not in STOP and names(f"a {n}") and not re.search(rf"\b{n.lower()}\b", self.text)
                and len(re.findall(rf"\b{n}\b", self.text)) > len(re.findall(rf"\b(?:in|to|from|at|near|of|through|across|on) {n}\b", self.text))]  # Paris is nobody.
        return sorted(good, key=lambda n: (-len(re.findall(rf"\b{n}\b", self.text)), self.text.find(n)))

    def about(self, names):
        """The sentences in which somebody is named."""
        return " ".join(s for s in shorts.split_script(self.text) if any(self.at(n, s) for n in names))

    @staticmethod
    def at(name, text):
        """Where a name is in a text, as a match, or None. "Will" is somebody and "will" is not."""
        return re.search(rf"\b{re.escape(name)}\b", text, 0 if name[:1].isupper() else re.I)

    def called(self, name):
        """How the story writes a name that a model filled in: "Capt. Rosa", "MIA" and "Mia (the girl)" are Rosa and Mia. "" if nobody in it is called anything like it."""
        name = re.sub(r"\([^)]*\)|,.*", "", written(name).translate({0x2019: "'", 0x2018: "'"})).strip(" .\"'")
        words = re.sub(r"^(?:(?:the|an?|his|her|my) )+", "", name, flags=re.I).split()
        for size in range(len(words), 0, -1):
            parts, found = [" ".join(words[at:at + size]).strip(" .\"'") for at in range(len(words) - size, -1, -1)], []
            for part in parts:
                if not re.search(r"[^\W\d_]{2}|^[^\W\d_]$", part) or part.lower().strip(".") in TITLES and len(words) > 1 or size < len(words) and part.endswith("'s"):  # "Rosa's brother" is not Rosa.
                    continue
                at = [m[0] for m in re.finditer(rf"(?<!\w){re.escape(part)}(?!\w)", self.text, re.I)]
                if at:
                    found.append(part if part in at and part[0].isupper() else next((a for a in at if a[0].islower()), at[0]))  # "The Captain" is the captain, but mia is Mia.
            if found:
                best = next((f for f in found if f[0].isupper()), found[0])
                return re.sub(r"^(?:[^\W\d_]+ )+?(?=[A-Z\u00c0-\u00de])", "", best) if best[0].islower() else best  # "grandfather Otto" is Otto.
        return ""

    def kind(self, name, made=""):
        """man, woman, boy ...: what the model says, unless the story itself says it: "her sister Nell", or she all the time and never he."""
        near = f"{name} " + " ".join(" ".join(g or "" for g in m.groups()) for m in re.finditer(rf"(?:(\w+) )?\b{re.escape(name)}\b(?:,? (?:(?:was|is) )?(?:the|an?|his|her|my) ((?:\w+ )?\w+))?", self.text))
        kind = next((k for k, sign in KINDS if re.search(rf"\b(?:{sign})\b", near, re.I)), "")
        if kind and (made not in folk.IS or made in ("animal", "thing") or (made in folk.SHE) != (kind in folk.SHE)):
            made = kind
        he, she = self.sexes(name)
        if made in folk.IS:
            others = [self.sexes(n) for n in self.names() if n != name]  # Once is enough if nobody else can be meant. "Ben gave her the key" says nothing about Ben.
            if not kind and (she > any(o[1] for o in others) and not he and made not in folk.SHE and made in OTHER or he > any(o[0] for o in others) and not she and made in folk.SHE):
                return OTHER.get(made) or next(k for k, v in OTHER.items() if v == made)
            return made
        return ("girl" if she > he else "boy") if re.search(r"\blittle\b", near, re.I) else ("old " if re.search(r"\bold\b", near, re.I) else "") + ("woman" if she > he else "man")

    def sexes(self, name):
        """How often the story says he and she in the sentences with this name and the ones right after them."""
        told = re.sub(r'"[^"]*"', "", self.text)
        others = "|".join(n for n in capitals(told) - STOP - {name, "He", "She"}) or "$^"  # "Ida pointed at Ben, who held his trousers" says nothing about her.
        close = " ".join(m[0] for m in re.finditer(rf"\b{re.escape(name)}\b(?:(?!\b(?:{others})\b)[^.!?\n])*[.!?]?(?: (?:He|She)\b)?", told))
        return len(re.findall(HE, close, re.I)), len(re.findall(SHE_, close, re.I))

    def meet(self):
        """Everybody who plays in it, with one look and one voice for the whole film. The most important part of what the model does here is to say who an animal is, and how everybody looks."""
        self.box.tell("1. Meeting the people in it.")
        self.who = {}
        given = re.findall(r"\b(?:call|called|calls|name|named) (?:you|him|her|it) ([A-Z]\w+)", self.text)
        named, text = list(dict.fromkeys([*self.names(), *(n for n in given if len(re.findall(rf"\b{n}\b", self.text)) > 2)])), {"type": "string", "maxLength": 80}
        person = form(a_name=text, b_is=folk.IS, c_what=text, d_looks=text, **folk.SHORT)
        made = self.fill(f"{WHO.format(parts=PARTS, people=PEOPLE, props=PROPS)}\n\nThe story:\n{self.text}" + (f"\n\nThese are named in it: {', '.join(named[:PARTS])}." if named else ""),
                         form(people=rows(person, 1, PARTS), things=rows(text, 0, PROPS)))
        looks, fixed, found, me = {}, {}, [], ""
        old = self.part["cast"] if self.part else {}
        for name in [n for n in old if self.at(n, self.text)]:  # Whoever is known from an earlier part is not chosen again.
            found.append({**old[name]["row"], "a_name": name, "known": old[name]["is"]})
        for row in made["people"] if isinstance(made.get("people"), list) else []:
            if not isinstance(row, dict):
                continue
            name, kind = written(row.get("a_name"), "nobody", "narrator", "the narrator"), one_from(row.get("b_is"), folk.IS)
            if name.lower() in ("i", "me", "you", "myself", "the narrator (i)"):
                me = me or kind
                continue
            both = [self.called(n) for n in re.split(r" (?:and|&) |, ", name)] if not self.at(name, self.text) else []
            whole = both if len(both) > 1 and all(b[:1].isupper() for b in both) else [self.called(name)]  # "Tim and Hana" in one row are two.
            if not any(whole):
                self.odd.append(f'"{name or row}" was thrown out of the people, because the story does not name them.')
            found += [{**row, "a_name": n, "b_is": kind} for n in whole if n and not any("known" in r and (self.at(n, r["a_name"]) or self.at(r["a_name"], n)) for r in found)]
        spoke = r"|".join([rf'" ?(?:{SAYS} (?:\w+ ){{0,2}})?{{0}}\b', rf"\b{{0}} (?:\w+ )?{SAYS}"])
        more = []
        for name in [n for n in named if not (self.foreign and re.search(r"\b(?:der|das|und|ist)\b", self.text)) or re.search(spoke.replace("{0}", n), self.text)]:  # German writes more than names with a capital. Whom it forgot although they speak or are named again and again.
            if not any(self.at(name, str(r.get("a_name"))) for r in found) and (len(re.findall(rf"\b{name}\b", self.text)) > (2 if found else 1) or re.search(spoke.replace("{0}", name), self.text)):
                if first := self.same_as(name, found):  # "Then I will call you Winter," said Marta to the stranger.
                    first["also"] = [*first.get("also", []), name]
                    continue
                what = re.search(rf"\b{name},? (?:was |is )?(?:the|an?) (?:\w+ )??({'|'.join(silent.EYES)})\b", self.text)
                more.append({"a_name": name, **({"b_is": "animal", "c_what": what[1]} if what else {})})
        found += more
        for row in found:  # Bolo the bear is no man, whatever the model says.
            if what := re.search(rf"\b{re.escape(row['a_name'])},? (?:was |is )?(?:the|an?) (?:\w+ )??({'|'.join(silent.EYES)})\b(?! \w+(?:er|or|man)\b)", self.text):
                row.update(b_is="animal", c_what=what[1])
        for heard in re.finditer(rf'" ?{SAYS} (?:the|an?|his|her) (?:\w+ )?(\w+)\b|\b[Tt]he (?:\w+ )?(\w+) {SAYS}, "', self.text):  # An animal or a thing that speaks and was forgotten, or was put among the things.
            word = heard[1] or heard[2]
            if (word in silent.EYES or word in map(str, made["things"] if isinstance(made.get("things"), list) else []) or re.fullmatch(TALKERS, word)) and not any(re.search(rf"\b{word}\b", f"{r['a_name']} {r.get('c_what')}", re.I) for r in found) and not any(re.search(rf"\b{n},? (?:was |is )?(?:the|an?) (?:\w+ )?{word}\b", self.text) for n in named):
                found.append({"a_name": word, "b_is": "animal" if word in silent.EYES else "thing", "c_what": word})
        if not found:  # A story without a name in it, and no answer: whoever is spoken of most.
            animals = [n for n in realistic.heard(self.text) if n in silent.EYES and len(re.findall(rf"\b{n}\b", self.text, re.I)) > 1][:2]
            people = [w for w in ("boy", "girl", "man", "woman", "king", "queen", "farmer", "witch", "knight", "grandmother", "child") if re.search(rf"\bthe {w}\b", self.text, re.I)][:2]
            found = [*({"a_name": n, "b_is": "animal", "c_what": n} for n in animals), *({"a_name": n, "b_is": "girl" if n == "child" else ""} for n in people)]
        told = re.sub(r'"[^"]*"?', "", self.text)
        if len(re.findall(r"\bI\b", told)) > 2 or re.search(rf'" ?I {SAYS}\b|\bI {SAYS},? "', self.text):  # Somebody tells it about themselves.
            self.who["you"] = {"names": ["I"], "is": me if me in folk.IS[:6] else "man", "alive": False}
        elif len(yours := re.findall(r"\byou\b", told, re.I)) > 2 and 2 * len(yours) > len(shorts.split_script(told)):  # Or about whoever listens.
            self.who["you"] = {"names": ["you"], "is": me if me in folk.IS[:6] else "man", "alive": False}
        for row in found:
            name = row["a_name"]
            last = name.split()[-1]
            if any(name in w["names"] for w in self.who.values()):
                continue
            if "you" in self.who and re.search(rf"\b(?:my name is|I am|I'm|call me|calls me|called me) {re.escape(name)}\b", self.text):
                self.who["you"]["names"].append(name)
                continue
            kin = next((k.split() for k in KIN if {name.lower(), folk.plain(written(row.get("c_what")))} & set(k.split())), [])
            if name.lower() in kin and (same := next((w for w in self.who.values() if w.get("kin") == kin), None)):
                same["names"].append(name)
                continue
            if len(self.who) >= PARTS:
                self.odd.append(f"{name} has no place in the film: more than {PARTS} parts.")
                continue
            what, proper = folk.plain(letters(written(row.get("c_what")))).split(" ")[-1], name[0].isupper()
            kind = row["known"] if "known" in row else row.get("b_is") if row.get("b_is") in ("animal", "thing") else self.kind(name, row.get("b_is", ""))
            others = [n for w in self.who.values() for n in w["names"]]
            also = [n for n in dict.fromkeys([name, *([last] if last[0].isupper() else []), *([name.split()[0]] if proper and name.split()[0].lower().strip(".") not in TITLES else []), *row.get("also", [])]) if n not in others
                    and (n == name or not any(r is not row and n in r["a_name"].split() and r["a_name"] != n for r in found))]  # Two people are called Anna, so Anna alone is neither.
            if len(name.split()) > 1 and (title := name.split()[0].lower()) in ("captain", "doctor", "king", "queen", "prince", "princess", "professor", "detective", "officer", "wizard", "witch") and title not in others \
                    and not any(r is not row and re.search(rf"\b{title}\b", f"{r['a_name']} {r.get('c_what')}", re.I) for r in found) and re.search(rf"\b{title}\b", self.text, re.I):
                also.append(title)
            if what and what not in others and not any(re.search(rf"\b{what}\b", str(r.get("c_what", "")), re.I) for r in found if r is not row) and what not in also and what not in cartoon.PLACES and re.search(rf"\b(?:the|her|his|my) (?:\w+ )?{re.escape(what)}\b(?!')", self.text, re.I):
                also.append(what)  # "Mara" is "the baker" two lines later.
            also += [n for n in dict.fromkeys(m[0] for m in re.finditer(rf"\b(?:{'|'.join(kin)})\b", self.text, re.I)) if n not in (*also, *others) and not any(self.at(n, r["a_name"]) for r in found if r is not row)] if kin else []
            if kind in ("animal", "thing"):
                key = folk.plain(what or letters(name))
                if key in self.who or key in (*cartoon.PEOPLE, *cartoon.PLACES, *cartoon.SIZES) or not key:
                    key = folk.plain(f"{letters(name)} {what}")
                if key and key not in self.who:
                    self.who[key] = {"names": also, "is": kind, "alive": True, "looks": " ".join(str(row.get("d_looks", "")).split())[:80] or key, "what": what or key}
                continue
            if sum(not w["alive"] for w in self.who.values()) >= PEOPLE:
                self.odd.append(f"{name} has no place in the film: more than {PEOPLE} people.")
                continue
            key, said = folk.plain(letters(name)) or kind, f"{self.about(also)} {what}"
            role = folk.CALLED.get(key, key)
            there = None if proper and key not in self.folk.own and role not in ("grandma", "grandpa", "mom", "dad") else role if role in (*self.folk.ready, *self.folk.own) else None  # The user may have said once how Mara looks.
            key = there or (key if key not in (*cartoon.PEOPLE, *self.folk.ready, "narrator", "thing", "nothing") else f"{key} {what}".strip())
            key = next((k for k in (key, " ".join(letters(name).lower().split()[-2:]), f"{key} {what}", f"other {key}") if k not in self.who and k != "you"), "")  # The little red hen and the little red fox.
            if not key:
                continue
            self.who[key] = {"names": also, "is": kind, "alive": False, "what": what, "kin": kin}
            if not there:
                looks[key], fixed[key] = folk.made_up(row, kind, said), folk.told_look(said)
        if len(self.who) < 2 and "you" not in self.who and re.search(r'(?m)^"[^"]*"?\n"[^"]*"?$', self.text):  # Two talk, and at most one of them has a name.
            self.who["you"] = {"names": ["Somebody"], "is": "man", "alive": False}
            if len(self.who) < 2:
                self.who["friend"] = {"names": ["Somebody else"], "is": "woman", "alive": False}
        for key in looks:  # Newcomers have to look different from those who are known, and not the other way round.
            if known := old.get(self.who[key]["names"][0], {}).get("look"):
                looks[key], fixed[key] = dict(known), set(known)
        folk.told_apart(looks, fixed)
        looks.update({key: dict(known) for key in looks if (known := old.get(self.who[key]["names"][0], {}).get("look"))})
        self.folk.own.update(looks)  # Only for this film. Another story has another Mara.
        people = []
        for key, who in self.who.items():
            he, she = self.sexes(who["names"][0]) if who["alive"] else (0, 0)
            large, little = (re.search(sign, f"{key} {who.get('what', '')} {who.get('looks', '')}", re.I) for sign in (folk.LARGE, folk.LITTLE))
            people.append({"name": key, "age": "kid" if who["is"] in ("boy", "girl") else "old" if who["is"].startswith("old") else "adult", "size": ("big" if large else "small" if little else "") if who["alive"] else "",
                           "sex": ("woman" if she > he else "man" if he > she else "") if who["alive"] else "woman" if who["is"] in folk.SHE else "man"})
        spoken = {key: tuple(old[who["names"][0]]["voice"]) for key, who in self.who.items() if who["names"][0] in old}
        self.voicing = {**voices.cast([p for p in people if p["name"] not in spoken], self.narrator, [o["voice"][0] for o in old.values()]), **spoken}
        if self.part:
            for row in found:
                if (key := next((k for k, w in self.who.items() if w["names"][0] == row["a_name"]), None)) and row["a_name"] not in old:
                    old[row["a_name"]] = {"row": {k: v for k, v in row.items() if isinstance(v, str)}, "is": self.who[key]["is"], "look": looks.get(key), "voice": list(self.voicing[key])}
        self.folk.spoken = dict(self.voicing)
        self.props = [p for p in dict.fromkeys(folk.plain(written(t)) for t in (made.get("things") if isinstance(made.get("things"), list) else [])) if p and self.at(p.split()[-1], self.text) and p not in self.who][:PROPS]

    def same_as(self, name, found):
        """Who of those without a name gets this one later in the story, or None."""
        nameless = [r for r in found if r["a_name"][0].islower()]
        for row in nameless:
            if re.search(rf"\b{re.escape(row['a_name'])}(?:,? (?:who )?(?:was |is )?(?:named|called)|,) {name}\b", self.text):
                return row
        given = re.search(rf"\b(?:(?:call|called|name|named|calls|names) (?:you|him|her|it)|(?:my|his|her|its) name (?:is|was)|I am|I'm) {name}\b", self.text)
        before = [r for r in nameless if given and self.at(r["a_name"], self.text[:given.start()])]
        return before[0] if len(before) == 1 and self.text.find(name) >= given.start() - 60 else None

    def crew(self):
        super().crew()
        self.folk.file = self.temp / "people.json"  # Whoever is made up for a story stays in it.
        return self.folk

    def named(self, text):
        """Who is named in a text, in that order."""
        found = [(m.start(), -len(m[0]), key) for key, who in self.who.items() for n in who["names"] for m in re.finditer(rf"\b{re.escape(n)}\b", text, 0 if n[:1].isupper() else re.I)]
        out, end = [], 0
        for start, long, key in sorted(found):  # In "Anna Klein" there is no other Anna.
            if start >= end:
                out, end = [*out, key], start - long
        return list(dict.fromkeys(out))

    def meant_by(self, text, last):
        """Who does it when a sentence says only "he", "she" or "it", at its beginning or after a comma and an "and", before anybody is named. last: {she: who that was last}"""
        first = min((m.start() for who in self.who.values() for n in who["names"] if (m := self.at(n, text)) and not text[m.end():].startswith("'s")), default=len(text))
        for found in re.finditer(r"(?:^\W*(?:(?:at|in|on|by|for|after|before|one|that|every|the) (?:\w+ ){1,3})?|, |\b(?:and|but|so|then|when|because|until|as|while|now|at last|in the end|slowly|suddenly) )(he|she|it|they)\b", text, re.I):
            if found.start() < first and found[1].lower() in last:
                return last[found[1].lower()]
        return ""

    def note(self, keys, last):
        for key in keys:
            kind = self.who[key]["is"]
            if key == "you" and self.who[key]["names"][0] in ("I", "you"):  # Nobody calls themselves he.
                continue
            last["they"] = key
            if re.fullmatch(MANY, self.who[key]["names"][0], re.I):
                continue
            for word in ("she",) if kind in folk.SHE else ("it", "he", "she") if kind in ("animal", "thing") else ("he",):
                last[word] = key

    # What is told and what is said

    @staticmethod
    def tag(sentence, sure=False):
        """(who says it and how, what else happens in that sentence), or None if it is no "said Mara, and she laughed". sure: the comma before it, or its small letter, shows that it is one."""
        if found := TAG.match(sentence):
            return found[1], found[3] or ""
        if (found := HEAD.match(sentence)) and not NO_TAG.match(found[1]) and len(found[1].split()) < 9 and (sure or TAG.match(found[1])):
            return found[1], found[3] or ""
        return None

    @staticmethod
    def clear(quote, after):
        """Whether a sentence after a quote has to say who spoke: "Danke," fragte Emil."""
        return bool(re.search(r",\W*$", quote) or re.match(r"[ ,]*[^\W\d_]", after) and after.lstrip(" ,")[0].islower())

    def turns(self, paragraphs):
        """The story as lines: {"say", "who", "sure": whether the story says who speaks, "p": the paragraph}. Nothing is lost but "said Tom"."""
        units, last, talk, talked = [], {}, [], -9
        for p, paragraph in enumerate(paragraphs):
            pieces = [(bool(q), (q or t).strip()) for q, t in re.findall(r'("[^"]*"?)|([^"]+)', paragraph) if (q or t).strip()]
            joined = []
            for quoted, text in pieces:  # A word in quotation marks that nobody says: the sign with "Closed" on it.
                inside = text.strip('" ')
                if not inside:
                    continue
                if quoted and len(inside.split()) < 4 and not re.search(r"[.,!?\u2026-]$", inside) and not (joined and joined[-1][1].endswith((",", ":"))):
                    quoted, text = False, inside
                if joined and not quoted and not joined[-1][0]:
                    joined[-1] = False, f"{joined[-1][1]} {text}" if text[0] not in ".,;!?" else joined[-1][1] + text
                elif re.search(r"\w", text):
                    joined.append((quoted, text))
            told, here, skip = " ".join(t for q, t in joined if not q), "", False
            for i, (quoted, text) in enumerate(joined):
                after = shorts.split_script(joined[i + 1][1])[:1] if i + 1 < len(joined) and not joined[i + 1][0] else []
                if quoted:
                    who, sure = self.speaker(after[0] if after else "", joined[i - 1][1] if i else "", told, here, talk, last, p - talked == 1, text)
                    if who is None:  # "said the driver", and there is no driver in this film. So the narrator says it all.
                        units += [{"say": s, "who": "narrator", "sure": True, "p": p} for s in halves(f"{text.strip(chr(34) + ' ')} {after[0]}")]
                        here, skip = "narrator", True
                        continue
                    say = re.sub(r",$", ".", text.strip('" '))
                    if units and units[-1]["p"] == p and units[-1]["who"] == who != "narrator" and i > 1 and len(f"{units[-1]['say']} {say}".split()) <= SAYS_MOST and self.untagged(joined[i - 1][1], who, self.clear(joined[i - 2][1], joined[i - 1][1])) == "":
                        units[-1]["say"] = f"{units[-1]['say']} {say}" if say[0].isupper() else f"{units[-1]['say'].rstrip('.')}, {say}"
                    else:
                        units += [{"say": s, "who": who, "sure": sure, "p": p} for s in spoken(say)]
                    here, talked = who, p
                    if not talk or talk[-1] != who:
                        talk.append(who)
                    self.note([who] if who in self.who else [], last)
                    continue
                said = shorts.split_script(text)
                if skip:
                    said, skip = said[1:], False
                for n, sentence in enumerate(said):
                    if n == 0 and i and joined[i - 1][0]:
                        sentence = self.untagged(sentence, here, self.clear(joined[i - 1][1], sentence))
                    elif n == len(said) - 1 and i + 1 < len(joined) and (cut := self.tag(sentence.rstrip(",: "))) and not cut[1]:
                        self.note(self.named(sentence), last)
                        continue  # Tom said, "..."
                    if re.search(r"\w", sentence):
                        self.note(self.named(sentence)[::-1], last)
                        units += [{"say": s[0].upper() + s[1:] if k == 0 else s, "who": "narrator", "sure": True, "p": p, "goes_on": k > 0} for k, s in enumerate(halves(re.sub(r"[,:]$", ".", sentence)))]
        return self.in_turn(units)

    def in_turn(self, units):
        """Without a "said Tom" for many lines, two people take turns. Who speaks last is often named or spoken to, and then it is counted back from there."""
        said = []
        for p in dict.fromkeys(u["p"] for u in units):
            mine = [u for u in units if u["p"] == p]
            said.append((p, mine) if all(u["who"] != "narrator" for u in mine) and len({u["who"] for u in mine}) == 1 else None)
        for now, after in reversed(list(zip(said, said[1:]))):
            if now and after and after[0] - now[0] == 1 and not now[1][0]["sure"] and now[1][0]["who"] == after[1][0]["who"]:
                near = [o[1][0]["who"] for o in said if o and abs(o[0] - now[0]) < 6 and o[1][0]["who"] != after[1][0]["who"]] or [k for k in self.who if k != after[1][0]["who"]]
                for unit in now[1] if near else ():
                    unit["who"] = near[0]
        return units

    def spoken_to(self, say):
        """Who is called by name in what somebody says: "You came, Finn!" is not said by Finn."""
        return {key for key, who in self.who.items() if key != "you" for n in who["names"] if re.search(rf"(?:^\W*(?:(?:oh|hey|hello|hi|no|yes|well|dear|good \w+|thank you|thanks|come on|look|wait|but),? )?|, (?:dear |little |my )?){re.escape(n)}(?=[,!?]|\W*$)", say, 0 if n[0].isupper() else re.I)}

    def speaker(self, after, before, told, here, talk, last, goes_on, say=""):
        """(who says a sentence, whether the story says so). None if it is somebody who is not in the film."""
        lead, sure, to = shorts.split_script(before)[-1] if before else "", self.clear(say, after), self.spoken_to(say)
        cut = self.tag(after.lstrip(" ,.;-"), sure)
        for part, near in ((cut[0] if cut else "", True), (lead, lead.endswith((",", ":")))):
            if near and part:
                heard = re.match(rf"\W*(he|she|it|they) (?:\w+ly )?{SAYS}\b", part, re.I)  # "she told Lou": Lou only listens.
                if heard and (found := self.named(part)):
                    to = to | set(found)
                elif found := self.named(part):
                    return found[0], True
                if self.foreign and (found := re.search(r"\b(?:(er|il|\u00e9l|lui|hij|ele)|(sie|elle|ella|lei|zij|ela))\b", part, re.I)):
                    return last.get("he" if found[1] else "she") or here or self.other(talk) or next(iter(self.who), "narrator"), True
                if found := re.search(r"\b(he|she|it|they)\b", part, re.I):
                    if (who := last.get(found[1].lower())) in to and who:  # "You came, Ben," he said. Ben is not the one who says it.
                        who = next((k for k in reversed(talk) if k not in to), "") or next((k for k in self.who if k not in to), who)
                    if goes_on and not before and who and who == talk[-1] and (found[1].lower() == "he") != (self.who.get(self.other(talk), {"is": "girl"})["is"] in folk.SHE) and self.other(talk) in self.who and found[1].lower() in ("he", "she"):
                        who = self.other(talk)  # In a line of its own, he is the one who answers.
                    return (who or here or self.other(talk) or next(iter(self.who), "narrator")), found[1].lower() in last
                if re.search(r"\bI\b", part) and "you" in self.who:
                    return "you", True
                if re.search(rf"\b(?:the|an?|old|his|her|their) \w+|\b[A-Z][a-z]+\b", re.sub(rf"\b{SAYS}\b", "", part)) and part is not lead:
                    return None, True
        if here:  # Everything in one paragraph is said by the same one.
            return here, True
        if found := [k for k in self.named(told) if k not in to]:  # Tom shook his head. "..."
            return found[0], True
        if (who := self.meant_by(told, last)) and who not in to:
            return who, True
        others = [k for k in self.who if k not in to]
        if to and len(others) == 1:
            return others[0], True
        if talk and goes_on:
            who = self.other(talk)
            who = who if who and who not in to else next((k for k in others if k != talk[-1]), who or talk[-1])
            return who, len(set(talk[-4:])) == 2 or len(self.who) == 2 and len(set(talk)) == 2  # A new paragraph is somebody else.
        who = last.get("they") or next(iter(self.who), "narrator")
        return (who if who not in to or not others else others[0]), False

    @staticmethod
    def other(talk):
        """Who answers: the last one before the one who spoke just now."""
        return next((who for who in reversed(talk) if who != talk[-1]), "") if talk else ""

    def untagged(self, sentence, who, sure=False):
        """What is left of "said Mara, and she stirred it into the dough" when one hears who speaks."""
        sentence = sentence.lstrip(" ,.;:-")
        if (tag := self.tag(sentence, sure)) is None:
            return sentence[:1].upper() + sentence[1:]
        rest = tag[1]
        if len(rest.split()) < 3 or re.match(r"if\b", rest) or re.fullmatch(r"(?:the|an?|his|her|their|my|its) (?:[\w'-]+ ){0,3}[\w'-]+", rest) and not re.search(SAID_TOO, rest) or who not in self.who:  # "said Finn, the cabin boy"
            return ""
        starts = re.match(r"(he|she|it|they|I|you)\b", rest) or any((m := self.at(n, rest)) and not m.start() for w in self.who.values() for n in w["names"])
        name, be = self.display(who), "am" if self.display(who) == "I" else "are" if who == "you" else "is"
        if rest.startswith("who "):  # "said Nuri, who came every day"
            return f"{name} {rest[4:]}."
        if re.match(r"\w+ing\b", rest):  # "said Ben, holding the lamp"
            return f"{name} {be if re.search(NOW, tag[0]) else 'were' if name == 'You' else 'was'} {rest}."
        if starts or not re.match(r"\w+(?:ed|s|ew|ut|ook|ave|an|at|ood|ent|ell|id|aw|old|et|ot)\b", rest) or re.match(r"(?:his|its|this|as|the)\b", rest):
            return f"{rest[0].upper()}{rest[1:]}."
        return f"{name} {rest}."

    def display(self, who):
        name = self.who[who]["names"][0]
        return "You" if name == "you" else name if name[0].isupper() else f"The {name}"

    # Where it happens

    def listed(self, units, start=1):
        return "\n".join(f"{n}. " + ("" if u["who"] not in self.who else f"{self.display(u['who'])}: ") + u["say"] for n, u in enumerate(units, start))

    def cut(self, units, most):
        """The scenes: [{"place", "night", "mood", "caption", "from", "to"}], with the numbers of their lines."""
        self.box.tell("1. Finding the scenes.")
        places = [p for p in cartoon.PLACES if p not in ("nowhere", "inside the body")]
        shape = form(scenes=rows(form(a_first=int, b_place=places, c_night=bool, d_mood=MOODS, e_caption={"type": "string", "maxLength": 40}), 1, most))
        made = self.fill(f"{PLACE.format(most=most)}\n\nNow this story:\n{self.listed(units)}", shape).get("scenes")
        scenes, plain, before = [], self.by_hand(units), -1
        made = [(n, row) for row in made if isinstance(row, dict) and (n := number(row.get("a_first"))) is not None] if isinstance(made, list) else []
        zero = min((n for n, _ in made), default=1) == 0  # It counts from 0.
        for first, row in made:
            first -= not zero
            if not 0 <= first < len(units) or first <= before:
                continue
            before = first
            near = next(s for s in reversed(plain) if s["from"] <= first)
            scenes.append({"from": first if scenes else 0, "place": one_from(row.get("b_place"), places) or near["place"], "night": yes(row.get("c_night")),
                           "mood": one_from(row.get("d_mood"), MOODS) or near["mood"], "caption": self.card(row.get("e_caption"))})
        for jump in plain if scenes else []:  # "In the morning" begins a scene, also where the model saw none.
            if jump["caption"] and jump["from"] and jump["from"] not in [s["from"] for s in scenes]:
                near = max((s for s in scenes if s["from"] < jump["from"]), key=lambda s: s["from"])
                if following := next((s for s in scenes if s["from"] == jump["from"] + 1), None):
                    following["from"] = jump["from"]  # It was one line late.
                    following["caption"] = following["caption"] or jump["caption"]
                else:
                    scenes.append({**near, "from": jump["from"], "night": jump["night"], "caption": jump["caption"]})
                    scenes.sort(key=lambda s: s["from"])
        if not scenes:
            self.odd.append("There was no usable answer about the scenes, so words in the story decided them.")
        scenes = scenes or plain
        while len(scenes) > most:  # The shortest one becomes a part of the one before.
            at = min(range(1, len(scenes)), key=lambda n: ((scenes[n + 1]["from"] if n + 1 < len(scenes) else len(units)) - scenes[n]["from"]) * (1 if scenes[n]["place"] == scenes[n - 1]["place"] else 3))
            scenes.pop(at)
        for scene, later in zip(scenes, [*scenes[1:], {"from": len(units)}]):
            scene["to"] = later["from"]
        return scenes

    def card(self, text):
        """What can stand on the card at the beginning of a scene, or "". Somebody whom the story does not know cannot."""
        text = " ".join(re.sub(r"[\"#*_.]", " ", written(text)).split())
        if not re.search(r"\w{2}", text) or len(text) > CAPTION or text.lower() in ("none", "empty", "no caption", "nothing") or names(f"a {text}") - capitals(self.text) - STOP:
            return ""
        return text[0].upper() + text[1:]

    def by_hand(self, units):
        """The scenes as far as words tell them: a new one when a line names another place, or says that time has passed."""
        scenes, place = [], ""
        for n, unit in enumerate(units):
            said = unit["say"]
            new = cartoon.place_of(re.sub(r"\b(?:after|before|from|about|like) (?:the |an? |his |her )?\w+", "", said, flags=re.I), cartoon.HINTS) if unit["who"] == "narrator" else ""
            new = "" if new in ("car", "bus") and not re.search(rf"\b({new}|driv\w+|drove)\b", said, re.I) else new  # The steering wheel is not the only wheel.
            if new == "sea" and not re.search(r"\b(sw[aiu]m\w*|div\w+|dove|under\w*|bottom|deep)\b", said, re.I):  # Under water, that is.
                new = next((p for p in ("harbor", "beach") if p in cartoon.PLACES), new)
            new, later = new if new in cartoon.PLACES and new not in ("nowhere", "inside the body") else "", LATER.match(said)
            if not scenes or later or new and new != place and n - scenes[-1]["from"] > 1:
                scenes.append({"from": n, "place": "", "night": False, "mood": "", "caption": self.card(later[1]) if later else ""})
            if new == "roof" and not re.search(r"\b(?:on|onto|up to|across) (?:the|a|his|her|their) (?:\w+ )?roof", said, re.I) or new == "space" and not re.search(r"\b(?:space|rocket|spaceship|(?:to|on) the moon)\b(?! together| light)", said, re.I) or new == "space" and re.search(r"\bup to the moon\b", said, re.I):
                new = ""  # Who mends the roof or looks at the moon is somewhere else.
            place = new or place
            scenes[-1]["place"] = scenes[-1]["place"] or new
        usual = next((s["place"] for s in scenes if s["place"]), "street" if "street" in cartoon.PLACES else cartoon.PLACES[0])
        for number, scene in enumerate(scenes):
            said = " ".join(u["say"] for u in units[scene["from"]:scenes[number + 1]["from"] if number + 1 < len(scenes) else None])
            scene["place"] = scene["place"] or (scenes[number - 1]["place"] if number else usual)
            scene["night"] = bool(re.search(r"\b(night|midnight|moon|moonlight|stars|dark)\b", said, re.I)) and not re.search(r"\b(morning|noon|sunny|sunrise|every night)\b", said, re.I)
            counts = {mood: len(re.findall(sign, said, re.I)) for mood, sign in TONES}
            scene["mood"] = max(counts, key=counts.get) if any(counts.values()) else "calm" if not number else "curious"
        return scenes

    # The lines

    def script(self, units, time):
        """What is heard in the film. A story that fits is filmed as it is, every word of it. Of a longer one each scene is cut down, one question for each."""
        whole, lines = sum(map(cost, units)), []
        role = f"{SCRIPT}{self.kept_wishes}\n\nThe people in this film: {', '.join(self.display(k) for k in self.who) or 'nobody with a name'}."
        for number, scene in enumerate(self.scenes):
            self._go_on()
            mine, last = units[scene["from"]:scene["to"]], number == len(self.scenes) - 1
            share = max(5, time * sum(map(cost, mine)) / whole)
            fits = whole <= time * 1.2 or sum(map(cost, mine)) <= 6
            if not mine:
                continue
            if fits and all(u["sure"] for u in mine):
                chosen = mine
            else:
                self.box.tell(f"1. Writing scene {number + 1} of {len(self.scenes)}.")
                chosen = self.shorten(role, mine, sum(map(cost, mine)) if fits else share, last)
            lines += [{"say": u["say"], "who": u["who"], "scene": number, "place": scene["place"], "goes_on": u.get("goes_on", False)} for u in chosen]
        most = min(time * 1.25, shorts.MOST - 12)
        while sum(map(cost, lines)) > most and len(lines) > 4:  # The first and the last line stay whatever happens.
            worth, parts = self.worth(lines, units), self.sentences(lines)[1:-1]
            if not parts:
                break
            gone = min(parts, key=lambda part: sum(worth[n] for n in part) / sum(cost(lines[n]) for n in part))
            lines = [l for n, l in enumerate(lines) if n not in gone]
        return lines

    def shorten(self, role, mine, share, last):
        """One scene in as many seconds as it has, written by the model, or chosen from the story without it."""
        passage, words = " ".join(u["say"] for u in mine), max(10, round(share * shorts.PACE * .88))
        most, speakers = max(2, round(share / 2.6)), ["narrator", *(self.display(k) for k in self.who)]
        shape = form(lines=rows(form(a_who=speakers, b_say={"type": "string", "maxLength": 160}), 1, most + 2))
        request = (f"Now this passage:\n{self.listed(mine)}\n\nWrite the lines of it, together about {words} words, at most {most} lines." + (" It is the end of the film, so its last line is how the story ends." if last else ""))
        fault, best = "", []
        for _ in range(2):
            made = self.fill(request + fault, shape, role, steady=False).get("lines")
            good, wrong = self.held_to(made if isinstance(made, list) else [], mine, passage)
            if sum(map(cost, good)) > share * 1.45:
                wrong = wrong or f"It is too long: {sum(len(l['say'].split()) for l in good)} words. Say it in {words}."
            if len(good) > len(best) or not wrong:
                best = good
            if not wrong:
                break
            self.odd.append(f"Lines of {mine[0]['say'][:40]!r}...: {wrong}")
            fault = f"\nYour last try was not good: {wrong}"
        if sum(map(cost, best)) < min(share, sum(map(cost, mine))) * .4:
            best = self.pick(mine, share, last)
            self.odd.append("So the best lines of the story itself were taken there.")
        elif last and not (stories.telling(best[-1]["say"]) & stories.telling(" ".join(u["say"] for u in mine[-2:]))) - stories.telling(" ".join(n for w in self.who.values() for n in w["names"])):  # Pip is in every line.
            best = [*best, mine[-1]]  # A story without its end is none.
        return best

    def held_to(self, made, mine, passage):
        """(the lines that can be used, what is wrong with the others). Everything that is said has to be in the story."""
        by, good, wrong, there = {self.display(k).lower(): k for k in self.who}, [], "", stories.telling(passage)
        for row in made:
            if not isinstance(row, dict):
                continue
            who, say = written(row.get("a_who")), re.sub(r"\*|\([^)]*\)", "", written(row.get("b_say")).translate({0x201c: '"', 0x201d: '"', 0x2019: "'"})).lstrip(" :;,-").strip()
            if not say:
                continue
            who = by.get(who.lower()) or next(iter(self.named(who)), "narrator")
            if (found := re.match(r"([\w'. ]{1,24}): +(?=\S)", say)) and (found[1].lower() in by or found[1].lower() == "narrator"):
                who, say = by.get(found[1].lower(), "narrator"), say[found.end():]
            if '"' in say and who == "narrator":
                parts = [{"say": u["say"], "who": u["who"]} for u in self.turns([say])]
            else:
                parts = [{"say": s, "who": who} for s in (spoken(say.replace('"', "")) if who != "narrator" else [h for s in shorts.split_script(say) for h in halves(s)])]
            for line in parts:
                said = stories.telling(line["say"])
                if not re.search(r"\w", line["say"]) or any(shorts.bare(line["say"]) == shorts.bare(g["say"]) for g in good):
                    continue
                if new := {n for n in names(line["say"]) - capitals(self.text) - STOP if not re.search(rf"\b{n}\b", self.text, re.I)}:  # The story may write "the captain".
                    wrong = wrong or f"There is no {', '.join(sorted(new))} in the story."
                elif line["who"] == "narrator" and "you" not in self.who.get("you", {"names": []})["names"] and re.search(r"\b(you|your)\b", line["say"], re.I):
                    wrong = wrong or f'"{line["say"]}" talks to "you". The narrator tells what the people in the story do, by their names.'
                elif line["who"] != "narrator":
                    near = max((u for u in mine if u["who"] != "narrator"), key=lambda u: len(stories.telling(u["say"]) & said), default=None)
                    if near and len(stories.telling(near["say"]) & said) >= max(1, .6 * len(said)):  # Word for word is better than nearly.
                        line["who"] = near["who"] if near["sure"] else line["who"]
                        line["say"] = near["say"] if len(near["say"].split()) <= SAYS_MOST and near["say"] not in [g["say"] for g in good] else line["say"]
                        good.append(line)
                    elif said and len(said & there) < .6 * len(said):
                        wrong = wrong or f'Nobody says "{line["say"]}" in the story. Take what they really say, word for word.'
                    else:
                        good.append(line)
                elif said and len(said & there) < .4 * len(said):
                    wrong = wrong or f'"{line["say"]}" is not in this passage. Tell only what happens in it.'
                else:
                    good.append(line)
        return good, wrong or ("" if good else "There are no lines in it.")

    def worth(self, lines, units):
        """How much a story would lose with each line: what is said, turned around, wanted or explained counts more, and so does what other lines speak of too."""
        counts = {}
        for unit in units:
            for word in stories.telling(unit["say"]) - stories.LITTLE:
                counts[word] = counts.get(word, 0) + 1
        out = []
        for line in lines:
            said = stories.telling(line["say"]) - stories.LITTLE
            out.append(1 + 1.5 * (line["who"] != "narrator") + bool(stories.TURN.search(line["say"])) + bool(stories.WISH.search(line["say"])) + bool(re.search(r"\b(so|because)\b", line["say"], re.I))
                       + 2 * sum(counts.get(w, 0) > 1 for w in said) / max(1, len(said)) + bool(self.named(line["say"])))
        return out

    @staticmethod
    def sentences(lines):
        """The numbers of the lines, those of one sentence together. Half a sentence is worse than none."""
        out = []
        for n, line in enumerate(lines):
            if n and line.get("goes_on"):
                out[-1].append(n)
            else:
                out.append([n])
        return out

    def pick(self, mine, share, last):
        """The lines of the story itself that matter most, in their order."""
        worth, parts = self.worth(mine, mine), self.sentences(mine)
        kept = [parts[0], *([parts[-1]] if last and len(parts) > 1 else [])]
        for part in sorted(parts, key=lambda part: -sum(worth[n] for n in part) / len(part) / sum(cost(mine[n]) for n in part) ** .5):
            if part not in kept and sum(cost(mine[n]) for p in (*kept, part) for n in p) <= share * 1.1:
                kept.append(part)
        return [mine[n] for part in sorted(kept) for n in part]

    # 2. Who and what has to be drawn

    def cast(self, lines):
        """The animals and things that act, and the objects of the lines that there is a picture of. One object that he cannot draw yet may be drawn new, the most important one."""
        self.box.tell("2. Choosing what has to be drawn.")
        cast = {key: {"alive": True, "looks": who["looks"]} for key, who in self.who.items() if who["alive"]}
        said = LIKE.sub("", " ".join(l["say"] for l in lines))
        rooms = {cartoon.one(w) for w in " ".join([*cartoon.HINTS.values(), *cartoon.PLACES]).split()} - {"boat", "phone", "sock", "tree"}
        shown, new = {w for key in cast for w in key.split()} | {n.lower() for w in self.who.values() for n in w["names"]}, 1
        for name in [*self.props, *realistic.heard(said, self.box.home)]:
            name = cartoon.one(name)
            if len(cast) >= PARTS + PROPS or name in cast or name.split()[-1] in shown or not re.search(rf"\b{re.escape(name.split()[-1])}", said, re.I) or name in rooms | SCENERY and name not in self.props or name in (*cartoon.PEOPLE, *self.folk.ready):
                continue
            if not (realistic.find(name, self.box.home) or self.book.find(name)):
                if name not in self.props or not new:
                    continue
                new = 0
            cast[name] = {"alive": False, "looks": name}
            shown.add(name.split()[-1])
        return cast

    def actors(self, cast):
        self.players = ()  # Everybody has been met already.
        return {}

    def draw_thing(self, name, looks, alive):
        try:
            shapes, known = super().draw_thing(name, looks, alive)
        except (RuntimeError, LookupError, TypeError, AttributeError, ValueError):  # One picture is no reason to lose the film.
            self._go_on()
            shapes, known = None, False
        if not shapes and alive:  # Somebody has to stand there.
            self.notes.append(f"I could not draw the {name}, so a ghost plays it.")
            return self.real_thing("ghost", "white", True) or (self.book.find("ghost") or self.book.find("cat"), True)
        return shapes, known

    def gather(self, lines):
        self.crew()
        self.people = [*(key for key, who in self.who.items() if not who["alive"]), "nobody"]

    # 4. What is seen

    def direct(self, lines, cast):
        self.said, self.there, self.plans = [{"scene": 0, **l} for l in lines], cast, {}
        self.turning = self.turning_point(self.said)
        self.watching, self.mended, self.made_so_far = continuity.Supervisor(cast, self.people, {k: [n for n in w["names"] if n not in ("I", "you", "Somebody", "Somebody else")] for k, w in self.who.items()}), [], 0
        for key, who in self.who.items():  # The supervisor would have to guess who "he" is, and guesses wrong when two could be meant.
            he, she = self.sexes(who["names"][0]) if who["alive"] else (who["is"] not in folk.SHE, who["is"] in folk.SHE)
            if he != she and key != "you" and not re.fullmatch(MANY, who["names"][0], re.I):
                self.watching.kind[key] = "she" if she > he else "he"
        self.stretch = 0
        return super().direct(lines, cast)

    direct.along, ahead = True, True  # It can be watched scene by scene. All that plays in it is there before, because several lines are directed with one question.

    def turning_point(self, lines):
        """The number of the line in the second half with which everything turns, or None. The music holds its breath before it."""
        def weight(n):
            say = lines[n]["say"]
            return (3 * bool(re.match(r"\W*(then|suddenly|at last|but then|and then)\b", say, re.I)) + say.startswith("So ") + 2 * bool(first_of(SOUNDS_LIKE, say)[0]) + bool(first_of(MOVED, say)[0]) + say.endswith("!") + bool(stories.TURN.search(say))
                    + (self.scenes[lines[n]["scene"]]["mood"] == "upbeat" != self.scenes[lines[n - 1]["scene"]]["mood"]))
        late = range(len(lines) // 2, max(len(lines) // 2, len(lines) - 2))
        return max(late, key=lambda n: (weight(n), -n), default=None) if len(lines) > 5 else None

    def choice(self, number):
        """What is seen during a line, in the words that Cartoon.shot wants."""
        if number not in self.plans:
            scene = self.said[number]["scene"]
            mine = [n for n, l in enumerate(self.said) if l["scene"] == scene and n not in self.plans]
            for part in (mine[n:n + AT_ONCE] for n in range(0, len(mine), AT_ONCE)):
                if number in part:
                    self.arrange(part)
        plan = self.plans[number]
        return {"a_picture": self.said[number]["say"], "b_place": plan["place"], "c_night": plan["night"], "d_who": plan["who"], "e_does": plan["does"], "f_feels": plan["feels"], "g_thing": plan["thing"] or "nothing",
                "h_thing_does": plan["thing_does"], "i_thing_feels": plan["feels"] if plan["main"] == plan["thing"] else "calm", "j_size": plan["size"], "k_camera": plan["camera"], "l_word": plan["when"], "m_shout": plan["shout"], "plan": plan, "big": number == self.turning}

    def arrange(self, numbers):
        """Directs some lines of one scene with one question. What a line says itself is stronger than what the model chooses: "she knocked" is somebody who knocks."""
        lines, props = [self.said[n] for n in numbers], [k for k, t in self.there.items() if not t["alive"]]
        stars = {self.display(k): k for k in self.who if not self.who[k]["alive"] or k in self.there}
        scene = self.scenes[min(lines[0]["scene"], len(self.scenes) - 1)]
        acts, cameras = [a for a in self.acts if a != "hits"], [*cartoon.CAMERAS, "close on with"]
        shape = form(a_line=int, b_who=[*stars, "nobody"], c_does=acts, d_feels=cartoon.FEELINGS, e_with=[*stars, "nobody"], f_with_does=acts, g_thing=[*props, "nothing"], h_thing_does=self.moves, i_camera=cameras)
        role = f"{DIRECT}\n\nWho plays in this film: {', '.join(stars) or 'nobody'}."
        made = self.fill(f"The scene: {scene['place']}{', at night' if scene['night'] else ''}, {scene['mood']}.\n" + "\n".join(f"{n}. {l['who'] if l['who'] not in self.who else self.display(l['who'])}: {l['say']}" for n, l in enumerate(lines, 1))
                         + f"\n\nDirect all {len(lines)} lines.", form(shots=rows(shape, len(lines), len(lines))), role).get("shots")
        made = [row for row in made if isinstance(row, dict)] if isinstance(made, list) else []
        if not made:
            self.odd.append(f"Nobody directed the lines {numbers[0] + 1} to {numbers[-1] + 1}, so their words alone decided what is seen.")
        chosen = dict(zip(numbered([row.get("a_line") for row in made], len(lines)), made))
        before = self.plans.get(numbers[0] - 1)
        for at, (number, line) in enumerate(zip(numbers, lines), 1):
            row = {k: meant for k, v in chosen.get(at, {}).items() if (options := shape["properties"].get(k, {}).get("enum"))
                   and (meant := one_from(v, options) or (next((self.display(w) for w in self.named(v) if self.display(w) in stars), "") if k in ("b_who", "e_with") and isinstance(v, str) else ""))}
            before = self.plans[number] = self.seen(line, row, before, stars, props, scene)

    def seen(self, line, row, before, stars, props, scene):
        """One line, decided. before: what was seen just before, also in the last scene."""
        say, same = line["say"], bool(before) and before["scene"] == line["scene"]
        last, here = dict(before["last"]) if before else {}, list(before["here"]) if same else []
        speaks = line["who"] in self.who
        row_who, row_with, named = stars.get(row.get("b_who"), ""), stars.get(row.get("e_with"), ""), [k for k in self.named(say) if k in stars.values()]
        about = {n for n in props if re.search(rf"\b{re.escape(n.split()[-1])}s?\b", LIKE.sub("", say), re.I)}
        starts = re.match(rf"\W*(?:(?:and|but|so|then|now|the|an?|old|his|her|their) )*(?:\w+ )?({'|'.join(re.escape(n.split()[-1]) for n in props) or '$^'})s?\b", say, re.I)
        thing_first = next((n for n in props if starts and n.split()[-1].lower() == starts[1].lower()), "") if not speaks else ""
        owners = [k for k in named if re.search(rf"\b(?:{'|'.join(map(re.escape, self.who[k]['names']))})'s\b", say)]
        # Who it is about.
        if speaks:
            main = line["who"]
        elif who := self.meant_by(say, last):
            main = who if who in stars.values() or who in props else row_who
        elif thing_first and not (named and self.named(say[:starts.end()])):
            main = thing_first
        elif named:
            main = next((k for k in named if k not in owners), before["main"] if same and before["main"] in stars.values() else named[0])  # Grandpa does not stand in the street because it speaks of his window.
        elif re.search(r"\bI\b", say) and "you" in stars.values():
            main = "you"
        else:
            main = row_who if row_who in here or not here else "" if row.get("b_who") == "nobody" else before["main"] if before and before["main"] in stars.values() else here[0]
        sure = speaks or main and (main in named and (main not in owners or len(re.findall(rf"\b(?:{'|'.join(map(re.escape, self.who[main]['names']))})\b(?!'s)", say)) > 0) or main == thing_first or bool(self.meant_by(say, last)) or main == "you") or line.get("goes_on")  # Otherwise "a lid fell off the shelf" would be Mara who falls.
        # Who else.
        others = [k for k in named if k != main and (k not in owners or k in here)]
        if speaks:
            partner = (others or [row_with if row_with in here and row_with != main else ""])[0] or next((k for k in reversed(here) if k != main), "") or (row_with if row_with != main else "")
        else:
            partner = (others or [row_with if row_with in here and row_with != main else ""])[0]
        if not main and not (row.get("g_thing") in about or about) and before and (same or (before["place"], before["night"]) == (scene["place"], scene["night"])):
            # An empty room only says something when one sees it for the first time. Otherwise somebody of this scene is there.
            main = next((k for l in self.said if l["scene"] == line["scene"] for k in ([l["who"]] if l["who"] in stars.values() else [n for n in self.named(l["say"]) if n in stars.values()])), "")
        partner = partner if main in stars.values() else row_who if row_who in here else ""
        act, word = first_of(ACTED, SKY.sub("", say)) if not speaks and sure else ("", "")
        move, moved = first_of([m for m in MOVED if main not in self.who or m[0] not in ONLY_THINGS], say) if not speaks and sure else ("", "")
        person = lambda k: k in self.who and not self.who[k]["alive"]
        plan = {"scene": line["scene"], "main": main, "speaks": speaks, "place": scene["place"], "night": scene["night"], "mood": scene["mood"], "who": "nobody", "with": "", "with_feels": "", "with_does": "", "thing": "", "also": "", "told": False,
                "does": "stands", "thing_does": "sits", "enters": "", "leaves": "", "cut": "", "caption": "", "shout": "" if speaks else first_of(SOUNDS_LIKE, say)[0]}
        plan["feels"] = (first_of(FELT, say)[0] if not speaks else "") or row.get("d_feels") or SETS_IN[scene["mood"]]
        if person(main):
            plan["who"] = main
            if person(partner):
                plan["with"] = partner
            elif partner:
                plan["thing"] = partner
            object_ = next(iter(sorted(about, key=lambda n: say.lower().find(n.split()[-1]))), "") or (row.get("g_thing") if row.get("g_thing") in props and not speaks and before and row["g_thing"] == before["thing"] and re.search(r"\b(it|them)\b", say, re.I) else "")
            if object_ and not plan["thing"]:
                plan["thing"] = object_
            wish = row.get("c_does") or "stands"
            if speaks:
                plan["does"] = wish if wish in TALKING and not (wish == "points" and plan["with"]) else "stands"  # Whoever points while the other one stands close pokes them in the face.
            elif act and act in self.acts:
                plan.update(does=act, told=True)
            else:
                plan["does"] = wish if wish in PLAIN or wish in self.acts and plan["thing"] and wish in ("holds", "looks closely", "gives") else "stands"
            if plan["does"] == "eats" and not plan["thing"] and same and before["who"] == main and not self.there.get(before["thing"], {}).get("alive"):
                plan["thing"] = before["thing"]  # "She took a big bite", of what she has in her hand.
            if plan["does"] in ("holds", "eats", "throws") and not (plan["thing"] and not self.there.get(plan["thing"], {}).get("alive")):
                plan.update(does="stands" if plan["does"] == "holds" else "points" if plan["does"] == "throws" else "stands", told=False)
            if plan["does"] == "hugs" and plan["with"]:
                plan.update(thing="", feels="happy")
            if plan["does"] == before["does"] if same and before["who"] == main and not plan["told"] else False:
                plan["does"] = next((a for a in ("stands", "" if plan["with"] else "points", "cheers" if plan["feels"] == "happy" else "", "thinks" if "?" in say else "") if a != before["does"] and a in self.acts), "stands")
            if plan["thing"]:
                self.moves_of(plan, plan["thing"], row, "")
        else:
            thing = main or (row.get("g_thing") if row.get("g_thing") in about else next(iter(about), ""))
            plan.update(thing=thing, who=partner if person(partner) else "nobody", also=partner if partner and not person(partner) else next(iter(about - {thing}), ""))
            if thing:
                plan["thing_does"] = "talks" if speaks else ""
                self.moves_of(plan, thing, row, move if main else "")
                word = moved or word
            if plan["who"] != "nobody":
                plan["does"] = row["c_does"] if row.get("c_does") in PLAIN else "stands"
        if plan["thing"] and plan["thing"] not in self.who and not speaks and (gone := GONE.search(say)):  # The box is not to be seen when the line says that it is gone. Whoever finds that out is.
            seen = plan["who"] if plan["who"] != "nobody" else before["who"] if before else "nobody"
            if person(seen):
                plan.update(who=seen, thing="", also="", thing_does="", does="points" if plan["does"] == "holds" else plan["does"], feels="surprised", told=False)
                word = gone[0]
        if plan["with"]:
            wish = row.get("f_with_does") or "stands"
            plan["with_does"] = wish if wish in PLAIN | {"sits down"} and not (speaks and wish == "points") else "hugs" if plan["does"] == "hugs" and "hugs" in self.acts else "stands"
            plan["with_feels"] = ANSWERS.get(plan["feels"], "calm") if speaks else plan["feels"] if plan["does"] == "hugs" else before["feels"] if same and before["who"] == plan["with"] else ANSWERS.get(plan["feels"], "calm")
        self.goes(plan, say, here, same, speaks)
        bare = shorts.bare(say).split()
        plan["when"] = next((w for w in shorts.bare(word).split() if w in bare), "") or next((w for w in shorts.bare(plan["thing"]).split() if w in bare), "") or max(bare, key=len, default="")
        plan["size"] = "giant" if re.search(r"\b(giant|huge|enormous|gigantic)\b", say, re.I) and plan["thing"] and not speaks else "small" if plan["thing"] and re.search(rf"\b(tiny|little|small)\b (?:\w+ )?{re.escape(plan['thing'].split()[-1])}\b", say, re.I) else "big"
        camera = row.get("i_camera") or ("close on face" if speaks and same and not before["camera"].startswith("close") and len(say) % 3 == 0 else "push in" if speaks else "zoom in" if plan["feels"] == "surprised" else "zoom out" if act in ("runs", "walks") else "push in")
        if camera == "close on with" and not plan["with"] or camera == "close on face" and plan["who"] == "nobody" and not plan["thing"] or camera == "close on thing" and not plan["thing"]:
            camera = "push in"
        if camera.startswith("close") and (plan["enters"] or plan["leaves"] or plan["told"] and plan["does"] not in ("cries", "laughs", "thinks", "sleeps", "shakes")):
            camera = "zoom out"  # All of what happens has to be seen.
        plan["camera"] = camera
        if not same:  # First where we are.
            plan["camera"], plan["caption"] = "zoom out", scene["caption"]
            if before:
                plan["cut"] = "" if (before["place"], before["night"]) == (scene["place"], scene["night"]) and not scene["caption"] else "fade" if before["night"] != scene["night"] or scene["caption"] else "wipe"
        plan["here"] = list(dict.fromkeys([k for k in here if k not in self.gone(plan)] + [k for k in (plan["with"], plan["who"], plan["thing"], plan["also"], main) if k in self.who and k not in self.gone(plan)]))
        self.note([k for k in (*reversed(named), main) if k in self.who], last)
        if main in props:
            last["it"] = main  # "The kite jumped up. It flew over the street."
        plan["last"] = last
        return plan

    def moves_of(self, plan, thing, row, move):
        """What the animal or thing in the picture does: what the line says, or something quiet."""
        alive, wish = self.there.get(thing, {}).get("alive"), row.get("h_thing_does") or "sits"
        if move and move in self.moves:
            plan["thing_does"], plan["told"] = move, True
        elif plan["thing_does"] != "talks":
            plan["thing_does"] = wish if wish in (LIVELY if alive else GENTLE if plan["main"] == thing else ()) else "sits"

    @staticmethod
    def gone(plan):
        return [plan[k] for k in ("who", "with") if plan["leaves"] in (k, "both")]

    def goes(self, plan, say, here, same, speaks):
        """Who walks in or out during this line."""
        who, other = plan["who"], plan["with"]
        still = plan["does"] in ("sleeps", "is stuck", "hides", "sits down", "falls", "climbs", "hugs")
        if who == "nobody":
            return
        known = {k for p in self.plans.values() if p["place"] == plan["place"] for k in (p["who"], p["with"], p["main"])}
        comes = [k for k in (who, other) if k and k not in here and k not in known and (speaks and k == who or COMES.search(say) or plan["does"] in ("runs", "walks"))] if same and here else []  # Seen for the first time in the middle of a scene.
        if not speaks and COMES.search(say) and who not in comes and not here:
            comes.append(who)
        names = "|".join(re.escape(n) for w in self.who.values() for n in w["names"])  # "The lamp went out": nobody leaves.
        leaves = not speaks and not still and any(re.search(rf"\b(?:he|she|they|it|I|you|who|and|then|both|together|\w+ly|{names})\W*$", say[:m.start()], re.I) for m in GOES.finditer(say))
        if leaves and who not in comes:
            plan["leaves"] = "both" if other and re.search(r"\b(together|both|they)\b", say, re.I) else "who"
        elif comes and not (still and who in comes):
            plan["enters"] = "both" if len(comes) > 1 else "who" if who in comes else "with"

    def shot(self, made, line, cast, before):
        shot, plan = super().shot(made, line, cast, before), made.get("plan")
        if not plan:
            return shot
        if plan["told"] or shot["does"] == "looks closely":  # Its own checks only know "you", and the present.
            shot["does"], shot["thing_does"] = plan["does"], plan["thing_does"]
        shot.update({k: plan[k] for k in ("place", "night", "mood", "who", "thing", "with", "with_feels", "with_does", "enters", "leaves", "cut", "caption")})
        shot["alive"] = bool(plan["thing"]) and cast[plan["thing"]]["alive"]
        if not shot["thing"]:
            shot["thing_does"], shot["also"] = "sits", ""
        elif plan["speaks"] and plan["main"] == plan["thing"]:
            shot["thing_does"] = "talks"
        shot["also"] = plan["also"] or ("" if shot["also"] == shot["thing"] or shot["with"] else shot["also"])
        shot["speaker"] = "narrator" if not plan["speaks"] else "thing" if plan["main"] in cast else plan["main"]
        if plan["cut"] or not before or plan["camera"] == "close on with" and before["camera"] not in cartoon.CLOSE:
            shot["camera"] = plan["camera"]
        elif shot["camera"] == "close on with":
            shot["camera"] = "push in" if before["camera"] != "push in" else "zoom in"
        if shot["camera"] == "close on thing" and not shot["thing"]:
            shot["camera"] = "push in" if not before or before["camera"] != "push in" else "zoom in"
        shot["shout"] = plan["shout"]
        if made.get("big"):
            shot["big"] = True
        if plan["speaks"]:
            line["feels"] = plan["feels"]  # Also for an animal, whose face is not the one of the person in the picture.
        self.made_so_far += 1
        if not before or plan["cut"]:  # Where only the mood turns, the picture goes on. A fade between a threat and the answer to it would tear them apart.
            self.stretch += 1
        shot, found = self.watching.mend({**line, "scene": self.stretch}, shot, last=self.made_so_far == len(self.said))  # Here and not at the end, so that the next shot follows from what is really seen.
        shot["mood"] = plan["mood"]
        if shot["who"] in ("", "nobody") and not shot["thing"] and not plan["speaks"] and shot["place"] in sound.INDOORS and re.search(r"\b(out on|out at|outside|far away|in the distance|out in)\b", line["say"], re.I):
            there = {"sea": "harbor"}.get(cartoon.place_of(line["say"]), cartoon.place_of(line["say"]) or "street")
            shot["place"] = there if there not in sound.INDOORS else "street"  # An empty room shows nothing of what is heard from outside.
        if other := self.who.get(shot.get("also"), {}).get("alive"):  # Somebody of the story, with a face.
            shot["also_alive"], shot["also_feels"] = bool(other), shot.get("also_feels") or plan["feels"]
        if shot.get("caption"):  # Both stand at the top of the picture.
            shot["shout"] = ""
        self.mended += [(self.made_so_far, kind, text) for kind, text in found if kind != "mood" and not (kind == "night" and text.endswith("before") and any(m[1:] == (kind, text) for m in self.mended[-9:]))]  # Said once is enough.
        return shot

    def goodbye(self, channel):
        star = next(iter(self.who), "you")  # The most important one comes first.
        pet = star in self.who and self.who[star]["alive"] and star in self.drawn
        return {**super().goodbye(channel), "who": "nobody" if pet else star if star in self.people else "you", "thing": star if pet else "", "alive": bool(pet), "mood": "upbeat", "cut": "fade", "end": "TO BE CONTINUED" if self.part and self.part["number"] < self.part["of"] else channel or "THE END"}  # What the voice says, too.

    # The end

    def wrap(self, idea, lines):
        said = "\n".join(l["say"] for l in lines)
        made = self.fill(f"This is what is heard in a finished animated film:\n{said}\n\nFill in: \"a_title\", 2 to 6 words about something that is in the story, which does not tell how it ends; \"b_caption\", one short question to the viewers that "
                         "fits the story; \"c_hashtags\", 3 to 5 single words that say what it is about.", form(a_title={"type": "string", "maxLength": 80}, b_caption={"type": "string", "maxLength": 200}, c_hashtags=rows({"type": "string", "maxLength": 30}, 3, 5)))
        if self.part:
            return self.wrap_part(made, lines)
        title = self.title or written(made.get("a_title"), "untitled", "title").strip('".') or " and ".join(self.display(k) for k in list(self.who)[:2]) or "A story"
        tags = [t for t in made["c_hashtags"] if written(t)] if isinstance(made.get("c_hashtags"), list) else []
        if (failed := sum(a[2].startswith(("NO ANSWER", "NOT USABLE")) for a in self.asked)) > 1 and 3 * failed > len(self.asked):
            self.notes.append(f"The model gave no usable answer to {failed} of {len(self.asked)} questions, so much of this film was chosen without it" + (f" ({self.lost})" if self.lost else "") + ". how-it-was-written.txt in its folder has the details.")
        self.title = self.topic = title[:90]  # The same story gets the same melody.
        return {"title": self.title, "caption": f"{written(made.get('b_caption')) or 'What would you have done?'}\n\n{cartoon.MADE_BY}", "hashtags": tags or ["story", "animation", "cartoon"], "lines": lines}

    def wrap_part(self, made, lines):
        """The words to post with one part of a series: which one it is, and that there is more."""
        number, count, tags = self.part["number"], self.part["of"], made["c_hashtags"] if isinstance(made.get("c_hashtags"), list) else []
        self.topic = self.part["title"]  # All parts have the same melody.
        self.title = f"{self.part['title']}, part {number} of {count}"
        asks = self.part["question"] or written(made.get("b_caption")) or "What would you have done?"
        name = "" if re.fullmatch(rf"part {number}", self.part["name"], re.I) else f": {self.part['name'].rstrip('.!')}"
        return {"title": self.title, "caption": f"Part {number} of {count}{name}.\n{asks if number < count else 'This is the last part.'}" + (f" Part {number + 1} comes next." if number < count else "") + f"\n\n{cartoon.MADE_BY}",
                "hashtags": [*(t for t in tags if written(t)), "series", f"part{number}"], "lines": lines}

    def pack(self, script, video, credits):
        folder = super().pack(script, video, credits)
        (folder / "story.txt").write_text(f"{script['title']}\n\n" + "\n\n".join(self.text.split("\n")) + "\n", encoding="utf-8")
        (folder / "how-it-was-written.txt").write_text(self.report_of(script["lines"]), encoding="utf-8")
        return folder

    def report_of(self, lines, broke=""):
        """Everything one has to know to find out why a film is strange: what is heard and seen, who is who, what was thrown away or put right, and every answer of the model."""
        listed = lambda rows: "\n".join(rows) or "Nothing."
        shots = getattr(self, "directed", None) or []
        what = lambda s: f"\n   [{s['place']}{', night' if s.get('night') else ''}, {s.get('mood', '')}] " + ", ".join(f"{k}: {s[k]}" for k in ("who", "does", "feels", "with", "with_does", "thing", "thing_does", "also", "enters", "leaves", "camera", "shout") if s.get(k) and s[k] not in ("nobody", "sits"))
        parts = [f"{self.calls} questions to the model, {sum(a[1] for a in self.asked):.0f} seconds. The story has {len(self.text.split())} words.", *([f"IT BROKE OFF:\n{broke}"] if broke else []),
                 "What is heard and seen:\n" + listed(f"{n}. {self.display(l['who']) if l['who'] in self.who else 'Narrator'}: {l['say']}" + (what(shots[n - 1]) if n <= len(shots) else "") for n, l in enumerate(lines, 1)),
                 "Who is in it:\n" + listed(f"{key}: {' / '.join(who['names'])}, {who['is']}, {who.get('what') or '-'}, voice {(getattr(self, 'voicing', None) or {}).get(key, ('?',))[0]}" for key, who in self.who.items()) + f"\nThings: {', '.join(self.props) or 'none'}. Drawn: {', '.join(self.there) or 'none'}.",
                 *(["How one thing leads to the next, before he wrote it out:\n" + self.board.board()] if self.board else []), *(["What only came \"and then\", and what it became:\n" + listed(f"{old}\n   -> {new or 'left out'}" for old, new in self.board.changed)] if self.board and self.board.changed else []),
                 *([f"The end:\nEverybody expected: {' / '.join(self.turned['expected'])}\nIt was: {self.turned['old']}\nNow it is: {self.turned['new']}"] if self.turned else []),
                 "The scenes:\n" + listed(f"from sentence {s['from'] + 1}: {s['place']}{', night' if s['night'] else ''}, {s['mood']}{', card: ' + s['caption'] if s['caption'] else ''}" for s in self.scenes),
                 "Art styles:\n" + (f"The whole film: {self.overall['title']}" if self.overall else elements.told(self.passages, self.kept) or "The usual look."),
                 "What was put right in the pictures:\n" + listed(f"Line {n}, {kind}: {text}" for n, kind, text in self.mended), "What was thrown away or done without the model:\n" + listed(self.odd),
                 "What the user was told:\n" + listed(self.notes),
                 "What the model answered:\n" + listed(f"{n}. {what_for}, {took:.1f} seconds: {answer[:1500]}{' ...' if len(answer) > 1500 else ''}" for n, (what_for, took, answer) in enumerate(self.asked, 1)), "The story as it was given:\n" + (self.given.strip() or self.text)]
        return "\n\n".join(parts) + "\n"
