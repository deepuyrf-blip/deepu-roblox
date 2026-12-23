"""Blender 4.5 LTS: build the portable neutral part library and inspection layout."""
import sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True
import body,hair,face
from forms import *
from mathutils import Quaternion

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.device='GPU';sc.cycles.use_denoising=True
    sc.cycles.denoising_use_gpu=True;sc.cycles.denoiser='OPENIMAGEDENOISE'
    sc.render.fps=30;sc.render.resolution_x=1080;sc.render.resolution_y=1920
    sc.render.resolution_percentage=100
    return sc

def view(centre,distance):
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            v=a.spaces.active
            v.overlay.show_overlays=False;v.shading.type='SOLID';v.shading.light='STUDIO'
            v.shading.color_type='MATERIAL';v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
            v.shading.background_type='VIEWPORT';v.shading.background_color=(.33,)*3
            v.region_3d.view_perspective='ORTHO'
            v.region_3d.view_rotation=Quaternion((1,0,0),pi/2)
            v.region_3d.view_distance=distance;v.region_3d.view_location=centre

def group(name):
    col=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[col.name]
    return col

def make():
    setup()
    mats=body.clay()
    components={}
    def save(ob,at):
        ob.location=at
        me=ob.data
        assert me.name==ob.name
        components[me.name]=dict(vertices=len(me.vertices),polygons=len(me.polygons),
             channels=[m['npc_channel'] for m in me.materials],shapes=list(me.shape_keys.key_blocks.keys())[1:] if me.shape_keys else [])
    for index,(label,maker,z,h,spacing) in enumerate([('Hair',hair.hair,3.58,1.46,1.1),
            ('Eyes + brows',face.eyes,1.01,.48,1.05),('Noses',face.nose,.07,.42,1.05),
            ('Mouths + teeth',face.mouth,-.71,.43,1.05)]):
        group('%02d | '%(index+1)+label)
        for k in range(1,11):
            ob=maker(mats,k)
            save(ob,(-1.66+((k-1)%5-2)*spacing,0,z-((k-1)//5)*h))
            if label.startswith('Eyes'):ob.scale=(1.90,)*3
            if label=='Noses':ob.scale=(3.5,)*3
            if label.startswith('Mouths'):ob.scale=(2.35,)*3
        print('Built',label,flush=True)
    group('05 | Body sections')
    locations={'Head':(0,0,3.85),'Ear.L':(.184,0,3.85),'Ear.R':(-.184,0,3.85),
      'Neck':(0,0,3.31),'Waist':(0,0,2.04),'Shoulder':(.71,0,2.96),
      'UpperArm':(.84,0,2.53),'Elbow':(.89,0,2.14),'Forearm':(.96,0,1.79),
      'Wrist':(1.0,0,1.48),'Torso':(0,0,2.69),'Shorts':(0,0,1.70),
      'ShortLeg.R':(-.23,0,1.34),'ShortLeg.L':(.23,0,1.34),
      'Thigh':(.24,0,.85),'Knee':(.24,0,.42),'Shin':(.24,0,.03),
      'Foot.R':(-.24,0,-.35),'Foot.L':(.24,0,-.35)}
    for ob in body.core(mats):
        p=locations[ob.name]
        save(ob,(2.55+p[0]*1.27,0,p[2]))
        ob.scale=(1.25,)*3
        if ob.name in ('Shoulder','UpperArm','Elbow','Forearm','Wrist','Thigh','Knee','Shin'):
            twin=ob.copy();twin.asset_clear();bpy.context.collection.objects.link(twin)
            twin.location.x=2.55-p[0]*1.27
    group('06 | Hands • both sides')
    for i,ob in enumerate(body.hands(mats)):
        save(ob,(2.55+(i%3-1)*.8,0,-.95-(i//3)*.61))
        ob.scale=(1.54,)*3
        ob.rotation_euler.y=pi if i%3!=2 else -pi/2
    view((-.12,0,1.22),7.65)
    out=ROOT/'NPC-Parts.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    meta=dict(file='kits/npc/NPC-Parts.blend',sha256=hashlib.sha256(out.read_bytes()).hexdigest(),parts=components)
    (ROOT/'index.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('NPC parts',len(components),'vertices',sum(v['vertices'] for v in components.values()))
if __name__=='__main__':make()
