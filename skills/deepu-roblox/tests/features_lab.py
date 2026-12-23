"""Small data-only Blender checks for the rig adapter and timed effects. No rendering."""
import os,sys,tempfile
from pathlib import Path
import bpy
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root=Path(__file__).resolve().parents[1]/'template'
os.chdir(root)
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
from direct import write,compile_plan,frames
from performance import cue_keys,acting
from studies import make
from stage import obj
from skeleton import REQUIRED,OPTIONAL
from cast import Player
from graphics import FX,add
from speech import SHAPES

def fixture(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.object.armature_add(enter_editmode=True)
    rig=bpy.context.object
    rig.name='TestRig'
    bones=rig.data.edit_bones
    bones.remove(bones[0])
    for i,k in enumerate(REQUIRED+OPTIONAL):
        bone=bones.new(k)
        bone.head=(i*.07,0,1)
        bone.tail=(i*.07,0,1.42)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.mesh.primitive_cube_add(size=.45)
    mesh=bpy.context.object
    mesh.parent=rig
    mesh.modifiers.new('Skin','ARMATURE').object=rig
    mesh.vertex_groups.new(name='right').add(list(range(8)),1.,'REPLACE')
    mesh.shape_key_add(name='Basis')
    mesh.shape_key_add(name='Speak').data[0].co.z+=.11
    bpy.data.libraries.write(str(path),{rig,mesh})

with tempfile.TemporaryDirectory() as tmp:
    source=Path(tmp)/'dummy.blend'
    fixture(source)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage=obj(None,'Fixture')
    bones={k:k for k in REQUIRED+OPTIONAL}
    bones['right']=dict(name='right',axis=[0,5,10])
    actor=Player(stage,'Test',dict(model=str(source),armature='TestRig',bones=bones,morphs={'mouth':'Speak'}))
    story,timing=make('greeting')
    plan=compile_plan(story,timing)
    row=next(frames(story,plan))
    pose=acting(row['actor'],row,plan,story,cue_keys(plan))
    pose.update(targets={},right=0,mouth=0)
    actor.key([0,0,0],pose,1)
    pose.update(right=83,mouth=.67)
    actor.key([0,0,0],pose,8)
    scene=bpy.context.scene
    def sample(f):
        scene.frame_set(f)
        mesh=actor.rig.meshes[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
        return mesh.data.vertices[-1].co.copy(),actor.rig.shapes['mouth'][0].value
    a,x=sample(1)
    b,y=sample(8)
    assert (b-a).length>.15 and x==0 and abs(y-.67)<.001
    marks=[add(actor.base,stage,dict(kind=k,value=2,frames=9),5) for k in FX]
    for f,k in [(4,.0001),(7,1.16),(16,.0001)]:
        scene.frame_set(f)
        assert all(g.children and abs(g.scale.x-k)<.001 for g in marks)
    from npc_blender import library
    from npc import weights
    mouths=library({f'Mouth.{i:02d}' for i in range(1,11)})
    for mesh in mouths.values():
        for key in SHAPES:
            pose=weights(dict(face='neutral',blink=1,mouth=.7,viseme=key))
            assert set(pose['mouth'])<=set(mesh.shape_keys.key_blocks.keys())
    result=dict(blender=bpy.app.version_string,bones=len(bones),skin_vertex_motion_m=round((b-a).length,4),
                mouth_keys=[round(x,2),round(y,2)],effects=list(FX),mouth_meshes=len(mouths),
                scope='Generated fixture, bone movement, morph weights, effect scale keys and rigged mouth controls.')
    write(out,result)
    print('PASS',result)
