# Deepu • NPC kit

**Phone par:** `NPC-10-Mobile.glb` ko GLB support karne wale 3D viewer mein kholo. Do columns mein upar se neeche 01–10 hain. Zoom aur rotate karke dekh sakte ho. Ye lightweight copy hai. Har character ka alag GLB `Mobile/` mein hai.

**Blender 4.5 LTS:** `NPC-Lineup.blend` mein saare 10 neutral models hain. `Characters/` mein har model ki alag rigged file hai. `NPC-Parts.blend` mein 65 editable mesh assets hain. `index.json` mein har part ke material channels aur facial controls hain.

**Ek part chahiye?** `Parts/` mein har ID ki `.blend` aur usi naam ki `.png` hai. PNG mein original GPU photo se us part ki jagah ya uska close-up dikhta hai. Kuch joints kapdon ke andar hain. Left hand ka reference right hand photo ko mirror karke banaya hai. Blender file mein sirf woh part hai, asli size aur assembly pivot ke saath. Dono sides ki meshes alag hain. `PNG/` mein 21 poori original photos hain.

| ID | Hairstyle | ID | Hairstyle |
|---|---|---|---|
| 01 | Spikes | 06 | High ponytail |
| 02 | Side sweep | 07 | Bob |
| 03 | Coils | 08 | Long waves |
| 04 | Centre part | 09 | Twin buns |
| 05 | Quiff | 10 | Braid |

### Pose aur expressions

1. `Characters/NPC-01.blend` jaisi file kholo. Outliner mein armature select karo. **Shift + Alt + Z** se overlays on karke Pose Mode mein joints move karo.
2. Armature ke **Object Properties → Custom Properties** mein `hand_R` aur `hand_L` alag hain: **0** open, **1** fist, **2** point.
3. Eyes aur Mouth meshes ke **Object Data Properties → Shape Keys** mein facial controls hain. Eye 07 hansi wali band aankhen hain. Mouth 06 mein braces hain. Speech: Rest, Closed, A, E, I, O, U, F, R, Teeth, Kiss.
4. Body aur face ke parts grey hain. Video ke liye AST Blender Studio scene mein colours assign karta hai. Master file mein colour save karne ki zaroorat nahi hai. Gold D locket sirf Deepu ke hero looks mein hai.

### Video cast

Naye AST project ki brief mein `npc: 4` se model 04 milega. Mix karne ke liye:

```json
{
  "cast": {
    "Deepu": {},
    "Riya": {"role":"friend","npc":{"hair":10,"eyes":3,"nose":2,"mouth":6}},
    "Avi": {"role":"kid"}
  }
}
```

`design.py` random actors ka look save karta hai. Ek hi actor ko har set mein wahi naam do. Multiple episodes ke liye `--series` aur `--cast-from` use karo. Face reactions aur dialogue ke liye named actor rakho. Background crowd geometry share karti hai aur expressions static rehte hain.

### Source

`source/` mein Blender Python generator aur verification scripts hain. Rebuild ke liye pehle backup banao, phir Blender ke `-b --factory-startup --python-exit-code 1 -P` option se `build.py`, `characters.py`, `mobile.py`, `check.py` aur `fit.py` isi order mein chalao. `build.py` library aur manifest ko saath update karta hai. In dono ko ek hi revision mein rakho.

`source/split_parts.py` Blender se 65 alag files banata hai aur dobara khol kar check karta hai. Sirf check ke liye command ke end mein `-- --check-only` lagao. Shape badalne par PNG references bhi dobara check karo.

Individual GLB files mein skeletal rig, face morphs aur open hands hain. Saare hand variants aur procedural materials Blender files mein hain. Phone lineup static hai. `checks.json` mein geometry aur rig tests hain. Lighting aur final appearance ke liye GPU preview dekho.
