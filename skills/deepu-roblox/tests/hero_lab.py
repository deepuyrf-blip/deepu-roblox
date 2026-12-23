"""Blender: exercise all five lead costumes in mixed scenes and verify the seat contact."""
from pathlib import Path
from types import SimpleNamespace
import json,os,sys,traceback
import bpy
import numpy as np
sys.dont_write_bytecode=True
dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(root))
os.chdir(root)
from direct import compile_plan,load,write
from studies import make
from film import configure,build
from stage import material,geometry
from wardrobe import printed
from lead import LOOKS

def case(kind,outfit):
    for fn in (material,geometry,printed):fn.cache_clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    story,timing=make(kind)
    role=story['beats'][0]['who']
    story['lead']=role
    for name,spec in story['cast'].items():
        person={'at':spec['at'],'yaw':spec.get('yaw',0)}
        if name==role:person.update(avatar=outfit,identity='Deepu')
        else:person.update(npc=6,role='friend')
        story['cast'][name]=person
    for p in story['places'].values():p.update(npcs=0)
    plan=compile_plan(story,timing)
    assert plan['hero_look']==outfit and plan['hero_shots']
    configure(scene,story,SimpleNamespace(device='cpu'))
    folder=dest/(kind+'-'+outfit)
    folder.mkdir(parents=True,exist_ok=True)
    build(scene,story,plan,folder)
    count=sum(role in p.get('actors',story['cast']) for p in story['places'].values())
    assert len([x for x in scene.objects if x.get('avatar')==outfit])==count
    assert len([x for x in scene.objects if 'D pendant' in x.name])==count
    assert all(0<=x<=1 for s in load(folder/'framing.json') for r in s['frames'] for x in r['bounds_uv'])
    perf=list(map(json.loads,(folder/'performance.jsonl').read_text().splitlines()))
    assert len(perf)==plan['frames']
    errors=[v['error_m'] for r in perf for v in r['contacts']]
    assert max(errors,default=0)<.0001,errors
    result=dict(frames=len(perf),contacts=len(errors),worst_error_mm=max(errors,default=0)*1000)
    if kind=='seat':
        scene.frame_set(54)
        seat=scene.objects['Seat']
        actor=scene.objects['ACTOR · '+role]
        deps=bpy.context.evaluated_depsgraph_get()
        half=np.array(seat.dimensions)/2
        gap=1.
        for o in actor.children_recursive:
            if o.type!='MESH' or o.hide_render:continue
            ev=o.evaluated_get(deps)
            pts=np.empty((len(ev.data.vertices),3),dtype='float32')
            ev.data.vertices.foreach_get('co',pts.ravel())
            x,y,z,_=np.asarray(seat.matrix_world.inverted()@ev.matrix_world)@np.vstack((pts.T,np.ones(len(pts))))
            mask=(abs(x)<half[0]-.015)&(abs(y)<half[1]-.015)
            if np.any(mask):gap=min(gap,float(z[mask].min()-half[2]))
        result['seat_gap_mm']=round(gap*1000,3)
        assert abs(gap)<.008,result
    if kind=='applause':
        # Re-evaluate the actual keyframes after the build, including rebounds.
        actor=scene.objects['ACTOR · '+role]
        torso=scene.objects[role+' · pelvis']
        hands=[next(o for o in actor.children_recursive if o.name.startswith('Hand | palm and digits.'+k))
               for k in ('R','L')]
        def gap_at(frame):
            scene.frame_set(frame)
            deps=bpy.context.evaluated_depsgraph_get()
            edges=[]
            for ob,extreme in zip(hands,(np.max,np.min)):
                mesh=ob.evaluated_get(deps)
                coords=np.empty((len(mesh.data.vertices),3),dtype='float32')
                mesh.data.vertices.foreach_get('co',coords.ravel())
                mat=np.asarray(torso.matrix_world.inverted()@mesh.matrix_world)
                edges.append(float(extreme(coords@mat[0,:3]+mat[0,3])))
            return edges[1]-edges[0]
        hits=plan['shots'][0]['clap_frames'][role]
        assert len(hits)==len(errors)==3
        gaps=[gap_at(f) for f in hits]
        opens=[gap_at(f+4) for f in hits]
        assert max(map(abs,gaps))<.001 and min(opens)>.25,(gaps,opens)
        result.update(hits=hits,clap_mm=[round(v*1000,4) for v in gaps],reopen_mm=round(min(opens)*1000,2))
    if kind=='journey':
        assert [e['owner'] for e in plan['transitions']]==[['Dev','right'],['Tara','left']]
    return result

items=[(action,key) for action in ('seat','applause') for key in LOOKS]+[
       ('transfer',LOOKS[0]),('relay',LOOKS[2]),('journey',LOOKS[3]),('greeting',LOOKS[4])]
results={};failed={}
for k,outfit in items:
    if sys.argv[sys.argv.index('--')+2:] and k not in sys.argv:continue
    key=k+'-'+outfit
    try:
        results[key]=case(k,outfit)
        print('PASS',key,results[key],flush=True)
    except Exception:
        failed[key]=traceback.format_exc()
        print('FAILED',key,failed[key],flush=True)
write(dest/'hero-qa.json',dict(results=results,errors=failed))
assert not failed,list(failed)
