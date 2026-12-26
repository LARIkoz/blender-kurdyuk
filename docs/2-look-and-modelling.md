# 2. Look and modelling

Everything is modelled by formulas in Python and rendered with Cycles in Blender 4.5.9. Not used, and therefore not judged here: EEVEE, armatures and skinning, Geometry Nodes, simulations, volumes, downloaded models.

What is marked **(kit)** is in `kit/`. The sections on faces, hair, hands and cloth are lessons from a film with people: the kit has the materials for them and the shape functions to build them, but no ready people.

## Order of work inside one picture

1. Place the camera and make one grey still of the moment.
2. Choose the film look (view transform) and the light on that still, BEFORE any colour or material. Under the wrong transform every colour is judged wrong.
3. Characters: formula, grey preview from several sides, expressions as a sheet, then the scene.
4. Six to eight key moments at small size.
5. Close looks at full size: faces, hands, everything that touches, icons, text.
6. Only then movement and passes ([3](3-animation.md) and [5](5-final-pass.md)).

A new thing costs roughly 10 to 30 minutes of an agent's time (a guess, not a measurement).

## Measure and camera

- One measure for everything. x right, y away from the camera, z up, faces look to -y. In the film 1 unit was 100 points of a picture 390 wide at the depth of the hero, so every fault could be told in picture points. In the kit the PICTURE is always 390 units wide, whatever its size and shape (`picture.py`), and the scene has its own units.
- The camera is given by the WIDTH of the picture at its target, not by millimetres. One lens; the camera moves instead of zooming. In the film: width 3.90, about 69 mm, f/1.0.
- Close shots: stop the lens down with the width, `fstop = f * max(1, (W0 / w) * 0.75)`, else the blur grows five to six times.
- Test a risky camera way with single stills from any place (`probe.py`, kit) before animating it. "Can the sign be read behind glass", "does the camera pass the person": one render each, no question to anybody.

## Shapes (kit: `sdf.py`)

- A shape is a function "point -> distance to the surface, negative inside". Parts melt together with `suni(k, ...)` and are cut with a rounded edge by `ssub(k, ...)`. `mesh()` makes a net with exact normals outside Blender. A large bodywork shape took 9 s on 8 threads.
- Give each net two masks: `edge` (outer edges) and `cav` (grooves). Paint wears off where a hand would rub it, dirt sits in grooves. This does more against "plastic" than any texture.
- Cells that were fine enough, in units of the film: a large painted shell .0075, head .0055, clothes .0045, teeth .0046 or finer, a hand in a close view .0021. Rough trials: cells 1.6 to 1.9 times larger.
- Trap: melts softer than k = 0.20 need a larger `CULL` (the 0.24 in `mesh()` of `sdf.py`), else square patches appear on soft shapes.
- Model a thing in its own small frame and place it with a matrix. The fingers that hold a thing are modelled in the frame of that thing.
- Mix straight and curved; add corners, flat planes, seams, screws, gaps. All-round shapes read as balloons.

## Faces

A face is a skull and a face ellipsoid melted together, plus chin, jaw, cheeks, a brow bone that follows the brows, pressed temples, cut eye sockets, bridge, tip and wings of the nose, folds from nose to mouth, ears, neck. The expression is a small set of numbers: lids, brow height, worry, mouth open, smile, mouth width, look, iris size.

| Fault seen | Cause and cure |
| --- | --- |
| Eyes bulge | eyeball too big: radius .128 -> .112 of the head, and set deeper |
| Chin swallowed by the open mouth | mouth too tall and low, chin too far back: mouth smaller and higher, chin forward; chin and jaw go down with the mouth |
| Brows vanish in a shocked face | hair line too low: keep the forehead free, brows thick and always visible; they carry the expression |
| Villain frightens instead of being funny | brows in a V, lids half shut: brows UP, comic |
| "Strange mouth" | the hollow behind the lip ate the lip in the middle, roots of the teeth stood over the gum: move the hollow back. Measure the lip, do not push teeth about. The same fault sat in two more faces |
| Teeth read as loose blocks, or popcorn | ONE even upper row under the lip, shallow lines, gum above; no lower row in a laugh |
| Smile shows fangs | the row of teeth has to follow the lip |
| Slit in a shut eye | lids must overlap when shut |
| Gap at the neck when the head goes back | add a stump of neck on the trunk |
| Moustache tips look like door handles | small and close to the face |

Eyes: the iris is painted by the shader and the look is a property of the object (kit: `mats.eye2`, `mats.set_look`), so looking aside costs no modelling. A small iris = fear. Judge faces at fine quality and at full size; a trial 390 points wide is too small for teeth.

## Hair

Real strands along centre lines (kit: `bl.hair`, `bl.load_hair`, `mats.hair_mat`): each lock = path + width + frizz. A curly head: 77 locks of 170 strands. Dark scalp under them, else bald patches. A shader with a LOW index of refraction (1.32), else cool back light turns dark curls grey. Hair follows late by a spring (`act.lag`); fade the lift out, else locks stand up like a cap.

## Hands (the fault that came back most often)

