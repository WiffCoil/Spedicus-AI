"""How Spedicus writes a story that hangs together.

A small model that is simply told to write a story strings sentences together: each one fits the last, and nothing fits the
beginning. So he works the way writers do. First he tells what happens, in a few sentences that lead from one to the next up to
the end, as one tells it to a friend. Then he makes scenes of that, and then he reads it like a stranger would. What a program can check is checked by the program.
"""
import json
import random
import re

from . import cartoon, chain, elements, ending, shorts, web

NOTHING = "NOTHING USEFUL"  # What the reader of a web page says; see tools.py.

form, rows = cartoon.form, cartoon.rows
ROLE = "You are a storyteller. You write plain, clear stories in which everything has a reason. You do each task by filling in a form."
# What he knows about the craft. Each is one thing to do, with the reason, because a small model does little with "be coherent".
CRAFT = [
    "One person wants one thing, badly, and the reader knows why. Say it early and in plain words.",
    "Between two things that happen one can say BUT or THEREFORE. If one can only say AND THEN, change the second one until it comes from the first, or leave it out.",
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
# What a film of a minute needs besides. Without it he told of a nice person with a small problem, and everybody was friends in the end.
HOOK = [
    "The first sentence shows something that is wrong or that nobody has ever seen. No weather, and not who somebody is or where they live.",
    "One mad thing is true, and everybody treats it as if it were quite normal.",
    "People are stubborn, petty and sure that they are right. What they do against the trouble is what makes it bigger, each time.",
    "The end turns something around that one has believed since the beginning, and it was there to be seen all the time. Then stop at once: nobody hugs, thanks or explains.",
]
GENTLE = re.compile(r"\b(?:bedtime|lullaby|gentle|calm|sooth\w*|sad|touching|moving|heartwarming|goodbye|toddlers?|babies|cute|sweet|fables?|fairy)\b", re.I)  # Who asks for that gets it.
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
# Stories for films, at least one of each kind, told and filmed. The first ones were gentle, and nobody wanted to know how they went on. In these, something is wrong in the first sentence, what they do
# against it makes it worse, and the end turns around what one has believed. Somebody who always sees the same one writes that one again. What they are about is
# made for the stage: its places, its deeds, two or three people. "names" and "things" are what must not turn up in his own story, see copied(); she and he say who can stand in for whom.
TALES = [
    {"kind": "funny", "of": "the burglar without boots", "she": "Hedda", "he": "Edgar", "things": "burglar plumber sink clock boots", "told":
     "Edgar was a burglar with good manners, so he took off his boots before he climbed into old Hedda's kitchen. He wanted the gold clock on her wall. But Hedda woke up and took him for the plumber, so he had to "
     "mend the sink. Because he pulled too hard, the water shot up and put out the lamp, and he had to mend that as well. When she slept at last, he ran off with the clock. But the street was cold, and his boots were still "
     "inside. So he climbed back in, and there sat Hedda with the boots on her lap. He gets them when the clock runs again.", "filmed": """Edgar the burglar always took off his boots before he broke in.
Tonight he wanted the gold clock on Hedda's kitchen wall.
He climbed through the window and reached for it. The light went on.
"At last, the plumber!" said Hedda. "The sink is full."
Edgar hid his sack and pulled at the pipe. Water shot up to the ceiling.
"Now the lamp is broken too," said Hedda. "There is the ladder."
At three in the morning, everything worked, and Hedda slept in her chair.
So Edgar took the clock from the wall and ran.
In the street the stones were cold. He looked down at his feet.
He climbed back in, but his boots were gone.
Hedda held them on her lap, and both her eyes were open.
"That clock stopped years ago," she said. "Repair it, and you get your boots." """.strip()},
    {"kind": "spooky", "of": "the toaster that came back", "she": "Vera", "he": "Emil", "things": "toaster receipt counter manager shop", "told":
     "Vera had not slept since Monday, because her toaster screamed at night, and she wanted her money back. But Emil in the shop asked for the receipt. The toaster spat it out, and it burned, so Emil refused. Because of that the toaster got angry: the lamps went out and every radio laughed. It wanted to speak to the manager. But the manager had died in March, and Emil had to say so. It turned out that the toaster was the manager, and he wanted his job back. The next day he sat behind the counter and asked for receipts himself.", "filmed": """Vera slammed a toaster on the counter. "It screams at night," she said.
"Do you have the receipt?" asked Emil.
The toaster spat out the receipt. It was on fire.
Emil stamped on it. "We take nothing back that is burned," he said.
The lamps went out. Every radio in the shop began to laugh.
"I want to speak to the manager," said the toaster.
Emil crawled under the counter. "The manager died in March," he said.
"I know," said the toaster. "Who has my chair?"
Emil stood up slowly. It was his chair now.
Vera ran out of the shop without her money.
In the morning she came back with a kettle that cried.
The toaster sat behind the counter and wore a tie.
"Do you have the receipt?" it asked."""},
    {"kind": "adventure", "of": "the forgotten shovel", "she": "Brida", "he": "Jonk", "things": "pirate shovel island chest anchor treasure", "told":
     "Brida the pirate had looked for the treasure island for eleven years, and when she stood on it at last, she had forgotten the shovel. She would not admit it, so she made Jonk dig with her hat. The hat tore. So they took the anchor off the ship and dug with that, but because of that the ship floated away. Now they had to find the treasure, or it had all been for nothing. At night they hit a chest. In it lay a shovel, and a note in Brida's own writing: she had been there before.", "filmed": """After eleven years, Brida the pirate stood on the treasure island. She had forgotten the shovel.
"Dig with your hands," she told Jonk.
"With my hands?" asked Jonk. "There are crabs in there."
So he dug with her best hat. A crab ate the hat.
Brida ran back to the ship and dragged the anchor onto the beach.
The anchor dug very well. They laughed and dug until it got dark.
Then Jonk looked up. "Captain, what held the ship?"
The ship was already very small.
"Dig faster," said Brida.
At midnight they hit a chest. Brida broke the lock with her boot.
There was no gold in it. There was a shovel, and a note.
Jonk held the note up to the moon. "Do not forget it again," he read.
He looked at Brida. "Captain, this is your writing." """.strip()},
    {"kind": "touching", "of": "the chainsaw at midnight", "she": "Ines", "he": "Mattis", "things": "chainsaw bed wife pig quiet", "told":
     "Mattis started a chainsaw in his bedroom every midnight, and Ines next door wanted to sleep. She shouted at him, but he only said that it was too quiet. She took the chainsaw away, so he fetched a pig, and because the pig ate his pillow and made no noise, he played the tuba. Then Ines sat down on the chair beside his bed to watch him until he was quiet. He told her that his wife had snored for forty years, and that her side had been empty since March. Ines was so tired that she fell asleep on the chair, and she snored like a chainsaw. So Mattis slept at last.", "filmed": """At midnight, Mattis started a chainsaw in his bedroom.
Ines from next door hammered at his door. "Are you cutting up the bed?"
"I cannot sleep," said Mattis. "It is too quiet."
Ines took the chainsaw away from him.
The next night he brought a pig to bed. The pig ate the pillow and said nothing.
So he played the tuba until the plates fell off her wall.
Ines walked in with her blanket and sat down beside his bed.
"I will sit here until you are quiet," she said. "What is wrong with you?"
Mattis looked at the empty side of the bed.
"My wife snored for forty years," he said. "She stopped in March."
Ines wanted to say something, but her eyes fell shut.
Then she snored. The window shook, and the pig ran away.
Mattis pulled up his blanket. "Much too loud," he said, and he slept."""},
    {"kind": "mystery", "of": "the hat on the night train", "she": "Fenna", "he": "Pavel", "things": "train hat detective suitcase conductor king", "told":
     "Fenna the detective woke up on the night train, and her hat was gone. She wanted it back at any price, so she locked all the doors and searched everybody. In the first suitcase she found stolen gold, but she did not care, because it was no hat. Under a seat lay a king in handcuffs, and she pushed him back. Meanwhile the train went faster and faster. Then she saw the hat on Pavel, the conductor. He had been cold up in front. But a conductor has no business in front, so he had to admit that he was the driver. So she had her hat, and nobody was driving.", "filmed": """"Nobody leaves this train," said Fenna, the detective. "Somebody has stolen my hat."
She locked the doors and opened the first suitcase. It was full of stolen gold.
"No hat," she said, and she closed it again.
The train went a little faster.
Under a seat lay a king in handcuffs. "Help me!" he whispered.
"Do you have my hat?" asked Fenna. He shook his head. She pushed him back.
The lamps shook now, and the gold rolled down the floor.
Then she saw Pavel, the conductor. He wore her hat.
"I was cold," said Pavel. "The window in front is broken."
"What does a conductor do in front?" asked Fenna.
Pavel looked at his shoes. "I am not the conductor. I am the driver."
Fenna put on her hat and smiled. She had never been so fast.
Then she stopped smiling. "Pavel, who drives the train?" """.strip()},
    {"kind": "clever", "of": "the devil without a stamp", "she": "Gesa", "he": "", "things": "devil paper stamp office knees", "told":
     "Gesa had sold her soul to the devil for two good knees, and after ten years he stood in her kitchen and wanted it. She did not say no. She only asked for the paper, and there was no stamp on it. So he had to go to the office and wait in line all day. But the stamp was blue, and it had to be red. When he came back with the red one, he had lost a horn in the crowd, and now form nine was missing. Nobody at the office had ever heard of form nine. The devil tore up the paper and cried. Gesa had run that office for forty years.", "filmed": """The devil stood in Gesa's kitchen. "Ten years are over," he said. "I want your soul."
Gesa had sold it to him for two good knees.
"Of course," said Gesa. "Where is the stamp?"
The devil looked at his paper. There was no stamp on it.
So he stood in line at the office until it got dark.
On Tuesday he held the paper under her nose.
"That stamp is blue," said Gesa. "It has to be red."
On Wednesday he came back with a red stamp and only one horn.
"Very good," said Gesa. "And form nine?"
The devil sat down on the floor and cried. Nobody at the office knew form nine.
He tore up the paper, threw it into the oven and slammed the door.
Gesa danced through the kitchen on her two good knees.
On the wall hung an old picture. It showed Gesa, the boss of the office."""},
    {"kind": "animal", "of": "the dog and the vacuum cleaner", "she": "Minka", "he": "Rufus", "things": "vacuum cleaner dog cat sofa hole", "told":
     "Rufus the dog wanted to protect the house, and Minka the cat wanted the sofa for herself. So she told him that the vacuum cleaner ate dogs, and he buried it in the garden. She said the same about the television, so he buried that too. But the man thought of burglars, and because of that he bought a second dog, a very big one. Now there were two dogs on the sofa, and Minka sat on the floor. So she whispered something into the ear of the big one. Then he looked at Rufus and began to dig.", "filmed": """"The vacuum cleaner eats dogs," said Minka the cat. "I saw it."
Rufus the dog looked at it. It had a very long mouth.
At night he dragged it into the garden and buried it.
Now the house was quiet, and Minka lay on the sofa.
"The television is worse," she said. "It has already eaten small people."
So Rufus buried the television. The hole was bigger this time.
In the morning the man stood in the empty room. "Burglars!" he cried.
And he bought a second dog, as big as a cow.
Now two dogs lay on the sofa, and Minka sat on the cold floor.
She thought for a while. Then she jumped up to the big dog.
"Do you see that small one?" she whispered. "That is a vacuum cleaner."
The big dog looked at Rufus. Then he went out and began to dig."""},
    {"kind": "everyday", "of": "the war of the two walls", "she": "Halina", "he": "Ruben", "things": "trumpet wall drum neighbor broom", "told":
     "Every morning at six Ruben played the trumpet, and Halina on the other side of the wall wanted to sleep. She knocked with a broom, but he played louder. So she bought a drum and hit it whenever he played. Because of that he bought a bigger trumpet, and she bought a bigger drum, until a hole broke into the wall. They stood in front of each other and shouted. Then it was quiet, and they heard that the whole street was clapping. They had sold no tickets, and they still could not stand each other. But somebody below them knocked with a broom, and he had rhythm.", "filmed": """Every morning at six, Ruben played the trumpet. He knew one song, and he played it wrong.
Behind the wall, Halina fell out of bed.
She knocked at the wall with her broom. Ruben played louder.
So Halina bought a drum. "Good morning, neighbor!" she called, and she hit it.
On Tuesday Ruben had two trumpets.
On Wednesday her drum was as big as a car.
On Thursday the wall fell down.
"You are too loud!" shouted Halina through the dust.
"You are too slow!" shouted Ruben.
Then they heard something. Down in the street, two hundred people clapped.
"I still hate you," said Halina. "I know," said Ruben. "Same time tomorrow?"
Under their feet, somebody knocked at the ceiling with a broom.
They both listened. "He is good," said Halina."""},
    {"kind": "quarrel", "of": "the lock on the trash can", "she": "Nora", "he": "Otis", "things": "trash can lock boxes number fence", "told":
     "I was sure that my neighbor Otis was a thief of space. Every Monday my trash can was full before I came home from work. So I hid behind the fence, and at night he came with two big boxes. I asked him what that was, and he said that it was only two. "
     "So I put a lock on the can. The next morning the whole street stood at my door and shouted at me because of poor Otis. I wanted to prove that I was right, and turned the can around so that everybody could read the number on it. It said twelve. "
     "I live in number fourteen.", "filmed": """I put a lock on my trash can, and now the whole street hates me.
Every Monday the can was full before I came home.
So last night I hid behind the fence.
My neighbor Otis sneaked over with two big boxes.
"Is that your trash?" I asked.
"It is only two boxes," said Otis.
"It is my can!" I shouted, and he ran.
In the morning I put a big lock on it.
An hour later, half the street stood at my door.
"You are cruel," said old Nora. "Poor Otis has to keep his boxes in the bathtub!"
"It is my can, and I can prove it," I said.
Everybody followed me to the fence. Otis came as well, in his slippers.
I turned the can around, so that they could all read the number.
"Twelve," read Nora.
I live in number fourteen."""},
    {"kind": "everyday", "of": "the lunch thief", "she": "Dana", "he": "Lou", "things": "sandwich fridge office lunch thief salt", "told":
     "Somebody at the office stole Dana's lunch every day and complained about the salt. She wanted to catch the thief, so she wrote her name on the box, but it was gone by ten. She locked the fridge, but then the lock was gone too. So she made a sandwich with nine hot peppers and waited for somebody to scream. Nobody did. Now she was hungry, so she took a box from the back of the fridge, as she did every day, and she screamed herself. The box belonged to Lou. Because somebody ate his lunch every day, he had eaten hers, and today he had put her sandwich into his box.", "filmed": """Somebody at the office had stolen Dana's lunch again. This time there was a note.
"Less salt tomorrow," Dana read out loud.
She wrote her name on the box. It was gone by ten.
She put a lock on the fridge. Then the lock was gone too.
So on Thursday she made a sandwich with nine hot peppers.
"Whoever screams is the thief," she told Lou.
Lou looked at his shoes.
At noon, nobody screamed. Dana waited until two, and she got hungry.
So she took a box from the fridge, as she did every day.
She took a big bite. Her face went red, and she screamed.
"That is my box," said Lou. "Somebody eats my lunch every day."
Dana drank the water out of the flowers.
"So I eat yours," said Lou. "Today I gave the thief your sandwich." """.strip()},
]
# By which words of an idea one knows which kind of story it will be.
KINDS = {
    "quarrel": r"quarrel\w*|argu\w+|internet|reddit|sides?|roommates?|refus\w+|confess\w*",
    "funny": r"funny|fun|silly|jok\w+|laugh\w*|crazy|clumsy|burglar|clown|wrong|ridiculous", "spooky": r"spook\w*|scar\w+|ghosts?|haunted|monsters?|vampires?|witch\w*|night|dark|shadows?|halloween|creepy|skeletons?",
    "adventure": r"adventur\w*|treasure|pirates?|mountains?|ship|sail\w*|jungle|desert|dragons?|knights?|explor\w*|storm|space|rescue\w*|island|expedition|journey|snow", "touching":
    r"touching|sad|grand\w+|goodbye|old|last|lonely|miss(?:es|ed)|remember\w*|love\w*|letters?|mother|father|memor\w+|moving|heart\w*|promise\w*", "mystery":
    r"myster\w*|secrets?|detective|missing|disappear\w*|vanish\w*|stolen|thief|clues?|strange|who|riddle|crime", "clever": r"clever|tricks?|trick\w+|outwit\w*|greedy|king|bet|cheat\w*|smart|rich|contest|market|merchant", "animal":
    r"animals?|dogs?|cats?|fox\w*|bears?|mouse|mice|birds?|owls?|rabbits?|hedgehogs?|wolf|wolves|frogs?|ducks?|pigs?|goats?|horses?|elephants?|penguins?|snails?|fish|crows?|squirrels?|lions?|tigers?|turtles?|octopus",
    "everyday": r"neighbou?rs?|school|bus|office|work|kitchen|elevator|family|sister|brother|birthday|everyday|shop|apartment|teacher|driver|phone|wedding"}

# When nobody says what a story shall be about. A small model that has to think of something always thinks of the same: a girl, a forest, a glowing stone. Any of these goes with any other.
WHO = ["a ghost", "a retired pirate", "a night bus driver", "the worst magician in town", "a vampire", "a very polite burglar", "a king", "a dentist for dragons", "a grandmother with a motorbike", "a crossing guard",
       "a raccoon in a stolen suit", "a robot", "a wedding singer", "a detective"]
WANTS = ["wants to return something that is haunted", "has to share an elevator with an old enemy", "wants to win against the neighbor at any price", "has to pretend to be a doctor for one day", "wants to find out who eats the lunch in the fridge",
         "has been declared dead by mistake and wants that put right", "has to hide a cow in an apartment", "wants to be thrown out of a very friendly hotel", "has sold the same house to two people", "wants the last piece of cake",
         "has to give a speech for somebody nobody knows", "wants to complain about the end of the world"]
SNAGS = ["but the only witness is a parrot that lies", "but everybody is much too helpful", "but every lie comes true an hour later", "but somebody else says exactly the same", "but the form for that is only given out on Mondays", "but the other one has known it all along",
         "but the thing has a will of its own", "but a child has seen everything and wants money for it", "but it was the wrong door", "but everybody thinks that it is a show, and they clap"]
IDEAS_KEPT = 12
# What somebody says who has no idea yet, only a wish for one. The second part says of which kind, and that counts.
OPEN = set("""story stories tale film movie video cartoon animation animate animated short long little small nice good great cool best new original own another different first any some something anything whatever idea ideas surprise surprising
random choose pick think want wants like make tell write create show give please topic up about for with which that whose interesting beautiful amazing fantastic creative minute minutes second seconds kid kids child children everyone adults me own self yourself
characters character people named names scenes scene end ending turn turned happen happens""".split())
FLAVOR = set("""funny fun silly spooky scary creepy sad happy touching moving heartwarming emotional exciting adventure adventurous mystery mysterious clever crazy strange weird cute bedtime fairy christmas halloween everyday kind dark magical
fantasy""".split())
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
# The end that a small model puts after the end. It can go without anything being lost.
HAPPY = re.compile(r"""(?:.*\bhappily ever after\b|(?:and |so |in the end,? |from (?:that|then) (?:day|moment|night)? ?on,? )*(?:they|everyone|everybody|the (?:whole )?(?:town|village|family)|(?:the )?(?:two|three)(?: of them)?|[A-Z]\w+ and [A-Z]\w+) (?:all |both )?"""
                   r"""(?:lived happily|(?:were|was|became|remained|stayed) (?:all |now |very |so |always |the )*(?:happy|happily|best friends|best of friends|good friends|friends(?: forever)?))(?: (?:again|together|forever|ever since|now))*[.!]$)""", re.I)
TROUBLE = re.compile(r"\b(but|yet|until|too|only|without|no|not|nobody|nothing|never|gone|lost|stolen|missing|empty|stuck|late|locked|closed|cold|dark|broken|broke|tore|torn|fell|slipped|crashed|cracked|snapped|burned|leaked|sank|stopped|stops|wrong|cannot|cried|shook|worse|\w+n['\u2019]t)\b", re.I)
AIM = re.compile(WISH.pattern + r"|\b(will|shall|tomorrow|tonight|please|let['\u2019]?s|look(?:ing|ed)? for|search\w*|tr(?:y|ied|ies|ying)|before|afraid|looking forward|every (?:day|night|morning|evening)|where is|have to|i['\u2019](?:ll|d))\b", re.I)
FELT = re.compile(r"\b(?:felt|was|were|became|got|is|are) (?:very |so |really |suddenly |all |quite |a (?:little|bit) |now )*(?:sad|happy|afraid|scared|frightened|nervous|excited|proud|relieved|anxious|worried|lonely|overjoyed|disappointed|determined|grateful|hopeful|delighted|devastated|heartbroken"
                  r"|frustrated|thrilled|confused|curious|brave|joyful|desperate|terrified)\b(?! of the| to (?:see|be)\b)", re.I)
SUMMARY = re.compile(r"\b(?:(?:over|during|in|for) the (?:next|following|coming) (?:few |several |many |\w+ )?(?:days|weeks|months|years)|as (?:the )?(?:days|weeks|months|time|years) (?:went|passed|turned)|(?:days|weeks|months|years) (?:went by|passed)|after (?:many|several|countless|a lot of|a few) (?:\w+ )?(?:attempts|tries|"
                     r"adventures|challenges|obstacles|failures|days|weeks|months)|(?:many|several|countless|various|all kinds of) (?:\w+ )?(?:challenges|obstacles|adventures|difficulties|problems|dangers)|things (?:got|went|became|started)|(?:worked|works) (?:hard )?together|(?:along|on) the way,|with (?:teamwork|courage|determination|"
                     r"perseverance|patience|(?:the|her|his|their) help)|(?:soon )?became (?:good |best |close |fast )?friends|faced|overcame|embark\w*|journey(?:ed)?)\b", re.I)
# What everybody can say to everybody in every story. If that is all they say, one cannot tell them apart.
HOLLOW = re.compile(r"\b(?:we (?:can|will|must|have to|did|made) (?:do |make )?(?:it|this)(?: together)?|we did it|together,? we|(?:never|do not|don['\u2019]t) (?:give up|worry|be afraid)|believe in (?:you|yourself|us|me)|(?:i(?: am|['\u2019]m)|we(?: are|['\u2019]re)) (?:so |very |really )?(?:proud|happy|glad|grateful|sorry|scared|here for you)"
                    r"|thank you(?: so much| for)|you(?: are|['\u2019]re) (?:right|welcome|amazing|a (?:true|good|real) friend)|everything will be|i will help you|i['\u2019]ll help you|let me help|(?:good|great) (?:job|idea|work)|well done|what a (?:wonderful|beautiful|great|lovely) \w+)\b", re.I)
# A beginning that only says who somebody is, and an end in which all are nice to each other. Both are what a small model writes when nothing else comes to its mind.
SLOW = re.compile(r"(?:once\b.*|(?:there|it) (?:once )?(?:was|lived)\b.*|(?:the |an? |old |little |young )*[\w'-]+(?:,? (?:the|an?) [\w' -]+,?)? (?:was an? .*|lived .*|(?:always )?(?:loved|liked|enjoyed) .*))", re.I)
SWEET = re.compile(r"\b(?:hugg?(?:s|ed)|(?:smiled|laughed)(?: at (?:each other|him|her|them))?[.!]?$|(?:laughed|smiled|danced|ate|celebrated|played) (?:\w+ )?together|thank(?:s|ed)\b.*|(?:friends|friend)[.!]?$|cheered|(?:perfect|wonderful|happy)[.!]?$)", re.I)
SAID = re.compile(r'["\u201c]([^"\u201c\u201d]+)["\u201d]')
VAGUE = set("idea plan courage bravery love hope help hand hands voice luck truth time nothing friend friends friendship kindness patience determination strength trust memory mind heart eyes teamwork cleverness honesty it him her them "
            "himself herself themselves told something someone everyone".split())


class StoryError(ValueError):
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
    said = [s for s in said if len(s.split()) > 1 and not (len(s.split()) < 4 and re.search(r"\b(said|asked|called|whispered|shouted|answered)\b", s))]  # Where people talk, "said Ada" may come back.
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


SENSE = telling("make makes making made it the this story tale more much really please better improve fix coherent coherence coherently sense logic logical confusing confused together hang hangs work works flow flows boring dull "
                "interesting exciting use rule therefore but and then change adjust so that less very little parts everything put right")


ABOUT = re.compile(r"\b(?:story|stories|tale|chapter|write|film|movie|cartoon|animate|animation|video|series)\b[^.!?\n]{0,60}?\b(?:about|of|on)\b\s+([^.!?\n]{3,200})", re.I)
NO_THING = re.compile(r"(?:ness|ship|ity|tion|sion|ment|ence|ance|ing|ism|ful|less|ous|ive|ly)$")  # Loneliness, friendship: a story can be about that without saying so.


HOW_MADE = re.compile(r"[,;]?\s+(?:and\s+)?(?:in|with|using|as|about)\s+(?:[\w-]+\s+){0,6}?(?:styles?|looks?|parts?|episodes?|seconds?|minutes?|words?|voices?|music)\b.*", re.I | re.S)  # How it is made is not what it is about.


def concrete(idea):
    """What a wish names that one would see in the story: "griffin" and "eggs" of "a sad story about griffin eggs", and nothing of "a story about courage"."""
    plain = OPEN | FLAVOR | VAGUE | set("how why what when where who get gets got have did make made write tell find happen people person kid child children word words chapter next ending mood tone people about idea scene hero growing old young big day night life death world family time first last".split())
    return [w for w in dict.fromkeys(shorts.bare(idea).split()) if w not in plain and not NO_THING.search(w) and telling(w) - LITTLE - telling(" ".join(plain))]


def elsewhere(idea, text):
    """What the wish names, if not one thing of it is in the text. Asked for griffin eggs, he told of Diogenes in his barrel five times, and the fifth one was handed over."""
    wanted = concrete(idea)
    if not wanted or telling(" ".join(wanted)) & telling(text):
        return []
    from . import explain  # It needs this module itself. It knows the other names of things: a gryphon is a griffin.
    same = lambda t: {name for _, _, name in explain.standing(t)}
    return [] if same(" ".join(wanted)) & same(text) else wanted


def lost(idea, told, text):
    """What the wish names, if a written story has left it. A mail carrier who is called Ada all the time is still one: so it is enough if the story is the one that he had
    planned, and that one is about the wish."""
    missing = elsewhere(idea, text)
    mine, plan = telling(text) - LITTLE, telling(told) - LITTLE
    return [] if missing and not elsewhere(idea, told) and len(mine & plan) >= .3 * min(len(mine), len(plan)) else missing


def named_by_user(asked):
    """What the user themselves said that the story is about, or ""."""
    found = ABOUT.search(asked)
    return HOW_MADE.split(found[1])[0].strip(" ,;:") if found else ""


def rename(text, known="", shown=()):
    """Another name for everybody who got the one that a small model gives to everybody, unless it was asked for. The same everywhere in the text.
    Shown are the examples that he has seen: a name out of one of them goes, too. For that alone, the story need not be written again."""
    for stock, fresh in [(stock.union(*(tale[sex].split() for tale in shown)), fresh) for (stock, fresh), sex in zip(STOCK, ("she", "he"))]:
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
    tale = re.search(r"\bfairy|\bhappily\b|\bbedtime\b", idea, re.I)  # There "happily ever after" belongs to it.
    for _ in range(2):  # Seldom more than two sentences of it.
        if sum(map(len, paragraphs)) > 5 and not re.search(r'["\u201c\u201d]', paragraphs[-1][-1]) and (LESSON.match(paragraphs[-1][-1]) or not tale and HAPPY.match(paragraphs[-1][-1])):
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


def fitting(idea, dice=random):
    """The examples for a film of this idea, the best first: one of its kind, and never one with the things that the idea is about, because he would tell that one
    again. He sees the first while he thinks it up and the second while he writes, so that nothing pulls him towards one of them twice."""
    about = telling(idea)
    fits = lambda tale: (-len(about & telling(f"{tale['things']} {tale['she']} {tale['he']}")), len(set(re.findall(rf"\b(?:{KINDS[tale['kind']]})\b", idea, re.I))))
    return sorted(dice.sample(TALES, len(TALES)), key=fits, reverse=True)


def runs(text, long=6):
    row = shorts.bare(text).split()
    return {" ".join(row[n:n + long]) for n in range(len(row) - long + 1)}


def copied(text, shown, known=""):
    """Whether he tells an example again: in its words, or in his own with half of the things that it is about, though nobody asked for them."""
    for tale in shown:
        if len(runs(text) & runs(f"{tale['told']} {tale['filmed']}")) > 2 or len((telling(tale["things"]) & telling(text)) - telling(known)) > len(tale["things"].split()) / 2:
            return True
    return False


def unborrowed(text, shown):
    """Without the sentences that stand in an example."""
    known = set().union(*(runs(f"{tale['told']} {tale['filmed']}") for tale in shown))
    return "\n\n".join(p for p in (" ".join(s for s in shorts.split_script(paragraph) if not runs(s) & known) for paragraph in re.split(r"\n+", text)) if p)


def open_wish(idea):
    """Whether somebody wants a story and does not say what about: "a story", "something funny"."""
    return not telling(idea) - telling(" ".join(OPEN | FLAVOR))


def invent(home, wish="", keep=True, dice=random):
    """An idea for somebody who has none: who, what they want and what stands in the way, put together by dice, and nothing of it from the last ones."""
    try:
        past = [i for i in json.loads((home / "story-ideas.json").read_text(encoding="utf-8")) if isinstance(i, str)][-IDEAS_KEPT:]
    except (OSError, ValueError, TypeError):
        past = []
    parts = []
    for some in (WHO, WANTS, SNAGS):
        recent = " / ".join(past[-(len(some) // 2):])
        parts.append(dice.choice([p for p in some if p not in recent]))
    idea = f"{parts[0]} {'who ' if ' who ' not in parts[0] else 'and '}{parts[1]}, {parts[2]}"
    if keep:
        try:
            (home / "story-ideas.json").write_text(json.dumps([*past, idea][-IDEAS_KEPT:], indent=1), encoding="utf-8")
        except OSError:
            pass  # The film matters more.
    flavor = [w for w in dict.fromkeys(shorts.bare(wish).split()) if w in FLAVOR]
    return idea + (f". It is a {' and '.join(flavor)} story" if flavor else "")


def weak(story, idea=""):
    """What is weak about a story for a film, as far as it can be counted, each as a sentence that tells him what to do. The worst first. Only what is wrong beyond doubt: he
    writes the story once more because of it, and a good one does not get better by that."""
    said, talk = shorts.split_script(story), SAID.findall(story)
    if len(said) < 6:
        return []
    told = [s for s in shorts.split_script(SAID.sub('""', story)) if len(re.findall(r"\w+", s)) > 2]
    plain, found = " ".join(told), []
    trouble = sum(bool(TROUBLE.search(s)) for s in said[1:-1])
    if trouble < 2 and not any(AIM.search(s) for s in said[:max(3, len(said) // 2)]):  # Only both together. With a cow in the kitchen nobody has to say what they want.
        found.append("Nobody wants anything and nothing goes wrong. At the beginning somebody says what they want and why it has to be today. The first try makes it worse, and only the second one works.")
    elif not trouble:
        found.append("Nothing goes wrong. Something stands in the way, the first try makes it worse, and only the second one works.")
    if not GENTLE.search(idea):
        if (OPENING.match(said[0]) or SLOW.fullmatch(said[0].strip(' .!?"'))) and not any(TROUBLE.search(s) for s in said[:2]):
            found.append(f'"{said[0]}" only says who or where somebody is. Begin with the first thing that is wrong, and tell the rest on the way.')
        if SWEET.search(SAID.sub(lambda m: m[1], said[-1])) and not TROUBLE.search(said[-1]):
            found.append(f'"{said[-1]}" is a nice end that everybody expects. End with the one thing that turns out to be different from what one believed, and stop there.')
    if late := names(" ".join(said[-max(2, len(said) // 5):])) - capitals(" ".join(said[:-max(2, len(said) // 5)])) - capitals(idea):
        found.append(f"{' and '.join(sorted(late))} is new at the end. Whoever is there at the end is seen at the beginning.")
    if row := chain.strung(told):
        found.append(f'"{" ".join(row[0].split()[:6])} ..." and {len(row) - 1} more only say that something comes next. Let it happen because of what was done before, or against it, and leave out what would not be missed.')
    last = SAID.search(said[-1])
    if last and LESSON.match(last[1]) and not re.search(r"\b(moral|lessons?|fables?|parables?|teach\w*|learns?)\b", idea, re.I):
        found.append(f'"{last[1]}" is a lesson. End with something that one can see, or with a joke.')
    if len(sums := list(dict.fromkeys(m[0] for m in SUMMARY.finditer(plain)))) > 1:
        found.append(f"{' and '.join(f'“{w}”' for w in sums[:3])} only sums it up. Show one moment instead: who does what, and what does it do to them?")
    if len(felt := list(dict.fromkeys([*(m[0] for m in FELT.finditer(plain)), *worn(plain)]))) > 2:
        found.append(f"{' and '.join(f'“{w}”' for w in felt[:3])} only names a feeling. Show what they do then, with their hands or with a thing.")
    if len(talk) < 2 and len(story.split()) > 90:
        found.append("They hardly talk. At least four times somebody says something short, in quotation marks, and wants something by it.")
    elif len(hollow := [t for t in talk if HOLLOW.search(t)]) > max(1, len(talk) * .4):
        found.append(f"{' and '.join(f'“{t}”' for t in hollow[:2])} could be said by anybody. Everybody talks in a way of their own: one asks, one jokes, one grumbles.")
    firsts = [re.findall(r"\w+", s)[0].lower() for s in told if not s.startswith('"')]
    row = next((a for a, *rest in zip(firsts, firsts[1:], firsts[2:], firsts[3:], firsts[4:]) if set(rest) == {a}), "") or next((f for f in firsts if len(firsts) > 7 and firsts.count(f) > .6 * len(firsts)), "")
    if row:
        found.append(f'Too many sentences begin with "{row.capitalize()}". Begin some with when, where, or somebody else.')
    if len(long := [s for s in told if len(s.split()) > 22]) > 2:
        found.append(f'"{" ".join(long[0].split()[:8])} ..." and {len(long) - 1} more sentences are too long for one picture. Make two of each, of at most 14 words.')
    return found


class Teller:
    def __init__(self, box, ask):
        self.box, self.ask, self.notes, self.tip, self.past = box, ask, [], "", ""
        self.hooked = False  # Whether it is for a film that needs a hook.
        self.turned = None  # The end that he found instead of the one that everybody expects; see ending.py.
        self.chain = None  # How the last story hangs together; see chain.py.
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

    def role(self, tip="", hook=False):
        """Who he is while he writes: the craft, what practice has taught him, and what the user said about stories."""
        wishes = [f for f in self.box.facts() if re.search(r"\b(stor(y|ies)|tales?|chapters?|writ(e|es|ing)|characters?|endings?)\b", f, re.I)][:8]
        return (f"{ROLE}\n\nWhat you know about stories:\n" + "\n".join(f"- {rule}" for rule in [*CRAFT, *(HOOK if hook else []), *learned(self.box.home), *([tip] if tip else [])])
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
        told = rename(max(good, key=lambda t: soundness(t) + .3 * drive(t), default=told), f"{idea} {before} {self.past} {' '.join(self.box.facts())}")
        if not good and not before:
            told = self.keep_to(told, idea)
        return self.hang(told, idea, 4, before) if good else told

    @staticmethod
    def keep_to(text, idea, told=""):
        """The text, if it is about what was asked for at all. A wrong story is worse than none: the user reads it to the end before they see it."""
        if text and (missing := lost(idea, told, text)):
            raise StoryError(f"The model kept writing about something else and not about {' or '.join(missing[:4])}, so nothing was saved. Try again, or say in one or two sentences who is in the story and what happens to them.")
        return text

    def hang(self, told, idea, most, before="", wishes=""):
        """The telling, with everything thought up anew that only comes "and then"."""
        told, self.chain = chain.tighten(self, told, f"{idea} {before}", most, lambda new: not self.astray(new, idea, before))
        self.turned = None
        if not before and not GENTLE.search(f"{idea} {wishes}"):  # A chapter in the middle does not end the story.
            better, turned = ending.turn(self, told, f"{idea}. {wishes}" if wishes else idea)
            if turned and not self.astray(better, idea):
                told, self.turned = better, turned
        return told

    def tell_once(self, idea, words=500, before="", fault="", example=EXAMPLE, hook=False):
        end = ("it gets worse with everything they try, and in the end it turns out that something was quite different from what one believed" if hook else
               "it gets worse, and then they see what they can do with something small that was there from the beginning, and they do it themselves, though it costs them something")
        return clean(self.ask(self.role(self.tip, hook), f"Before you write a story, you tell a friend what happens in it, in {max(7, min(14, words // 70))} or so sentences, in the past tense. "
                              "Who is it about, what do they want, and why? What goes wrong, what do they do about it, and what does that lead to? Between two sentences one can always say BUT or THEREFORE, never only AND THEN: what they do makes the next thing happen, "
                              f"{end}. Few people, few things. " + ("" if hook else "Nothing magical, unless it is asked for.") + "\n\n"
                              f"You told the story of {example[0]} like this:\n{example[1]}\n\n{before}Now tell another one, with other people and other things. This is what it has to be about: "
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
        both answers are good, and one more if a program finds something weak in it; the long way of make() would take longer than the filming."""
        if open_wish(idea):
            idea = invent(self.box.home, idea, not self.box.private)
        fault, told, tales, hook = "", "", fitting(idea), not GENTLE.search(f"{idea} {wishes}")
        self.hooked, known = hook, f"{idea} {wishes} {' '.join(self.box.facts())}"
        for _ in range(TRIES):
            self._go_on()
            tale = tales[0]
            try:
                last = self.tell_once(idea, 490, "", fault, (tale["of"], tale["told"]), hook)
            except RuntimeError:  # No usable answer. The next one may be better.
                self._go_on()
                continue
            if copied(last, [tale], known):
                fault = "\nYour last one was not good: It copies the example."
                tales.append(tales.pop(0))  # Another example, or he copies it again.
                continue
            last = rename(last, known, [tale])
            told = last if not told or elsewhere(idea, told) else told
            if not (wrong := self.astray(last, idea)):
                told = self.hang(last, idea, 2, wishes=wishes)  # Somebody waits for the film, so only the worst.
                break
            fault = f"\nYour last one was not good: {wrong}"
        best, fault = "", ""
        known = f"{idea} {told}"
        self.box.tell("1. Writing the story.")
        for number in range(1, TRIES):
            self._go_on()
            tale = tales[number]
            raw = self.reads(self.role(self.tip, hook), f"You write a story that is filmed as an animated film at once. The story of {tale['of']} was filmed like this:\n\n{tale['filmed']}\n\nNow another one. Take no names, things or jokes from that one. The idea: {idea}\n"
                           f"What happens in it:\n{told}\n{wishes}\nWrite it the same way:\n- About {words} words, not more. Every sentence has at most 14 words, and one can see what happens in it.\n- At most 4 people or animals, each with a "
                           "short name or one plain word. Two to four places. Say where they are when they go somewhere.\n- They talk to each other: 6 to 10 spoken sentences of at most 10 words, in quotation marks, and always with who says it.\n"
                           "- What counts in the end is seen at the beginning.\n- One sees or hears why the next thing happens: because of what somebody did, or against what somebody wants. Do not begin sentences with Then.\n" + elements.HINT + "- The first sentence is in the middle of the trouble. The last one is the surprise: it can be seen or is said by somebody, and nothing comes after it.\n" + (f"- It ends with this, and nobody says a word before that gives it away: {self.turned['new']}\n" if self.turned else "") + "Write only the story, without a title." + fault, None, steady=False) or ""
            text = rename(unborrowed(unpreached(clean(raw), idea), [tale]), known, [tale])
            wrong = "It copies the example." if copied(raw, [tale], known) else f"It says nothing about {' and '.join(off[:4])}. That is what it has to be about." if (off := lost(idea, told, text)) else self.unfilmable(raw, text, words, idea, told)
            if not wrong:
                return self.sharpen(text, words, idea, told)
            best = max(best, text, key=lambda t: (min(len(t.split()), words), '"' in t))
            fault = f"\nYour last try was not good: {wrong}"
        return self.keep_to(best if len(best.split()) >= 40 and not lost(idea, told, best) else told, idea, told)

    @staticmethod
    def unfilmable(raw, text, words, idea, told):
        """What makes it useless for a film, or ""."""
        size = len(text.split())
        return ('You went round in circles with "He did this. He did that."' if circling(raw) else f"It has only {size} words. Tell all of it, to the end." if size < words * .5
                else f"It has {size} words. Tell it in {words}." if size > words * 1.6 else "Nobody says anything. Let them talk to each other, in quotation marks." if not re.search(r'["\u201c]', text)
                else f'"{help_}" That is help from outside.' if (help_ := rescued(text, f"{idea} {told}")) and not rescued(told) else "")

    def sharpen(self, text, words, idea, told):
        """The story once more if something is weak in it, and only once. He sees his own story and what exactly is wrong, and no example. The new one counts only if it is
        still the same story, still a usable one, and better in what was counted."""
        if not (faults := weak(text, idea)):
            return text
        raw = self.reads(self.role(self.tip, not GENTLE.search(idea)), f"This story is filmed as an animated film at once:\n\n{text}\n\nThis is not good in it:\n" + "\n".join(f"- {f}" for f in faults[:2])
                         + f"\nWrite the whole story again, so that this is put right. Keep the same people, what happens and all that is good. About {words} words, sentences of at most 14 words, and who speaks is always named. "
                         "Write only the story, without a title.", None, steady=False) or ""
        new = rename(unpreached(clean(raw), idea), f"{idea} {told} {text}")
        same = telling(text) - LITTLE
        better = len(weak(new, idea)) < len(faults) and len(same & telling(new)) >= .4 * len(same) and not lost(idea, told, new) and not self.unfilmable(raw, new, words, idea, told)
        return new if better else text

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
        """A few true things, so that the story takes place somewhere real. A story does without them if that fails."""
        from . import explain
        if card := explain.CARDS.get(explain.card_of(" ".join(concrete(idea)))):  # Checked before, and about nothing else.
            return "\n".join(f"- {s}" for s in [*card["steps"], card["surprise"]])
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
                    known = capitals(f"{idea} {what}")  # Who is named on a strange page has no business in the story: he takes them for its hero.
                    kept = [line for line in answer.strip()[:900].splitlines() if not names(line) - known]
                    if any(re.search(r"\w", line) for line in kept):
                        return "\n".join(kept).strip()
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
        talk = self.voices(told, known)
        story = self.write(idea, told, words, facts, known, talk)
        if not before and lost(idea, told, story):  # The plan was right, and he lost it while he wrote. The details from the internet are what mostly leads him away.
            story = self.keep_to(self.write(idea, told, words, "", known, talk), idea, told)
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
        if not re.search(r"\n\s*\n", story):  # Every line is a paragraph then, or the whole story would be written again for one step.
            story = story.replace("\n", "\n\n")
        title = text.strip().partition("\n")[0].strip() if body(text) != text.strip() else "The story"
        if len(story) > 20000:
            raise StoryError("That is too long to work on at once. Save one chapter in a file of its own.")
        self.step = 3
        self.box.tell("1. Reading it.")
        faults = [wish] if wish else []
        if not wish or re.search(r"coheren|sense|together|confus|logic|better|improve|fix|therefore|and then|boring|dull|interesting|exciting|flow", wish, re.I):
            self.box.tell("2. Finding what does not fit.")
            for at, fault, better in chain.gaps(self, [p.strip() for p in re.split(r"\n\s*\n", story) if p.strip()]):
                self.where[fault] = at, at, better
                faults.append(fault)
            found = [*self.gaps(story), *self.late(story), *(f for f in faults if f != wish)]
            faults = [wish] * bool(telling(wish) - SENSE or wish and not found) + found  # "Make more sense" is what was looked for. "And the dog shall talk" is a wish of its own.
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
