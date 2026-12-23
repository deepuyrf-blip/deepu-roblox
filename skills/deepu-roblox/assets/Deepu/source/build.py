"""Run: blender -b --factory-startup -t 4 --python-exit-code 1 -P build.py -- [look ...]
Writes standalone .blend files and portable .glb copies, without rendering anything.
"""
from pathlib import Path
import json,sys,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from forms import *
import identity,wardrobe_d as cloth
from mathutils import Quaternion

def skeleton():
    data=bpy.data.armatures.new('Deepu D | performance')
    rig=bpy.data.objects.new('Deepu.D',data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    rig.show_in_front=True
    data.display_type='STICK'
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(key,a,b,parent=None,connected=False):
        e=data.edit_bones.new(key)
        e.head=xyz(a);e.tail=xyz(b)
        if parent:e.parent=data.edit_bones[parent]
        e.use_connect=connected
        e.inherit_scale='NONE'
        return e
    bone('Root',(0,0,1520),(0,0,1440)).use_deform=False
    bone('body',(0,0,815),(0,0,397),'Root')
    bone('head',(0,0,397),(0,0,144),'body',True)
    bone('Pendant',(0,175,513),(0,175,616),'body')
    for s,l,h in [(-1,'R','right'),(1,'L','left')]:
        bone(h,cloth.arm(s,0),cloth.arm(s,172),'body')
        bone('elbow'+l,cloth.arm(s,172),cloth.arm(s,331),h,True)
        bone('wrist'+l,cloth.arm(s,331),(s*419,62,879),'elbow'+l,True)
        for i,path in enumerate(cloth.finger_paths(s)):
            k='Digit%d.%s'%(i,l)
            bone(k,path[1][:3],path[2][:3],'wrist'+l)
            bone(k+'.tip',path[2][:3],path[-1][:3],k,True)
        bone('leg'+l,cloth.leg(s,815),cloth.leg(s,1060),'body')
        bone('knee'+l,cloth.leg(s,1060),cloth.leg(s,1311),'leg'+l,True)
        bone('ankle'+l,cloth.leg(s,1311),(184*s,157,1421),'knee'+l,True)
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in data.bones:
        b.color.palette='THEME04' if b.name.startswith('Digit') else 'THEME03' if b.name=='Pendant' else 'THEME01'
    rig.select_set(False)
    return rig

def manifest(rig):
    spec=dict(armature=rig.name,bones={},grips={},morphs={'mouth':'Open','blink':'Blink','brow':'Lift',
        'lookL':'Look.L','lookR':'Look.R','wide':'Wide','relax':'Relax','worry':'Worry','furrow':'Furrow'})
    for k in identity.MOUTHS:
        if k!='Open':spec['morphs'][k.lower()]=k
    for b in rig.data.bones:
        if b.name.startswith('Digit') or b.name in ('Root','Pendant'):continue
        axes=b.matrix_local.to_quaternion().inverted().to_euler()
        spec['bones'][b.name]=dict(name=b.name,axis=[round(degrees(v),7) for v in axes])
    for s,l,hand in [(-1,'R','right'),(1,'L','left')]:
        fore=rig.data.bones['elbow'+l]
        tip=fore.matrix_local.inverted()@xyz((s*414,89,851))
        spec['grips'][hand]=dict(at=list(tip),pole=[s*.35,.24,-1])
    return spec

def setup(look):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Deepu / '+cloth.LOOKS[look][0]
    scene.unit_settings.system='METRIC'
    scene.render.fps=30
    scene.render.resolution_x=1080;scene.render.resolution_y=1920;scene.render.resolution_percentage=100
    scene['ast_look']='natural'
    scene.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version<(5,0,0) else 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples=scene.cycles.samples=24
    scene.cycles.device='GPU'
    scene.cycles.use_denoising=True;scene.cycles.denoising_use_gpu=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.18
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            v=a.spaces.active
            v.overlay.show_overlays=False
            v.shading.type='SOLID';v.shading.light='STUDIO'
            v.shading.color_type='MATERIAL';v.shading.show_cavity=True
            v.shading.cavity_type='BOTH'
            v.shading.studio_light='paint.sl'
            v.shading.background_type='VIEWPORT';v.shading.background_color=(.32,.34,.39)
            v.region_3d.view_perspective='ORTHO'
            v.region_3d.view_rotation=Quaternion((1,0,0),pi/2)
            v.region_3d.view_distance=2.9;v.region_3d.view_location=(0,0,1.17)
    col=bpy.data.collections.new('Deepu / '+look)
    scene.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[col.name]
    return col

def build(look):
    col=setup(look)
    rig=skeleton()
    rig['avatar']='deepu-'+look
    rig['guide']='Pose Mode: Root, body, head, arms, wrists, digits, legs and Pendant. Alt+Z toggles X-Ray; Shift+Alt+Z overlays. Facial mesh Shape Keys for expression and phonemes.'
    m=identity.palette()
    identity.head(rig,m)
    identity.jewellery(rig,m)
    cloth.dress(rig,m,look)
    from finish_fit import fit
    fit(rig)
    bpy.context.view_layer.update()
    spec=manifest(rig)
    col.asset_mark()
    col.asset_data.description='Deepu D • '+cloth.LOOKS[look][0]+' | rigged character'
    col.asset_data.author='Deepu'
    out=ROOT/'Blender'/('deepu-'+look+'.blend')
    glb=ROOT/'Mobile'/(out.stem+'.glb')
    for d in [out,glb]:d.parent.mkdir(exist_ok=True,parents=True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    print('SAVED',out.name,len(col.objects),'objects',sum(len(o.data.vertices) for o in col.objects if o.type=='MESH'),'vertices',flush=True)
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_animations=False,
        export_morph=True,export_skins=True,export_cameras=False,export_lights=False,
        export_yup=True,export_morph_normal=False,export_extras=False)
    return spec,dict(file='kits/deepu/'+out.name,title=cloth.LOOKS[look][0],sha256=hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=='__main__':
    keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    file=ROOT/'index.json'
    idx=json.loads(file.read_text()) if file.exists() else {'avatars':{}}
    for key in (keys or cloth.LOOKS):
        idx['rig'],idx['avatars']['deepu-'+key]=build(key)
        file.write_text(json.dumps(idx,indent=2)+'\n')
