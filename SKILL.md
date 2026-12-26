---
name: blender-kurdyuk
description: How to make 3D stills, clips and short films with Blender driven by Python and an AI coding agent, plus a starter kit that runs. Read before planning, ordering, modelling, animating or rendering anything in Blender. Holds the route from idea to finished film with its stop points, modelling from formulas, faces, hands, materials, light, animation as functions of time, one render machine with one graphics card, final pass, checks, repairs, words on signs, encoding.
---

# Blender Kurdyuk

A playbook and a kit. It comes from ONE film of 32 seconds (about 950 pictures, 1080x1920, people, props, night light) that went from idea to assembled film in about 24 hours. Where something was not tried, the text says so. **Worked: speed, look, story, the pipeline. The weak place: poses and movement of people**; that film had crooked arms which its first viewer saw at once, and half of it was rendered again. The way that mended it is in [3](docs/3-animation.md#poses-that-a-body-can-do); its checks are described there and are not in the kit.

## Read what you need

| You are about to | Read |
| --- | --- |
| plan or order a film, talk to a client about one | [1 route](docs/1-route.md) |
| model a thing or a character, choose light and colours | [2 look and modelling](docs/2-look-and-modelling.md) |
| move something | [3 animation](docs/3-animation.md) |
| render anything, estimate a time | [4 render machine](docs/4-render-machine.md) |
| start a long pass, check, repair, lay words, encode | [5 final pass](docs/5-final-pass.md) |
| write code | [6 code](docs/6-code.md) |
| start a new project | [kit](kit/README.md) |

Before you model or animate for a film read this file, 2 and 3 completely; before its first long pass read 5.

## Words used here

- **net**: a mesh of points and quads. **piece**: the net of one soft thing for one frame. **hard / soft**: keeps its form / changes its form.
- **the card**: the graphics card. **card-free**: needs only the processor. **the lock**: the file that lets one render at a time use the card.
- **pass**: rendering a stretch of frames in one setting. **trial**: a small, rough one.
- **story time**: the moment `time(i)` returns for picture i; it may stand still or jump. **bone**: the straight line between two joints, for example the forearm; no armature is meant.
- **points**: pixels. **units**: in the picture 390 = its width; in the scene your own measure.
- **sign**: any surface that gets words after rendering. **safe box**: the part of the picture no network covers with its buttons.
- **the film**: the one this playbook was learned from. It is not in this repository.

## The way, short

1. Ask first: where will it run? From that shape, size, length, languages, sound.
2. Script as text. **Stop for a yes.**
3. Grey moving draft. **Stop.**
4. One moment as a still in two looks. **Stop**, the client chooses.
5. One living scene in final quality, plus a still of the whole cast. **Stop.**
6. The rest scene by scene, each shown joined to everything before it, without waiting.
7. Captions on a sample. **Stop.**
8. Trial in the final shape, checks without the card, then ONE final pass.
9. A fresh pair of eyes, then the client. Publishing and spending always need their own yes.

"The client" is whoever you work for. If that person says "do it all", the stops fall away, the checks do not.

## Fourteen rules that were paid for

1. **Shape and size of the master before the first final-quality pass.** The film was rendered twice because of this, one whole pass too many.
2. **Memory, not the SSD:** everything that can be made again lives in `/dev/shm/<project>` from the first run.
3. **One shared lock for the card**, low priority, a bound on threads.
4. **The film look before the colours:** Filmic, High Contrast, exposure -0.55 for a night scene; in that scene AgX turned warm colours pale. Previews in the same look.
5. **Everything is a function of time** in plain Python. Any frame alone, any order, checked without Blender.
6. **Soft things are modelled anew every frame** with `rest` and `velocity`; made anew = a mesh, never a curve.
7. **Everything is set in every frame**, also what is hidden. Check with `stale.py`.
8. **The cause must be seen**, meaning slow, gags fast. A stranger must understand why.
9. **Hands hold, nothing goes into anything, limbs stay possible.** Contact and joints are checked by numbers over the whole film; then poses are looked at in motion, one character at a time, before the long pass.
10. **Signs are rendered empty**, words and numbers are laid over, with masks for what passes in front.
11. **Close looks before the long pass**, not after: faces, hands, icons (mirrored?), print, at full size.
12. **A long pass needs no living agent turn:** frozen sources, a runner that goes on after a fault, copy to the disk, status file, automatic assembly.
13. **Look at the lock before blaming the machine.** A job that mostly uses the processor must not hold it.
14. **One file holds the story and every correction** in the client's own words. Notes after every pass.

## Numbers for planning

One RTX 5060 (8 GB); conditions in [4](docs/4-render-machine.md).

- Final picture 1080x1920 (up to 256 samples, threshold .04) of a scene with people: 12 s of the card, 13 s by the clock. 30 s of film = about 3 h 20 min.
- Small trial picture 360x640: 1.7 s. Eight corrected pictures with words and two new films: under 3 minutes.
- Way of a 30 s film: draft 1 to 2 h, look 1 h, first living scene 3 h, the other 26 s 4 h, final pass 3.5 h.

## Start

```
cd kit
./new-project.sh my-film           # makes a folder and prints it; go there, set HOST= in its project.env
./prepare.sh                       # once: checks the render machine, fetches Blender 4.5.9
./rr 'python3 shapes3d.py'         # model the hard things
./quick t1 0,14,20 390 48          # three moments -> shots/t1.jpg
```

Then change `src/act.py`, `shapes3d.py`, `frameparts.py`, `film.py`: [kit/README.md](kit/README.md).

## Not known

Sound; people in longer motion than single gestures; trembling at 1080; how a film looks on a phone and after a network has compressed it; results in ads; rendering on a Mac or on Windows; EEVEE, armatures, simulations, downloaded models.

## Keeping it true

A new lesson goes into ONE place: a rule into the page it belongs to, with reason and number; a general tool into the kit after it ran once. If a sentence turns out wrong, replace it, do not add a second one. The story of a film does not belong here.
