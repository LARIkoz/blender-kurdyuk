# 6. Code: function catalogue of the kit, contracts, traps

All files are in `kit/src`. Every file starts with a description of its use; this page is the overview.

## A. `sdf.py`: shapes

A shape is `N(f, c, r)`: f = distance function of `P(x, y, z, c, r)`, (c, r) = a ball that holds the solid part. The ball makes the numpy way fast: parts far from a block are skipped. **Give your own N a ball** (`N(lambda p: ..., (0,0,0), 0.3)`), else it is calculated everywhere. With compiled formulas the ball matters less.

Placement and hard operations (methods):

- `s.at(t=(0,0,0), R=None, sc=1.0)` move, turn (3x3), scale evenly. `s.mx()` / `s.my()` mirror: give the shape for x > 0 / y > 0.
- `a | b` union, `a & b` common part, `a - b` cut (all sharp). `s.off(v)` grow by v. `s.shell(t)` only a skin t thick to the inside. `s.disp(g, m)` push the surface out by g(p), m = biggest push.

Soft operations, k = width of the melt in units: `suni(k, *shapes)` melt together, `ssub(k, a, *cuts)` cut with a rounded edge, `sint(k, *shapes)` rounded common part, `uni(*shapes)` hard union of many; `smin(a,b,k)`, `smax(a,b,k)` the same on plain distances inside a lambda. `None` in `uni` / `suni` is ignored.

Bodies:

- `sph(c, r)`; `ell(c, (rx,ry,rz), R=None)`; `box(c, half_sizes, r=0, R=None)`, r = rounding
- `cap(a, b, ra, rb=None)` rod with round ends; `cyl(a, b, r, rr=0)` flat ends, rim rounding rr; `cone(a, b, ra, rb, rr=0)`
- `torus(c, R, r, ax=(0,0,1))`; `halfspace(n, d)`
- `tube(points, r, closed=False)` rope, r a number or a list (one per point); usually `tube(spline(pts, 6), r)`
- `spline(points, n=8, closed=False)` smooth line through points, any number of columns; `(m-1)*n+1` points come out, `m*n` when closed

Flat outlines: `rpoly(points, r, n=6)` polygon with rounded corners (r a number or one per corner); `extr(outline, h, r=0)` pushed along local z, half thickness h; `poly2(outline)` -> g(u, w), signed distance in the plane; `line2(points, closed=False)` distance to a line, for seams and engraved grooves.

Helpers: `rx ry rz(degrees)` 3x3; `axis(d, up)` turn whose z column is d; `noise(x,y,z)`; `step(a, b, x)` soft step (a > b allowed = falling); `norm_f(g)` turns any smooth field into a distance; `edge_mask(r)` mask: > 0 on outer edges, < 0 in grooves; `curvature(...)` the same read off the finished net, much cheaper; `wanted(name)` which parts were named on the command line; `spread(jobs, nt)` jobs over processes.

**`mesh(name, shp, lo, hi, h, masks=None, nt=None, quiet=False, snap=2, B=14, curv=None, vecs=None, xf=None)`**

- lo, hi = box that holds the shape with some air. Too small = the shape is cut open at the wall, with a message; nothing inside = `RuntimeError: <name>: empty mesh`.
- h = size of a cell = finest detail.
- `masks={'lips': fn(p, n, shp)}` any number per point; `curv={'edge': .016, 'cav': .045}` wear masks from the net: use this for pieces made every frame.
- `vecs={'rest': fn(v, n), 'velocity': fn(v, n)}` vectors per point ([3](3-animation.md), Soft things).
- `xf=(R, t)` modelled in its own small frame, put into place afterwards. `snap` = how often points are pulled onto the true surface (1 is enough per frame). `nt` = processes (else env `NT`, default 4); per frame use `nt=1` and spread the FRAMES.
- Output line: name, points, blocks kept, seconds sampling + seconds net.
- Shapes farther than `CULL` are only estimated. With a value of 0.12 soft melts (k up to 0.20) showed square patches; it is at least 0.24 now. If you melt with k > 0.20, raise the 0.24 in the line `CULL[0] = ...` of `mesh()`.

Files in `mesh/<name>.npz`: `v` points, `n` normals, `q` quads, `mask_*`, `vec_*`. Hair files: `p` (S,K,3), `r` (S,K).

## B. `jit.py`, `tape.cpp`: compiled formulas

`mesh()` calls `jit.fast(shape)` by itself. The formula is run once with recording numbers; the list of steps then runs in C++ (`tape.so`, compiled at first use, needs AVX2, so x86-64 only).

