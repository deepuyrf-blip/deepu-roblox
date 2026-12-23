"""Build a self-contained wardrobe comparison scene. Authoring only."""
import bpy,sys
from pathlib import Path
from mathutils import Vector,Quaternion
from math import pi,radians

root=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
scene=bpy.context.scene
scene.name='Deepu D | Five looks'
scene['ast_look']='natural'
scene.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version<(5,0,0) else 'BLENDER_EEVEE'
scene.eevee.taa_render_samples=24
scene.cycles.device='GPU'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.cycles.denoising_use_gpu=True
scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.render.resolution_x=3840
scene.render.resolution_y=1344
scene.render.resolution_percentage=100
scene.render.fps=30
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.18
scene.world=bpy.data.worlds.new('Softbox')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.42
def link(name,data):
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    return ob
def aim(ob,pos,dest):
    ob.location=pos
    ob.rotation_euler=(Vector(dest)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
for i,label in enumerate(['street','varsity','teal','racer','royal']):
    with bpy.data.libraries.load(str(root/'Blender'/('deepu-'+label+'.blend')),link=False) as (src,dst):
        dst.collections=[src.collections[0]]
    col=dst.collections[0]
    scene.collection.children.link(col)
    rig=next(o for o in col.objects if o.type=='ARMATURE')
    rig.location.x=(i-2)*1.67
    rig.rotation_euler.z=radians((2-i)*5)
    rig.name='Deepu • '+label
    assert len(col.objects)==22
profile=[(-12,0),(1.7,0),(2.43,.1),(2.96,.37),(3.35,.85),(3.55,1.45),(3.60,2.2),(3.60,10)]
me=bpy.data.meshes.new('Seamless paper')
me.from_pydata([(x,y,z-.001) for y,z in profile for x in (-16,16)],[],
               [(j,j+1,j+3,j+2) for j in range(0,2*len(profile)-2,2)])
mat=bpy.data.materials.new('Dove grey')
mat.diffuse_color=(.58,.61,.67,1)
mat.roughness=.96
me.materials.append(mat)
for face in me.polygons:face.use_smooth=True
link('Studio sweep',me)
for name,pos,w,size,color in [('Key',(-3.5,-4,5.8),790,5,(1,.91,.81)),
                              ('Fill',(4,-3.5,3.2),490,4,(.81,.90,1)),
                              ('Rim',(0,2.1,4.6),960,5,(.86,.93,1)),
                              ('Catchlight',(0,-4.1,2.9),170,2.1,(1,.97,.91))]:
    data=bpy.data.lights.new(name,'AREA')
    data.energy=w;data.size=size;data.color=color;data.shape='DISK'
    aim(link(name,data),pos,(0,0,1.16))
cam=bpy.data.cameras.new('Comparison')
cam.type='ORTHO';cam.ortho_scale=8.65
scene.camera=link('Five looks',cam)
aim(scene.camera,(0,-11,2.56),(0,0,1.168))
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type!='VIEW_3D':continue
        v=a.spaces.active
        v.overlay.show_overlays=False
        v.shading.type='SOLID';v.shading.light='STUDIO'
        v.shading.studio_light='paint.sl'
        v.shading.color_type='MATERIAL';v.shading.show_cavity=True
        v.region_3d.view_location=(0,0,1.16)
        v.region_3d.view_rotation=Quaternion((1,0,0),pi/2)
        v.region_3d.view_distance=6.4
        v.region_3d.view_perspective='ORTHO'
bpy.context.view_layer.update()
assert not any(o.library for o in scene.objects)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Deepu-D-Lineup.blend'),compress=True)
