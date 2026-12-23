"""Create self-contained poseable clay characters from the same pieces used by Studio."""
from pathlib import Path
import sys,json
import bpy
from mathutils import Matrix,Vector
from math import pi,radians
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True
import npc
from build import setup,view,group
from npc_blender import SIDES,HANDS,joints,pieces,library

def armature(label,parts):
    sk=bpy.data.armatures.new(label)
    rig=bpy.data.objects.new(label,sk)
    bpy.context.collection.objects.link(rig)
    rig.show_in_front=True
    sk.display_type='STICK'
    for key,value in parts.items():rig['npc_'+key]=value
    rig['guide']='Pose Mode to move. Object Properties > Custom Properties: hand_R, hand_L = 0 open, 1 fist, 2 point. Eyes & Mouth meshes > Shape Keys.'
    for l in ('R','L'):
        rig['hand_'+l]=0
        rig.id_properties_ui('hand_'+l).update(min=0,max=2,description='0 open, 1 fist, 2 point')
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    pivot={'Root':Vector((0,0,0))}
    root=sk.edit_bones.new('Root')
    root.head=(0,0,0);root.tail=(0,0,.175);root.use_deform=False
    for name,parent,delta,tip in joints():
        e=sk.edit_bones.new(name)
        pivot[name]=pivot[parent]+Vector(delta)
        e.head=pivot[name]
        e.tail=e.head+Vector(tip)
        e.parent=sk.edit_bones[parent]
        e.inherit_scale='NONE'
        if name.startswith(('elbow','wrist','knee','ankle')):e.use_connect=True
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in sk.bones:
        b.color.palette='THEME03' if b.name.endswith('L') or b.name=='left' else 'THEME04'
    rig.select_set(False)
    return rig,pivot

def switch(ob,rig,l,mode):
    for prop in ('hide_render','hide_viewport'):
        dr=ob.driver_add(prop).driver
        dr.type='SCRIPTED'
        v=dr.variables.new();v.name='pose';v.type='SINGLE_PROP'
        v.targets[0].id=rig;v.targets[0].data_path=f'["hand_{l}"]'
        dr.expression=f'pose != {mode}'

def model(i,stock,at=(0,0,0),hands=(0,0)):
    name='NPC-%02d'%i
    col=group(name+' | '+npc.STYLES[i-1])
    parts=npc.choose('local',i,i)
    rig,pivots=armature(name,parts)
    rig.location=at
    rig['hand_R'],rig['hand_L']=hands
    for key,bone,z in pieces(parts):
        me=stock[key].copy()
        del me['npc_stock']
        ob=bpy.data.objects.new(key+' | '+name,me)
        col.objects.link(ob)
        ob.parent=rig
        mat=Matrix.Translation(pivots[bone]+Vector((0,0,z)))
        if key.startswith('Hand.'):
            _,pose,side=key.split('.')
            sign=-1 if side=='R' else 1
            mat=mat@Matrix.Rotation(-sign*radians(71),4,'Z')
            switch(ob,rig,side,HANDS.index(pose))
        me.transform(mat,shape_keys=True)
        me.update()
        vg=ob.vertex_groups.new(name=bone)
        vg.add(list(range(len(me.vertices))),1,'REPLACE')
        mod=ob.modifiers.new('Pose','ARMATURE')
        mod.object=rig
        mod.use_deform_preserve_volume=True
    for s,l,key in SIDES:
        for bone,angle in [(key,-s*7),('elbow'+l,-6)]:
            pb=rig.pose.bones[bone]
            q=pb.bone.matrix_local.to_quaternion()
            axis='X' if bone.startswith('elbow') else 'Y'
            pb.rotation_quaternion=q.inverted()@Matrix.Rotation(radians(angle),3,axis).to_quaternion()@q
    col.asset_mark()
    col.asset_data.description='Neutral NPC • '+npc.STYLES[i-1]+' • armature, speech and 3 hand poses'
    col.asset_data.author='Deepu'
    bpy.context.view_layer.update()
    return rig

def save(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    print('SAVED',path.name,flush=True)

def character(i):
    scene=setup()
    scene.name=f'NPC {i:02d} · '+npc.STYLES[i-1]
    parts=npc.choose('local',i,i)
    stock=library(k for k,_,_ in pieces(parts))
    rig=model(i,stock)
    view((0,0,1.205),2.87)
    save(ROOT/'Characters'/(rig.name+'.blend'))
    # A GLB captures the displayed hand pose. Alternate hands remain in the Blender rig.
    for ob in list(rig.children):
        if ob.name.startswith(('Hand.Fist.','Hand.Point.')):bpy.data.objects.remove(ob,do_unlink=True)
    dest=ROOT/'Mobile'/(rig.name+'.glb')
    dest.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_animations=False,
        export_morph=True,export_skins=True,export_cameras=False,export_lights=False,
        export_yup=True,export_morph_normal=False,export_extras=False)

def lineup():
    setup().name='Deepu | NPC • 01–10'
    stock=library()
    for j in range(10):
        model(j+1,stock,((j%5-2)*1.83,0,2.88 if j<5 else 0),((j//2)%3,j%3))
    view((0,0,2.65),8.25)
    save(ROOT/'NPC-Lineup.blend')

if __name__=='__main__':
    ids=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for i in ids or range(1,11):character(int(i))
    if not ids:lineup()
