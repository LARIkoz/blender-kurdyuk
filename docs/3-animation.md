# 3. Animation

The whole film is Python functions of time. Blender only receives numbers.

## Layout as code

- **One function of time per thing**, without any import of Blender: `ball(t)`, `person(t)`, `camera(t)`, `light(t)`. Each returns numbers (place, pose, face, strengths). Modelling, rendering and checks call the same functions. A whole film can be checked in seconds without Blender, and frames can be modelled in any order by several processes. In the kit: `act.py`.
- For a film with many things add `who(t)` = who is in the picture, and `plan(i)` = which soft pieces frame i models, reuses or leaves out. This was the largest saving of modelling time. In the kit you would write an `if` around `put(...)` in `frameparts.pieces`; the example does not need it.
- Everything without a key (seen or not, lamp strength, material knobs) is set in one place for every frame: `moment(i)` in `film.py`.
- Film time is not story time. Use `time(i)`, never `i / FPS`: a shot of 51 pictures was put in later by changing one constant.
- Name the marks of the story (`LAND = .62`) and write keys relative to them. Absolute seconds are hard to move.
- Keep places and times in ONE file without Blender. In the film the same numbers stood in two or three files.
- When new scenes come, leave the accepted code untouched: `f(t) = old(t) if t < T1 else new(t)`.

## From the draft to 3D

- Export every value of the accepted draft as a table (each 1/60 s) and read it in 3D: tempo, jokes and staging are already accepted.
- Do not copy: six turns in half a second (they tremble at 30 frames a second; three were right), hanging arms of a flat figure (read as broken), fast camera whips.

## Keys and life

- One function is enough: `K(t, (time, value, easing), ...)`. Easings: soft, fast start, slow start, overshoot, spring. Plus `rg` (ringing after a hit), `bp` (one hump: blink, hop), `wn` (soft window), `osc` (breath), `lag` (a spring that follows: hair, strings).
- Fast actions .05 to .14 s with a soft stop; landings with a slow start; a blink .14 s.
- Before a jump a dip, before a start a run-up, before a shout a breath in. The head reads its keys one frame late. The person jumps a breath after the thing that frightened them. Never two things in step.
- A hit moves the camera a little, and the thing itself jumps and tilts.
- What must be understood: camera square to it, everybody nearly still, 0.4 s and more of held breath, 1.5 s and more to read.
- What is seen in one frame only is lost: a spray needed five frames.
- An important mark lies ON the surface. One sat 3 to 4 cm inside the thing it belonged to, behind a leg.

## Soft things: a new net in every frame

- No skinning. Faces, clothes, sleeves, hands and ribbons are modelled again from the joints for every frame, so elbows and folds are right. Hard things are one net with keys.
- `rest` (vector per point = where it sits on the resting body) is the texture coordinate: patterns do not swim.
- `velocity` (vector per point = (place at t+dt minus place at t-dt) / 2dt, dt = 1/60 s) gives motion blur to a net that has no keys. Shutter .45, centred.
- Hard things need keys for every rendered frame AND one before and after, linear, with the sign of the quaternion kept continuous, else they spin the long way round.
- Pieces: one file per part and frame, and one list per frame that is written LAST; its presence means "complete". 14 to 30 MB a frame with people, 3 MB in the kit's example.
- Rough trials get their own folder of pieces, else they overwrite fine ones.

The kit's jelly shows all of this once.

## Things that come, go, or are held

- Everything is set in EVERY frame, also when the thing is "off" and the function returns early. Things that were not hidden before their time stood in the middle of the room as an unexplained bright stick. Single test frames never show it; `stale.py` does (forwards and backwards through a stretch, about 45 s on the film, no card).
- What appears or leaves keeps its nearest place in the keys. Parked far away it draws a streak across the picture.
- What is made anew every frame is a MESH (`bl.pipe`), never a curve (`bl.rope`): with the kept scene a curve now and then keeps an old shape. 6 of 30 pictures were wrong; as a mesh 0 of 60.
- The thing first, then the hand: compute the thing, put the closed FINGERS on it, then solve the elbow. One function gives the angle of wheel, handle and hand.
- Wheels that roll: turn = way / radius. On a moving thing use one matrix for everything that travels with it.
- A held thing knows its holder along one path (pile, first hand, second hand).

## Camera

- Describe what it shows: middle of the picture, direction, width, focus. Go between two views by the logarithm of the width with a fixed goal, .3 to .5 s.
- Ways past people: a smooth curve through six points; find the free corridor with stills first (`probe.py`).
- Focus follows a named target. In a close shot put the second object into the same plane, then one focus serves both.

## Poses that a body can do: the weak place

**This part is not solved.** The solver used for arms put the hand at the right place and never asked whether the arm looked possible (it could stretch to 1.16, in places 1.25 times its length). The result was seen at once: an arm that came out from under the chin, a forearm turned back, a twisted hand.

Before a stretch is called ready: every person alone, from the film camera and from one other side, at normal and half speed. Are shoulder, elbow and wrist seen and in line? Does the sleeve start at the shoulder? Does the free hand hang loosely? A pose that only works with a hidden joint is a wrong pose. Limits in the code (greatest bend of wrist and elbow, no stretch above 1.05) are a proposal, not tried. If people in motion are the heart of your film, consider a rigged character with joint limits; this playbook has no experience with that.

## Trials, from cheap to dear

1. Numbers only: all functions over all frames. A fault is a single spike in the differences, a wanted fast move is a run of numbers.
2. Single moments, 390 points wide, 24 samples, several side by side (`quick`).
3. A stretch, every 3rd or 4th frame, 290 to 390 points wide, beside the accepted draft at the same times. Ask what is UNDERSTOOD: same beats, same order.
4. Close looks at faces, hands, contact, icons.
5. Card-free checks ([5](5-final-pass.md)), then the final pass from a frozen copy of the sources.

Sheets of every 3rd frame do not show flashes of one frame, old shapes or the feel of motion. Look at moving parts frame by frame, 40 small pictures on a sheet.

## Joining

- Inside one timeline: new scenes start from the last values of the old one, or blend into them over .22 to .3 s.
- Between passes: `joins.py` compares the seam with its neighbours, not with a fixed limit; then look.
- `splice.py` makes one film out of several passes by links. Before mixing old and new sources render some old frames again and compare.
- Loop: the last second runs into the first with `t - length`; an oscillation that is not a whole number of cycles jumps.

## Times seen

One agent, one afternoon, a shared render machine: a program that takes any scene after 30 min; 10 s of story from first stills to finished pass and showing in 2 h 10 min; 26 s of story in 3 h 50 min. Modelling with the compiled formulas took 1 to 12 s of processor time a frame; two or three processes are enough beside a pass.