- **Write formulas so that they can be recorded:** + - * / ** %, comparisons, `& | ~` on comparisons, `np.maximum minimum abs sqrt exp sin cos arctan arctan2 sign floor where clip interp`, `sdf.ln / smin / smax / noise`. Not possible: `if` on a value of the point, `.astype(int)`, indexing with a point value, `np.stack`, arrays as operands, other functions. Then the shape falls back to numpy: right, only 3 to 13 times slower. `jit.STAT` = `{ok, no, why}` tells.
- `JIT=0` switches it off. Without g++ or AVX2 (for example on an Apple processor) it switches itself off with a message.

## C. `bl.py`: Blender in few words

- Scene: `reset()` empty file with a world, once per process; `world(colour, strength)`; colours everywhere: `'#RRGGBB'` or linear (r,g,b).
- Objects: `empty(name, loc, rot(deg), sc, parent, M)`; `load(name, mat, parent, loc, rot, sc, M)` a net from `mesh/`; `load_hair(name, mat, parent)`; `mesh_data(name)` (kept in `_cache`); `exists(name)`; `hair(name, strands(S,K,3), radii(S,K), mat, parent)`.
- Simple bodies made in Blender, no npz: `cube(name, half, mat, loc, rot, bevel, parent, seg)`, `lathe(name, [(r,z)...], mat, n, parent, loc, rot, sc, M, deg)`, `ball(name, r, mat, loc, parent, seg, sc, rot)`, `rope(name, pts, r, mat, ...)` (a CURVE: only for things that stay), `pipe(name, pts, r, mat, parent, n)` (a NET: for everything made anew each frame), `grid(name, f(u,v), nu, nv, mat, ...)`, `from_arrays(name, v, q, mat, parent, uv, smooth, attrs)`, `board(name, w, h, mat, parent, loc)` flat board looking to -y (signs), `glow(name, colour, r, k, parent, loc, power)` a soft round card of light.
- `Mat(name)`: a material in words. Sources `co('Object'|'UV') geo(k) attr(name) map(v, sc, rot, loc) noise(sc, det, rough) voro(sc) wave(sc, dist, kind=) img(path, uv, interp, ext, data) ao(dist) fresnel(facing)`; arithmetic `mul add sub mx mn inv mth(op,..) rng(x, a, b, c=0, d=1)` (map a..b to c..d), `mix(f, a, b) ramp sep comb bump(h, st, dist)`; any other shader node by `n(kind, inputs, **properties)`; finish `bsdf(color=, rough=, metal=, coat=, coatr=, sss=, sheen=, trans=, ior=, emit=, emits=, normal=, ...)`, `mixsh(f, a, b)`, `done(shader)`; the result is `.m`. Quick ones: `plain(name, c, rough, **k)`, `emit(name, c, strength)`.
- Light: `area(name, loc, target, size, power, c, spread, size_y, parent, cam, gloss)`, `spot(name, loc, target, power, c, deg, blend, r)`, `point(name, loc, power, c, r, parent)`, `aim(obj, target, roll)`. `gloss=False` = the lamp is not mirrored in shiny things.
- `camera(loc, target, width, fstop, focus, shift, roll, clip)`: **width = how wide the picture is at the target**, in units.
- `render_setup(w, h, samples, threads, noise, look, exposure, bounces, clamp, view)`, `bloom(strength, threshold, size, sat)`, `shoot(path)`, `opt('name', default)` reads `--name value` and takes the type from the default, `args()`.

## D. `mats.py`: what they look like

`matsheet.py` renders them on one body (not `hair_mat`; `printed` and `screen` only with `--img`). The same call = the same material, except `screen`. Masks `edge` / `cav` come from the net; if a net has none, the wear simply does not appear.

- Metal, paint: `toy_paint(name, c, chips, scale, seed, rough, under)` thick enamel, worn on edges, scratches, dust; `car_paint(name, c, low)` old waxed paint, `low` = heights between which road dirt grows; `chrome`; `steel`; `brass`; `rubber(name, c, dust, rough)`.
- Clear: `glass(name, tint, rough)` see-through pane, mirror only from outside; `smudged_glass`; `glassy` drop of water; `foam` milky drops.
- People: `skin(name, c, red, lip, stubble, scale)` soft skin, uses masks lips cheek in lash beard; `eye`, `eye2(name, iris, white)` eyeball whose look (and in eye2 iris size) are properties of the OBJECT (`set_look(o, lx, ly, iris)`); `toon_eye` big flat iris for a thing that has a face; `teeth`; `hair_mat(name, c, rough, var, ior=1.32)`.
- Cloth: `cloth(name, c, worn, wear, dirt, sheen, grain, bump, rough, stripe, knit, rest)`; `rest=True` needs the vector `rest`; `workwear(name, c, band)` with mask `trim`; `leather`.
- Toys and wood: `vinyl` soft toy plastic; `wood`, `painted_wood(name, c, wear, ...)`; `desk()` varnished table with dust; `card` grey cardboard; `printed(name, picture)` label glued on a box.
- Paper: `paper(name, img, c)` light comes through; in the print picture the red channel = dark ink, green channel = red ink.
- Light: `neon(name, c, st)`; `dark`; `screen(name, picture, k)` a screen that looks in the finished film like the file (needs `tex/lut.json` from `lut.py`, made for exactly the look of this film); its nodes `pic` and `gain` can be changed per frame.

