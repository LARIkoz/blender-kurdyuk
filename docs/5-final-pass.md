# 5. Final pass, checks, repairs, words, encoding, ads

Tools named here are in `kit/src` unless said otherwise.

## Before the long pass

1. **Shape, size, length, safe box and places of captions are fixed** and agreed with whoever lays the captions. After the pass the film cannot be moved in its frame.
2. The whole film is accepted in trial quality; captions are accepted on a sample with the longest languages.
3. A trial in the final shape, every 10th frame, small. Going from 3:4 to 9:16 it showed a coloured ceiling, a prop lying in the room and a moon too bright. Look at tops of tall things, door frames, ends of strips, interiors, screens.
4. Pictures inside the picture (screens) are large enough: 592x1296 had to become 888x1944.
5. Card-free checks over EVERY stretch: `stale.py` (things left over from other moments, also a thing that is never hidden), `coplanar.py` (two light cards in one plane), and a touch check for hands and bodies in things, which you write for your own shapes ([2](2-look-and-modelling.md), Hands).
6. Moving and bending things as sheets of 40 frames in a row.
   **People in motion, one at a time, at normal and half speed:** shoulder, elbow, wrist, fingers, neck, feet. Does the arm come out of the shoulder? Does the wrist bend in a way a wrist can? No tool in the kit checks this. A film passed every numeric check for contact and jumps, and half of it was rendered again because of its arms; the list of joints out of bounds in [3](3-animation.md#before-every-final-pass) would have shown them in seconds.
7. Crops at full size: every face, hand, icon, print. Icons mirrored? A pass was stopped after 42 final frames because of one.
8. Signs empty, corners written; masks for signs planned.
9. One sample setting, tried on two neighbour frames with a face.
10. Seconds of one heavy frame of EVERY scene; end time told; `free -g`; room on the disk.
11. Frozen sources, own folder of pieces, copy to the disk every 20 minutes, status file, automatic assembly (`bgrun`, `night.sh`). First about 9 frames under another pass name, and the whole chain (pieces, pictures, masks, words, film) once on three tiny pictures.
12. Clean scenes first, disputed ones in a second wave: they can be mended while the rest renders.

## During

- Look at the first pictures at full size at once.
- Judge the pace by "card held / pictures" in the log, not by the clock of the first half hour: tests share the card then (20 s a picture seen, 12 real).
- Nobody stands by. A light job may run beside it without the lock.
- Check every finished stretch while the rest renders. A mended file goes into the frozen copy BEFORE its frames start.
- Lay captions on trial frames meanwhile, and start an assembly that waits for the last picture.

## After

1. All pictures there and whole (the runner checks the end of each PNG).
2. `pops.py` over everything; then `cropsheet.py` on what it reports. It finds things of one frame and jumps, not steady faults.
3. `joins.py` at every border of stretches.
4. Sheets of the whole film. Never explain an odd mark away: one was taken for a prop and was a digit laid over a hand.
5. Masks, words.
6. Encode, then look at the FILE: size, frames, colour tags, five moments taken out of it, decode to the end.
7. **A fresh pair of eyes** looks through the whole film. It found three real faults after the maker had called it clean.
8. In motion on a phone, and after upload to the network. NOT done for the example film.

## Faults found late, and the check that finds them early

| Fault | Cost | Early check |
| --- | --- | --- |
| Shape changed from 3:4 to 9:16 | whole film again | ask where it runs before final quality |
| Mirrored icon, missing sign | pass started again | full-size look at the first pictures beside the original |
| Forearm up to 16 cm inside furniture | about 90 frames | touch check of every scene |
| Hand lying on a thing instead of holding it | new hand, frames again | crop of every "holds" moment |
| Rod kept an old shape for up to 8 frames | parts of 160 frames | mesh instead of curve; 40 frames in a row |
| Props in the room before their time | frames again | `stale.py` |
| Hand brown for 4 pictures: its lamp came .25 s late | 8 frames, under 3 min | frames in a row at every change of light; print a point of skin per frame |
| Straight edge of light on a wall | 49 frames, 12 min | `coplanar.py` |
| Impossible poses: arm from under the chin, wrist twisted | half of the film again: 473 frames, two hours of the card | list of joints out of bounds ([3](3-animation.md#before-every-final-pass)), then each person alone in motion |
| Digits over a palm and over things flying past | masks for all pictures | masks from the start |

A sheet can show OLD pieces: look at the age of the pieces before mending the same thing twice.

## Rendering single pictures again

Fixed seed and same setting: a new picture differs from the old one by 1 of 255 at most, so single frames fit in without a seam. Eight pictures with words and two films took 2 min 40 s. Change the source, then `bgrun -n clip1 '... 0-119=1 120-130=src 131-950=1'`. Keep old pictures and old films beside the new ones. Safest: render the correction into a pass of its own and put its pictures in by copy and rename; then the old ones can stay as hard links, which cost nothing. Never render straight into pictures that are hard links: Blender writes into the old file and both change (tried). Before you mix them, lay today's words over the OLD pictures in memory and compare with the old worded ones (a few lines around `reel.finish`): 0 differences means the change touches only what was rendered. Tell everybody who uses the frames the exact numbers.

## Layers of the finished picture, from bottom to top

1. The rendered picture, never overwritten.
2. Digits and words on the signs (`post.py` through `reel.py`), cut by the mask of what stands in front (`mask.py`).
3. Overlay, one transparent picture per frame: a soft dark gradient where the background is bright, name and address, captions, numbers, end card. It was made as a web page photographed frame by frame with a headless browser. Not in the kit.
4. Encoding.

Keep two folders of pictures, with words and without. A sample for judging captions can be built from trial frames in 20 minutes.

## Encoding that was right

From the PNG pictures, never from another mp4:

```
ffmpeg ... -vf "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p" \
  -c:v libx264 -preset slow -crf 16 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -movflags +faststart
```

The film of 32 s at 1080x1920, with crf 15: 41 MB, 10 Mbit/s. Without the matrix and the tags every player guesses the colours. `reel.py video` sets them; colours of the kit's mp4 were within 0.3 of 255.

## Showing a film where no video plays

Some chats and documents play no video and run no script. `reel.py sprites` makes sheets of small frames that a page can move with CSS alone. Fill the last sheet with the last picture (`PAD=` in `splice.py`), else the loop stands on black. A new file name for every version. Always give the mp4 too. Pictures often reach an agent smaller than they are, so judge hands and small print on crops.

## Facts about ads (mostly second-hand, and they change: open the official pages before you rely on them)

- 9:16, 1080x1920, 30 fps, H.264. The networks lay their own buttons over the lower part and the right side. The film kept its text in x 120 to 888, y 288 to 1248 and its floor empty; look up the present safe area of your network.
- Store marks and calls to install have rules that differ per network and per platform. Use official art only.
- Do not promise a viewer a result that a usual user will not reach.
- One thing to read at a time. Check at 390 px width.
- Open the landing page before the ad sends people there.
- Endings differ, the film is one: build several files from the same pictures.

## Sound

None was made. Settle it at the start; the pictures need no new rendering for it.
