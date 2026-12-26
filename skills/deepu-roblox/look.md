# AST 7.1 Natural · lighting and camera

Every project uses Natural. `look` can be omitted or set to `"natural"`. For a different mood, change the light source, time, weather and staging. Keep Deepu’s hair, cyan streak, facial proportions and gold D consistent across cuts.

Compare an establishing view, a moving insert and a reaction at the same exposure. Use a foreground edge, midground action and a background that supports the camera path. Check printed weave, skin, hair, leather, paper, ceramic and fruit at their closest framing. Studio applies fine surface relief to scene materials while preserving the source rigs, print atlases, eye glints and jewellery. Avoid plastic highlights, uniform gloss, featureless walls and shadows detached from the feet.

## Start with the place

Imagine the source of the brightest light. Pick one side of the face and keep it consistent through a conversation. `key_side:1` puts the source at negative set X; `-1` reverses it. `key_power` is a multiplier. Start near `1`. Inspect the shadow under the chin before changing the exposure of the entire film.

| Situation | Place settings | What to inspect |
|---|---|---|
| Open daylight | `"set":"park","time":"day"` | Foliage behind the hair, contact below the shoes, a clear eye glint |
| Rain on a street | `"set":"street","time":"day","weather":"rain"` | Broader shadows and irregular wet patches across paving and asphalt |
| Late afternoon | `"set":"living","time":"golden"` | Warm window light, neutral teeth and separation between cheek and collar |
| Mist at night | `"set":"street","time":"night","weather":"mist"` | Pools below lamps, some dark windows, cool edge light and softer distant buildings |

The visible sky has a horizon, clouds and a zenith gradient. A separate HDR supplies reflections and ambient light. Sky colours change at cuts. Selected outdoor surfaces fade with distance; mist increases that effect. Weather and local light settings belong to the place. For two different times in the same street use two place IDs and the same `set_seed`.

## Direct the viewer's attention

| Shot | Starting lens | Focus |
|---|---:|---|
| Group / wide | 35 / 36 mm | f/10, depth of field disabled |
| Two people | 46 mm | f/10, depth of field disabled |
| Full body | 41 mm | f/7.1 |
| Medium | 50 mm | f/5.6, nearer eye on the built-in rigs |
| Reaction / close | 60 / 64 mm | f/4.5, nearer eye |

Camera fitting can shorten the lens to protect the selected moving meshes. Check the final lens in `framing.json`. A `target:[x,y,z]` directs focus to a specific detail. For a focus pull choose `move:"rack"` with a listener; focus travels over ten frames around the hit and starts at f/2.8. Stage the subjects at different depths so the change is visible. `protect_hands:true` or several actors in `keep` raise the default f-stop to at least 8. A chosen `fstop` overrides the default. Standard shots use depth of field below f/8.

## Review the actual picture

1. Run `python3 -B studio.py check`. In `out/<revision>/natural-look.json` inspect the transform, exposure, shutter, light colours, powers, positions and camera settings. Compare `framing.json` to `performance.jsonl` at a blink, a change of grip and the next cut.
2. Start with EEVEE Next, 24 samples, AgX Medium High Contrast, exposure −0.18 and a 0.22-frame shutter. Verify contact shadows and foliage edges. Use `shutter:0` for a diagnostic comparison. Check fabric grain on a moving sleeve; check legibility of the open centre of the pendant against every costume.
3. Inspect the moving GPU preview on a phone. Look for a sharp near eye, an unobstructed hand silhouette and consistent depth from shot to shot. In [the word-shot study](assets/Word-Shots-6.4.blend), check the chalk lines under the aerial at F1–11, the landing at F62, the ball at F80–81 and F108–109 and palms at F131 and F139. Compare the full motion with the muted cut.
4. The gallery contains model photographs. Solid viewport colours and GLB viewer lighting are approximate. The numerical tests check geometry, settings and animation data. Get separate approval of newly rendered frames before a master.
