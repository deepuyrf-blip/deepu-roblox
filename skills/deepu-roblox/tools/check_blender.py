"""Build all surface and wardrobe shaders and check the NPC kit. No render."""
from pathlib import Path
import sys, os
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]/"template"
sys.path.insert(0,str(root))
os.chdir(root)
import bpy
from direct import load,require
from stage import material,SURFACES
from wardrobe import printed
from npc_blender import library

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
for k in sorted(SURFACES):
    material("ddaa66",k)
for i,style in enumerate(load("outfits/catalog.json")):
    for part in ("torso","leg","arm"):
        printed(style["id"],part,"336677","ffb67a")
parts=library()
require(len(parts)==65,'NPC kit incomplete')
for i in range(1,11):
    for part in ('Eyes','Mouth','Hair','Nose'):
        data=parts[f'{part}.{i:02d}']
        require(len(data.vertices)>0,part)
        if part in ('Eyes','Mouth'):require(data.shape_keys is not None,part)
for image in bpy.data.images:
    if image.source=="FILE":
        require(image.size[0]>0 and image.size[1]>0,image.name)
print('PASS: wardrobe materials, surfaces, 65 NPC parts and expression controls.')
