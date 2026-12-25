# Starter kit: 3D pictures and films, Blender driven by Python

Your computer is the pen, the render machine is the workshop (it may be the same computer: `HOST=local`, Linux). Everything made on the way lives in the memory of the render machine, `MEM/PROJECT` (`/dev/shm/PROJECT`); the disk folder `~/PROJECT-render` gets hard parts, finished passes and films.
The example shows every pattern once: a mug (hard, formula, worn edges), a jelly (soft, a new net every frame), a cherry that comes in the middle, an empty sign that gets a number and a word after rendering.

## Start

In the new project write your render machine into `project.env` (`HOST=`, and `LOCK=`, `BLENDER=` if they lie elsewhere). For more projects keep one such file of your own outside the repository: `SETTINGS=<file> ./new-project.sh <name>`.

```
./new-project.sh coffee-ad                  # a clean copy; prints its folder; go there: cd <folder>, set HOST= in project.env
./prepare.sh                                # once per machine: checks it, fetches Blender 4.5.9 and compares its sha256, makes the lock file
./rr 'python3 shapes3d.py'                  # hard things, seconds
./pv mug 34,front,side                      # one thing from several sides -> shots/pv-mug.jpg
./quick t1 0,14,20 390 48                   # model and render a few moments, words laid on -> shots/t1.jpg
./rr 'blcheck stale.py; blcheck coplanar.py'    # faults that single frames never show; no card
./bgrun clip1 'bash night.sh clip1 540 256 5 0-29=src && bl45 mask.py -- --out clip1 --px 540 && python3 reel.py video clip1 clip1.mp4 16'
                                            # the pass, what stands before the signs (leave it out if nothing does), the film. Again the same line = goes on
./bgrun -s clip1                            # how far? done = "JOB END code 0" (-x = end it)
./rr 'python3 pops.py clip1 0-29; python3 reel.py sheet clip1 sheet.jpg 10 190'
./rr -g sheet.jpg clip1.mp4                 # to shots/. Fetch the mp4: only pictures are copied to the disk there, a restart loses the rest of out/
```

No graphics card: put `CY=CPU` before every command (`CY=CPU ./quick ...`), about 19 times slower. It uses 6 threads; for another number begin the command of `rr` or `bgrun` with `export THREADS=12;`.

## Your own film: change these, in this order

1. `project.env`: SHAPE (9:16, 3:4, 16:9, 1:1). Trial in another shape: `--shape 16:9`, for a pass begin the whole command of `bgrun` with `export SHAPE=16:9;` (it holds for the masks too).
2. `src/act.py`, below the line YOUR FILM: FPS, FRAMES, places, marks in time, `eye(t)` camera, BOX = what must be seen in every shape, one function of t per thing, `words(i)`.
3. `src/shapes3d.py`: a formula per thing, a `mesh(...)` line at the end, a `pv_` function. The box lo..hi must hold the shape (a message tells if not). `./pv` until it is right. **After every change run `./rr 'python3 shapes3d.py'` before `quick` or `bgrun -n`**: passes model only the soft things, hard ones are taken as they lie in `mesh/`.
4. `src/frameparts.py`, `pieces(i, q, put)`: only for things that change their FORM; hair with `put.hair(...)`. Nothing soft: leave the body `pass`.
5. `src/film.py`: `build()` hangs hard things on `s.mover(name, f)`, empty signs into `s.boards`, soft pieces into `s.put`; `moment(i)` sets everything without a key.

## Files

On your computer: `project.env` all names and paths · `far.sh` the way to the render machine · `prepare.sh` · `new-project.sh` · `rr` run there · `bgrun` long job from a frozen copy · `pv` preview · `quick` a few frames.
Yours: `act.py` numbers over time · `shapes3d.py` shapes · `frameparts.py` soft pieces · `film.py` scene.
Stay: `filmkit.py` class Base, look, rendering loop · `picture.py` shape and units · `framelist.py` `0-9,20-40:4` · `sdf.py` formulas -> nets · `jit.py`, `tape.cpp` compiled formulas · `bl.py` things, lights, camera, render · `mats.py` materials · `lamps.py` glow is no lamp · `turn.py` frames for a living Blender · `prev.py` studio of pv · `matsheet.py` all materials on one picture.
Pass: `passrun2.py` one pass, resumes · `night.sh` until all is there, copies to the disk · `ramroot.sh` memory folder · `tools.sh` the words `bl45` and `blcheck`.
Pictures: `reel.py` sheet, video, words, sprites · `post.py` word onto four corners · `strip.py` a part of some frames · `sheet.py` files side by side · `cropsheet.py` five neighbours round a place · `splice.py` one film out of passes · `mask.py` what stands before a sign · `lut.py` table for `mats.screen` (pictures on screens).
Checks: `stale.py` not set in every frame · `whatis.py` what is at this point · `coplanar.py` two glow cards in one plane · `pops.py` does not fit its neighbours · `joins.py` jump between passes · `flicker.py` boiling · `boil.py` which samples · `probe.py` any camera place.

