# 4. The render machine: one graphics card, memory, speed

All numbers were measured on ONE machine: a desktop with an RTX 5060 (8 GB), a 28-thread Intel processor with fast and slow cores, plenty of RAM (the working folder of a film took 12 GB), Ubuntu 24.04, Blender 4.5.9, shared with other work. Yours will differ; the ratios are what travels.

## What it needs

Linux x64 with an NVIDIA card that OptiX supports (or patience: `CY=CPU`), bash, the usual tools (`curl tar xz setsid ionice`), python3 with numpy, scipy and Pillow, ffmpeg, g++, rsync, `flock`, the font DejaVu Sans Bold. No root, no display. Blender itself: `kit/prepare.sh` fetches 4.5.9 from blender.org and compares its sha256. On the machine above no system library was missing and it took 6 minutes.

Stay on one Blender version inside a film. In one comparison of speed with that film's scene 5.2 was 6 to 7 % faster, but skin looked different; the kit itself was never run in Blender 5, and two places of it (`bloom()`, `keys()`) would need changes.

You can sit at another computer (Linux or Mac, `HOST=` in `project.env`, ssh with a key) or at the render machine itself (`HOST=local`).

## Rules

1. **Memory first, not the SSD.** Everything that can be made again lives in `/dev/shm/<project>` from the first run on: sources, nets, pieces, trial frames, temp files (`TMPDIR` too). Why: 14 to 30 MB of pieces a frame, written again on every trial. On the machine above a film's pieces were among the largest writers of a busy system disk, and single writes waited more than half a second.
   - The disk gets: Blender, one copy of hard parts, finished pictures of a long pass (in portions, every 20 minutes, never one by one), films.
   - `free -g` before a pass, and leave room for others: `/dev/shm` IS memory. Remove the pieces of a scene after its final pass is accepted, not before: with the pieces a correction takes minutes.
2. **One lock for the whole card.** Every project and every session that renders takes the same lock file (`LOCK=` in `project.env`), never its own.
3. **Low priority and a bound on threads.** The kit runs with `nice -n 15`; about 8 threads in all left the machine usable for others.
4. **One Blender per stretch**, not one per picture, with the scene built BEFORE the lock is taken.
5. **A long pass runs from a FROZEN copy of the sources** and without any living agent session or open laptop. The kit's `bgrun` does both.

## After a restart of the machine

Lost: everything in `/dev/shm`. Kept: Blender, hard parts, copied pictures and films on the disk; the sources on your computer. The same `bgrun` line again renders only what is missing (masks are made again). (Tried by emptying the memory folder, not by a real restart.)

## What a picture costs

A night scene with people, large props, depth of field and motion blur. Loading included, card not shared unless said.

| Size | Samples / threshold | Seconds a picture | Basis |
| --- | --- | --- | --- |
| 780x1040 | 160 / .015 | 7.9 | one frame |
| 780x1040 | 256 / .06 | about 5 | one frame; 5.6 to 6.0 over 14 frames with start |
| 1080x1440 | 256 / .06 | 7.4 | one frame |
| 1080x1920 | 256 / .06 | 8.7 | one frame |
| 1080x1920 | 160 / .015 | 14.7 | one frame |
| **1080x1920** | **256 / .04** | **12.0 to 12.1 of card, 13.2 by the clock** | **the real pass, about 950 pictures, 3 h 29 min** |
| 360x640 | 48 / .05 | 1.65 | trial of 105 frames |

Memory of the card at 1080x1920: 2.1 GB for one Blender. On the processor the same scene took 54.9 s instead of 2.9 s (780x1040, 64 samples, 8 threads): about 19 times as long. The kit never falls back to the processor silently; it stops with a message.

**Estimate of a pass:** sum over the scenes of frames x seconds of ONE HEAVY frame of that scene at final size, plus about a tenth. A promise of 10 to 11 s came from the first scene alone and was wrong by 2 to 3 s a picture. Ray time grows less than the number of points: 780x1040 to 1080x1920 is 2.56 times the points but took 1.7 to 2 times the rays (the added part was plain wall and floor).

## Samples

- Default for a film: **up to 256 samples, noise threshold .04, fixed seed.** Against 1024 samples it was as good as or better than 160 / .015 on faces, a little worse on the floor. Short of time: .06 (faces tremble 14 % more than with 160 / .015).
- A threshold of .015 stops nothing. 64 samples: faces tremble 43 % more; 96: 23 %.
- Judge on TWO neighbour frames against 1024 samples (`boil.py`), never on one still: too few samples show as trembling faces.
- One setting for the whole film. Show 2 to 3 seconds in motion before the long pass.
- All this was measured on one pair of frames 780 points wide. Trembling at 1080 has not been measured.

## What makes it slow, and the cure

1. **Waiting, not rendering.** A pass at 23.2 s a picture was 7.6 s of rendering; the rest was other renders at the lock (11.8), tests (2.8) and starts of Blender (1.0). Look at the lock before blaming the machine.
2. **Starts of Blender.** The first picture of a Blender costs 1 s more on a calm machine and was seen to cost up to 48 s more on an overloaded one. One Blender per stretch (`passrun2.py`).
3. **A job that mostly builds on the processor must not hold the lock.** One effect used the card a fifth of the time and kept the main pass waiting: card 20 % busy. Beside the pass, without the lock: 99 %.
4. **Two card-bound Blenders at once are slower**: 7.1 s a picture against 6.5.
5. **Glowing triangles as lamps:** 10 to 15 s a frame ("Updating Lights | Computing tree" in the output). `lamps.py` takes them out.
6. **Nets into Blender as whole arrays** (`attributes['position']`, `['.corner_vert']`, normals as `custom_normal`): 1.1 -> .3 s a frame.
7. **Formulas compiled** (`jit.py`, `tape.cpp`): processor time a frame 37 -> 8 to 9 s, 53 -> 12, 40 -> 3, same picture. `tape.so` belongs to the processor it was built on: never copy it.
8. **Kept scene** (`use_persistent_data`): set it once (switching it off and on costs 1 s a frame); things made anew every frame must be meshes. Frames of scenes that share no things do not go into one Blender: it stopped with a KeyError. `act.scene(i)` separates them.
9. Words laid only round the sign: 4 s -> .06 s a picture.

Tried and not worth it there: the OptiX denoiser, light tree off (blotches), fewer bounces, baking the floor, modelling on the card while something renders.

## Habits

- Blender ends with code 0 even when the Python script inside it failed: start it with `--python-exit-code 1`, else a runner takes the fault for a success.
- Two passes that share one folder of pieces overwrite each other. Own folder of sources AND pieces per pass; the kit does it by itself.
- Use the clock of the render machine for `since` values: `$(date +%s)` there. A time ahead of the clock would make a pass wait for ever; the kit refuses it.
- `kill $(pgrep -f ...)` over ssh also hits its own shell: read the numbers first, or use `bgrun -x`. After a killed pass look for modelling processes that stayed.
- ssh times out now and then; the next try works. Let the machine write a status file and read that, instead of holding a connection.
- Speed test: same frames, three times, load noted beside it; single times jump by a factor of 2.
- Before a tuning patch: a script that checks every place first, writes nothing if one has changed, and can undo.

Never tried: rendering on a Mac or on Windows, AMD or Intel cards, more than one card, a render farm.
