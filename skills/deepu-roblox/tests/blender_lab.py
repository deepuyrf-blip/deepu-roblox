"""Run from Blender: -b --factory-startup --python-exit-code 1 -P tests/blender_lab.py -- studies /tmp/qa"""
from pathlib import Path
import json,os,sys,traceback,math
from types import SimpleNamespace
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
mode,dest=sys.argv[sys.argv.index('--')+1:]
dest=Path(dest).resolve()
dest.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]/'template'
os.chdir(root);sys.path.insert(0,str(root))
from direct import compile_plan,load,write,frames,require,SETS
from studies import STUDIES,make
from film import build,configure
from stage import build_set,material,geometry
from wardrobe import printed
from cast import Player
from performance import acting,cue_keys

def empty(story=None):
    for fn in (material,geometry,printed):fn.cache_clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    configure(scene,story or {},SimpleNamespace(device='cpu'))
    return scene

def check_study(name):
    s,t=make(name)
    p=compile_plan(s,t)
    folder=dest/name;folder.mkdir(exist_ok=True)
    scene=empty(s)
    build(scene,s,p,folder)
    write(folder/'plan.json',p)
    perf=[json.loads(x) for x in (folder/'performance.jsonl').read_text().splitlines()]
    errors=[v['error_m'] for r in perf for v in r['contacts']]
    result=dict(frames=len(perf),objects=len(scene.objects),shots=len(p['shots']),
                contacts=len(errors),max_error_mm=round(1000*max(errors,default=0),5),
                review=p['review'],needs_direction=p['needs_direction'])
    assert not result['needs_direction'],result
    assert all(0<=v<=1 for g in load(folder/'framing.json') for row in g['frames'] for v in row['bounds_uv'])
    assert len(perf)==p['frames']
    if name=='transfer':
        f,g=[e['frame'] for e in p['events']]
        assert len(errors)==3 and max(errors)<.0001
        owners=[r['objects']['parcel']['owner'] for r in perf]
        assert all(o is None for o in owners[:f-1])
        assert all(o==['Dev','right'] for o in owners[f-1:g-1])
        assert all(o==['Tara','left'] for o in owners[g-1:])
        result['ownership']=[owners[j] for j in (0,f-1,g-1)]
        motion=[math.dist(a['objects']['parcel']['at'],b['objects']['parcel']['at']) for a,b in zip(perf,perf[1:])]
        result['peak_motion_m']=round(max(motion),5)
        result['cut_motion_m']=round(max(motion[x['f']-2] for x in p['shots'][1:]),5)
        assert result['cut_motion_m']<.09 and result['peak_motion_m']<.12,result
        item=bpy.data.objects['Wrapping']
        top=bpy.data.objects['Display rim']
        gaps=[]
        for i in range(f,g+1):
            scene.frame_set(i)
            plane=max((top.matrix_world@v.co).z for v in top.data.vertices)
            bottom=min((item.matrix_world@v.co).z for v in item.data.vertices)
            gaps.append(bottom-plane)
        result['support_penetration_frames']=sum(z<-.001 for z in gaps)
        result['clearance_after_9_frames_mm']=round(gaps[9]*1000,2)
        assert abs(gaps[0])<.001 and min(gaps)>-.001 and gaps[9]>.09,gaps
        result['contact_window']=[f,g]
    if name=='paths':
        assert len(p['shots'][0]['path'])>2
        assert perf[25]['actors']['Tara']['action']=='run' and perf[25]['actors']['Dev']['action']=='walk'
        first=load(folder/'framing.json')[0]['frames']
        assert len({tuple(r['at']) for r in first})==len({r['lens'] for r in first})==1
        result['route']=p['shots'][0]['path']
    if name=='seat':
        scene.frame_set(54)
        seat=next(o for o in scene.objects if o.name=='Seat')
        # Contact is between the outer fabric and the seat. Limit the test to
        # the support surface, excluding the rounded edges and free hems.
        items=[o for o in scene.objects['ACTOR · Tara'].children_recursive
               if o.type=='MESH' and not o.hide_render]
        half=seat.dimensions/2
        inv=seat.matrix_world.inverted()
        contact=[]
        for ob in items:
            mat=inv@ob.matrix_world
            points=(mat@v.co for v in ob.data.vertices)
            contact.extend((z-half.z,ob.name) for x,y,z in points
                           if abs(x)<half.x-.015 and abs(y)<half.y-.015)
        gap,result['seat_surface']=min(contact)
        assert result['seat_surface'].startswith('ShortLeg'),result
        result['seat_gap_mm']=round(gap*1000,2)
        assert abs(gap)<.008,gap
        assert perf[55]['actors']['Tara']['seated']==1 and perf[-1]['actors']['Tara']['seated']==0
    if name=='traffic':
        assert len([o for o in scene.objects if o.name.startswith('Tyre')])>=4
        axles=[o for o in scene.objects if o.name.startswith('Axle')]
        scene.frame_set(40)
        result['tyre_centres_z']=[round(o.matrix_world.translation.z,4) for o in axles]
        assert len(axles)==4 and all(abs(o.matrix_world.translation.z-.382)<.002 for o in axles)
    if name=='door':
        scene.frame_set(44)
        assert abs(bpy.data.objects['PROP · door'].rotation_euler.z)>1
    if name=='greeting':assert len(errors)==2
    if name=='cups':
        assert len(errors)==2 and max(errors)<.001
        assert {tuple(x['owner']) for x in perf[-1]['objects'].values()}=={('Ira','left'),('Ira','right')}
        result['quantity']=len(p['words'][2]['evidence']['matching_props'])
        assert result['quantity']==2
    if name=='mystery':
        scene.frame_set(p['frames'])
        assert abs(bpy.data.objects['Lid joint'].rotation_euler.x)>1.7
        assert any(o.name.startswith('Cue · question') for o in scene.objects)
    if name=='snack':
        scene.frame_set(p['shots'][1]['hit'])
        item=bpy.data.objects['Apple'].matrix_world.translation
        lip=bpy.data.objects['Ish · head'].matrix_world@Vector((0,-.3,-.11))
        result['apple_center_to_lips_m']=round((item-lip).length,4)
        assert .09<result['apple_center_to_lips_m']<.235,result
    if name=='relay':
        a,b=p['events']
        assert a['caught'] and a['end']==b['target'] and len(errors)==2
        assert perf[-1]['objects']['ball']['owner']==['Zoya','right']
        result['airborne_frames']=b['frame']-a['frame']
        result['flight_end_change_m']=round(math.dist(*[r['objects']['ball']['at'] for r in perf[b['frame']-2:b['frame']]]),3)
        assert result['flight_end_change_m']<.32
        catch=[r['actors']['Zoya'] for r in perf[a['frame']-1:b['frame']]]
        result['watched_sample_count']=sum(q.get('tracking')=='ball' and q['blink']==1 for q in catch)
        assert result['watched_sample_count']==len(catch)
        assert min(q['pitch'] for q in catch)<-3 and catch[-1]['pitch']>5
        assert perf[a['frame']-3]['actors']['Avi']['left']>perf[a['frame']-3]['actors']['Avi']['right']
    if name=='applause':
        result['palms_meet']=[r['frame'] for r in perf if r['contacts']]
        assert result['palms_meet']==[19,35,50]==[e['frame'] for e in p['sfx']]
        hands=[o for o in scene.objects['ACTOR · Dev'].children_recursive if o.name.startswith('Hand.Open.') and o.type=='MESH']
        assert len(hands)==2
        def palm_gap(f):
            scene.frame_set(f)
            assert all(not o.hide_render for o in hands)
            inv=bpy.data.objects['Dev · pelvis'].matrix_world.inverted()
            edges=[]
            for hand in hands:
                mat=inv@hand.matrix_world
                edges.append([(mat@v.co).x for v in hand.data.vertices])
            left,right=sorted(edges,key=min)
            return min(right)-max(left)
        gaps=[palm_gap(f) for f in result['palms_meet']]
        result['reopen_mm']=round(min(palm_gap(f+4) for f in result['palms_meet'])*1000,3)
        result['max_palm_gap_mm']=round(max(map(abs,gaps))*1000,5)
        assert result['max_palm_gap_mm']<.1 and result['reopen_mm']>250,result
    if name=='journey':
        changes=p['transitions']
        assert [e['owner'] for e in changes]==[['Dev','right'],['Tara','left']]
        assert [(r['previous'],r['place']) for r in changes]==[('set','hall'),('hall','set')]
        replicas=[o for o in scene.objects if o.name.startswith('PROP · parcel')]
        assert len(replicas)==2
        for f in range(1,p['frames']+1):
            scene.frame_set(f)
            active=[o for o in replicas if any(not x.hide_render for x in o.children_recursive if x.type=='MESH')]
            assert len(active)==1,(f,active)
            assert active[0].name==('PROP · parcel.001' if 86<=f<136 else 'PROP · parcel')
            assert all(x.hide_render==x.hide_viewport for o in replicas for x in o.children_recursive if x.type=='MESH')
        assert not perf[60]['objects'] and not perf[-1]['objects']
        assert perf[118]['objects']['parcel']['owner']==['Tara','left']
        assert perf[182]['objects']['parcel']['owner'] is None
        result.update(transitions=changes,frames_with_one_replica=p['frames'],placed_at=183)
    if os.environ.get('AST_SAVE_STUDIES'):
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/'scene.blend'),compress=True)
    return result

