# The user's own pictures, clips and voice

Part of the explainer guide ([README.md](../README.md)). Read it when the user gives pictures, clips or a recording.

## A recording of their voice

`vf new --skill … --recording FILE` (audio, or a video whose sound is it): their voice becomes the narration, heard
into one shot per sentence (each with its `span`, seconds in the recording). Fix what was misheard in each `line`
(homophones: 乌台失案 → 乌台诗案; it is the subtitle), keep the spans, then choose layouts and pictures as usual. To
join two shots, join their lines and give the first the range of both spans. Needs the study environment.

## Pictures and clips

When the user gives pictures or clips of their own, they are the film's best material: they show
the real thing, and nobody else has them. `vf.py new … --media FILES_OR_FOLDERS` (a folder gives the
files in it, by name) or `vf.py mine PROJECT FILES` copies them into `media/mine/` (a phone photo
turned upright; a picture over 3840 px, a clip over 2560 px or one the browser cannot play made
lighter), lists them in explainer.json `"mine"` (`n`, `file`, `kind`, `w`, `h`, `name`; a clip also
`seconds`, `poster`, `sound`) and makes one sheet, `media/mine/sheet.jpg`: pictures numbered, six to
a row; each clip on a row of its own, a few moments across it labelled `N @12s`.

1. **Look at the sheet** (and at any picture you need closer) before writing. Note what each one
   shows, where its subject is, and whether it is upright or wide. The facts come from them: do not
   write what the pictures do not show or the user did not say.
2. **Write around them.** With a topic, give the user's pictures the shots they fit; with none,
   find the story the pictures tell and make that the topic, in the skill's way of telling it. Use
   every one that serves the film, in an order that tells it; leave out a blurred or repeated one and
   say so.
3. **Put them in.** `vf.py pick PROJECT s03=mine:2 s05=mine:4@12.5 s07.2=mine:1`: number 2 as shot
   s03's picture, clip 4 from 12.5 s (it plays from its start without `@`), picture 1 as the 2nd item
   of s07 (a clip in an item becomes a still of it). The user's own need no credit line. Any shot
   whose layout shows a picture can take one; `search` is not needed.
4. **Frame them.** An upright picture in a landscape film, or a wide one in a portrait film, is
   cropped hard when it fills the frame: give it a framed layout (`split`, `headline`, `number`,
   `grid`) or set `focus` on its subject. Clips play muted under the voice.
5. **Fill the rest** with searched pictures ([README.md](../README.md#3-pictures), section 3) only where the user's do not cover a line.
   `vf.py status` lists the user's pictures and clips no shot shows yet.