Pictures of your own (for `mats.screen`, `mats.printed`, `--img`): put them into `src/`, it travels along; name them in `film.py` as `os.path.join(os.path.dirname(os.path.abspath(__file__)), "pic.png")`.
Functions and materials one by one: `docs/6-code.md` in the repository. `new-project.sh` stays there too.

## Contract between the files

- Units: the picture is 390 wide in every shape and size, y from the top (`picture.py`). Scene: x right, y AWAY from the camera, z up; signs look to -y.
- `python3 frameparts.py 1.0 <frames> <processes>` writes `mesh/anim/NNNN_<piece>.npz` and LAST `NNNN.json`, the list of pieces, also when it is empty. That file means "frame is modelled".
- `film.py -- --frames --px --s --n --out --keep 1 --turn <dir> [--h]` writes `out/<pass>/NNNN.json` (corners of the signs) and `NNNN.png`; passrun2 counts a picture only with both. `filmkit.main` does it.
- passrun2 also needs `act.time(i)` and `act.scene(i)`: frames with different scene numbers get a Blender of their own. Things of one scene must not be asked for in the other.
- Checks need `Film(frames)` with `camera, keys, soft, moment, signs, places` (Base has them all; its `moment` is empty, write yours) and call `moment(i)` in any order: never remember the last frame.
- `=src` makes soft pieces and pictures again when they are older than the sources of the frozen copy (`words(i)` lies in `act.py`, so a changed word counts too; to lay words only, run `reel.py video` or `reel.py words` through `rr`); `=1` takes what is there. To repair some frames of a long pass: `bgrun -n clip1 '... 0-119=1 120-130=src 131-950=1'`.

## Traps

- Form changes every frame -> `bl.pipe` or a net, never `bl.rope` (a curve kept by `--keep 1` now and then shows an old frame).
- A glowing thing that has to LIGHT others: name its material in `Film.LAMPS`, else a net of more than 5000 triangles gives no light (a message says so).
- Blender ends with code 0 even when the Python inside it failed. `bl45`, `blcheck` and passrun2 start it with `--python-exit-code 1`; do the same if you start it by hand.
- Words are laid with one font (`FONT` in `post.py`, DejaVu Sans Bold); `like=` in `words(i)` keeps the size of the letters while a text changes.
- Every `bgrun` job has its own sources and nets (`src-clip1`, `mesh-clip1`), `quick` has `mesh-try`: change and try what you like while a pass runs. Checks that need soft pieces take those of `mesh/` (missing ones are made) unless told whose: `--pass clip1`, `--pass try`.
- Memory: a frame of soft pieces takes 3 MB here, 14 to 30 MB in a film with people. When a film is accepted and copied to the disk, delete `/dev/shm/PROJECT`.
- The lock is shared with everybody who renders on this card. Work that is mostly building, not rendering, runs with `blcheck`, without it.
- After a restart of the machine: the same `bgrun` line again; finished pictures and hard parts come back from the disk.

## Tested

Blender 4.5.9, Ubuntu 24.04, RTX 5060 (8 GB), 28-thread desktop processor.

- Over ssh: a new project from the empty copy (hard parts, preview, three trial pictures, checks, pass of 30 pictures 540x960 with up to 256 samples, masks, words, mp4) in about 80 seconds; the pass alone 39 s, 1.2 s a picture. A still with 256 samples, card not shared: 780x1040 2.1 to 2.4 s, 1080x1920 4.7 s. This scene is small; a film with people took 12 s a picture. Processor, 6 threads, 390x694 with 64 samples: 16.1 s against 1.0 s.
- `HOST=local`, everything on the render machine itself: `prepare.sh` fetched Blender and refused a download with a wrong sha256; hard parts, two trial pictures, a pass of 6 pictures and the mp4; `KEEP` as a whole path.
- `night.sh`: Blender killed, Blender frozen (STALL), a fault in the sources (gives up after three starts), stopped by `bgrun -x` (nobody stays behind), memory folder gone, three pictures rendered again in a finished pass. Two passes at the same time do not disturb each other.
- Sign corners and `--crop` in 9:16, 3:4, 1:1 and 16:9; a planted fault (cherry seen too early) is found by `stale.py`; colours of the mp4 (bt709) within 0.3 of 255; `lut.py`, `probe.py`, `splice.py`, `strip.py`, `joins.py`, `flicker.py`, `boil.py`, `matsheet.py`, two glow cards in one plane, hair as a soft piece (one tuft), a frame without soft things, no g++, wrong lock, wrong Blender, a folder of somebody else.
- NOT tested or not solved: a Blender that hangs while it BUILDS a scene is waited for (STALL watches only the rendering); `stale.py` and `coplanar.py` print what they find but end with code 0, so read their last line; `CY=CPU` waits for the same lock; passes longer than 30 pictures or larger than 540x960, a real restart of the machine (only its emptied memory), `FILMS=2`, skin, cloth and eyes on real figures (seen only on the test body), Blender 5.
