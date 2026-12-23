"""Blender 4.5 LTS: export and reopen the neutral meshes at their assembly pivots."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from build import setup,view
from npc import KIT,LIBRARY,catalog,verify

def check(path,key,info):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    assert len(bpy.data.objects)==1 and not bpy.data.libraries,key
    ob=bpy.context.scene.objects[key]
    me=ob.data
    assert me['npc_id']==key and ob.asset_data and ob.matrix_world.is_identity,key
    assert len(me.vertices)==info['vertices'] and len(me.polygons)==info['polygons'],key
    assert [m['npc_channel'] for m in me.materials]==info['channels'],key
    assert all(len(set(m.diffuse_color[:3]))==1 for m in me.materials),key
    assert (list(me.shape_keys.key_blocks.keys())[1:] if me.shape_keys else [])==info['shapes'],key

def export(path,key):
    scene=setup()
    scene.name=key
    scene.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version<(5,0,0) else 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples=24
    with bpy.data.libraries.load(str(LIBRARY),link=False) as (src,dst):
        dst.meshes=[key]
    ob=bpy.data.objects.new(key,dst.meshes[0])
    scene.collection.objects.link(ob)
    ob.asset_mark()
    ob.asset_data.author='Deepu'
    ob.asset_data.description='AST 6.3 | Neutral modular NPC | '+key
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    bpy.context.view_layer.update()
    center=sum((Vector(c) for c in ob.bound_box),Vector())/8
    view(center,1.75*max(ob.dimensions))
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)

if __name__=='__main__':
    verify()
    target=KIT/'Parts'
    target.mkdir(exist_ok=True)
    for name,spec in catalog().items():
        path=target/(name+'.blend')
        if '--check-only' not in sys.argv:export(path,name)
        check(path,name,spec)
    print('Verified',len(catalog()),'standalone neutral parts, including shape keys and local pivots.')
