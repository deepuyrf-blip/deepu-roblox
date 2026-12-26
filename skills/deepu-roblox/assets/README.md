# Deepu D · 7.1 Natural asset guide

[Har word ka shot](Word-Shots-6.4.blend) · [Model gallery](index.html) · [Phone par saari photos](Deepu-6.4-Phone.html) · [Deepu ke 5 looks](Deepu/Deepu-5-Looks.jpg) · [NPC lineup](NPC/NPC-10.jpg) · [Faces](NPC/NPC-Faces.jpg) · [Hands](NPC/NPC-Hands.jpg)

ZIP ko poora extract karo. `index.html` se models aur original PNGs kholo. Phone par `Deepu-6.4-Phone.html` akele bhi chalega. Usmein saari 92 photos ki halki copies hain. Photo badi karne ke liye tap karo, band karne ke liye dobara tap karo. GLB dekhne ke liye compatible 3D viewer aur rig edit karne ke liye Blender 4.5 LTS use karo.

| Folder / file | Kya milega |
|---|---|
| `Deepu/Blender/` | Teal bomber, varsity, street hoodie, racer aur royal sherwani. Har look mein wahi face, cyan streak, chain aur gold D pendant. |
| `Deepu/Deepu-D-Lineup.blend` | Paanchon looks ek scene mein. |
| `Deepu/PNG/` · `Deepu/Mobile/` | 5 full-body photos, locket close-up aur 5 GLBs. |
| `NPC/Characters/` · `NPC/NPC-Lineup.blend` | 10 alag rigged neutral characters aur ek saath saare 10. |
| `NPC/Mobile/` · `NPC/NPC-10-Mobile.glb` | 10 GLBs aur phone ke liye halka lineup. |
| `NPC/PNG/` | 10 full-body photos, 10 face photos aur 1 hand-pose sheet. |
| `NPC/NPC-Parts.blend` | 65 editable parts, total 498,782 vertices. Blender Asset Browser mein part ID se search karo. |
| `NPC/Parts/` | 65 alag `.blend` files aur 65 matching PNG references. Jaise `Hair.08.blend` + `Hair.08.png`. |
| `NPC/index.json` · `NPC/references.json` | Part IDs, vertex counts, material channels, shape keys aur PNG crop ka source. |
| `Deepu/source/` · `NPC/source/` | Dono kits ka Blender Python source. Rebuild sirf backup copy mein karo. |
| [Word-Shots-6.4.blend](Word-Shots-6.4.blend) | 5 seconds, 13 cameras aur 8 effects. F1–11 par drone, F81 par release, F109 par catch aur F131/139 par do alag taaliyan. [Frame guide](../word-shots.md). |
| `Studio-6.3.blend` | Purana silent example: Deepu as Kabir, Pia, 36 extras, 4 cameras aur 144 frames. Timeline scrub karke blocking dekho. |
| [Motion-6.3.blend](Motion-6.3.blend) | Deepu aur Riya ka 150-frame silent example. Frame 15 par run, 62 par landing, 81–108 mein ball flight, 109 par catch aur 131/139 par taali. [Motion controls](../motion-fx.md). |

**NPC parts:** 10 hairstyles + 10 eyes/brows + 10 noses + 10 mouths + 19 body pieces + 6 hand variants = 65. Hands mein dono sides ke open, fist aur point hain. Grey masters par permanent colour mat lagana. Scene mein har actor ka colour, outfit aur seed alag save hota hai. Same actor ko har shot mein same ID do. Gold D locket aur cyan streak Deepu ke liye rakho.

**PNG references:** 27 original GPU photos aur unse bane 65 part references hain. Inse character aur outfit pehchaan sakte ho. Scene ka Natural look dekhne ke liye Blender mein naya GPU preview chahiye. Left hand photos right hand se mirror ki gayi hain. Blender mein dono haath alag meshes hain. GLB viewer ki lighting aur Blender ke procedural fabric mein farq ho sakta hai.

**Edit karne ke baad:** [Deepu guide](Deepu/README.md) aur [NPC guide](NPC/README.md) ke checks chalao. Deepu ke five `.blend` aur `index.json` ko `../template/kits/deepu/` mein, `NPC-Parts.blend` aur uska `index.json` `../template/kits/npc/` mein ek saath update karo. `template/` se `python3 -B library.py --check` chalao. Har project ko runtime files milti hain; poori photo gallery aur source archive sirf skill folder mein rehte hain.
