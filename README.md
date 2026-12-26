# Blender Kurdyuk

**3D stills, clips and short films with Blender, written in Python by an AI coding agent. A playbook of what worked and what did not, and a starter kit that runs.**

No clicking in Blender, no downloaded models. Shapes are formulas, movement is functions of time, and an agent such as Claude Code or Codex writes both, looks at the pictures and mends them. You decide at the stops.

```
Where will it run? → Script → Grey draft → One still in two looks → One living scene → The rest → Trial → One final pass
                       stop      stop              stop                   stop                    card-free checks
```

![The example of the kit: a cherry falls on a jelly, the number on the sign behind it grows](assets/example.gif)

_The example of the kit: 30 pictures, 540x960, rendered in 39 s. [As mp4](assets/example.mp4) · [one still, 780x1040](assets/example.jpg)_

"Kurdyuk" is the fat tail of a sheep, a store of energy for hard times. It is the shared name of this project and its sister Kurdyuk Lite, spec-driven development for coding agents.

---

## For whom

For somebody who wants a clip, a short film or a set of stills, has a coding agent and one Linux machine with an NVIDIA card, and does not want to learn the Blender interface. It also helps people who already script Blender: the runner, the checks and the numbers stand on their own.

What one can make with it: product and object stills, short animated scenes, ad clips in 9:16, 3:4, 1:1 and 16:9 from one scene, signs and numbers that change their words or language without rendering again.

## Quick start

On your computer (Linux or Mac) with `bash`, `ssh`, `rsync`. The render machine is Linux x86-64 with `python3` (numpy, scipy, Pillow), `ffmpeg`, `g++`, `rsync`, the usual small tools and the font DejaVu Sans Bold; `prepare.sh` names what is missing. If you sit at that machine, write `HOST=local`.

```bash
cd blender-kurdyuk/kit                 # after git clone of this repository
./new-project.sh my-film               # a clean copy in ~/blender-films/my-film
cd ~/blender-films/my-film
nano project.env                       # HOST=user@address of the render machine, or HOST=local
./prepare.sh                           # looks what is there, fetches Blender 4.5.9, compares its sha256
./rr 'python3 shapes3d.py'             # model the hard things, 5 s
./quick t1 0,14,20 390 48              # three moments -> shots/t1.jpg
./bgrun clip1 'bash night.sh clip1 540 256 5 0-29=src && bl45 mask.py -- --out clip1 --px 540 && python3 reel.py video clip1 clip1.mp4 16'
./bgrun -s clip1                       # how far? done = "not running" and "JOB END code 0"
./rr -g clip1.mp4                      # -> shots/clip1.mp4
```

The long line, in words: pass `clip1`, 540 points wide, up to 256 samples, 5 processes for modelling, frames 0 to 29, make again what is older than the sources (`=src`); then the masks of what stands before the signs; then the film with quality 16. "JOB END" with another code: the lines above it name the log to read.

Only a word or number on a sign changed (`words(i)` in `src/act.py`)? `./rr 'python3 reel.py video clip1 clip1.mp4 16'` lays it anew without rendering.

No graphics card? Put `CY=CPU` before the commands; it took about 19 times as long.

## With an agent

The folder is a skill: [SKILL.md](SKILL.md) says what to read before which step.

- **Claude Code:** clone it to `~/.claude/skills/blender-kurdyuk`, then ask for a film.
- **Codex and others:** say "read SKILL.md in this folder first", or name it in your `AGENTS.md`.

## What is in it

```
blender-kurdyuk/
├── SKILL.md                     # entry for an agent: the way, fourteen rules, what to read when
├── docs/
│   ├── 1-route.md               # from idea to film: stops, what was wasted, what viewers notice, order template
│   ├── 2-look-and-modelling.md  # formulas, faces, hands, hair, cloth, materials, light, signs
│   ├── 3-animation.md           # everything a function of time, soft things, camera, joins
│   ├── 4-render-machine.md      # one graphics card, memory first, one lock, samples, measured times
│   ├── 5-final-pass.md          # checks before, during, after; repairs; words; encoding; ads
│   └── 6-code.md                # function catalogue, traps
├── kit/                         # the tools and the example; project.env holds all names and paths
├── tests/                       # tests/run.sh : checks without Blender and without a card
└── assets/                      # pictures of the example
```

## What is proven, and what is not

The basis is **one film**: 32 seconds, about 950 pictures at 1080x1920, people, props, night light, about 24 hours from idea to assembled film with one graphics card. The film is not in this repository. Its last correction, the poses, meant rendering half of it again. The kit is its general code, tried on the example of one second.

| Worked | Not proven |
| --- | --- |
| Speed: 12 s of an RTX 5060 for a 1080x1920 picture with people, 3 h 29 min for the film | **People in motion.** The weak place: the film had crooked arms that its first viewer saw at once. How they were mended is in [3](docs/3-animation.md#poses-that-a-body-can-do); that way was used on one film, and the kit has no check for it |
| Look: two looks of one still side by side settled it in one reply | People from the kit alone: it has skin, cloth, eyes and hair materials, but no ready body, hand or face |
| Long passes that go on after a killed Blender, a frozen Blender or an emptied memory | Passes with this kit longer than 30 pictures or larger than 540x960, a real restart of the machine |
| Words and numbers laid on empty signs, with masks | Sound, results of ads, how it looks after a network has compressed it |
| `HOST=local`, `HOST=` over ssh, `CY=CPU`, four shapes of picture | macOS or Windows as the render machine, AMD and Intel cards, this kit in Blender 5 |

## Tests

```bash
tests/run.sh          # needs python3 with numpy; with Pillow it also checks a laid word
```

## Where the methods come from

The code was written for this project; the methods are known ones. Distance formulas, their soft melting (polynomial smooth minimum) and the ellipsoid approximation follow the published articles of Inigo Quilez; the noise is Ken Perlin's improved noise; the nets are made by the surface nets method (Sarah Gibson); the perspective of words on a sign is the usual system of eight equations.

Not connected with the Blender Foundation. Blender is its trademark.

## License

[MIT](LICENSE). Blender itself is not part of this repository; `prepare.sh` fetches it from blender.org, it has its own licence (GPL).