## E. `act.py`: motion helpers

`K(t, (time, value[, easing into it]), ...)` keys, value a number or a list; easings `EA`: `s` soft (default), `o o3 o5` fast start, `i i3` slow start, `io`, `l`, `b` overshoot, `e` spring. `cl(v,a,b)` clamp, `rg(t, a, freq, damp)` ringing after a hit at a, `bp(t,a,b)` one hump, `wn(t,a,b,f,g)` soft window 0..1, `osc(t,hz)`, `lag(t, point, hz, k, damp)` something that trails behind.

Not in the kit, and needed for people: arms from two directions, a two-bone solver for hands and feet on things that stand in the room, a check of joint bounds, a hand, a face, folds, a maker of hair strands. [2](2-look-and-modelling.md) and [3](3-animation.md) say what they must be able to do.

## F. `filmkit.py`: class Base

Your `film.py` writes `class Film(Base)` with `build()` (every hard thing, once) and `moment(i)` (everything without a key, for EVERY frame). Base gives `mover(name, f)` an empty that goes where f(t) says, `show(o, on)` with children, `boards` (signs), `put` (soft pieces -> material, parent), and the methods the checks rely on: `camera keys soft signs places`. `LOOK`, `BLOOM` = the look of film, previews and `lut.py`. `T Rm Sc sight` matrices.

## G. Runners

- `passrun2.py <name> <px> <samples> <procs> <frames>=<since> [...]`: one pass, resumes. since = `src`, `1`, or clock seconds. Env `H`, `SHAPE`, `NOISE`, `SLICE`, `STALL`, `LOCK`, `MESH_DIR`, `FILMS` (leave 1). Log `tmp/<name>.log`. Ends with 0 only when all pictures are there and whole.
- `night.sh <same words>`: passrun2 until everything is there, up to 20 times, copy to the disk every 1200 s; started again = goes on.
- `turn.py`: how the living Blender and passrun2 talk to each other through small files.

The contract between `act`, `frameparts`, `film` and the runner is in [kit/README.md](../kit/README.md).

## H. Looking tools

- `reel.py sheet <pass> <out.jpg> <cols> <width> [step | a-b:step]`; `reel.py video <pass> <out.mp4> [crf] [px]`; `reel.py words`, `reel.py sprites`; `BARE=1` = without words.
- `sheet.py out.jpg a.png b.png ...`; `cropsheet.py <pass> <out.jpg> <size> <frame:x:y> ...`; `strip.py <pass> <frames> <box | all> <width> <out.jpg> [columns]`; `splice.py <name> <pass>:<frames> ...`.
- Faults: `pops.py <pass> <frames> [how many]`; `joins.py <pass:frame> <pass:frame> ...`; `flicker.py <pass> a-b`; `boil.py "<x,y,w,h=name;...>" <refA> <refB> <A> <B> ...`; `stale.py`; `coplanar.py`; `whatis.py -- --frame 12 --at 300,560` thing, material and place under a point.
- `probe.py` any camera place; `mask.py` what stands before a sign; `lut.py` table for screens.

## I. Traps for the first hour

1. `rope` = curve, only for things that stay; `pipe` = net for things that change. With `--keep 1` a curve made anew sometimes shows an old frame.
2. Everything decided in `moment()` has to be decided for EVERY frame, also before an early `return`. A single test frame does not show the fault. `stale.py` does.
3. `mats._done` and `bl._cache` outlive `bl.reset()`. One `reset()` per process only, else they hand out things of the deleted file.
4. `Film.LAMPS` works by the beginning of the material NAME. A glowing thing of more than 5000 triangles that really has to light the room and is not listed is no longer sampled as a lamp; a line in the output says so.
5. Materials of the same name but called with other arguments become `name.001`; keep them in variables, do not look them up by name.
6. `from bl import *` also brings `os, sys, math, np, bpy, Matrix, Vector, Euler`; other files rely on it.
7. Files that only calculate (`act`, `shapes3d`, `frameparts`) must not import Blender files at the top, else they cannot run in plain Python.
8. `rr` makes `src` on the render machine a mirror of yours. A long pass must not read it: use `bgrun`, which freezes a copy.
9. Places in the picture are given in the units of `picture.py`, never in points of one size.
10. A changed `LOOK` makes `tex/lut.json` wrong: run `lut.py` again.
11. Blender 5: `bloom()` and `keys()` need changes. Stay on 4.5.9.