- One hand function with spread, curl per joint, thumb. If it makes a LEFT hand, mirror it for the right. Left and right were swapped on everybody until somebody looked close: thumbs on the wrong side.
- Holding = the hand wraps the thing: fingers built in the thing's frame, one by one, the thing's volume cut out of the hand. They stay on the thing for the whole film; wrist and forearm are modelled anew in every frame.
- A thing that stands in the room leads, the hand follows, then the elbow is solved. A thing carried in the air follows the arm ([3](3-animation.md#poses-that-a-body-can-do)).
- Prove contact by numbers in every frame of the WHOLE film: ask the distance formula of the furniture at the points of the hand's net. A character's forearm was 16 cm inside a piece of furniture although small sheets looked fine. Keep 4 mm. The kit has no ready tool for this.
- Hands before the mouth hide the face: put them under the chin.

## Cloth and ribbons

- Folds are not simulated: soft sine ridges at elbows, cuffs, armpits, belly, knees, amplitude about .009.
- What reads as clothing: ribbed cuffs and hem, a pocket as a thin offset with a stitched groove, a thick hood, turned-up trouser legs, strings.
- A thin ribbon: a path with a direction outward, 13 points across, twist, cupping, an uneven end; every point is pushed outside the other things by their distance formulas. Light comes through and the blank side has another colour: then one reads that it runs behind. Two loops on the outside only look taped on: lead it over and behind.
- A thing seen edge-on is not understood: tilt it to the viewer.

## Machines and bodywork

- A body of a few curves (each limited to its range) melted softly, glass as parts of their own, cut openings, hollow inside, gaps cut along outlines, seals, trim, screws, rubber with a profile.
- A part that changes shape every frame is a panel of its own with a real gap; the shell stays hard.
- Metal behaves like metal: it hops, dips and rocks on springs, it does not stretch.
- Painted metal seen from inside and lit by a coloured lamp gives a bright coloured ceiling: line the inside with something dull and dark.

## Materials that were accepted (kit: `mats.py`)

| Material | Recipe |
| --- | --- |
| Old waxed paint (`car_paint`) | coat 1, coat roughness .03 to .13 by noise, base .34; dirt in grooves and low on the body |
| Skin | subsurface .55, radius (1, .36, .18), scale .05, roughness .40, pores by noise; masks for lips, cheeks, lash line, stubble |
| Cloth | large colour noise, worn edges, dark grooves, weave bump, sheen .12 to .55, roughness .82 |
| Chrome / steel / brass | metal 1, roughness .07 / .34 / .22 varied by noise |
| Glass | transparent mixed with gloss by Fresnel, no refraction; OFF on back faces (else a pane is a mirror from inside) and for shadow rays |
| Concrete | noise colours, cracks from cell edges, glossier stains (not in the kit) |
| Smoke | soft balls with facing-dependent alpha, no volumes (not in the kit) |

Glass that mirrors a lamp across the thing to be read: hide it in that shot, or exclude the lamp by light linking.
One drawing for one emblem everywhere: a second variant on another prop was not recognised as the same.

## Colour and light

- Accepted for a dark, warm and teal night: **view Filmic, look High Contrast, exposure -0.55, bloom .22** (threshold 1.4, size .5). AgX turned mustard cloth peach, Khronos Neutral gave red faces; both may be right for another scene. For another mood render the same still in four settings side by side and choose again. In the kit this is `LOOK` and `BLOOM` in `filmkit.py`.
- Previews must use the same look as the film, else colours are judged wrong. The kit's `pv` does.
- Under a strong look plain amber goes yellow. Pictures that must look exactly like their file (a screen, a display): measure the look once (`lut.py`) and feed the light through the inverse curve; error 0.5 %.
- A night set-up that worked: one warm spot from upper right (1500, #ffd09a), a cool moon from the left behind (400, #35c4cf), an amber rim from behind right (190), a weak cool fill, a dark bottom, colour patches on the wall. Powers belong to the size of that scene; the example in `film.py` has its own.
- Give a face, a hand or a key prop its OWN small lamp instead of raising everything. A hand under teal light went brown and looked like another man's: a soft lamp by light linking that falls only on the hand, switched on in the same frame as the change.
- Two cards of soft light in exactly one plane: Cycles shows only the first, and its edge stands as a straight line in the light. Offset them by .012 units or more; `coplanar.py` finds pairs that lie in one plane.
- Things that only glow are not lamps: `material.cycles.emission_sampling = 'NONE'` (kit: `lamps.py`). 2.85 million glowing triangles cost 10 to 15 s in EVERY frame.

## Words, numbers, signs

- Render signs EMPTY. Write the four corners of each sign for every frame, lay words and digits over afterwards. A changed number, a unit, another language then need no new rendering.
- What passes in front of a sign needs a mask, else the digits lie over it. Plan `mask.py` from the start.
- Try the longest languages on the signs early. On a small sign two letters beat a long word.
- Printed things that belong to the world (a label, a poster) are textures made with Pillow. Blender's own Python has no Pillow.
- Mirrored icons: an icon on a prop was the wrong way round, found only after 42 final frames. Compare every icon and print at full size with the original before the long pass.
- Make signs larger than taste asks for; one sign on a prop had to grow 16 %.
