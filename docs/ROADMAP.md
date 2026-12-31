# Task board

## Done
- Local agent that works on your files, with no credits
- Faster replies
- Internet search, a library it can study into, and learning from your corrections
- Saved chats with folders and search
- Short videos from a topic or script, with voiceover, music, sounds, captions, animation and a fact check
- Cartoons that it invents, draws, directs and films by itself
- Posting finished videos to YouTube
- Sending finished videos to your TikTok inbox, where you post them yourself. Not tried with a real account yet
- Making and posting on fixed days, after you have approved the first few
- Ideas from old books, from any text you name, and stories in the way of Reddit; 33 checked animal stories; animated stories on a schedule
- Dreams, memories, legends and plans in a story film, each in an art style of its own that he chooses himself
- Art styles that he invents himself: he tries one out, looks at it, changes it and keeps it under a title of its own, for every kind of film with words
- Stories in several parts, with a cliffhanger after each, that the schedule can post one after the other
- In charge of other bots: they ask for a yes or no, and it learns from your corrections
- Safety protocol 10: it turns itself off when data or memory is leaking
- Reading pictures, photos of text and PDFs, scanned ones too
- Making pictures from a description, on your own PC
- A 3D world of its own: it chooses a body, builds, brings in 3D models, learns from what works and gets a character
- Settings with color themes, private chats, and full deletion of chats
- Easy setup: it installs what it needs, so friends can download their own copy
- A check-up that sets traps for Spedicus, on the ideas of [garak](https://github.com/NVIDIA/garak)
- Larger and sharper pictures, with the engine that [Upscayl](https://github.com/upscayl/upscayl) uses
- Finding and counting things in photos, which is what [Ultralytics](https://github.com/ultralytics/ultralytics) is known for
- Web pages, with parts of [Bootstrap](https://getbootstrap.com), UI UX Pro Max, Taste and Open Design
- How-to guides from [Agentic Awesome Skills](https://github.com/sickn33/agentic-awesome-skills)
- Checking your own code for security holes, on the ideas of [OpenHack](https://github.com/openhackai/OpenHack)
- Working with [LocalAI](https://localai.io) as well as Ollama
- Voice: talk to it and hear it answer
- Guest access on your own network, with suggestions you approve

## Next
1. **Posting to Instagram**. See below what is in the way
2. **Training the model itself**: the script is there. It needs a few hundred good answers and a first try on a real graphics card, see [LEARNING.md](LEARNING.md)

## Looked at and left out
- **3FS**: storage for data centers with many Linux servers and special network cards. It has no use on one PC
- **Deep-Live-Cam**: it puts one real person's face on another

## Paused
- **Guest access from the internet**: for now, friends download their own copy instead

## What is in the way of posting to Instagram

Checked in December 2026 in Meta's documentation. Your own account does not need Meta's review, but there are two ways in,
and neither fits a program on your PC yet:

- **Instagram Login**, the simple one, only takes a video from a public web address. Yours is on your PC, and Spedicus
  does not put your files on the internet. Uploading a file is ["only for apps that have implemented Facebook Login for
  Business"](https://developers.facebook.com/docs/instagram-platform/content-publishing/).
- **Facebook Login for Business** can upload a file. It needs a professional account that is linked to a Facebook Page, more
  permissions, and a way back from the sign-in to your PC. Meta wants a secure address (https) for that, and
  [allowed `http://localhost` only for apps in development mode](https://developers.facebook.com/blog/post/2018/06/08/enforce-https-facebook-login/).
  Whether that still holds has to be tried with a real Meta app.

**Next step:** somebody with a professional account, a linked Page and a Meta app tries that sign-in. If it works, the
upload can be built like the one for TikTok, and the schedule can use it.

## To try with a real account

- **TikTok:** the sign-in, and whether an app in TikTok's Sandbox may send to the inbox before TikTok has approved it.

## To try on a real PC

Story films and the live player were tested with the real voices, music and pictures on Linux, but with a stand-in for the chat model. Still to see and hear:

- **How long it takes** until the first scene plays, and whether the voices slow the chat model down while both work
- **How good his own stories are** as films: who is in them, where they happen, and what is seen during each line
- **But or therefore**: whether he finds the right weak spots in his stories, whether what he puts there is better, and how much longer one waits for it
- **Ends**: whether one really does not see them coming, and still understands them at once
- **Ideas from books**: whether he makes something new of an old plot, and whether his Reddit stories sound like somebody who was there
- **Art styles in a story**: whether he chooses them well, how long they take to draw on a real graphics card, and whether they play smoothly in the chat
- **Art styles of his own**: whether they are beautiful and new, how long he takes to invent one on a small model, and whether "at most one a day" is right
- **A series in parts**: whether his own plan holds together until the last part, and whether one wants to see the next
- **The sound**: whether each voice fits its person, and whether the music and the sounds of the places are nice to listen to
- **The live player** on Windows, and in browsers other than Chrome and Edge

## Still to improve in story films

- Animals glide when they walk or run: their legs do not move
- The dragon, the frog, the elephant and the rarer animals still have the old look, without faces that change
- A group such as "the children" is one child in the picture and in the voices
- The solid look has none of the new acting, and cannot be watched while it is made. In story films, 19 of the art styles have both

## Still to improve in art styles of his own

- Animals cannot act out a story without words in one yet, because such a film needs scenes of its own
- They are painted over the usual stage. A whole scheme, with its own scenes and people, still has to be written by hand

## Housekeeping
- Protect the `main` branch on GitHub
- Name a version as a save point
- Rename the GitHub repository to Spedicus