def check_world(name):
    scene=empty(dict(look='natural'))
    p=dict(set=name,npcs=0,palette='mint',weather='snow',particles=3,look='natural')
    if name=='custom':p['assets']=[dict(file='kits/kaykit-furniture/table_low.gltf',at=[0,4,0])]
    build_set(name,p,0,701,12)
    bpy.context.view_layer.update()
    broken=[im.name for im in bpy.data.images if im.source=='FILE' and not im.size[0]]
    assert not broken,broken
    assert len(scene.objects)>5
    return len(scene.objects)

def check_feet(name):
    scene=empty()
    amount=72 if name=='walk' else 30
    s=dict(demo=True,cast={'A':dict(at=[0,0],wardrobe='tide')},places={'set':dict(set='plaza')},
           beats=[dict(line='Aage jao',who='A',place='set',shots=[dict(on=1,hit=2,action=name,to=[0,-3],pace='linear')])])
    from studies import clock
    p=compile_plan(s,clock(s['beats'],[amount]))
    base=build_set('set',s['places']['set'],0,728)
    person=Player(base,'A',s['cast']['A'])
    track=cue_keys(p)
    rows=[]
    for r in frames(s,p):
        q=acting('A',r,p,s,track)
        person.key(r['points']['A'],q,r['frame'])
        rows.append(q)
    worst=tilt=slide=0.;last={};deep=0
    for f,q in enumerate(rows,1):
        scene.frame_set(f)
        low=1.
        for i,ankle in enumerate(person.ankles):
            foot=next(x for x in ankle.children if x.type=='MESH')
            bottom=min((foot.matrix_world@v.co).z for v in foot.data.vertices)
            low=min(bottom,low)
            target=q['feet'][i][1]
            worst=max(worst,abs(bottom-target))
            tilt=max(tilt,abs((foot.matrix_world.to_quaternion()@Vector((0,0,1))).angle(Vector((0,0,1)))))
            if target>.0001:last.pop(i,None)
            else:
                pt=foot.matrix_world.translation
                if i in last:slide=max(slide,(last[i]-pt).length)
                last[i]=pt.copy()
        deep+=int(low<-.01)
    assert worst<.00001 and tilt<.001 and slide<.0001 and not deep,(worst,tilt,slide)
    return dict(frames=amount,penetration_over_1cm=deep,peak_sole_error_mm=round(worst*1000,6),
                max_tilt_deg=round(math.degrees(tilt),4),planted_displacement_mm=round(slide*1000,6))

