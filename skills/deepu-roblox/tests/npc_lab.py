"""Blender integration checks, with no render calls or recording."""
from pathlib import Path
from types import SimpleNamespace
import json,sys,os,traceback
import bpy

root=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(root))
os.chdir(root)
sys.dont_write_bytecode=True
from studies import STUDIES,make,clock
from design import design
from direct import compile_plan
from film import build,configure
from stage import material,geometry
from wardrobe import printed
from npc import FEATURES

def run(case,dest):
    for fn in (material,geometry,printed):fn.cache_clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    if case=='mixed':
        brief={'cast':{'Deepu':{'avatar':'deepu-teal'},'Ira':{'npc':{'hair':8,'eyes':3,'nose':4,'mouth':6}}},
               'places':{'park':{'npcs':8,'roles':['kid','doctor','pupil','chef']}},
               'lines':[{'text':'Ira points here.','set':'park','who':'Ira','action':'point','hit':2,'camera':'two'}]}
        story,_=design(brief)
        story.update(demo=True)
        timing=clock(story['beats'],[45])
    else:
        story,timing=make(case)
        for i,(name,spec) in enumerate(story['cast'].items()):
            spec['npc']=1+i*5
    configure(scene,story,SimpleNamespace(device='cpu'))
    plan=compile_plan(story,timing)
    folder=dest/case
    folder.mkdir(parents=True,exist_ok=True)
    build(scene,story,plan,folder)
    frames=[json.loads(x) for x in (folder/'performance.jsonl').read_text().splitlines()]
    assert len(frames)==plan['frames']
    bounds=json.loads((folder/'framing.json').read_text())
    assert all(0<=x<=1 for shot in bounds for row in shot['frames'] for x in row['bounds_uv'])
    errors=[v['error_m'] for row in frames for v in row['contacts']]
    assert max(errors,default=0)<.0001
    extras=[o for o in scene.objects if o.name.startswith('EXTRA · ')]
    assert len(extras)==sum(site.get('npcs',0) for site in story['places'].values())
    cast=[o for o in scene.objects if o.name.startswith('ACTOR · ') and 'npc_seed' in o]
    assert cast
    identities={}
    for base in extras+cast:
        parts=[o for o in base.children_recursive if o.type=='MESH' and 'npc_id' in o.data]
        assert all(ob.material_slots[0].link=='OBJECT' for ob in parts)
        skin=next(o for o in parts if o.data['npc_id']=='Head')
        rgb=skin.material_slots[0].material.diffuse_color[:3]
        assert max(rgb)-min(rgb)>.01 and len(set(skin.data.materials[0].diffuse_color[:3]))==1
        assert all(any(o.data['npc_id'].startswith(k) for o in parts) for k in ('Eyes.','Mouth.','Nose.','Head','Foot.'))
        assert not any('Pendant' in o.name for o in parts)
        if base in cast:
            key=base.name.split(' · ')[-1].split('.')[0]
            identity=tuple(base['npc_'+k] for k in FEATURES)+tuple(base['color_'+k] for k in ('Skin','Iris','Hair','Shirt','Shorts','Shoe'))
            assert identities.setdefault(key,identity)==identity
            assert len([ob for ob in parts if ob.data.shape_keys and ob.data.shape_keys.animation_data])==2
    if case=='mixed':
        assert len(cast)==1
        assert scene.get('ast_hero_look')=='deepu-teal' and scene.get('ast_lead')=='Deepu'
        assert scene.render.engine.startswith('BLENDER_EEVEE') and scene.eevee.taa_render_samples==24
        assert scene.view_settings.view_transform=='AgX' and scene['ast_look']=='natural'
        assert not scene.camera.data.dof.use_dof and abs(scene.camera.data.dof.aperture_fstop-10)<1e-4
        assert all(x in scene.objects for x in ('Sky return','Floor bounce','Leaf spray','Distant ridge'))
        assert len([x for x in scene.objects if x.get('ast_light')=='key'])==1
        assert len(plan['shots'])==len(plan['words'])==3
        scene.frame_set(plan['takes'][0]['hit'])
        assert any(o.name.startswith('Hand.Point.R') and not o.hide_render for o in cast[0].children_recursive)
        assert any(o.get('avatar')=='deepu-teal' for o in scene.objects)
        filepath=folder/'baked.blend'
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(filepath),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(filepath))
        assert not bpy.data.libraries
        assert len([o for o in bpy.context.scene.objects if o.get('npc_seed') is not None])==9
    print('PASS',case,len(frames),'frames',len(extras),'extras',len(errors),'contacts',max(errors,default=0),flush=True)

out,*cases=sys.argv[sys.argv.index('--')+1:]
failed=[]
for case in cases or [*STUDIES,'mixed']:
    try:run(case,Path(out))
    except Exception:
        print('FAILED',case,flush=True)
        traceback.print_exc()
        failed.append(case)
assert not failed,failed
