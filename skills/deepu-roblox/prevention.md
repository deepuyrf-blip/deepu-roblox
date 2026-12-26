# Deepu 7.2.1 · Galti, wajah, sudhaar aur jaanch

Use before writing shot prompts, at preview review and after encoding. These examples come from the December 2026 school-test film. Its approved 7.3-second preview covered the aerial and the walk only. Measurements below describe those shots. Choose ranges, thresholds and references for the current story.

For each risky shot record: **word/time · intended visible change · possible mistake · frames before/during/after · finding · correction · recheck · unresolved**. Inspect the exported video at phone size and moving at normal speed. Use native crops to diagnose a defect. Keep the approved clip and matching source frames for comparison.

## 1. Aankhen aadhi band hote hi kaali ho gayin

Ten intermediate frames lost both eye interiors even though the open and closed poses passed. The outline overtook the shrinking eye layers. For compatible custom face prints in `template/portrait.py` preserve their depth order through the whole blink. Keep the iris, moving pupil, two unequal reflections and brows responsive to gaze. Aim eyes before turning the head. Check diagonal gaze, both profiles and a wink on each new face shape.

Track each eye separately through every intermediate frame. In a tight moving crop measure visible light area inside the outline. Mask skin, eyebrow and sky. Check that the interior narrows to the intended closure and returns gradually. A full closure shows a curved lid. The corrected five blinks closed and reopened progressively. Three of 800 highlight samples were dim in the distant opening; inspect small faces separately before increasing brightness everywhere.

## 2. Dialogue mein mouth ek hi cycle repeat kar raha tha

Periodic vowel poses missed consonants. Keep the recording, pauses, playback rate, BGM and levels fixed. Mark the actual speaking character and listen for lip contact in प, ब, म sounds. Shape the lips into contact, then vary jaw, corners, tongue and visible teeth for the neighbouring vowel. Preserve silent reactions and breaths. Avoid showing teeth continuously or animating the listener as the speaker.

Compare the exported gap at each marked closure with its adjacent vowel. The earlier film passed 1/14 pairs; the approved walk passed 14/14. Check waveform alignment at the start, edits and end against the original mix. The preview had zero measured lag in 30 windows. Listen at normal speed for perceived Hindi sync separately. If listening is unavailable, record that limitation.

## 3. Camera baar-baar palta, action samajh nahi aaya

29 cuts in five seconds broke screen direction. Keep a timed cue for every spoken occurrence. Use `camera_rhythm:"action"` and let a tracking shot continue through related cues. Cut at a new target, reveal or reaction. Match hand, eyeline, travel direction and prop position across the cut. The approved five-second walk used one cut. Compare the motion of the same action against its approved version; its median flow was 1.381 then 1.383 pixels/frame at 270×480. This is a comparison example, never a universal speed target.

For an exterior aerial start in motion, pass a foreground landmark, descend with restrained banking and slow before contact. Verify actual camera travel, parallax and facial readability through the approach. The example travelled 3.31 m horizontally and descended 4.87 m. Scale the move to the location. Check the fastest section for clipping and the landing for sudden braking. Use a ceiling-safe crane indoors. Check fast props with a lateral track.

## 4. Pair slide hue, pose aur colour artificial lage

Check planted shoes in world space through contact and release, including either side of cuts. Drive stride from distance and the recording. Transfer weight, let the shoulders follow, then settle the bag. Retain the approved R15 proportions, swept hair, rounded fingerless and thumbless hands and signature locket (gold D for public Deepu D). Preserve the approved costume, including the blue overshirt and bag when continuing the school walk.

Compare skin, fabric, foliage and shadow detail against a trusted frame under similar lighting. The washed-out film needed richer colour and more separation. Start from the approved Khronos PBR Neutral setup for this look. Use textured surfaces, soft contact shadows, natural roughness and depth. Check bright skies and dark hair after encoding. Avoid compensating for flat lighting by pushing saturation across the entire image.

## 5. Haath ke peeche bhi number dikh gaya

Testing only the centre missed the edge of the red 2. Mark which text must stay readable, which must disappear and exactly when it returns. Follow all printed edges in screen space. Inspect every concealed frame and both surrounding reveals. Use a colour mask only when the ink is distinguishable from the hand and background.

Moving the wrist caused about 77 mm of sleeve penetration. Restore the approved grip. Fit the print inside the paper margin first; this scene needed a 0.04 local-unit shift. Check hand and sleeve clearance in 3D as well as the rendered overlap. During F872–896 exposed ink dropped from 142–447 pixels to zero while the name remained visible. Recheck every shared copy, including classroom and windshield pages, for truncation and wrong orientation.

## 6. Patte, paper aur effects ne face ya locket dhak diya

Check the animated silhouette of every crossing prop against both eyes, speaking mouth and story clues through the entire move. Adjust the sprout lean or camera tilt before changing the actor. In the corrected opening the pendant stayed visible for 69 frames. A raised sheet can naturally hide it; verify its return after lowering. Anchor dust, trails, sound and focus changes to the actual event. Review onset, peak, fade and nearby shots.

## 7. Preview, transfer aur delivery

Read all production code twice after the last fix: script to output, then output back to source and preview. Keep separate dated findings tied to the revision. Render a representative moving preview on authorized GPUs, show it in chat and Telegram and obtain approval before the full render. Recheck changed looks. Split disjoint ranges across available GPUs, checkpoint every 50 frames and preserve the midpoint backup. Reuse native frames only when scene, settings, frame identity and hashes match.

A browser timeout can happen after Blender finished. Compare worker receipts to the downloaded archive and frame hashes. Recover the completed archive first. Recompute only missing or invalid frames. Verify the final range, disconnect each finished GPU and confirm the runtime state. Keep the notebook. Verify timestamps, unique frame sequence, intended holds and cuts, sound and full duration in each delivery encode. Check prior delivery receipts before retrying a send.

## Repeatable measurements

Run `python3 tools/check_performance.py measurements.json` on measurements taken from decoded frames. The tool checks supplied numbers only. Review the actual crops, listening and shot continuity separately. Include applicable fields only. Each blink lists consecutive left/right light counts, starting and ending open. `closed` is the zero-based index of the first fully closed sample. `closures` pairs are [closed gap, vowel gap]. `ink` lists ink counts in order. Example with synthetic values:

```json
{"blinks":[{"closed":2,"eyes":[[80,90],[31,29],[0,0],[27,35],[80,90]]}],"closures":[[0,5]],"ink":{"before":300,"hidden":[0,0,0],"after":320,"visible_min":250,"hidden_max":0}}
```

For fast head turns or changing scale, normalize measured areas to a consistent crop first. Investigate each flag in the neighbouring frames. Save the original finding and the result after the fix. Never infer user approval from a numerical pass.
