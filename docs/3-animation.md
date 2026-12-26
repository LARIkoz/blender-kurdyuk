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
- `velocity` (vector per point = (place half a frame later minus place half a frame earlier) x FPS) gives motion blur to a net that has no keys. Take both moments as `time(i + .5)` and `time(i - .5)`; the kit's example steps by 1/60 s of story time, which is the same only while `time(i) = i / FPS`. Shutter .45, centred.
- Hard things need keys for every rendered frame AND one before and after, linear, with the sign of the quaternion kept continuous, else they spin the long way round.
- Pieces: one file per part and frame, and one list per frame that is written LAST; its presence means "complete". 14 to 30 MB a frame with people, 3 MB in the kit's example.
- Rough trials get their own folder of pieces, else they overwrite fine ones.

The kit's jelly shows all of this once.

## Things that come, go, or are held

- Everything is set in EVERY frame, also when the thing is "off" and the function returns early. Things that were not hidden before their time stood in the middle of the room as an unexplained bright stick. Single test frames never show it; `stale.py` does (forwards and backwards through a stretch, about 45 s on the film, no card).
- What appears or leaves keeps its nearest place in the keys. Parked far away it draws a streak across the picture.
- What is made anew every frame is a MESH (`bl.pipe`), never a curve (`bl.rope`): with the kept scene a curve now and then keeps an old shape. 6 of 30 pictures were wrong; as a mesh 0 of 60.
- A thing that stands in the room (handle, wheel, edge of a table) comes first: compute the thing, put the closed FINGERS on it, then solve the elbow and check the pose. One function gives the angle of wheel, handle and hand. A thing carried in the air is the other way round, see [Poses](#poses-that-a-body-can-do).
- Wheels that roll: turn = way / radius. On a moving thing use one matrix for everything that travels with it.
- A held thing knows its holder along one path (pile, first hand, second hand).
- Every particle keeps its own object (number modulo count). Handed out in order, one that fades gives all others another look within one frame.

## Camera

- Describe what it shows: middle of the picture, direction, width, focus. Go between two views by the logarithm of the width with a fixed goal, .3 to .5 s.
- Ways past people: a smooth curve through six points; find the free corridor with stills first (`probe.py`).
- Focus follows a named target. In a close shot put the second object into the same plane, then one focus serves both.

## Poses that a body can do

**What it cost.** The arms were solved from the place of the hand. The hand was always right and the arm often impossible: elbow above the shoulder, forearm pointing into the lens, hand on a stub. Sheets of every 3rd frame and comparisons of neighbours did not show it; the first viewer saw it at once. Half of the film was rendered again: 473 of 951 frames, two hours of the card. New poses for five stretches, with all trials, took about an hour and a half. The way below mended it. It has been used on one film.

### Build the arm

- **A free arm, or one that carries something: directions, not the place of the hand.** Give the upper arm and the forearm one direction each. Elbow = shoulder + length x direction, wrist the same way. Between two poses blend the directions and make them unit length again. The lengths stay true while the trunk moves.
- **Who leads.** A thing that stands in the room leads: hand on it, elbow solved, then the bounds below; out of bounds = move the body. A thing carried in the air (phone, sheet, cup) follows the arm: arm first, hand at its end, the thing lies in the hand.
- **The wrist is modelled in every frame**, also when the fingers on a held thing are one piece for the whole film. A hand with a hard stub of arm breaks at the wrist as soon as the forearm turns.
- **Too short: move the body.** Lean or turn the trunk, shoulder first. Do not lengthen the arm.
- **Loose arm:** elbow about 145 degrees, hand in the line of the forearm. Turn both directions of the arm with three quarters of the trunk's lean and about half of its twist; with all of it the arm goes into the belly.
- **Arm before the chest:** elbow at the side of the body, forearm across the picture, not towards the lens.
- In a jump place arm and held thing relative to the body, not to the room, so that they rise with it.

### What reads and what looks broken

| | Read well | Looked broken |
| --- | --- | --- |
| Foreshortening: length the camera sees / true length of the bone at that distance | upper arm 80 to 100 %, forearm 70 to 100 % | 18 to 38 %: a stump or a sausage |
| Lengthening: modelled length of the bone / its normal length | up to 1.05; 1.16 passed unseen in reaches of 9 to 15 frames | 1.4 to 1.6 |
| Elbow | below the shoulder; 60 to 110 degrees when the arm holds or shows something, 145 loose | above the shoulder |
| Wrist against the forearm | 3 to 12 degrees loose, up to 80 with something in the hand | 100 to 120 |

- The eye must be able to follow shoulder, sleeve, elbow, forearm, wrist without a gap. A pose that needs a hidden joint is a wrong pose.
- Ask what the pose TELLS. An arm can be possible and still tell the wrong thing: whatever is held to the ear reads as a phone call.

### Find a pose, from seconds to minutes

1. Draw the new joints as lines over pictures that are already there. Seconds, no card. Most bad ideas end here.
2. Let a search run over the angles. It finds only what its goals say: bones seen, elbow low, nothing touched, face free. The front edge of a table, the belly, the whole face in the picture had to be added one by one, each after a look at a picture.
3. Judge the pose over ALL frames of its stretch, with everything that moves there. Hands and faces of others, marks and letters laid over the picture are forbidden places. A pose that was right alone lay behind the moving hand of another character.
4. Distances to everything near, by numbers, in all frames.
5. A small trial of the whole stretch, every frame looked at; then single frames at FULL size. A strap that cut into the edge of a table showed only there, after 20 minutes of the card.

### From pose to pose

- Measure the way of elbow, wrist and held thing from frame to frame, above all at the joins. Two keys in the wrong order in time let a hand fall 31 cm in one frame; sheets of every 3rd frame had not shown it. Let every list of keys assert that its times rise: a few lines, not in the kit.
- An arm that has to pass the face goes round it through a pose in between, elbow outwards.
- Motion blur of soft pieces: the pose at `time(i - .5)` and `time(i + .5)`. Where story time stands still or jumps, a fixed step in story time lands in another moment and smears the blur.

### What a new pose changes around it

- A camera that flies past a person: look at EVERY frame. A new elbow filled the lens in one of them.
- What the old pose had covered is seen now, for example a back of the head without hair. A near shot gets another background: something soft that nobody minds from afar stood there like a pale leg. Look to the edges of the picture.
- Others act on the old place. Who hands over, points or looks has to be moved too, or make way.
- Letters laid over the picture need new masks where a hand passes.
- Run `pops.py <pass> <frames> 200` on the trial and on the accepted film and compare the lists (without the last number it prints only 14 lines). What stands only in the new one is a new fault.

### Before every final pass

1. A list of joints out of bounds, all people, all frames: a few seconds, no card. The kit has no such check, write it for your own joints. Bounds that worked as a question, not as a verdict: wrist bent more than 62 degrees out of the line of the forearm; elbow folded to less than 38 (180 = straight); bone lengthened over 1.10 or seen to less than 42 %; head against the chest turned over 72, nodding over 42, tilted over 34 degrees. For one person the list fell from 950 entries (one joint or bone in one frame) to 245; what stayed were short places, mostly fast, and one wrist at 80 degrees that reads well. This list would have shown every strong fault before the first pass.
2. Each person alone, cut out at full size: every frame where it is fast or new; elsewhere every 2nd to 4th is enough for a pose, not for a jump.
3. Somebody watches it running, at normal and half speed. Rows of pictures show a wrong pose and a jump, not how a movement feels.

If people in motion are the heart of your film, consider a rigged character with joint limits; this playbook has no experience with that.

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
