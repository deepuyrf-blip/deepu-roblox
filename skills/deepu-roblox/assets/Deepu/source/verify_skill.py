"""Use Blender -b -t 4 -P verify_skill.py -- /path/to/skill/template. No render."""
import sys,os,json
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
os.chdir(ROOT)
from direct import POSE
from stage import obj
from cast import Player
from deepu import catalog,face_weights
from speech import SHAPES

bpy.ops.wm.read_factory_settings(use_empty=True)
root=obj(None,'Test floor')
checks=[]
for offset,key in enumerate(catalog()):
    player=Player(root,'Actor'+str(offset),dict(avatar=key,at=[0,0]))
    rig=player.rig
    assert rig.armature['avatar']==key and len(rig.armature.data.bones)==32
    pos=[offset*2,0,0]
    errors=[]
    for f,viseme in enumerate(SHAPES,1):
        q={k:0. for k in POSE}
        q.update(face='grin',viseme=viseme,yaw=0,feet=[(0,0),(-.145,.105)],seated=0,
                 targets={},gaze=.43,blink=0 if f==4 else 1,spread=4,tilt=-5,turn=22,lean=4,
                 twist=6,mouth=.68,bend=.027,sway=.016,hips=.02,right=76,left=13,elbowL=32)
        if f==5:q['targets']={'right':{'target':[pos[0]-.305,-.395,1.425],'weight':1.}}
        if f==6:q['clapping']=dict(width=.196,reach=1.)
        player.key(pos,q,f)
        bpy.context.view_layer.update()
        for i,k in enumerate(('R','L')):
            ankle=rig.b['ankle'+k]
            error=(ankle.head-rig.shoe_rest[i]-Vector((0,*q['feet'][i]))).length
            errors.append(error)
            assert error<.0002,(key,f,k,ankle.head,error)
            v=(ankle.matrix.to_quaternion()@ankle.bone.matrix_local.to_quaternion().inverted())@Vector((0,0,1))
            assert (v-Vector((0,0,1))).length<.0001
        for field,weight in face_weights(q).items():
            assert all(abs(k.value-weight)<.00001 for k in rig.shapes[field]),(field,key,f)
        if f==5:
            err=(rig.socket('right',root).translation-Vector(q['targets']['right']['target'])).length
            assert err<.002
            errors.append(err)
    assert rig.armature.animation_data.action
    bpy.context.scene.frame_set(4)
    assert rig.shapes['blink'][0].value>.99
    bpy.context.scene.frame_set(1)
    assert rig.shapes['blink'][0].value<.01
    checks.append(dict(avatar=key,visemes=len(SHAPES),max_residual_m=max(errors)))
    print('PASS',checks[-1],flush=True)
assert len(checks)==5
assert len(set(o.data.as_pointer() for o in bpy.data.objects if o.type=='ARMATURE'))==5
(Path(__file__).resolve().parents[1]/'pose-checks.json').write_text(json.dumps(checks,indent=2)+'\n')
