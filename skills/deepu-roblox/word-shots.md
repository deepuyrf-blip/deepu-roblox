# Har word ka apna shot · AST 7.1

**7.2.1 · [Mistakes and prevention](prevention.md)** — New voiced briefs use `camera_rhythm:"action"` with Khronos PBR Neutral. Each word retains its timing. The camera can follow a whole action and settle before contact. For older story JSON, set `camera_rhythm` explicitly; the per-word examples below describe `"word"` mode.

Run `python3 tools/check_performance.py measurements.json` from the skill directory to check measured blink, mouth and reveal samples. The public kit keeps its original Deepu D and modular NPC rigs. `template/portrait.py` provides layered eyes, gaze and mouth geometry for compatible custom face prints. It does not replace the public rigs automatically. The private cast and film assets are excluded.

**“Ruk, ruk, ruk!” = 3 spoken occurrences, 3 Blender cameras, 3 visible changes.** Start on the planted foot, cut to the raised palm and finish on the listener's stop. Keep the same action running through all three views. An extra camera name, crop, roll, focus pulse or caption change cannot carry a cut by itself.

## Direct the cut from the recording

1. Keep the actor, listener, on-screen speaker, owner and object separate. Write the change the viewer must catch on each word. For a prop, decide which surface and hand will be in focus. For an amount, show each item clearly. For “nahi”, keep the attempted result visible so the audience sees it fail.
2. Listen to each occurrence. Keep the voice at its recorded speed, including connectors, repeated words and silence. Use one ordered entry in `beats[].cues` for each token in `voice/timing.json`. Count occurrences by index. The original line remains intact.
3. Put physical actions in `beats[].shots`. Each `on` starts a continuous **take**. `hit` is its stressed local word. Keep a stride, reach, handoff, jump, catch or clap sequence on one physical clock. Use `cue.view` for each new camera, `cue.pose` for body or gaze on the word, `cue.keys` for further movement and `cue.do` only for a genuine change of action. The engine can suggest framing. Replace every generic or copied direction with something observable in this story.
4. `cut_mode:"word"` is the default and is required with a voice. `plan.takes` retains acting and physics. `plan.shots` contains one real view per word. The first camera starts on frame 1. Subsequent views begin on the verified onset. The last continues through the original tail. `stop` is exclusive. On silent frames speech closes; the visual action continues. Never stretch, drop or merge words to simplify a shot.
5. Keep the world moving: feet push, weight passes to the other leg, a listener reacts a moment later, a caught object settles. Check primary action, secondary motion and the background at 30 fps and frame by frame. Body movement must remain legible with the graphics and captions hidden.

### A repeated line, ready to plan

With a character named `Deepu` in `lane`, these three cues form one stop. They work with the timing in the repeated-cue exercise: 0.10–0.34, 0.47–0.72 and 0.87–1.20 seconds; total 1.40 seconds.

```json
{
  "line":"Ruk ruk ruk", "who":"Deepu", "place":"lane",
  "shots":[{"on":1,"hit":2,"action":"stop","face":"worried"}],
  "cues":[
    {"job":"Left hand rises as his weight settles","pose":{"left":73,"right":8,"lean":5},
     "view":{"camera":"full","move":"truck-right","az":-23}},
    {"job":"Right palm snaps up in front of his shoulder","pose":{"left":38,"right":104,"elbowR":18},
     "view":{"camera":"medium","move":"push","az":12,"protect_hands":true}},
    {"job":"Both palms open and the shoulders recoil","pose":{"left":96,"right":91,"lean":-4},
     "view":{"camera":"cowboy","move":"arc-left","az":36,"protect_hands":true}}
  ]
}
```

The hits are F4, F15 and F27. The cuts cover F1–14, F15–26 and F27–42. Recalculate them from the real recording on every production.

## Choose a view for the evidence

| Moment | Camera decision | Check at the cut |
|---|---|---|
| Outdoor route, neighbourhood, crowd | Bank in with `drone-in`, climb with `drone-rise` or cross the path with `drone-pass`. Use `camera:"drone"` on a word with at least six frames. | Ground marks move below the lens. Height and horizontal travel are measurable. Avoid spending the only clear contact or count on an aerial. |
| Run, chase, stop | Low `lead`, side `follow`, full tracking, then a close view of the brake. Move a real distance past a post or painted line. | Preserve left/right travel, planted shoes, deceleration and body weight. Keep the route physically reachable. |
| Fast “ne”, “to”, “ही”, “the” | Change the physical angle while keeping the subject and screen position stable. Use a new step around the same action, then land on the meaning-bearing word. | Inspect every 1–4 frame cut with its neighbours. Avoid oscillating sides, size jumps, white flashes and rapid wide/close alternation. |
| Dialogue, doubt, surprise | Two-shot, partner shoulder, near-eye detail, listener reaction. Leave room on the gaze side; stage partners at different depths for a rack. | Watch where each eye leads and which mouth speaks. Reserve a clean view of Deepu's cyan streak and gold D. |
| Pickup, count, release | Aim an `insert` at `focus_prop`, then widen to the contact. Use `show_props`, `protect_hands` and `keep` for proof. | Check the approaching palm at the end of the insert, actual contact, support clearance, wrist, object and the next owner. |
| Recorded pause | Continue a specific task, gaze or reaction in the current view. Add `keys` with non-zero frame offsets from the word onset. | Direct gaps of 18 frames or longer with at least one mark. Leave at most 24 frames between marks and the edges of the gap. |

