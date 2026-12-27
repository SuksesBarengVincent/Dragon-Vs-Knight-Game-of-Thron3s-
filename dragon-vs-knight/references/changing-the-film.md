# Changing the film

Contents: a new or changed shot / the dragon / another creature / another hero / the look / the fire / sound and cut / vertical

## A new or changed shot

Each shot is one block in `shot(n)` in `shots.py`: set the sky, build the ground, place the figures, light, camera, air, fog. Copy the nearest one.

- Units are metres. The knight stands at the origin, faces +y, and is about 1.8 m tall. The dragon comes from +y. The ground height at any spot is `H(x, y)`.
- `init(strength, rot)` sets how bright the sky is and which way it faces. The film stays between .36 and .5, and .16 for the fire shot, so the fire can light it.
- `camera(positions, targets, lens, fstop, focus)`: lists of (frame, point). Move slowly, then add `shake` for the operator's hand. Lenses used: 24-32 for size, 40-58 for faces.
- `sun((elevation, 0, heading), energy, colour)`: elevation 60-66 degrees from straight down is a low sun. Heading about 150 puts it behind the subject.
- `mist` cards sit between subject and background, `bits` are embers and ash. `fog_all` comes last, because it edits every material made so far.
- Change the length in three places: `L_` in the shot, `L` in `assemble.py`, and the times in `audio.py`. `build.py finish` has the list of cuts for the check.

## The dragon

`dragon(loc, offset, speed)` imports one long flying loop; `offset` picks the moment in it and `speed` its pace. Offsets that work: 60 far away, 0 flying past, 20 hovering, 112 at rest. Move the whole animal with `key(d, 'location', ...)`. `head_ik` aims the head, `jaw` opens the mouth. Wing skin is translucent, so light from behind makes it glow: use it.

## Another creature

Look for a model with a skeleton and a licence that allows changes. Objaverse mirrors many Sketchfab models without a login; check the licence on the model's own page. Leave out game rips and copies of characters from films or series: they are someone's property whatever the uploader wrote. Before building shots, import it and list the bones, the animations and the size, then render it from four sides.

Then write a loader like `dragon()`: one empty for position, a scale that gives real metres, darker and less saturated colour, a bump for skin. Find which bone is the head and which axis opens the jaw with two test stills, one closed and one open. Put its credit in `references/credits.txt` of the project.

## Another hero

`knight()` does the same for the armour. `cape()` pins a cloth to the shoulders at about 1.58 m and collides with parts whose names contain `underMesh`, `breastplate` or `waistclothOuter`. Another figure has other names and another shoulder height, so change both, or the cloth falls through. `turn_helmet` moves parts named `helmet` and `eyes`.

## The look

- Picture: AgX High Contrast, exposure -0.35, then the grade in `assemble.py` (soft glow, warm highlights, blue shadows, vignette, light grain). Try a grade on stills with `python scripts/assemble.py test in.png out.png`.
- Haze colour is `OV` in `shots.py`. It has to match the sky near the horizon. For dusk, desert or forest, change the sky, `OV`, the ground textures and the snow amount together; changing only one looks pasted.
- `terrain(snow=...)`: 0 gives bare rock.

## The fire

`bake.py` blows burning gas from the mouth toward `HIT` in `shots.py`. Arguments: detail, frames, speed. `fire()` holds the colour. The three point lights in shot 6 make the fire light the ground. The baked fire goes to `cache/dragonfire`, or to the folder in `FIRE_CACHE`. That `dragonfire` folder is emptied at every bake.

## Sound and cut

`audio.py` is a list of sounds with times in seconds of the finished film: wind, low drone, wing beats, roar, fire, armour. There is no melody. If the film will sit inside a narrated video, keep it well under the voice.

`assemble.py`: `L` is the frames in each shot and `START` lets a shot enter late. The fades and the length follow from them.

## Vertical

Not tried. `init(res=(1080, 1920))` turns the frame, but every camera needs new framing, because the dragon with its wings open is far wider than it is tall. Tell the user it is new ground, and expect to rework each shot.
