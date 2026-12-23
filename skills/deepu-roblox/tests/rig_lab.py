"""Re-open a generated two-link skinned arm after keying exact set-local grips."""
from pathlib import Path
import sys,os,tempfile,math
import bpy
from mathutils import Vector

dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root=Path(__file__).resolve().parents[1]/'template'
os.chdir(root)
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
from direct import compile_plan,write,frames
from performance import acting,cue_keys
from studies import make
from stage import obj
from skeleton import REQUIRED
from cast import Player
from objects import grip

def fixture(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.object.armature_add(enter_editmode=True)
    arm=bpy.context.object
    bones=arm.data.edit_bones
    bones.remove(bones[0])
    for role in REQUIRED:
        b=bones.new(role)
        x={'left':.617,'right':-.617,'legL':.2,'legR':-.2}.get(role,0)
        z=1.538 if role in ('left','right') else (1.63 if role=='head' else .8)
        b.head=(x,0,z)
        b.tail=(x,0,z+(.5 if role in ('body','head') else -.33))
        if role!='body':b.parent=bones['body']
        if role in ('right','left'):
            lower=bones.new('elbow'+role[0].upper())
            lower.parent=b
            lower.head=b.tail
            lower.tail=(x,0,z-.646)
            lower.use_connect=True
    bpy.ops.object.mode_set(mode='OBJECT')
    meshes=[]
    for hand,x in [('R',-.617),('L',.617)]:
        bpy.ops.mesh.primitive_cube_add(size=.13,location=(x,0,.892))
        mesh=bpy.context.object
        mesh.name='TestPalm'+hand
        mesh.parent=arm
        mesh.modifiers.new('Skin','ARMATURE').object=arm
        mesh.vertex_groups.new(name='elbow'+hand).add(list(range(8)),1.,'REPLACE')
        meshes.append(mesh)
    bpy.data.libraries.write(str(path),{arm,*meshes})

with tempfile.TemporaryDirectory() as tmp:
    source=Path(tmp)/'calibration.blend'
    fixture(source)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parent=obj(None,'Stage',(17,-4,.8))
    spec=dict(model=str(source),bones={r:r for r in (*REQUIRED,'elbowR','elbowL')},
              speaking=False,grips={'right':{'at':[0,.316,0]},'left':{}},size=.93)
    actor=Player(parent,'Test',spec)
    story,t=make('relay')
    plan=compile_plan(story,t)
    row=next(frames(story,plan))
    q=acting(row['actor'],row,plan,story,cue_keys(plan))
    q.update(yaw=21,twist=0,lean=0,roll=0,sway=0,bend=0)
    at=(.4,-.3,.12)
    expected={}
    for f in range(1,18):
        q.update(targets={},left=18+f,right=21+f)
        if f in (5,8,13):
            expected[f]={}
            for hand,sign in (('right',-1),('left',1)):
                x=sign*.617*.93
                y=-(.27+f*.012)*.93
                r=math.radians(21)
                pos=Vector((.4+x*math.cos(r)-y*math.sin(r),-.3+x*math.sin(r)+y*math.cos(r),.12+1.36*.93))
                q['targets'][hand]=dict(weight=1,target=list(pos))
                expected[f][hand]=pos
        actor.key(at,q,f)
    name=actor.rig.armature.name
    stage=parent.name
    path=Path(tmp)/'test.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    peak=0
    for f in [13,5,8]:
        bpy.context.scene.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        inv=bpy.data.objects[stage].matrix_world.inverted()
        for side,target in expected[f].items():
            part=bpy.data.objects['TestPalm'+side[0].upper()].evaluated_get(graph)
            center=sum((inv@part.matrix_world@v.co for v in part.data.vertices),Vector())/len(part.data.vertices)
            peak=max(peak,(center-target).length)
    assert peak<.0001,peak
    result=dict(blender=bpy.app.version_string,scope='Reopened generated two-link skinned fixture, both deformed palms, translated set, scaled and rotated actor.',
                contacts=6,frames=[5,8,13],peak_error_mm=round(1000*peak,5))
    write(dest,result)
    print('PASS',result)
