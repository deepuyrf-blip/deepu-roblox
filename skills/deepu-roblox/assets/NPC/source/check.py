"""Open every clay master and verify the editable rig, colors, morph targets and GLB."""
from pathlib import Path
import json,sys,math
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
import npc
from npc_blender import HANDS,SIDES,pieces

ROOT=npc.KIT
def gray(rgb):
    assert max(rgb[:3])-min(rgb[:3])<1e-5,rgb[:3]

def check_materials():
    assert not bpy.data.libraries
    for m in bpy.data.materials:
        if m.users and 'npc_channel' in m:
            gray(m.diffuse_color)
            gray(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value)
    for o in bpy.context.scene.objects:
        if o.type=='MESH':
            assert all('npc_channel' in m.material for m in o.material_slots)
            assert all(all(math.isfinite(v) for v in c) for c in o.bound_box)

def glb(name):
    path=ROOT/'Mobile'/(name+'.glb')
    raw=path.read_bytes()
    assert raw[:4]==b'glTF' and int.from_bytes(raw[8:12],'little')==len(raw)
    data=json.loads(raw[20:20+int.from_bytes(raw[12:16],'little')])
    assert len(data['skins'])==1 and len(data['skins'][0]['joints'])==15
    assert not any('uri' in buf for buf in data['buffers'])
    assert len(data['meshes'])==33
    assert len([n for n in data['nodes'] if 'skin' in n])==33
    assert len([n for n in data['nodes'] if n.get('name','').startswith('Hand.Open')])==2
    assert not any(n.get('name','').startswith(('Hand.Point','Hand.Fist')) for n in data['nodes'])
    for m in data['materials']:gray(m['pbrMetallicRoughness'].get('baseColorFactor',[1]*4))
    shapes={s for m in data['meshes'] for s in m.get('extras',{}).get('targetNames',[])}
    assert {'Blink','Wink.R','Angry','Sad','A','Closed','O','E','U','F','I','Kiss','R','Teeth','Rest'}<=shapes
    return len(shapes)

def check_character(i):
    name='NPC-%02d'%i
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Characters'/(name+'.blend')))
    rig=bpy.data.objects[name]
    assert len(rig.data.bones)==15
    check_materials()
    shape_ids={o.data['npc_id'] for o in rig.children}
    assert shape_ids=={key for key,_,_ in pieces(npc.choose('',i,i))}
    for o in rig.children:
        assert len(o.vertex_groups)==1 and o.modifiers[0].object==rig
    assert len(rig.children)==37
    for pose in range(3):
        rig['hand_L']=pose
        rig['hand_R']=2-pose
        rig.update_tag()
        bpy.context.view_layer.update()
        for l,n in [('L',pose),('R',2-pose)]:
            assert [o.data['npc_id'] for o in rig.children if o.name.startswith('Hand.') and
                    o.data['npc_id'].endswith(l) and not o.hide_render and not o.hide_viewport]==[f'Hand.{HANDS[n]}.{l}']
    dg=bpy.context.evaluated_depsgraph_get()
    soles=[min((ob.matrix_world@v.co).z for v in ob.evaluated_get(dg).data.vertices)
           for ob in rig.children if ob.name.startswith('Foot.')]
    assert len(soles)==2 and max(map(abs,soles))<.0001,soles
    # A real pose test: the wrist must rotate its mesh without moving the opposite hand.
    def points():
        return {ob.data['npc_id']:ob.evaluated_get(dg).data.vertices[0].co.copy()
                for ob in rig.children if ob.name.startswith('Hand.') and not ob.hide_render}
    start=points()
    rig.pose.bones['elbowL'].rotation_quaternion.rotate(__import__('mathutils').Quaternion((1,0,0),.6))
    bpy.context.view_layer.update()
    end=points()
    for key,v in start.items():
        distance=(v-end[key]).length
        assert distance>.11 if key.endswith('.L') else distance<.00001
    n=glb(name)
    print('PASS',name,'sole',soles,'morphs',n,flush=True)
    return dict(id=name,hair=npc.STYLES[i-1],bones=15,controls=n,hand_poses=3,
                vertices=sum(len(o.data.vertices) for o in rig.children),
                floor_error_mm=round(max(map(abs,soles))*1000,5))

if __name__=='__main__':
    npc.verify()
    bpy.ops.wm.open_mainfile(filepath=str(npc.LIBRARY))
    check_materials()
    assert len(npc.catalog())==len([o for o in bpy.context.scene.objects if o.asset_data])==65
    results=[check_character(i) for i in range(1,11)]
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'NPC-Lineup.blend'))
    check_materials()
    rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert len(rigs)==10 and all(len(r.children)==37 for r in rigs)
    assert sum(o.name.startswith('Hand.') and not o.hide_render for o in bpy.context.scene.objects)==20
    (ROOT/'checks.json').write_text(json.dumps(dict(blender=bpy.app.version_string,
        scope='Geometry and rig checks only. No image or video rendered.',
        neutral_parts=65,characters=results),indent=2)+'\n')
    print('PASS lineup, library, 10 rigs and GLB files')
