# Motion FX · 7.1

**Pehle demo dekho:** [Word-Shots-6.4.blend](assets/Word-Shots-6.4.blend) Blender 4.5 LTS mein kholo. Deepu racer jacket mein ball lekar daudta hai, koodta hai aur Riya ko ball phenkta hai. Catch ke baad Deepu do baar taali bajata hai. Is silent example mein 13 cameras, 5 continuous actions, 150 frames aur 8 effect events hain. [Har word ka frame guide](word-shots.md). Purana [Motion-6.3.blend](assets/Motion-6.3.blend) sparks aur shockwave ka reference hai.

| Frame | Kya dekhein |
|---|---|
| 15 | Speed lines Deepu ke saath move karti hain aur rukte hi hat jaati hain. |
| 50 → 62 | Jump ka top 50 par hai. Pair zameen par aate hi dust aur halka shake 62 par shuru hote hain. |
| 81 → 108 | Release par focus shift hota hai. Ball ki trail cameras badalne par bhi chalti hai, F96 aur F103 par check karo. |
| 109 | Riya ke catch karte hi trail band hoti hai aur camera thoda zoom karta hai. |
| 131, 139 | Dono taaliyon ke liye alag camera aur halka punch zoom hai. |

## Choose the amount of motion

New projects created by `design.py` use `auto`. Keep the action legible with the effects muted first. Use `--motion-fx manual` for only the accents you write yourself. `--motion-strength 0.5` gives a lighter touch. On a current project, change its `story.json` and re-plan to preserve its cast and outfit.

```json
{
  "motion_fx": "auto",
  "motion_strength": 0.7
}
```

- **Story:** `auto`, `manual` or `off`. Word cuts default to `auto`; silent `authored` cuts default to `manual`. `off` or a strength of zero silences the new effects, including any take or word overrides. Voice, dialogue, sound, prop ownership and actor timing stay on the original clock.
- **Line in a brief:** `motion_fx` and `motion_strength` set defaults for all shots on this line. A shot can override both.
- **Take (`beats[].shots`):** use a mode, single effect, settings object or list. An explicit list replaces automatic choices. `manual` allows cues only. `off` also silences word effects. In word mode automatic lens accents skip drone views, locked moves, rack focus, whips, dolly zooms and existing impact moves.
- **Word cue:** use `motion_fx` alongside `job`. It fires at that occurrence, including repeated words. Use `actor` to select a named participant. A matching effect at the same frame replaces its automatic counterpart. `off` suppresses accents starting on that word. Use shot-level `off` to remove ongoing effects such as a run.
- **Intensity:** `motion_strength` on the story and take multiplies each effect's `strength`. Each accepts 0–1.5, and final intensity is capped at 1.5. `frames` accepts integers from 4–90 for explicit durations. Lens effects stop at the camera boundary. Physical effects run through word cuts on their take clock. Leave at least two frames for an effect. Use a six-digit hex `color` without `#` on geometry. The three camera effects have no colour.

## Choose what moves

| Effect | Default timing and placement |
|---|---|
| `speed_lines` | Five tapered streaks follow actual motion, including turns and braking. Automatic on runs and drives, also on a framed second runner. Requires a route. |
| `trail` | Tracks the current prop or a wrist. The automatic ball trail follows its centre continuously from release to the frame before catch, including camera changes. Manual trails last 18 frames by default. Set `prop` to a scene object ID or `hand` to `left` or `right`. A custom rig needs a calibrated grip. |
| `dust` | Twelve small puffs start at ground contact. Automatic on outdoor jumps and stomps in dry conditions, excluding space. Default 14 frames. |
| `shockwave` | Optional graphic ring from a deliberately stylized landing or stomp. Default 12 frames. |
| `sparks` | Optional burst keyed to the contact point. Default 8 frames. |
| `punch_zoom` | Short focal-length pulse and eased return for a catch, surprise or clap. Default 13 frames. |
| `shake` | Damped camera displacement and roll on landing, high five, stomp, kick or punch. Default 9 frames. |
| `focus_pull` | A small optical focus change settling onto the subject within three frames. Useful for a reveal, pickup, phone, throw or handoff. Keep both hands readable. Default window 8 frames. |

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
python3 -B studies.py word-cuts ../../motion-study
cd ../../motion-study
python3 -B studio.py plan
python3 -B studio.py check
python3 -B studio.py bake
python3 -B studio.py bundle --range 1:150
```

`motion-fx.json` gives each event's `take`, `shot`, `last_shot`, actor, start `f` and exclusive `stop`. Find its ID in `frames.jsonl`, then inspect `motion-bake.json` for cameras and set-local anchors. Camera position, rotation, focal length and focus distance are keyed on every frame. Look for `FX` markers in Blender and editable curve and mesh groups in the Outliner. `framing.json` records the fitted camera, including roll. Compare effects on and off with the same story, recording, seed and timing. Check hands, face, locket and object visibility in the approved GPU preview before rendering a master.
