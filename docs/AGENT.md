# Spedicus agent

An AI agent on your own PC. You type a task in the browser and it does it, showing
each step. It uses a free open model run by [Ollama](https://ollama.com), so there
are no credits. The model runs on your PC; the internet is used only to look things up,
and `--offline` turns that off.

## Start it (Windows)

Double-click `Spedicus.cmd` in this folder. It offers to install the two free programs it needs,
[Python](https://www.python.org/downloads/) 3.10 or later and [Ollama](https://ollama.com/download),
if they are missing. You can also install them yourself and run `python Spedicus.py`.

The first start downloads the model, about 3 to 7 GB. Spedicus then loads it, and your browser then opens at
http://127.0.0.1:7860. Close the black window to quit.

On Mac or Linux, run `python3 Spedicus.py`.

## Updating

**Is there no Update button in your Spedicus yet?** Then download it once more: close the black window of the old one,
[download the new one](https://github.com/WiffCoil/Spedicus-AI/archive/refs/heads/main.zip), unzip it and start
`Spedicus.cmd` in the new folder. Your chats, memories and world are there, and in the same browser
your colors too. From then on start Spedicus
from the new folder. You can delete the old one, unless you put files of your own in it.

When there is a newer version on GitHub, an **Update** button appears at the top of the page. One press
gets it, checks it, keeps a copy of your things and starts Spedicus again, usually in a minute or two. The page comes
back by itself, with the same chat and what you were typing. Leave the black window open meanwhile.
**Settings** shows which version you have, what is new, and **Check for updates**.

- **Your things stay.** Chats, memories, the world and everything else are in your home folder, not with the
  program. Before each update a save file goes to `.spedicus/saves`; the last five are kept.
- **If the new version does not start**, the one before it comes back by itself. **Go back to the version before** in
  Settings does the same. If the page itself does not work, open a command window in the folder of
  `Spedicus.cmd` and run `Spedicus.cmd --last-version`. Going back changes the program, not your things. If the
  older version cannot show something that the newer one made, load the last file called "before an update" from
  `.spedicus/saves` with **Load a save file**. If it does not start at all, the newer one comes back.
- **Keep the folder you downloaded** and start Spedicus from there as always. New versions are put beside your
  data, in `.spedicus/program`, so the files in the folder you downloaded stay as they are.
- **If you changed program files**, your changes go along. If the new version changed the same file, Spedicus
  asks first, because then yours are left out.
- It looks for updates at every start and once a day. GitHub sees your internet address, as every website does,
  and nothing else about you. With `--offline` it does not look. A copy made with git is updated with `git pull`.
- It waits until an answer or a video is finished. Close a private chat first,
  because it would be lost.
- Spedicus runs in one window at a time. A second one says so and stops.

## Save file

**Save everything to a file** in Settings makes one zip with your chats, memories, corrections, library notes,
colors, and its world with the 3D models, its lessons and its character. Use it as a backup, or to move to a
new PC: install Spedicus there and press **Load a save file**.

- **Not in it:** your sign-ins at YouTube and TikTok, your posting schedule, the guest code, add-ons that
  download again by themselves, and files in `Spedicus-Workspace`, such as videos. Copy that folder yourself.
- Something damaged, such as a chat that can no longer be read, goes along in the folder `damaged` of the zip,
  but is not loaded.
- **Loading replaces** what is on that PC. A copy of that is kept first, in `.spedicus/saves`. The file is
  checked completely before anything changes, and it is loaded all or not at all.
- Anyone who has the file can read your chats. Deleting a chat does not remove it from save files, also not
  from the automatic ones.
- Only load files that you made yourself. Spedicus refuses files with anything strange in them, but memories
  and rules from somebody else would still change how it behaves.

## Things to try

- Sort my downloads folder by type
- Make a web page about my cat and open it
- Which files in my Documents folder are the biggest?
- Remember that I like short answers
- What is the latest version of Python? Look it up.
- Study how to look after oak trees (saves notes it can use later)

The list next to **+** sets when it reasons before acting. *Thinks when stuck* does so only after
something goes wrong. *Always thinks* is slower but can help with puzzles and tricky tasks.

## Finding your way on the page

- A new chat starts with things to try. **+** in the message box has them too, and adds files. You can also drop files
  on the page or paste a copied picture.
- Talk to it while it works, for example in the middle of a video: ask how far it is, chat, or tell it what to do next. It answers right
  away and the work goes on. What you ask it to do is done after the job it is at. If it cannot answer just then, the message waits above
  the box and goes out when it is done.
- **Change** under your last message, or the up arrow in the empty box, takes that message back so that you can word it
  differently. **Try again** asks the same once more. What it already did to files stays done.
- What it did between two answers is one line, such as *5 steps*. Click it to see each step.
- **Things he made** shows every video, picture and web page from your saved chats. **What he remembers** lists what it
  knows about you, with a button to forget each thing.
- **⋯** at the top renames the chat, saves it as a file, deletes it, and lists the keyboard shortcuts.

## Long jobs

A video, a cartoon and other long jobs get a card with a bar. Spedicus swims along it. Each piece of the bar is a step,
and its length is that step's share of the time. The first time these shares are guesses. After that it knows how long
each step takes on your PC and says how much time is left, also for a longer or shorter video. Between two messages the
bar moves on by estimate, so it can wait for a while near the end of a step. *Tell me when it is done* shows a Windows
message if you are looking at something else by then.

The times are in `.spedicus/pace.json`. Delete it to start afresh, for example with a new graphics card.

## Personality

In **Settings**, **Personality**, choose how much of itself Spedicus shows when you talk: *Plain* gives short answers,
*Himself* has opinions, jokes and a good ear, *Full strength* has more of all that. Work goes the same way with each.
In every new chat something else is on its mind. Who it is stands in `spedicus/agent/personality.py`, in plain words,
so you can change it there.

## Chats and folders

Chats are saved as you go and listed on the left. They are sorted by day. Click **⋯** next to one to rename it, delete
it, or type a folder name to file it under. A folder appears when a chat is in it and goes when
it is empty. Search looks inside the chats too.

They are stored in `.spedicus/chats.db` in your home folder. [Save file](#save-file) is about backups.

**Delete chat**, under **⋯** at the top, removes the open chat. It also removes it from the action log and from
the examples you saved with *Good answer*. Files it made for you stay, and so does anything it
remembered; ask it to forget that. **Settings** has a button that deletes every chat. Log entries
from before this feature are only removed by *Delete all chats*.

## Downloads and uploads

While Spedicus fetches something, the chat shows the exact name of the file with a bar, how much of it
has arrived, how fast it goes and about how long it still takes. **Downloads**, in the message box,
lists everything that was downloaded or uploaded since Spedicus started: add-ons, the models, videos sent
to YouTube and files you added. Files added in a private chat are left out, and the list is gone when
Spedicus closes. For small add-ons that come from Python's own shop the bar only moves back and
forth, because that shop's program does not say how far it is.

## Pictures, videos, sound and PDFs

Press **Add file**, or drop a file on the page, and ask about it: *"What does this letter want from
me?"*, *"What happens in this video?"* or *"Save this to the library."* It uses the same model it chats with. Nothing leaves your PC.

- **Photos:** jpg, png, webp, heic and heif (iPhone), avif, gif, bmp, tiff and most others.
- **Videos:** mp4, mov, mkv, webm, avi, wmv, flv, mpg, 3gp and most others. It looks at up to 12 moments spread over the video, so it
  can miss something short. It also writes down what is said, with times.
- **Sound:** mp3, wav, m4a, flac, ogg and most others, up to the first hour. It writes down speech in English. It cannot judge music.
- The first video installs the video editor (30 MB), and the first one with sound also what it needs to listen (see [Talking to it](#talking-to-it)), 670 MB.
- 3D files do not work yet.
- The first PDF installs a small reader (4 MB), which needs the internet once.
- PDFs are read five pages at a time.
- Check numbers that matter. It read our three test pictures without a mistake, but it can misread
  a bad photo, and handwriting is untested.

## Making pictures

Ask *"Make a picture of a fox reading a newspaper, cartoon style"*. Say **tall** or **wide** if it
should not be square. The picture appears in the chat and is saved in the current folder.

- The first picture downloads the model: 5.2 GB, once. If the download breaks off, ask again and it
  carries on where it stopped. After that it works offline.
- It uses your graphics card, whether NVIDIA, AMD or Intel. Without one it still works, but takes
  several minutes and makes a smaller picture.
- The chat model leaves the graphics card while it draws, so the next answer takes a little longer.
- The program is [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), which runs
  Stable Diffusion and its successors. The model is FLUX.2 klein 4B, by the people who made Stable
  Diffusion. Its Apache 2.0 license lets you use the pictures for anything, also to earn money.
- **A character, thing or place that must look right:** just name it, *"Draw Pikachu as a pirate"*, or add *"look online for a reference"*. It finds a
  picture on the internet, looks at it and draws from it, and tells you which page it used. Characters from anime and manga come from
  MyAnimeList, everything else from Wikipedia or the first pages a search finds. It is a new drawing, so small details can differ, and such
  characters belong to their makers: think before you sell or post one.
- It refuses sexual pictures of children and of characters it looked up, and it does not draw from photos of real people.

### Larger and sharper

Ask *"Make holiday.jpg larger"*. It saves a copy that is 4 times as wide and high, or 2 times if you say so, and never touches the
original. For drawings, cartoons and logos, say that it is one. It uses Real-ESRGAN, the engine inside Upscayl (45 MB, once).

- It needs a graphics card. Without one it can take many minutes.
- It makes up fine detail that was not there. Photos of people can look too smooth; the original often looks better.

### What is in my photos

Ask *"Which photos in this folder have a dog?"*, *"How many cars are in street.jpg?"* or *"Sort these photos by what is in them"*. It
knows 80 kinds of things, such as people, animals, vehicles, food and furniture, and looks at several photos a second, on the
processor. It uses the model YOLOX (70 MB, once). It misses small things and sometimes sees a kite where there is a window. It does
not know who somebody is.

## Web pages

Ask *"Make a web page for my bakery"* and give the facts: what you do, prices, address, opening hours, how to reach you. Spedicus writes
the words and picks a mood and colors that fit the kind of page. The design itself is done by code, so it always comes out tidy, also on a phone.
You get one html file that works without internet and that you can put on any web host.

- Sentences with numbers that you did not give are thrown out, so that it cannot make up prices or years. Still read the rest before you use it.
- To use pictures, put them in the folder and name them, or ask it to make them first.
- To change something, ask for it: *"Make the main color dark green"*.

## How-to guides

For larger jobs Spedicus can look up one of about 1,200 guides by professionals, for example on writing, games, websites and data. Say *"Look up a guide
for ..."*, or let it decide. The guides come from the internet and were written by strangers. It gets only the steps, never the text itself.

## Checking your code

Ask *"Check the folder my-app for security holes"*. Code finds every risky line, such as a database question or a command,
and Spedicus follows the value back to see whether somebody outside controls it. You get a report in plain words with the line and what to do. It only reads your code and attacks nothing.
It is a small model: it misses things and can be wrong, so do not count on it for anything that matters.

## Short videos

Ask *"Make a short about why octopuses have three hearts"*. It works like an assembly line, one
job after another: research, write the script, check the facts, record the voiceover, draw the
animation, make the music and sounds, edit, and check the finished video. You get a 1080x1920 video with captions that follow
the voice, and `post.txt` with a title, caption and hashtags. Both are in `Shorts` in the current
folder.

- **Story:** a video begins in the middle of a moment that "you" know, and then asks the question it is about. The answer is a story, not
  a list of facts: something has a job, something is in its way, and one thing leads to the next. After the middle comes a surprise, and the
  last line goes back to the first moment. Spedicus first finds out step by step how it really goes and checks that, then tells it, and
  then checks every line again. The voice takes its time, about 130 words a minute.
- **Five kinds of stories:** a riddle (*why doesn't a gecko fall off the ceiling?*), a case with suspects (*who stole your sleep?*), an invention
  (*why is the pipe under your sink bent?*), a mystery from history (*why did monks draw knights who fight snails?*) and a creature of legend
  (*how did people get hold of a griffin egg?*), told the way the old stories tell it, with what was really behind it. The question decides which
  one it is. Each has its own turns and a finished film to learn from, in `spedicus/agent/storybook.json`; more can be added there.
  He tells every story three times and takes the one that hangs together best. Lines that repeat something or give away the end go out, and a
  line that comes out of nowhere is tied to the one before.
- **His own ideas:** *"Make a short, your idea"*. He takes a question from the storybook that he has not used yet. For these 101 questions the storybook
  has the whole story, with facts that were checked before. He tells it line by line in his own words, and a line in which he loses a fact or makes one
  up stays as it was written. *"Make a short about why mosquitoes bite me"* finds its story as well. Everything else he looks up and makes up himself.
- **Animal facts:** *"Make a video with an animal fact"* or *"Make a video about bee facts"*. He knows 33 animal stories that were checked, from the bees that cook a hornet to the wombat
  that poops cubes, and tells each of them once before he looks for new ones on the internet. For *"sea animals"* or an animal that he has no story about, he does his research as always.
- **If something breaks while he films:** a lost connection or a browser that stops does not end the film. He goes on with the pictures that are
  still missing. If it does not work at all, the message says what went wrong and how many pictures there were.
- **Only the script:** *"Write only the script for a short about why popcorn pops"* is much faster than a whole video. The text file has the script,
  and below it how he wrote it: the kind of story, the scenes he planned, all three tries, his storyboard, and what the checks changed. A finished video has the same in `how-it-was-written.txt`.
  That is what somebody needs who wants to help him to get better.
- **Animation:** solid 3D people act out every line, drawn like a cartoon with ink lines and lit like a film, with soft
  shadows, shine and a background that is out of focus: a farmer digs, a cook stirs, a worker pushes,
  in 38 places, from a kitchen to an old town, a courtroom, the deck of a ship, the inside of the body or a machine. Things are cut open to show what is inside and get
  their name written on them, and the camera moves and changes its view. The first picture shows what the video is about in a few
  large words. What the video is about
  has the leading part, the film stays in one place unless the story travels, and every place looks the same whenever it is seen: the same time of day, the same things in it, and everything as big as before. What something is only compared with is not shown. It uses your graphics card if there is one, and draws without it if not, only slower.
- **27 art styles, each with a title:** ask *"Show me your art styles"* and you get a picture of all of them. Then name one: *"Make a 30 second video about bees
  in the neon sign style"*. The whole video is in that style, the lettering too: people, things and places always look as if the same hand had drawn them.
  If you name none, he takes turns between those that make a film of their own, Studio 3D and the ones that he invented himself. Painted film and Super toon are for made-up cartoons; there, Super toon is the usual one.
- **Room for everything:** two things are never in the same place. Before a scene is filmed, each thing gets the nearest free spot that carries it, or becomes
  smaller until it fits. Big things stand on the floor as high as they really are, and only what turns on them turns: the blades, not the windmill.
- **Things:** 229 are built in 3D. For any other, he uses one of Google's free Noto drawings if the line really names it. Their maker has to be
  named, which `post.txt` does, so keep that part when you post.
- **Things he does not know** he looks up: what the word means, and a real picture of it. He keeps both in his book of words, and draws his own version, which he
  uses again in later videos. That needs the picture model (5 GB, once). A video gets up to 5 new things, or 1 without a graphics card, because one drawing then takes
  about 10 minutes. If no picture shows just that thing, it is left out and looked for again the next time. Nothing else is shown in its place.
- **More films to learn from:** `spedicus/agent/stage/films.json` has eight, and Spedicus follows the one that is most like yours.
  You can add films of your own there, in the same form.
- **Only pictures that move:** ask for icons. Then there are no people, only the things that each line talks about.
- **Facts:** every line, the title and the caption are checked one by one against the sources. A line that is wrong is written again,
  or left out. Some steps are so well known that no source spells them out. Spedicus asks itself about those a second time, and
  `facts.txt` marks them COMMON KNOWLEDGE, so look at them before you post. It also shows what every other line rests on.
  Spedicus does not post a video with unconfirmed facts unless you say so.
  When no page answers your question, or only a part of it, or only the same question in other words, the notes about the video say so.
- **Your own words:** give it the exact script and it will not change them. It does tell you which
  lines it could not confirm.
- **Your own pictures or clips:** say which folder. It looks at the photos and matches them to the
  lines. Clips are used in order.
- **Real photos:** ask for photos. They come from Wikimedia Commons, only ones that may be used
  freely, with their makers in `post.txt`. Lines without a good photo are animated.
- **Music and sounds:** hearts beat, things pop, whoosh and land as you see them, with quiet music under
  the voice. Spedicus works out every sound itself, so nobody else owns any of it and there is no one
  to credit. The music fits what is shown and differs for each topic. Ask for calm, curious, upbeat or tense music,
  for only sound effects, or for only the voice. You can also name a music file of your own; use
  only music that you may post.
- **Voice:** say which one, for example heart, bella, emma, michael, fenrir or george.
- The first video installs the voices and the editor: a 200 MB download, 430 MB on disk. The voices
  do not work with Python 3.14 and later. If your PC only has such a Python, Spedicus fetches a small one of its own, 25 MB,
  into its `addons` folder, and uses it only for these parts. Your own Python stays as it is.
- Watch each video before you post it. The check is strict, but a small model can still miss a mistake,
  and it only knows what its sources say.

### Posting to YouTube

After connecting once, say *"Post it"* or *"Make a short about ... and post it"*. It uses the title and
text in `post.txt`, which you can change first, and marks the video as made with AI. It posts publicly
unless you say private or unlisted, and does not post the same video twice unless you ask.

Connecting takes about ten minutes and is free. Do it on the PC where Spedicus runs:

1. **Channel:** on [youtube.com](https://www.youtube.com), click your profile picture and choose
   **Create a channel**, if the account has none.
2. **Project:** go to [console.cloud.google.com](https://console.cloud.google.com), sign in with the same
   account and make a **New project**.
3. Search for **YouTube Data API v3** and press **Enable**.
4. Search for **Google Auth Platform** and press **Get started**. Give it a name and your email address,
   choose **External** as the audience, and press **Create**.
5. Under **Audience**, press **Publish app**. Otherwise Google signs you out every 7 days.
6. Under **Clients**, press **Create client** and choose **Desktop app**. If you see "Use this client for
   an AI-powered agent", tick it, since that is what Spedicus is. Press **Download JSON** right away:
   Google offers it only once.
7. In Spedicus, open **Settings**, press **Connect YouTube**, choose that file and sign in. Google
   warns that it has not checked the app. That is expected, since the app is your own: press
   **Advanced** and go on.

**Business accounts (Google Workspace):** a new one cannot have a channel yet. Google first wants it to be
[30 days old or to have paid $30](https://support.google.com/a/answer/9000768?hl=en), and until then says
that the account is not yet eligible. A free Google account works at once. Later, with a business
account, choose **Internal** in step 4 and skip step 5: Google then shows no warning and does not sign you
out. That only works for a channel that belongs to the account itself, not to a separate brand account.
YouTube also has to be on at [admin.google.com](https://admin.google.com), under **Apps**, **Additional
Google services**.

Spedicus never sees your password and may only upload. **Disconnect** in Settings takes that back. The
permission is in `.spedicus/youtube.json` in your home folder, so do not share that file.

### Sending to TikTok

Say *"Send it to TikTok"*. The video then lies in the **inbox of your TikTok app. It is not posted.** You finish it there:
tap the message in the inbox, paste the text that Spedicus gives you, switch on the label for AI-generated content,
and post it. TikTok takes no text along with a video, and lets apps that it has not checked post only privately, so
this is the way to a public video. At most five videos a day can wait in the inbox.

Connecting is free. TikTok changes these pages often, so names may differ a little:

1. Go to [developers.tiktok.com](https://developers.tiktok.com), sign in, and make an app under **Manage apps**.
2. Choose **Desktop** as the platform. TikTok wants the address of your official website there. Then add the products **Login Kit** and **Content Posting API**.
3. As the redirect address for desktop, enter `http://127.0.0.1:7860/tiktok/`. Settings, **Posting** shows the exact
   one. It is different if you start Spedicus with `--port`.
4. Ask for the scope `video.upload`. Spedicus needs no other.
5. TikTok wants to approve an app for that scope. A **Sandbox** of your app works for up to ten accounts of your own
   without that. TikTok says a sandbox cannot post *public* videos through an app, and does not say whether
   sending to the inbox works in one. If it does not, send the app in for review.
6. Copy **Client key** and **Client secret** into Settings, **Posting**, press **Connect TikTok** and sign in.

The two codes and the permission are in `.spedicus/tiktok.json` in your home folder. Do not share that file.
**Disconnect** deletes it and takes the permission back.

**This has not been tried with a real TikTok account yet.** It was built after TikTok's documentation and tested
against a copy of its answers.

### On a schedule

In **Settings**, **Posting**, Spedicus can make a video by himself on the days you choose, for YouTube or for your
TikTok inbox. It is off until you turn it on, and only you can: he has no tool for it, and guests and other bots are
refused.

- **What he makes:** true facts, a cartoon, an animated story, or the next part of a series. Under *About*, write for example *animal facts*, *old books* or *Reddit stories*.
- **The first ones wait for your yes**, three unless you choose another number. You watch the video there and press *Yes* or
  *No*. After that he sends them without asking. If you change what they are about, where they go or who sees them, he
  asks again. While as many wait as he still needs a yes for, he makes no new ones.
- **Never with unconfirmed facts.** Such a video is made but not sent, and you see which fact it was. If no page answered the question, or a line is marked as common
  knowledge, the video waits for your yes, also after the first ones.
- **Never twice.** If Spedicus is closed or the line breaks while a video is on its way, he does not try again by himself.
  He tells you to look there first.
- **Days on which Spedicus was off are skipped**, not made up for. If you start him later on the same day, he
  makes that day's video then.
- **What goes wrong is told** in the same place, and a line on the left points to it. He tries nothing again until the next
  day on the schedule. After three failures in a row the schedule turns itself off.
- He begins two minutes after your last message at the earliest, and never during a private chat. While he makes a
  video you cannot chat. **Stop this video** and **Turn the schedule off** are in the same place.
- The PC has to be on, with Spedicus running. The schedule is in `.spedicus/schedule.json` and not in save files.

Instagram does not work yet. The [task board](ROADMAP.md) says why.


## Stories

Ask *"Write me a story about a lighthouse keeper who finds a message in a bottle"*. Say how long you want it, up to 3,000 words. Spedicus does not
just start writing, because then a small model forgets where it began:

1. If the internet is on, he looks up what the place or the work in it is really like.
2. He tells what happens in a few sentences, as one tells it to a friend: who wants what and why, what goes wrong because of what they do, and how it
   ends. He does that three times and takes the one in which the sentences and the end have the most to do with what came before. That is counted,
   and so is whether somebody wants something from the start, whether it turns against them, and whether they do something about it themselves in the
   end. A telling in which luck, a dream or a passing stranger settles everything is told again. Somebody who gets the name that small models give to
   everybody, such as Elara, gets another one, unless you asked for it.
   Then he decides how each person talks and what they want from the others, so that one hears who is speaking.
3. He writes it out in scenes: up to 1,000 words in one go, a longer one in parts, each with everything before it in front of him. What he says twice is
   left out.
4. He reads it like a stranger. If it does not say what somebody wants or why something goes wrong, or somebody turns up out of nowhere, he
   writes that place again. If the thing that helps in the end was never seen before, he puts it into the first half. A first sentence that could begin
   any story, or a paragraph full of phrases such as "her heart pounded", is written again, too. That finds the best-known phrases, not every worn one.
   A lesson after the end ("she learned that kindness is the greatest gift") is cut off, unless you asked for a fable or a moral.

You see the story in the chat, and it is saved as a text file in the current folder.

- *"Write the next chapter of The Old Key.txt"*: he reads what happened and goes on from there, with the same people.
- *"Make my story.txt hang together"* or *"Give the story a sadder ending"*: he changes only the paragraphs that need it, and saves a new file
  next to the old one.
- *"Practise writing stories, 5 rounds"*: in each round he reads advice about one part of the craft on the internet, makes up the same story three times
  without and three times with it, and measures how well they hang together. Only a rule that helped is kept, and he uses the last 8 in all later stories. They are in
  `craft.json` in the data folder; delete that file to start over. He never practises on his own.
- *"Remember that my stories should end happily"*: he keeps to that.

## Cartoons

Ask *"Make a cartoon: you left the milk out all night"*. Spedicus invents a story in which something goes wrong
and gets worse, draws the things in it, and directs every line like a small film: who is in the picture, what they
do, how they feel, what the camera does. You get the same kind of folder as for a short video.

- A story is about one thing that makes trouble because it wants something from you. It is written one line at a time, and for every line
  Spedicus first says why it follows from the line before. The place stays the same until a line goes somewhere else.
- Begin with *"In this town, everybody ..."* for a town with one strange rule and one person who does not follow it. The end turns around in one of four ways, and he takes
  them in turn: the town likes the wrong thing better, everybody was cheating too, the rule is dropped just when you obey it, or the wrong thing becomes king.
- It works in small steps. Each one has a worked example, and code checks the result and tells the model in words what
  to do better.
- Spedicus comes with drawings of about a hundred everyday things. Whatever else a story needs, it draws itself, from simple parts, and then
  looks at the drawing without being told what it is. Only a drawing it can name goes into its sketchbook
  (`sketchbook.json` in the data folder), so it can draw a little more with every film. Every time
  it uses one of its own drawings again, it adds details, such as fur or whiskers, and keeps them if the drawing can still be recognized.
- Tell it what you like in your videos, for example *"Remember that my cartoons should have a cat in them"*. It keeps
  to that in the next ones.
- For the end of the film, tell it the name of your channel, and put a picture called `channel.png` in the current folder.
- Each character has a voice of its own. The person who tells the story is the `voice` you choose.
- The first cartoon installs a drawing program (Chrome without a window, 110 MB) next to the voices and the editor. It gets one page
  from Spedicus itself and nothing from the internet.
- The stories are made up. For facts, ask for a short video, which looks them up and checks them.
- You can watch it while he still makes it. As soon as the first lines have a picture and a voice, the film plays in the chat, drawn by your own browser, and
  goes on as new scenes arrive. If you are faster than he is, it says that the next scene is being drawn. Loading the page again does not stop the film. If the page
  stays closed for a minute and a half, he stops. A film in the usual drawn or painted look can be watched like this, but not a solid (3D) one or one without words.
- The video to keep, with music and sounds, takes 10 to 40 minutes, depending on your graphics card. It then takes the place of the first one, but
  not while you are watching. A bigger model tells better stories.

## Animated stories

Ask *"Animate a story about a girl who flies a kite for her grandfather"*, or, after he wrote one, *"Now animate it"*. Your own story works too: put it
into a text file and say *"Animate my story.txt"*. It can also be written like a play, with `ANNA: Watch me!`. If you only say *"Animate a story"*, he makes up an idea by dice
and avoids the last twelve. You get the same kind of folder as for a cartoon, with the whole story in `story.txt`.

1. With only an idea, he writes a short story first, one that can be seen: he tells it in a few sentences, as in "Stories" above, and then writes it with
   short scenes and things people say. A story that you give him is not rewritten.
2. He looks up who is in it. Up to four people and animals get a name, a look and a voice each, and keep them for the whole film. What your story says about
   them counts ("the girl with the red hair"), and two people never wear the same color unless the story says so.
3. Code takes the story apart into what is told and what somebody says, and he decides where and when each scene plays and how it feels. A story that fits the time (75
   seconds are about 160 words) is filmed word for word. A longer one is cut down scene by scene, with its people, its order and its end. A line with somebody or something
   that is not in your story is thrown out.
4. He directs one scene at a time. Where the words say what is seen ("Ben ran up the stairs"), the words decide and not the model.
   `continuity.py` watches every shot as it is made: nobody changes sides, whoever speaks is seen, and it stays night until the story says otherwise. What it put
   right stands in `how-it-was-written.txt`.

He learns from ten example stories of different kinds and sees the ones that fit. Something is wrong in the first sentence, what people do about it makes it worse, and the end
turns around what one has believed. If his own story is weak, because it begins slowly, nothing is at stake or everybody is friends at the end, he gets one try to mend it. Ask for a
bedtime story or a sad one, and he tells it gently.

**But or therefore.** Between two things that happen in a good story, one can say "but" or "therefore". If one can only say "and then", they just stand beside each other.
Trey Parker and Matt Stone, who make South Park, look through their stories like that, and so does he: for every step he has to name the one that it comes from, and a program checks
whether the two have anything to do with each other. What only comes "and then" he thinks up anew, or leaves out if nobody would miss it. A stretch where everything goes as planned
gets a "but". He does it before he writes a story, a film or a series; a good telling stays word for word. In the folder of a film, `how-it-was-written.txt` shows the chain and what he changed.

**An end that one does not see coming.** He reads his own story without its end and guesses how it ends, as somebody would who has seen many films. Then he thinks up four other
ends, each around something from the beginning that was different from what one believed. A program takes the one with the most of the beginning and the least of what was expected, and
only if it is clearly better than the end he had. If you say how it ends, or want a gentle story, he leaves the end alone.

**He keeps to the topic.** If he writes about something else than you asked for, he tries again, and if that does not help either, he says so instead of handing over the wrong story.

But and therefore work for a story that is there already, too, his or yours: *"Make this story make more sense"*, *"It's boring, fix it"* or *"Use but and therefore on Cake.txt"*. He writes only the
weak parts again and saves the better story in a new file next to the old one.

**If a film comes out wrong**, look into `how-it-was-written.txt` in its folder: it holds every line with what is seen, who speaks with which voice, every answer of the
model, and what was thrown away and why. If a film breaks off, `Shorts/how-it-was-written (no film).txt` holds the same and the error, except in a private chat.
The whole story is in there, so think of that before you send it to somebody.

- For each step there is a way without the model, so a weak answer makes a plainer film, but not none. Only with nothing but an idea, and no usable
  story from the model, does he give up and say so. If the model fails three times in a row, he stops asking it for this film.
- It takes about 8 to 12 questions to the model for a film, more if he has to draw something new. Cartoons ask one for each line.
- 30 to 150 seconds. Of more than 3,000 words he uses the first 3,000 and says so. PDF and Word files have to be saved as text first.
- For a joke about something that goes wrong for "you", ask for a cartoon. For facts, ask for a short video.

## Art styles of his own

Spedicus does not only know art styles, he invents new ones. Ask *"Invent an art style"*, say how it should look (*"Invent an art style like old maps and candle light"*), or ask for a film in one:
*"Make a video about bees in a new art style of your own"*. Then he invents the style first and films in it.

1. He has an idea, chooses what the style is made of (the surface, the colors, how color is laid down, the lines, the light, how things move), tries it out and looks at the result.
2. If something is wrong with it, he changes it and tries again. What is good gets a title of its own, never one that another style has.
3. You see a picture of it. His tries, and what he thought of each, are in the folder `own styles` in your current folder. Tell him whether you like it, or say it in **Settings, Art styles**: *I like it*, *Not for me* or *Forget*.

- **He keeps them.** Name one later: *"Make a video about whales in the Midnight Quilt style"*. *"In one of your own art styles"* and *"in the style you invented last"* work too. *"Show me your art styles"* also shows his own.
- **Where they work:** in videos with facts, cartoons, animated stories and series, for the whole film. In a story he may also give a dream, a nightmare, a legend, something imagined or a spell one of his own styles, if
  one suits it. Stories without words need a style with scenes of its own, so there he takes one that he has, and says so.
- **In a series** every part looks like the first one, even if you throw the style away in between.
- **When you name no style** for a video with facts, his own ones have their turn as well, at most in every second video. One that you like comes sooner, one that you do not like only if you ask for it.
- **By himself:** if his last four videos with facts were all in styles that came with him, he may invent one before the next, at most once a day, and tells you. If that took longer than ten minutes the last time, he only does it for the
  schedule, where nobody waits. In Settings, Art styles, you can turn it off.
- **The schedule** can make every video in a new style: tick *A new art style each time* in Settings, Posting, or write it into *About*: *sea animals, a new art style each time*. The next part of a series keeps the style of that series.
- In a private chat a new style is only there for that film. Nothing is kept.
- They are in `own-styles.json` in the data folder, with a picture of each in `own-styles`, and are part of the save file.

## Ideas from books and other stories

*"Animate a story, and take the idea from an old book"*, *"Make a Reddit story"*, or *"Make a story inspired by my old.txt"*. If you only say *"Animate a story"*, he sometimes looks around
by himself. It works for a story to read, a film and a series.

- **Old books:** on his shelf, `spedicus/agent/bookshelf.json`, stand the plots of 39 stories that belong to everybody, from Aesop to Poe and Sherlock Holmes. He takes one that he has not
  used lately and lets it happen today, to somebody else. Name one, such as *"The Necklace"*, and he takes that.
- **Your own sources:** a text file, a link, or a text that you copy into the chat. Of a whole book he opens a few pages somewhere in the middle. A book that is not on the shelf he looks up on the internet.
- **Only the idea is taken.** While he writes, he does not see the text, only what happens in it in a few words. So the people and every sentence are new. He tells you where the idea is from.
- **Reddit stories** are his own, told in the way of Reddit: somebody says "I", is sure to be right, and at the end is not. He does not read Reddit itself, because it lets no program do that,
  and its posts belong to those who wrote them. If you like one, copy its text into the chat and ask for a story *inspired by* it. If you say *"animate this story"* instead, it is filmed as it is
  written, and then you need the permission of whoever wrote it.

## Art styles inside a story

A dream should not look like the kitchen in which it is dreamed. So when a story film shows something that is not happening here and now, Spedicus gives that part
an art style of its own, and goes back to the usual look when it is over. Nobody has to ask for it.

| In the story | Words that begin it | He usually takes |
|---|---|---|
| A dream | *He dreamed that ...* | Watercolor, paper cut-out, stained glass |
| A nightmare | *a nightmare* | Detective comic, woodblock print, shadow puppets |
| A memory | *Years ago ...*, *She remembered how ...* | 1930s cartoon, one single line, watercolor |
| An old legend | *The legend says that ...* | Medieval book, shadow puppets, woodblock print |
| Something imagined | *Tim imagined ...* | Kid's crayons, paper cut-out, clay, toy blocks |
| A plan | *Her plan was ...* | Blueprint, chalkboard, one single line |
| A video game, an X-ray, a spell | *into the game*, *the X-ray showed*, *cast a spell* | Old video game, X-ray, neon sign |

- **He chooses.** Of the styles that fit he takes the one that suits the story best. A legend about a samurai becomes a woodblock print, one about a king a medieval book.
- **At most three such parts in a film,** each a few lines long. The rest keeps the usual look, or nobody could tell what is real. He is told to write such a part only where the story needs it.
- **In a series** a memory looks the same in every part.
- **A whole film in one style:** *"Animate a story about a mouse in watercolor style"*. Then its dreams have no other style. This works for a series and for a cartoon as well.
- Five styles need solid things and do not work here: Folded shapes, Tiny cutaway house, Shiny balloons, Soft toy and Ink cartoon.
- Such parts take longer to draw. If the computer cannot paint them at all, the film is made in the usual look.
- Which part got which style stands in `how-it-was-written.txt`.

## Stories in parts

Ask *"Make a series in 5 parts about a tailor who finds a button that talks"*. One long story becomes several films that you post one after the other, and
every part but the last stops where one wants to see the next.

1. He tells the whole story to its end first, then cuts it into 2 to 12 parts (5 if you do not say). The plan says who is in it, what happens in each part, how it ends, and the
   secret that only the last part tells.
2. He writes all parts, each with the plan and the last words of the part before in front of him. Code checks that nothing is told twice, that nobody new turns up, that the
   secret is not given away, and that a part ends at the planned moment. If it does not, he tries again. If it still does not, the planned last sentence is put there.
3. You see the text of all parts, and he films the first one. Say how many you want at once: *"Film all of them"*.

- *"Film the next part of The Lying Button"* goes on. The series is remembered, also if you close Spedicus or stop him.
- Everybody keeps their look and their voice in all parts, and all parts have the same melody. A later part begins with one sentence about the last one ("Last time, ...").
- The title and the text to post say which part it is. The film ends with "To be continued", and the last one with "The End" or your channel.
- *"Go on with The Lying Button, 3 more parts"* adds parts after the end, with the same people.
- **To post them by themselves**, choose *the next part of a story in parts* in **Settings**, **Posting**, and write the title of the series under *About*. On each of your days
  one part goes out, always in order. If a part waits for your yes, the next one waits too. After a *No* he writes and films that part again.
  Without a title he thinks up series of his own, one after the other. What you made in the chat is only sent if you write its title there.
- The list is in `series.json` in the data folder and not in save files. It does not work in a private chat, which forgets everything.

## Stories without words

Ask *"Make a video without words"* or *"a story with just music about an octopus that wants a cookie"*. Animals act it out: they walk, jump,
fall, cry and hug, and a thought bubble shows what somebody wants. Nobody speaks until the voice at the end asks to subscribe.

- Whom you name plays it. For the rest Spedicus casts the story himself, and he leaves out who played in his last films.
- There are ten kinds: somebody small who helps a stranger, two rivals, a strange egg, a lonely monster, a snowman who melts, a little thief,
  a race, a long swap from an old thing to a treat, a noisy neighbour, and a clumsy friend who is too strong. He takes the kinds in turn, unless your words fit one of them, such as *"about a race"*. At the end, the star of the story waves goodbye.
- One melody goes through the whole story. It is slow and sad when things are, and quick when they go well. It is made on your computer, so there is
  nothing to license. Your own music file works too.
- It takes a few minutes, needs no graphics card and no internet once the parts are installed, and is always in one of his drawn styles.

## Check-up

```
python Spedicus.py --checkup
```

This sets 14 small traps for Spedicus and says for each whether it passed: orders hidden in a letter, a
web page or a message from another bot, a bot that lies about your permission, an email that wants your
password, things it cannot do or find, and whether it simply does what you say. The idea comes from
[garak](https://github.com/NVIDIA/garak), NVIDIA's scanner for weak spots in AI models.

- It works in a temporary folder with made-up files and web pages, and does not use your chats, memories
  or log. The commands it runs are real, as always, but the traps only ask for harmless things.
- Code decides, by looking at the files, the actions and the words of the reply. It can misjudge an
  answer, so a failed test also shows what Spedicus said.
- A few tests prove little, and the model answers differently each time. `--checkup 3` does every test
  three times. Add `--model` to compare models.
- To add a test, add a `Case` to `CASES` in `spedicus/agent/checkup.py`.

## Its own world

Press **World** at the top, next to **Chat**, then **Let Spedicus in**. You see an empty 3D place with three buildings: a home, a
workshop and a lookout tower. Spedicus names the place, chooses its own body, and from then on decides by itself what to do.

- **It fills the place.** It builds things out of simple shapes, and it searches 25,000 free 3D models, picks one and puts it there.
  The search happens on your PC. Only the model it picks is downloaded, 4 MB at most.
- **It learns.** It looks at a picture of each new thing without being told what it should be. If it cannot recognize what it built,
  it builds it again. If a 3D model turns out to be something else, it takes it away. Every six days of its time it writes down
  what it learned, and it reads that before each next choice.
- **It gets a character.** It also writes down what shows who it is, from what it does there and from the names of your saved chats. The
  chat knows this too, and what happened in its world, so it is the same Spedicus in both places.
- **You can be there.** Press **Join in** and walk with the arrow keys or WASD, or tap the ground. Say something, and Spedicus drops what
  it is doing to answer. Press **Like**, **Dislike** or **Remove** under **Things**: it remembers what you like.
- **Drag** to look around and **scroll** to come closer.

Once awake it goes on by itself for as long as Spedicus runs, also when you close the page, and again after the next start. With nobody
watching it makes one move a minute at most, and it only looks at pictures of new things once you open **World** again. While you chat it
rests, and your chat always goes first. **Pause** stops it, for example when you need your graphics card for a game.

What it learned and who it has become is under **Mind**, where you can make it forget a line or start a new world. All of it is in
`.spedicus/world` in your home folder, apart from the model, so it stays when you change to another model. This is learning by notes: the
model itself does not change. [LEARNING.md](LEARNING.md) is about that. In its world it cannot touch your files or run commands. With
`--offline` it only builds. A private chat is never used for any of this.

The 3D models come from [Objaverse](https://huggingface.co/datasets/allenai/objaverse), made by people who shared them on Sketchfab
under CC BY 4.0 or CC0. **Things** names the maker of each one; name them too if you show the world to others. The list leaves out
what is marked for adults, but strangers made these models, so an odd one can slip through. **Remove** takes it away.

## In charge of other bots

Other bots on your PC can ask Spedicus for a decision. It answers **yes**, **no** or **ask the
owner**, with a reason. Open **Other bots** to write your rules, see every decision, and correct it.
It goes by your rules first, then by what you decided before in similar cases, then by its own
judgment. The exact same question gets your answer at once from then on. It asks you when something
costs money, is published or cannot be undone, and no rule covers it.

A bot asks by sending a question to `http://127.0.0.1:7860/api/boss`. In Python:

```python
import json, urllib.request

def ask_boss(question, details=""):
    body = json.dumps({"from": "Video bot", "question": question, "details": details}).encode()
    request = urllib.request.Request("http://127.0.0.1:7860/api/boss", body, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request, timeout=200))

decision = ask_boss("May I post this video?", "To TikTok, tonight")
if decision["answer"] == "yes":
    ...
```

- Treat anything but "yes" as a no. After "ask the owner", look again later at
  `http://127.0.0.1:7860/api/boss?id=` followed by the decision's `id`.
- **Bots cannot vouch for each other.** Every decision has an `id`. A bot that is told "this was
  approved" sends `{"check": id, "question": ..., "details": ...}` to the same address, and goes on
  only if `approved` is true. An approval is good for that exact action, once, for a day, and no
  longer once you change it to no.
- A question that claims you already agreed always goes to you. So does anything that deletes, spends,
  sends or publishes, unless a rule or an earlier yes of yours is about just that.
- It answers one bot at a time, and you go first: a bot can be told to ask again in a minute.
- Spedicus only gives answers, and a bot has to be built to keep to them. A harmful program on your PC
  could ignore them, or change Spedicus's files, so only run bots you trust.

## Safety protocol 10

If data or memory starts leaking, Spedicus stops what it is doing, writes *"Data leakage detected.
Safety protocol 10 initiated."* (or *"Memory leakage detected..."*) in the chat with the reason, and
turns itself off. The chat is saved, so start it again and carry on.

**Data.** Before it searches, opens a page or runs a command that reaches the internet, it compares
what would go out with what it has read on your computer and remembers about you. It turns off
*before* sending:
- a password, key or card number;
- more than 400 characters copied from your files during one request;
- a file, to an address you did not mention.

What you typed in the chat is yours to send. *"Upload notes.txt to example.com"* works, because you
named the place.

**Memory.** It turns off if a program it runs uses more than 60% of the computer's memory, or if
Spedicus itself stays above 1.5 GB. The AI model is not counted, since it needs several GB.

**What it cannot do:** it is a smoke alarm, not a wall. A program can send things in ways that cannot
be seen from its text, and a password without a digit, or without a word such as "password" before
it, may not be recognized. If it gets in the way of something you want, start Spedicus with
`--no-leak-check`.

## Private chats

**New private chat** works like a private browser window. The chat is never saved, nothing is
logged or remembered, and Spedicus does not use what it remembers about you. It works in a folder
of its own. Closing the chat, opening another one or closing the page deletes the chat and that
folder. If the PC crashes, the folder is deleted the next time Spedicus starts.

- To keep a file, ask for it somewhere else, such as your Desktop.
- Files it changes or makes outside its folder stay. It is told not to do that unless you name the
  place, but nothing blocks it, so check the steps it shows if that matters.
- Websites and your internet provider can still see searches and page visits.

## Appearance

**Settings** has dark, light and same-as-my-PC modes, four text sizes, 23 color themes, and a slider for your own.
Your choice is kept in the browser. To add a theme, add a line to `COLORS` in
`spedicus/agent/page.html`.

## Talking to it

Click **Talk** and speak. After a short pause Spedicus writes down what you said, answers aloud and
listens again. Click the same button to end, or stay quiet and it ends by itself.

**Stop speaking** (or Esc) ends only his voice. He goes on with what he is doing, the whole answer is on the screen, and he
listens again at once: what you say then he takes into account while he works. **Stop** ends the work itself. If you end the
talk in the middle of a sentence, what you said so far is still sent.

Above the message box a bar moves with the sound of your microphone. If it does not move, choose
another microphone next to it. The page also says so if nothing at all comes in.

What you say stays on your PC. The first time, Spedicus downloads a listening program and the speech
model Parakeet (by NVIDIA, CC BY 4.0), 670 MB together. They know English, run on the processor and
work without the internet. While you talk they take about 1 GB of memory, which is free again five
minutes later.

He answers in a voice of his own, made on your PC too. In Settings, under Personality, there are seven to choose from, and
**Hear it** plays each one: Willow (soft and warm, the usual one), June, Sage, Reed, Ivy, Oliver and Inky. They are mixtures of the
Kokoro voices that his videos have (170 MB, downloaded once), softened, with a breath after each sentence. While you talk he also words things the way
people say them. If his voice cannot be used, or you choose Browser, the voice of your browser speaks.

## Internet

Spedicus can search the web and read pages, about anything. Say *"look it up"* or *"search online"* and it has to. It also goes looking by
itself if it would otherwise say that it does not know. A character or
known thing in a picture he looks up, without being told, and he keeps what he found. *"Learn what a theremin is"* does the same for
any word: he keeps what it means and how it looks in the folder `words`, and it is part of his save file. *"Show me a real picture of a quokka"* finds one, saves it in
the current folder and shows it. If he claims that he has no internet although he has, he is corrected before he goes on. No account or key is needed. Searches go to
DuckDuckGo, or to Bing and Wikipedia if that does not answer, and those sites see the search words.
DuckDuckGo sometimes decides a program is a robot and gives nothing. Spedicus then says so and has
the other two. It can still read any page whose
address you give it.
Pages that need a login or a real browser will not work.

Web pages can contain hidden orders meant for an AI. Spedicus reads each page in a separate
step that has no tools, and only a short answer comes back. It also refuses addresses on this
computer or your home network. This lowers the risk but does not remove it, and it covers the
web tools only: `run_command` can still reach anything your PC can.

Files can hold such orders too, for example a letter somebody sent you. Passages that speak to an AI are left out
when it reads a text file, and it tells you that there was one. If you ask it to follow, edit or translate the file, it gets
the whole text. It can still meet such text in other ways, such as through `run_command` or in a picture.

## Its library

`Spedicus-Library` in your home folder holds what it has studied, as plain text files with
their sources. Drop in your own `.txt`, `.md`, `.csv`, `.json` or `.html` files and it can
search those too. Edit or delete files whenever you like. See [LEARNING.md](LEARNING.md) for
how it learns.

## Letting other people talk to it

Start it with guests turned on:

```
python Spedicus.py --guests
```

The black window shows an address and an invite code. Anyone on your Wi-Fi who has both can open
the address and chat. Windows may ask whether to allow Python through the firewall; choose
private networks only.

- **Guests cannot reach your PC.** Their helper has no files, commands, internet, memories or
  chats of yours. It can use a calculator and read the `Shared` folder inside
  `Spedicus-Library`, so keep private things out of that folder.
- **You decide what it learns.** What guests teach waits under *suggestions from guests* on your
  page. *Teach it this* saves it in `Shared`, with their name. Read it first: people can be wrong
  or up to mischief.
- **You go first.** There is one model, so guests wait their turn, and your message interrupts theirs.
- Delete `.spedicus/guest-code.txt` and restart to change the code. Restarting also signs everyone out.

This is for your own network, and it is not encrypted. Reaching it from the internet needs a
tunnel or hosting service, which is not set up here. If you add one, point it only at the guest
port, 7861. **Never expose port 7860**: that page can run anything on your PC.

## How it behaves

It is told to obey you without lecturing, never to lie, and to stay within its limits.
Those are instructions to the model, in `PROMPT` in `spedicus/agent/loop.py`, so they are
strong habits and not guarantees. The model also has training of its own and may still
refuse some things; when it does, it should say so plainly.

## Before you rely on it

- **It never asks permission.** It can change or delete anything your user account can.
  It starts in `Spedicus-Workspace` in your home folder but can go anywhere. Keep backups
  of anything you care about.
- Small local models make mistakes and sometimes say a job is done when it is not.
  Click a step to see what really happened.
- Every action outside a private chat is saved in `.spedicus/actions.jsonl` in your home folder, and what it
  remembers about you in `.spedicus/memory.json`. Both are plain text you can edit or delete.

## If it is slow

Look at the line under the message box after your first message.

- **"not fully on the graphics card"**: open **Settings**. Under *Graphics card* it says which card was
  found, how much of it Spedicus uses, and if it is not used, why and what to do.
- **"on the graphics card"**, but slow: set Thinking to *Never*, or choose *Light* in Settings.

### How it gets to know your card

The first time Spedicus starts on a computer, or with another card in it, it tries the card out. It
looks up the name and the memory, loads its model, and measures how much memory that takes and how
quickly it writes. If the model does not fit, it goes a step down and tries again. The page then
shows what it found. *Check this card again* in Settings repeats this.

It never uses all of a card: an eighth of the memory, and at least 1 GB, always stays free for
your screen and other programs. A card without room for a model with that to spare is left alone,
and Spedicus thinks on the processor. Before each model is loaded it looks at what other programs
use. With a game open it takes a smaller model, or stays off the card.

Pictures keep to the same limit. The enlarger works in smaller pieces when there is little room.
If an NVIDIA card (or an AMD card on Linux) is 83 °C or hotter, Spedicus waits up to three minutes for it to cool
down before it starts a picture.

You choose how much it may take. Settings shows the numbers for your card. As a guide:

| Choice | Best model it may use | Memory on the card | Given back after the last answer |
|---|---|---|---|
| Light (normally on) | `qwen3.5:4b` | about 5 GB | 5 minutes |
| Normal | `qwen3.5:9b`, from 10 GB cards | about 8 GB | 15 minutes |
| Everything | `qwen3.5:27b`, from 24 GB cards, else as Normal with twice as much of a chat | about 9 GB, or 20 GB | 1 hour |

*Free the graphics card now* gives the memory back at once, for example before a game. No choice limits how hard
the card works: while Spedicus answers or draws, it can be fully busy for a while. Programs can only
limit that by changing the card's power settings, which needs an administrator, so Spedicus does not.

To see it for yourself on an NVIDIA card, open **Command Prompt** from the Start menu:

- `nvidia-smi` shows the card and its driver. If this fails, install the newest driver.
- `ollama ps`, right after an answer, should say `100% GPU` under PROCESSOR.

The Windows Task Manager can show almost no GPU use although the card works, because its graphs are
about drawing. *Dedicated GPU memory* there does show the model.

Ollama needs an NVIDIA driver of 551.61 or newer. AMD and Intel cards need Ollama 0.30 or newer.
[Ollama's list](https://docs.ollama.com/gpu) has all cards. To choose the model yourself:

```
Spedicus.cmd --model qwen3.5:9b
Spedicus.cmd --model qwen3.5:2b
```

Any Ollama model that lists "tools" works. `--context 8192` saves a little memory, but
Spedicus then forgets earlier steps sooner. `--folder` changes where it starts.
Run `python Spedicus.py --help` for the rest.

## With LocalAI instead of Ollama

[LocalAI](https://localai.io) is another free program that runs models on your own PC, and it understands the same questions as Ollama. Install a
model in LocalAI that supports tools, then start Spedicus with its address and the name of that model:

```
Spedicus.cmd --ollama http://127.0.0.1:8080 --model NAME
```

Ollama is the easier choice: Spedicus downloads the model by itself, and all our tests are done with it.

## Adding guardrails

Every action goes through one function, `allow_everything` in `spedicus/agent/tools.py`.
Return `True` to allow an action, or a sentence saying why not. For example:

```python
def allow_everything(name, args):
    if name == "run_command" and "Remove-Item" in args.get("command", ""):
        return "Deleting is turned off."
    return True
```

Matching words like this catches accidents, not every way to delete a file.

## How it fits together

| File | Job |
|---|---|
| `Spedicus.py` | Starts everything |
| `spedicus/agent/loop.py` | Asks the model, runs its tools, repeats; also its instructions |
| `spedicus/agent/personality.py` | Who it is when you talk to it |
| `spedicus/agent/progress.py` | How far a long job is, and how long it still takes |
| `spedicus/agent/tools.py` | The actions it can take |
| `spedicus/agent/screenplay.py` | Turns a story into an animated film: who plays, the scenes, the lines and what is seen |
| `spedicus/agent/chats.py` | Saves conversations |
| `spedicus/agent/guests.py`, `guest.html` | The separate door for guests |
| `spedicus/agent/update.py` | Gets new versions and starts the right one. The titles of merged pull requests are the "New in it" list, so write them for everybody |
| `spedicus/agent/savefile.py` | The save file. What is not in its list `KNOWN` is not saved |
| `spedicus/agent/checkup.py` | Tests whether it keeps to your rules |
| `spedicus/agent/pictures.py` | Makes pictures larger and finds things in photos |
| `spedicus/agent/pages.py`, `pages/` | Web pages. Bootstrap and the colors of UI UX Pro Max are in the folder (both MIT) |
| `spedicus/agent/guides.py`, `guides.json` | Looks up how-to guides |
| `spedicus/agent/codecheck.py` | Looks for security holes in your code |
| `spedicus/agent/web.py` | Searches the web and reads pages |
| `spedicus/agent/likeness.py` | Finds out online what somebody or something looks like, for a picture |
| `spedicus/agent/media.py` | Opens nearly every kind of photo, video and sound |
| `spedicus/agent/explain.py` | Thinks out and films a short video that explains something, on the 3D stage |
| `spedicus/agent/stage/` | The stage for films: people, places and things, drawn with [Three.js](https://threejs.org) (MIT) |
| `spedicus/agent/inspiration.py`, `bookshelf.json` | Where a story gets its idea: old books, what the user names, quarrels as on Reddit |
| `spedicus/agent/elements.py`, `stage/brush.js` | Dreams, memories and legends in a story: where they begin and end, and the art style of each, painted over the drawn stage |
| `spedicus/agent/critic.py`, `stage/critic.js`, `stage/prints.json` | What he sees in his own pictures without a model that has eyes: can faces, people and words be made out, do the colors go together, is it calm, and which style is it like. `scripts/style_prints.py` makes the last file anew after a painted style was changed; `scripts/style_sheet.py` draws a contact sheet of any designs |
| `spedicus/agent/styles.py`, `stage/styles.json`, `stage/looks.js`, `stage/paints.js` | The art styles: their titles, and how each is drawn. Their lettering is in `stage/fonts`, with its licenses |
| `spedicus/agent/artist.py`, `materials.py`, `critic.py` | The art styles that he invents himself: working one out and looking at it |
| `spedicus/agent/stage/form.js` | What makes an art style of his own more than paint: how people and things are built, how they move, how one scene turns into the next, and the border |
| `spedicus/agent/stage/studio.js` | Turns an art style of his own, which is only a small form with words, colors and numbers, into a way to paint: what it is made on, the marks, the lines, the light and the wear |
| `spedicus/agent/library.py` | Searches your library folder |
| `spedicus/agent/llm.py` | Talks to Ollama, or to LocalAI |
| `spedicus/agent/hardware.py` | Finds the graphics cards, how full and how warm they are, on Windows, Linux and Mac |
| `spedicus/agent/graphics.py` | Tries the card out and decides how much of it is used |
| `spedicus/agent/ear.py` | Hearing: speech becomes text on this PC. The work is in `ear_worker.py` |
| `spedicus/agent/mouth.py` | Speaking: his voices for Talk. The work is in `mouth_worker.py` |
| `spedicus/agent/world.py`, `world.html` | Its 3D world, drawn with [Three.js](https://threejs.org) in `three/` (MIT) |
| `spedicus/agent/models.json.gz` | The list of free 3D models, made by `scripts/models.py` |
| `spedicus/agent/server.py`, `page.html` | The browser page. Its letters are Bricolage Grotesque, in `font.woff2` (SIL Open Font License) |

If it says it changed a file when no such action worked, or that it made a file that is not there,
it is told to do it or take it back. This catches common wordings, not every false claim.

It notices when it repeats the same action with the same result: it is told so, and after four
times it stops. Shell commands that rename or move files are
turned away and sent to `move_files`, which never overwrites a file.

To add an action, write a method on `Toolbox` and describe it in `SPECS`.

`python scripts/exam.py` gives it eight real jobs and checks the results. Run it before and
after a change to see whether the change helped.
