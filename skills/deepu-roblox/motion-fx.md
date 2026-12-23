# Motion FX · 6.3

**Pehle demo dekho:** [Motion-6.3.blend](assets/Motion-6.3.blend) Blender 4.5 LTS mein kholo. Space dabao ya timeline scrub karo. Deepu racer jacket mein ball lekar daudta hai, koodta hai aur Riya ko ball phenkta hai. Catch ke baad Deepu do baar taali bajata hai. Is silent example mein 5 shots, 150 frames aur 7 effects hain. Saari keys aur textures file mein hain.

| Frame | Kya dekhein |
|---|---|
| 15 | Speed lines Deepu ke saath move karti hain aur rukte hi hat jaati hain. |
| 50 → 62 | Jump ka top 50 par hai. Pair zameen par aate hi dust, ring aur halka shake 62 par shuru hote hain. |
| 81 → 108 | Ball ki trail throw ke baad dikhti hai. Frame 96 par camera badalta hai. |
| 109 | Riya ke catch karte hi trail band hoti hai aur camera thoda zoom karta hai. |
| 131, 139 | Dono taaliyon par alag sparks dikhte hain. |

## Choose the amount of motion

New projects created by `design.py` use `auto`. Keep the action legible with the effects muted first. Use `--motion-fx manual` for only the accents you write yourself. `--motion-strength 0.5` gives a lighter touch. On a current project, change its `story.json` and re-plan to preserve its cast and outfit.

```json
{
  "motion_fx": "auto",
  "motion_strength": 0.7
}
```

- **Story:** `auto`, `manual` or `off`. Omitting the key in an older story means `manual`. `off` or a strength of zero silences the new effects, including any shot or word overrides. Voice, dialogue, sound, prop ownership and actor timing stay on the original clock.
- **Line in a brief:** `motion_fx` and `motion_strength` set defaults for all shots on this line. A shot can override both.
- **Shot:** use a mode, a single effect name, a settings object or a list. An explicit list replaces that shot's automatic choices. `manual` allows cues only. `off` also silences word effects. Automatic camera accents skip locked shots, rack focus, whips, handheld, dolly zooms, existing impact moves and close detail angles. A deliberate camera cue can override a locked move.
- **Word cue:** use `motion_fx` alongside `job`. It fires at that occurrence, including repeated words. Use `actor` to select a named participant. A matching effect at the same frame replaces its automatic counterpart. `off` suppresses accents starting on that word. Use shot-level `off` to remove ongoing effects such as a run.
- **Intensity:** `motion_strength` on the story and shot multiplies each effect's `strength`. Each accepts 0–1.5, and final intensity is capped at 1.5. `frames` accepts integers from 4–90 for explicit durations. The shot boundary always wins. A cue with fewer than two frames left is skipped and reported in `review`. Use a six-digit hex `color` without `#` on geometry. The two camera effects have no colour.

## Choose what moves

| Effect | Default timing and placement |
|---|---|
| `speed_lines` | Five tapered streaks follow actual motion, including turns and braking. Automatic on runs and drives, also on a framed second runner. Requires a route. |
| `trail` | Tracks the current prop or a wrist. The automatic ball trail starts on release, rebuilds at each camera cut and stops before the catch. Manual trails last 18 frames by default. Set `prop` to a scene object ID or `hand` to `left` or `right`. A custom rig needs a calibrated grip. |
| `dust` | Twelve small puffs start at ground contact. Automatic on outdoor jumps and stomps in dry conditions, excluding space. Default 14 frames. |
| `shockwave` | A segmented ring expands from the ground. Automatic on a stomp; use an explicit shot setting for jump landings. Default 12 frames. |
| `sparks` | A brief burst around the contact point. Automatic on high fives and clap contacts. Default 8 frames. |
| `punch_zoom` | Short focal-length pulse and eased return for surprise, reveal or catch. Default 13 frames. |
| `shake` | A damped camera displacement and roll on landing, stomp, kick or punch. Default 9 frames. |

A shot effect starts on its `hit`, except that jump dust, ring and shake wait for landing, and speed lines use the actual travel interval. `dust`, `shockwave` and `sparks` also accept an explicit `at:[x,y,z]` in metres relative to the set. A word cue uses the word's own onset, so keep ground effects on the shot for automatic landing timing.

**Directed shot — landing:**

```json
{"on":1,"hit":2,"action":"jump","camera":"full","move":"arc-right",
 "motion_fx":["dust",{"kind":"shockwave","color":"ffdd93"},{"kind":"shake","strength":0.55}]}
```

**Word cue — follow a moving left wrist:**

```json
{"job":"Left hand sweeps upward","motion_fx":{"kind":"trail","hand":"left","frames":12,"color":"7aefff"}}
```

The actor still needs a real gesture or pose keys. A stationary hand produces no streak. Use `effect` for the existing symbols, `sfx` for sound, and `shutter` for optical motion blur. These remain independent of `motion_fx`.

## Check the result

To rebuild the example, run these commands from `template/` with a new destination:

```sh
python3 -B studies.py motion-fx ../../motion-study
cd ../../motion-study
python3 -B studio.py plan
python3 -B studio.py check
python3 -B studio.py bake
python3 -B studio.py bundle --range 1:150
```

`motion-fx.json` gives each event's shot, actor, start `f` and exclusive `stop`. Find its ID in `frames.jsonl`, then inspect `motion-bake.json` for the camera and set-local anchor samples. Camera position, rotation and focal length are keyed directly on the active camera. Look for `FX` timeline markers in Blender and editable curve and mesh groups in the Outliner. `framing.json` records the fitted camera, including roll. Compare the original and muted shots using the same story, recording, seed and timing. Check hands, face, locket and object visibility in the approved GPU preview before rendering a master.
