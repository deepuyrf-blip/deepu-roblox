"""Measure the built scene and optics in Blender without rendering any pixels."""
from pathlib import Path
from types import SimpleNamespace
import os,sys,tempfile
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
dest.mkdir(exist_ok=True,parents=True)
root=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(root))
os.chdir(root)
from film import configure,build
from stage import obj,oval
from cast import Player
from direct import compile_plan,frames,write
from studies import clock,line
from performance import acting,cue_keys
from natural import palette

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
sites={
    'clear':dict(set='street',set_seed=640,time='day',key_side=-1),
    'rain':dict(set='street',set_seed=640,time='day',key_side=1,weather='rain',particles=4),
    'dusk':dict(set='living',time='golden'),
    'night':dict(set='street',set_seed=640,time='night',weather='mist')
}
cast=dict(Ira=dict(at=[-.51,-.19],wardrobe='orchid',skin='ae6e45'),
          Avi=dict(at=[.59,.78],shirt='344b75',skin='e6a766'))
beats=[dict(line('Ira dekho','Ira','talk',2,'Glance','Meet eyes',listener='Avi',
                 camera=angle,move=move,az=8),place=name)
       for name,(angle,move) in zip(sites,[('close','push'),('two','rack'),('two','locked'),('medium','pull')])]
# This optics control compares the two ends of one uninterrupted rack per set.
# Word edits and the material copies used for production are tested in word_lab.
story=dict(demo=True,cut_mode='authored',cast=cast,places=sites,beats=beats)
plan=compile_plan(story,clock(beats,[18,28,18,18]))
configure(scene,story,SimpleNamespace(device='cpu'))
cams=build(scene,story,plan,dest)
assert scene['ast_look']=='natural' and scene.view_settings.view_transform=='AgX'
assert abs(scene.render.motion_blur_shutter-.22)<1e-5 and scene.eevee.use_shadows
assert abs(scene.view_settings.exposure+.18)<1e-5 and scene.eevee.taa_render_samples==24
assert scene.eevee.use_fast_gi and scene.eevee.fast_gi_method=='AMBIENT_OCCLUSION_ONLY'
assert [c.data.dof.use_dof for c in cams.values()]==[True,True,False,True]
assert all(c.data.dof.aperture_blades==9 for c in cams.values())
nodes=scene.world.node_tree.nodes
sky=next(n for n in nodes if n.label=='Horizon to zenith')
env=next(n for n in nodes if n.label=='Outdoor reflection').image
assert min(env.size)>0 and env.has_data and env.is_float
summary={}
def eye_depth(cam,actor):
    # Recompute the nearer eye's optical distance from the keyed actor matrices.
    eye=next(ob for ob in actor.children_recursive if ob.name.startswith('Eyes.'))
    inv=cam.matrix_world.inverted()
    groups=[[],[]]
    for v in eye.data.vertices:
        groups[v.co.x>=0].append(eye.matrix_world@v.co)
    centres=[Vector([(min(p[k] for p in g)+max(p[k] for p in g))*.5 for k in range(3)]) for g in groups]
    return min(-(inv@pt).z for pt in centres)

for s in plan['shots']:
    key=s['place']
    group=scene.objects['SET · '+key]
    lights={o['ast_light']:o for o in group.children if 'ast_light' in o}
    assert {'key','fill','bounce','edge','background'}<=lights.keys()
    lamp=lights['key']
    assert lamp.data.use_shadow and lamp.location.x*sites[key].get('key_side',1)<0
    players={o.name.split(' · ')[1].split('.')[0]:o for o in group.children if o.name.startswith('ACTOR · ')}
    assert len(players)==2 and all('npc_seed' in o for o in players.values())
    for name,actor in players.items():
        items=actor.children_recursive
        head=next(o for o in items if o.name.startswith('Head'))
        skin=head.material_slots[0].material
        assert skin['ast_finish']=='skin' and skin.node_tree.nodes['Principled BSDF'].inputs['Normal'].is_linked
        assert len(set(head.data.materials[0].diffuse_color[:3]))==1
        shirt=next(o for o in items if o.name.startswith('Torso'))
        cloth=next(slot.material for slot in shirt.material_slots if slot.material.get('ast_finish')=='cloth')
        maps=[n.image for n in cloth.node_tree.nodes if n.type=='TEX_IMAGE']
        if name=='Ira':
            assert len(maps)==2 and shirt.data.uv_layers.active.name=='NPC clothing'
        else:assert not maps
    wet=False
    if sites[key]['set']=='street':
        paving=next(o for o in group.children if o.name.startswith('Paver')).material_slots[0].material
        wet=bool(paving.get('ast_wet'))
        assert wet==(key=='rain') and paving['ast_haze']>0
        if wet:assert paving.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].is_linked
        if key=='night':
            assert paving['ast_haze']>.6 and 'practical' in lights
            assert not any(ob.name.startswith('Air · mist') for ob in group.children)
    errors=[]
    for f in (s['f'],s['stop']-1):
        scene.frame_set(f)
        cam=scene.camera
        assert cam==cams[s['id']]
        assert max(abs(x-y) for x,y in zip(sky.inputs[1].default_value,palette(sites[key])[1]))<.00001
        if cam.data.dof.use_dof:
            focus='Avi' if key=='rain' and f==s['stop']-1 else 'Ira'
            errors.append(1000*abs(cam.data.dof.focus_distance-eye_depth(cam,players[focus])))
    assert max(errors,default=0)<.2,(key,errors)
    summary[key]=dict(key_size_m=round(lamp.data.size,3),power_w=round(lamp.data.energy,3),
                      focus_error_mm=[round(e,5) for e in errors],wet=wet,light=lamp.data.shape)
assert summary['rain']['key_size_m']>summary['clear']['key_size_m']
assert summary['rain']['power_w']<summary['clear']['power_w']
assert summary['dusk']['light']=='RECTANGLE'

# The separate-part importer must remain usable alongside the two built-in rigs.
with tempfile.TemporaryDirectory() as tmp:
    file=Path(tmp)/'parts.blend'
    pieces={k:oval(None,'Probe '+k,(0,0,1),(.1,.1,.1),'cba37b') for k in
            ('body','head','right','left','legL','legR','mouth')}
    bpy.data.libraries.write(str(file),set(pieces.values()))
    for ob in pieces.values():bpy.data.objects.remove(ob,do_unlink=True)
    player=Player(obj(None,'Test stage'),'Guest',dict(model=str(file),parts={k:'Probe '+k for k in pieces}))
    q=acting('Ira',next(frames(story,plan)),plan,story,cue_keys(plan))
    player.key((0,0,0),dict(q,face='surprise',mouth=.8),1)
    assert abs(player.mouth.scale.z-.8*1.39)<.0001
write(dest/'optics.json',dict(sites=summary,frames=plan['frames'],printed_clothing=True,
                              neutral_master=True,rigid_import=True,blender=bpy.app.version_string))
print('PASS',summary)
