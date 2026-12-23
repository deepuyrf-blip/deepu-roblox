"""Export a single lightweight, static GLB for phone viewers. No render or network."""
from pathlib import Path
from math import pi,radians
import sys,json
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True
import npc
from build import setup,group
from npc_blender import library,joints,pieces,HANDS
from characters import ROOT

def mobile():
    setup()
    stock=library()
    shared={}
    group('10 grey NPCs')
    for i in range(1,11):
        sign=-1 if i%2 else 1
        origin=bpy.data.objects.new('NPC-%02d · '%i+npc.STYLES[i-1],None)
        bpy.context.collection.objects.link(origin)
        origin.location=(.915*sign,0,2.72*(2-(i-1)//2)-1.18)
        origin.rotation_euler.z=radians(-sign*(6 if i%3 else 15))
        poses={'Root':Matrix.Identity(4)}
        for bone,parent,loc,tip in joints():
            mat=poses[parent]@Matrix.Translation(loc)
            if bone in ('left','right'):
                mat=mat@Matrix.Rotation(radians(8 if bone=='right' else -8),4,'Y')
            if bone.startswith('elbow'):mat=mat@Matrix.Rotation(radians(-8),4,'X')
            poses[bone]=mat
        for key,j,z in pieces(npc.choose('local',i,i)):
            mat=poses[j]@Matrix.Translation((0,0,z))
            if key.startswith('Hand.'):
                _,pose,side=key.split('.')
                mode=(i-1)%3 if side=='R' else (i//3)%3
                if pose!=HANDS[mode]:continue
                mat=mat@Matrix.Rotation(radians(49 if side=='R' else -49),4,'Z')
            me=shared.get(key)
            ob=bpy.data.objects.new(key,me or stock[key].copy())
            bpy.context.collection.objects.link(ob)
            ob.parent=origin
            ob.matrix_basis=mat
            if me:continue
            if ob.data.shape_keys:ob.shape_key_clear()
            if len(ob.data.vertices)>900 and not key.startswith(('Mouth.','Nose.','Eyes.')):
                bpy.context.view_layer.objects.active=ob
                mod=ob.modifiers.new('Phone mesh','DECIMATE')
                mod.ratio=.19 if key.startswith('Hair.') else .23 if key.startswith('Hand.') else .53
                bpy.ops.object.modifier_apply(modifier=mod.name)
            shared[key]=ob.data
    path=ROOT/'NPC-10-Mobile.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_animations=False,
        export_skins=False,export_morph=False,export_extras=False,export_cameras=False,export_lights=False)
    raw=path.read_bytes()
    assert raw[:4]==b'glTF' and int.from_bytes(raw[8:12],'little')==len(raw)
    data=json.loads(raw[20:20+int.from_bytes(raw[12:16],'little')])
    roots=[data['nodes'][n] for n in data['scenes'][0]['nodes']]
    assert len(roots)==10 and all(len(n['children'])==33 for n in roots)
    assert len(data['meshes'])==65
    for m in data['materials']:
        rgb=m['pbrMetallicRoughness'].get('baseColorFactor',[1]*4)[:3]
        assert max(rgb)-min(rgb)<.00001
    print('MOBILE',len(raw),'bytes',len(data['meshes']),'shared meshes',len(roots),'actors')
if __name__=='__main__':mobile()
