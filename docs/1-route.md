# 1. The way from an idea to a finished film

"The client" is whoever has to say yes: a customer, a colleague, or you on the next morning. The times come from one film of 32 seconds (about 950 pictures, 1080x1920) that went from idea to assembled film in about 24 hours. They show proportions, not promises. That film ("the example film") is not in this repository; the example of the kit is another, tiny one.

## Ask before anything is drawn

One question per message, each with a recommendation. The first question decides the most work: in the example film it was settled only after much had been built.

1. Where will it run: ad, inside an app, a web page, a talk? On which networks?
2. From that: shape and size of the master (9:16 = 1080x1920 for phone ads), length, languages.
3. Look: show ONE still in two looks. Do not describe looks in words.
4. Sound: yes or no. It was forgotten in the example film, which is silent.

## Stages, with the stop after each

| # | Stage | What the client sees | STOP for a yes | Took |
| --- | --- | --- | --- | --- |
| 1 | Script, complete, inside the chat: scene, seconds, who does what, caption | the text | yes | 16 min |
| 2 | Grey draft, flat, whole length, frame = function of time | loop with pause, half speed, time | yes | 64 min, second draft 40 min |
| 3 | Transfer map: for each scene, what must be understood and which thing carries it; what the FIRST scene must already contain for later ones | nothing, it is for whoever draws | no | - |
| 4 | One moment as a still in two looks, side by side | two pictures, one question | yes | 55 min |
| 5 | One living scene in final quality, plus a still of the whole cast | loop and mp4 | yes | 3 h |
| 6 | The other scenes one by one, each joined to everything before it, from second 0 | the film so far | show, but go on without waiting | 3 h 50 min for 26 s |
| 7 | Captions, numbers, end card as an overlay on the trial film | a sample, longest languages tried | yes | 20 min to the first sample |
| 8 | Trial in the final shape and size, every 10th frame | nothing, or a sheet | no | minutes |
| 9 | Final pass, automatic assembly | the film | yes | 3 h 29 min |

Why this order:

- **Script first.** The first try went straight to generated pictures and clips. The result was a slide show, not a film: a film is one scene in which each action causes the next.
- **The grey draft is not wasted.** It was a small flat drawing program of its own (a web page or Pillow will do); the kit has no tool for it. Story, times, staging and camera went into 3D as a table of numbers; only its drawing code was dropped.
- **Two looks of one moment.** Side by side they settled it in one reply, and not in favour of the look the makers expected. So do not finish the second look before the choice.
- **One living scene before the rest.** All the big remarks (teeth, props) came there and were mended once, not eight times.
- **Show what exists as soon as it exists**, with the known faults named. Do not move the long pass to "tonight" without a real reason.
- The client may take the stops away. The newest word sets the stops.

## What was wasted, and what would have saved it

| Wasted | Cost | Would have saved it |
| --- | --- | --- |
| Generated stills and clips as "the film" | 26 min | script first |
| Draft of 15 s, made again at 30 s | about 1 h | count the things that must be understood, 1.5 s or more for each, then set the length |
| A second version for another place, with its own layouts and files | about 50 min | question 1 above, asked again before stage 6 |
| Whole film rendered at 780x1040, then again at 1080x1920 | one whole pass too many, hours of the graphics card | shape and size of the master fixed before the first final-quality pass |
| Four passes rendered again after a late find | 15 to 30 min each | close looks and card-free checks BEFORE the pass ([5](5-final-pass.md)) |

## What viewers notice at once

Remarks on one film, most of them made within seconds of looking. They served as rules for the rest of it. None has been tested with ad results or with viewers who do not know the story.

**Story and clarity**

- A stranger has to understand WHY, not only what. Show the cause itself, and show the same thing again at its result.
- The cause must be visible in the picture. A small control was not seen; a large coloured one turned towards the viewer was, with a visible answer to every move.
- A thing the next scene goes to must have been seen before.
- A thing that has to be recognised carries its word, large.
- A state changes by one clear gesture and its result.
- A character that needs an explanation goes out.
- **Meaning slow, gags fast.** What must be understood stands 1.5 s or more; jumps, clicks and tears stay fast. A draft shown at half speed was "clearer" at once. Short versions are cut, never sped up.