For example, `{"job":"Follow the parcel into Tara's hand","view":{"camera":"insert","move":"arc-left","focus_prop":"parcel","az":-28}}` follows the mesh. Use `target:[x,y,z]` for a fixed point. For a portrait `lead_room:0.10` leaves space to the right, `-0.10` to the left. `speed` controls camera travel. `metres_per_second` controls body travel. The recorded performance is the clock for both.

For a last word at F60 with a pause extending through F99, a cue can use `{"job":"He spots the empty hook","pose":{"turn":9},"keys":[{"offset":16,"job":"Glance at the door","pose":{"turn":-20,"gaze":-0.6}},{"offset":31,"job":"Look back at the hook","pose":{"turn":8,"gaze":0.3}}]}`. Check the actual end of speech: the extra marks must cover the pause. A negative offset is possible only inside the head of the first camera. Keep all marks strictly ordered.

## Five-second Blender study

Open [Word-Shots-6.4.blend](assets/Word-Shots-6.4.blend) or run `python3 -B studies.py word-cuts /absolute/new-folder` from `template/`. In the new project run `python3 -B studio.py plan` and `python3 -B studio.py bake`. This is a silent, illustrative clock with 13 word cameras across five continuous takes. Use `quick-links` for the short Hindi connector study. Use `rain-focus` to check the eye-to-eye focus pull, wet paving and the same street in daylight and mist.

| Frames | Words and views | Inspect |
|---|---|---|
| 1–33 | Deepu → tez → dauda. · descending drone, low lead, full follow | Route, planted foot and restrained speed lines. |
| 34–71 | Phir → kooda! · orbit into crouch, rising crane | Jump apex F50, landing dust and camera response F62. |
| 72–95 | Ball → fenki. · moving insert into two-shot | Palm and ball, release F81, focus shift and start of the flight. |
| 96–121 | Riya → ne → pakdi! · high angle, moving insert, catch | Eyes lead the arc. The trail crosses both cuts and ends at the F109 catch. |
| 122–150 | Waah! → Taali → taali! · reaction, side track, arc | Two separate palm contacts F131 and F139 with a reset in between. |

## What must pass

- **Plan:** `shot-list.json` and `pace.json` must match the exact word order and all source frames. Resolve generic jobs, uncontrolled holds, weak cuts, movement and timing issues. If two onsets round to the same frame, check them by ear and follow `fast_words` in [api.md](api.md). Unresolvable timing stops the build.
- **Blender:** compare `pace-bake.json`, `framing.json` and `word-proof.json` with the take and camera markers. Inspect projected detail, contact hands, visible prop replicas, grip positions, movement within shots, rapid matches and sightlines. A blocked ray can mean a real obstruction or an intended overlap. Reframe the former and document the latter. Check the evaluated characters, textures, sky, shadows and effects in motion.
- **Cut comparison:** `cut_changes` compares each same-location exit and entry. Use `angle_deg` and `camera_m` with the fitted head centre shift (`head_shift_uv`) and relative size (`head_scale_ratio`) when both shots show the same head. An ordinary cut with less than 9° of angle change, less than 0.075 shift and a scale ratio below 1.18 needs a clearer new view. Deliberately matched rapid shots have their own drift check.
- **Moving preview:** `studio.py bundle` chooses up to 150 continuous frames. Use the authorized GPU to render that range. Import the returned ZIP with `studio.py review-motion --input /path/to/result.zip`. Inspect the decoded `preview.mp4`, `screening.json` and, for a voiced film, `watch.mp4` with the original mix. Watch at phone size with audio, then muted. Compare first frame, release, impact, reaction and exit. Take another range if the first misses a risky moment.
- **Approval:** get approval of the moving picture. Complete both code reviews and the generated `review-template.json` as described in [api.md](api.md). Master workers must use the identical packed scene, Blender version and engine. A changed cut needs another proof. Check the final decode separately. No count, measurement or automated check can decide whether the film feels convincing.