def check_crowd():
    s=load('story.json')
    scene=empty(s)
    s['places']['square']['npcs']=120
    plan=compile_plan(s,load('voice/timing.json'))
    build(scene,s,plan,dest)
    extras=[o for o in scene.objects if o.name.startswith('EXTRA · ')]
    people=[next(x for x in o.children_recursive if x.name.startswith('Head')) for o in extras]
    walls=[(o.matrix_world.inverted(),o.dimensions/2) for o in scene.objects if o.name.startswith('Stucco')]
    samples=[]
    for f in (1,15,41,62,84,108,120,132,144):
        scene.frame_set(f)
        inside=0
        for h in people:
            for matrix,half in walls:
                local=matrix@h.matrix_world.translation
                if all(abs(v)<edge-.06 for v,edge in zip(local,half)):
                    inside+=1;break
        samples.append(dict(frame=f,heads_inside_buildings=inside,airborne=sum(o.location.z>.01 for o in extras)))
    assert len(extras)==120 and max(r['airborne'] for r in samples)==120
    assert not any(r['heads_inside_buildings'] for r in samples)
    return dict(people=len(extras),objects=len(scene.objects),samples=samples)

def verify_bake(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/'scene.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    plan=load(folder/'plan.json')
    assert scene.frame_end==plan['frames']==144 and scene.render.fps==30
    assert scene['ast_look']=='natural' and scene['ast_hero_look']=='deepu-teal'
    assert scene.render.engine.startswith('BLENDER_EEVEE') and scene.eevee.taa_render_samples==24
    from natural import defocus
    assert all(m.camera.data.dof.use_dof==defocus(plan['shots'][int(m.camera.name[:3])-1]) for m in scene.timeline_markers if m.camera)
    assert any(m.camera and m.camera.data.dof.use_dof for m in scene.timeline_markers)
    cast={name:[x for x in bpy.data.objects['ACTOR · '+name].children_recursive if x.type=='MESH'] for name in ('Kabir','Pia')}
    assert any('D pendant' in x.name for x in cast['Kabir'])
    assert len([o for o in cast['Kabir'] if o.name.startswith('Face | eye.')])==2
    assert any(o.name.startswith('Face | speech') and o.data.shape_keys for o in cast['Kabir'])
    assert sum(o.name.startswith('Mouth.') and bool(o.data.shape_keys) for o in cast['Pia'])==1
    eyes=next(o for o in cast['Pia'] if o.name.startswith('Eyes.'))
    from framing import HEAD
    worst=0;edge=1.;blink=[];gap=0;prev={};seen=set()
    from numpy import asarray,ones,vstack,empty as np_empty
    for f in range(1,145):
        scene.frame_set(f)
        cam=scene.camera
        shot=next(s for s in plan['shots'] if s['f']<=f<s['stop'])
        assert int(cam.name[:3])==shot['id']
        seen.add(cam.name)
        deps=bpy.context.evaluated_depsgraph_get()
        matrix=asarray(cam.calc_matrix_camera(deps,x=1080,y=1920)@cam.matrix_world.inverted(),dtype='float32')
        if 78<=f<=98 and eyes.data.shape_keys.key_blocks['Blink'].value>.65:blink.append(f)
        for name,items in cast.items():
            assert sum(o.name.startswith('Hand') and not o.hide_render for o in items)==2
            for o in items:
                if o.hide_render:continue
                # The D rig deforms its vertices in place. Sample evaluated vertices at every frame.
                evaluated=o.evaluated_get(deps)
                v=np_empty((len(evaluated.data.vertices),3),dtype='float32')
                evaluated.data.vertices.foreach_get('co',v.ravel())
                xyz=asarray(evaluated.matrix_world,dtype='float32')@vstack([v.T,ones(v.shape[0],dtype='float32')])
                if o.name.startswith(('Foot','Sneaker')):
                    worst=min(worst,float(xyz[2].min()))
                if o.name.startswith('Hand'):
                    hand=Vector(xyz[:3].mean(axis=1))
                    if f==42:gap=max(gap,(prev[o.name]-hand).length)
                    prev[o.name]=hand.copy()
                if shot['id']==3 and (name!='Pia' or not o.name.startswith(HEAD)):continue
                proj=matrix@xyz
                if f==41 and name=='Kabir' and o.name.startswith('Hand'):
                    edge=min(edge,float((proj[0]/proj[3]).min()+1)*.5)
                assert proj[3].min()>0 and abs(proj[:2]/proj[3]).max()<=.937,(f,name,o.name)
    assert len(seen)==4 and worst>-.00001 and edge>.03 and blink==[79,80,81] and gap<.15,(seen,worst,edge,blink,gap)
    broken=[x.name for x in bpy.data.images if x.source=='FILE' and not x.packed_file and not Path(bpy.path.abspath(x.filepath)).is_file()]
    assert not broken,broken
    return dict(frames=144,cameras=len(seen),missing_images=broken,packed_images=sum(bool(x.packed_file) for x in bpy.data.images),
                objects=len(scene.objects),f41_leftmost_hand_px=round(1080*edge,2),minimum_sole_mm=round(worst*1000,6),
                f41_42_largest_hand_change_cm=round(100*gap,2),pia_blink_frames=blink)

result={};errors={}
if mode=='crowd':result=check_crowd()
elif mode=='bake':result=verify_bake(dest)
else:
    options={'studies':(STUDIES,check_study),'worlds':(SETS,check_world),'feet':(('walk','run'),check_feet)}
    group,fn=options[mode] if mode in options else ([mode],check_study)
    for case in group:
        try:
            result[case]=fn(case)
            print('PASS',case,result[case],flush=True)
        except Exception:
            errors[case]=traceback.format_exc()
            print('FAIL',case,errors[case],flush=True)
write(dest/(mode+'-qa.json'),dict(blender=bpy.app.version_string,results=result,errors=errors))
print('QA',mode,repr(result)[:800])
require(not errors,'Failures: '+', '.join(errors))