**Numbers**

- Every number carries its unit.
- A list of numbers must be recognised for what it is at a glance.
- Show a change as the old number struck out beside the new one.
- A headline may only use a number that the film itself proves. Check a claimed figure before using it.

**Look**

- Own characters only. Nothing that can be taken for a known studio's figure, no real brands.
- No balloons. All-round shapes were rejected as "blown up": corners, flat planes, seams, joints, panel gaps, a silhouette of its own for every character.
- Faces friendly and funny, never frightening. Mouths and teeth are noticed first.
- Hands really hold, nothing goes into anything, things stand straight.
- One thing at a time carries the eye.

**In an ad**

- It must be clear what is advertised, and whose it is: the name through the whole film, the call at the end.
- Extras are named only where the story needs them.

## How to talk to a client about a film

- Short sentences, one recommendation, one question. People read a still faster than an explanation; the best corrections came on single frames.
- A yes often comes as the next wish. Write your reading next to the client's words and say what you understood.
- With a film: what one sees in three or four lines, your honest opinion, the known faults, what was not checked, one question.
- Look through it yourself first, every half second.
- Before the pass write in one sentence what a stranger would understand, and compare it with the script. This found the only real story fault after five rounds of polishing. The author judging clarity alone is weak evidence; a fresh reader is better.

## One place for story and corrections

At one point the story of the example film was spread over five files and four agent sessions. Then it moved into one file, `SCENARIO.md`:

- goal; what is accepted and by which words;
- what the film is about: problem, answer, what must be understood, caption;
- script by seconds; what is the same in all scenes; hard rules;
- a table of ALL corrections: number, when, the client's words verbatim, what changed, where it stands;
- what the artists added and the client may strike; what is open.

A new remark goes into the table first, then into the script, then into the picture. All other files point there.

## Working with agents

| Session | Does | Must not |
| --- | --- | --- |
| Lead | carries the client's words into SCENARIO.md, looks at every result, shows films, asks | draw or render |
| Drawing session (ONE) | models, acts, renders; no helpers, so that the cast stays the same | let a second drawing session into the same folder; publish |
| Captions session | overlay, numbers, end card, endings | touch the film's sources or the graphics card |
| Tuning session (optional) | speed, on a copy of the sources, short tests through the same lock | change the film's files; it hands over patches |
| The render machine | long pass and assembly, alone | depend on a living agent session |

- Context fills fast: one drawing session reached 905k tokens in 2 h 20 min, mostly pictures and long reading. Write notes after EVERY pass, take times from `date`, change sessions only between two steps.
- After a summary of the context compare notes, SCENARIO.md and transcript before any work: details are lost there.
- A new lead tells every running session its address at once.

## Needs its own yes, always

Script, end of draft, look, first living scene, any change of something accepted. And everything outside the film: publishing, uploads, ad accounts, spending, switching anything on for people.

## Order for a drawing session (template)

```
<Title>
ROLE: you take over <part> with a clean context. Accepted so far, with the client's words: ...
USE: where it runs; networks; master <size>, fps 30, length; languages; sound; what the viewer does after it.
READ FIRST, completely: 1 SCENARIO.md  2 last state file  3 transfer map  4 this playbook (SKILL.md, then docs 2 and 3)  5 accepted pictures
STORY: per scene: problem / answer / what a stranger must understand / caption
LOOK: the client's words; own characters only; banned: brands, characters of others, generators, bought models
FRAME: safe box, places of captions, words allowed in the picture, signs stay empty
STOPS: after <stages>. Everything between them runs without asking.
SHOW: loop + mp4, 3 to 4 lines, one question
CHECKS: sheets every 0.5 s, every frame where it is fast; list of joints out of bounds; every person alone in motion; close looks and card-free checks before every long pass; one sentence "what a stranger understands"
RULES: model everything yourself, no helpers; write only into <folder> and /dev/shm/<project>; long jobs in the background; notes after every pass in <state file>
NOT COVERED BY ANY YES: publishing, uploads, accounts, spending
FIRST ANSWER, at most 10 lines, before building: the scenes in one sentence each, what you build first, what you are least sure of. Then go on.
```
