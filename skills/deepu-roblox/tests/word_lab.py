"""Build real Blender scenes, scrub every camera, verify contacts. No render or voice."""
import json
import hashlib
import math
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(root))
os.chdir(root)
from direct import compile_plan, frames, load, write
from film import build, configure, camera_view, approved_scene
from framing import rotation
from pace import planned,cut_list
from stage import material, geometry,DETAIL
from motion import digest,request as make_request,pack,extract
from studies import STUDIES, make
from wardrobe import printed
from interaction import arc
from prop_detail import BALL_RADIUS


def palm_distance(scene,actor,side,centre):
    """Re-measure the saved, evaluated hand independently of the grip solver."""
    base=scene.objects['ACTOR · '+actor]
    part,=[o for o in base.children_recursive if o.type=='MESH' and o.name.startswith('Hand')
           and ('.L' if side=='left' else '.R') in o.name and not o.hide_render]
    mesh=part.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points=np.empty((len(mesh.data.vertices),3),dtype=np.float32)
    mesh.data.vertices.foreach_get('co',points.ravel())
    vertices=points@np.asarray(mesh.matrix_world.to_3x3()).T+np.asarray(mesh.matrix_world.translation)
    return np.linalg.norm(vertices-np.asarray(centre),axis=1).min()-BALL_RADIUS


def trail_projection(scene,centre,points,widths):
    """In-frame clearance of a nonzero stroke from the projected ball silhouette.

    A path pointing straight at the camera can be much longer than the ball
    radius in 3D and still disappear behind it. Find the tangent ray in the
    plane through each sample, the optical centre and the ball centre.
    """
    cam=scene.camera
    eye=cam.matrix_world.translation
    axis=centre-eye
    distance=axis.length
    axis.normalize()
    slope=BALL_RADIUS/math.sqrt(distance**2-BALL_RADIUS**2)
    best=0.
    for a,b,ra,rb in zip(points,points[1:],widths,widths[1:]):
        for t in (0.,.25,.5,.75):
            if ra*(1-t)+rb*t<.0001:continue
            p=a.lerp(b,t)
            u,v,z=world_to_camera_view(scene,cam,p)
            if z<=cam.data.clip_start or not (0<u<1 and 0<v<1):continue
            ray=p-eye
            along=ray.dot(axis)
            radial=ray-along*axis
            if along<=0 or radial.length<=slope*along:continue
            edge=centre+radial.normalized()*(slope*distance)
            x,y,_=world_to_camera_view(scene,cam,edge)
            best=max(best,math.hypot((u-x)*1080,(v-y)*1920))
    return best


def check_pass(scene,plan,poses,dest):
    """Read saved Blender control points and evaluated centres across the cuts."""
    release,catch=plan['events']
    a,b=release['frame'],catch['frame']
    trail,=[e for e in load(dest/'motion-bake.json') if e['kind']=='trail']
    assert (trail['f'],trail['stop'])==(a,b) and len(trail['lead_in'])==3
    ribbon,=scene.objects[trail['group']].children
    centres={}
    cams=[]
    widths=[]
    span=[]
    visible=[]
    for f in range(a-3,b+3):
        scene.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        centre=scene.objects['Ball'].evaluated_get(graph).matrix_world.translation.copy()
        centres[f]=centre
        assert math.dist(centre,poses[f-1]['objects']['ball']['centre'])<1e-5
        active=a<=f<b
        assert ribbon.hide_render==ribbon.hide_viewport==bool(not active)
        if not active:continue
        if not cams or cams[-1]!=scene.camera.name:cams.append(scene.camera.name)
        curve=ribbon.evaluated_get(graph)
        points=curve.data.splines[0].points
        loc=[curve.matrix_world@p.co.xyz for p in points]
        radii=[p.radius*curve.data.bevel_depth for p in points]
        assert radii[0]>.0001 and radii[-1]==0 and all(x>=y for x,y in zip(radii,radii[1:]))
        assert all((pt-centres[f-j]).length<.00002 for j,pt in enumerate(loc) if f-j in centres)
        length=max((pt-centre).length for pt,r in zip(loc,radii) if r>.0001)
        assert length>BALL_RADIUS,(f,length)
        span.append(length)
        visible.append(trail_projection(scene,centre,loc,radii))
        widths.append(radii[0])
    assert cams==trail['cameras']
    assert min(visible)>1.,[(f,round(d,2)) for f,d in enumerate(visible,a) if d<=1.]
    hand='hand:'+catch['who']+':'+catch['hand']
    steps=[math.dist(x['marks'][hand],y['marks'][hand]) for x,y in zip(poses[a-1:b-1],poses[a:b])
           if hand in x['marks'] and hand in y['marks']]
    assert steps and max(steps)<.105, max(steps)
    height=[row['objects']['ball']['centre'][2] for row in poses[b-1:b+8]]
    assert all(v<u for u,v in zip(height,height[1:])),height
    angles=[]
    for f in (a,b):
        u=centres[f]-centres[f-1]
        v=centres[f+1]-centres[f]
        angle=math.degrees(u.angle(v))
        assert angle<12 and math.dist(u,v)<.05,(f,angle,u,v)
        if f==a:assert .65<v.length/u.length<1.4
        else:assert .35<v.length/u.length<1.0 and centres[b+2].z<centres[b+1].z
        angles.append(round(angle,3))
    return dict(heading_change_deg=angles,trail_frames=len(widths),trail_cameras=len(cams),
                max_receiving_step_mm=round(1000*max(steps),3),
                min_trail_clearance_px=round(min(visible),3),
                min_radius_mm=round(1000*min(widths),3),min_trail_extent_mm=round(1000*min(span),3))


def eye_depth(scene,base):
    """Optical-axis distance from saved eye meshes, independent of the focus solver."""
    inv=scene.camera.matrix_world.inverted()
    depths=[]
    for ob in base.children_recursive:
        if ob.type!='MESH' or not ob.name.startswith(('Eyes.','Face | eye.')):continue
        mesh=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        groups=[[],[]] if ob.name.startswith('Eyes.') else [[]]
        for v in mesh.data.vertices:
            groups[int(len(groups)==2 and v.co.x>=0)].append(mesh.matrix_world@v.co)
        for points in groups:
            centre=Vector([.5*(max(p[i] for p in points)+min(p[i] for p in points)) for i in range(3)])
            depths.append(-(inv@centre).z)
    return min(depths)


def rain_focus(scene,plan,dest):
    """Check actual uses of a street, both identities and both ends of the rack."""
    bpy.ops.file.pack_all()
    camera_view(scene)
    path=dest/'scene.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
    assert scene['ast_hero_look']=='deepu-varsity'
    references=[]
    lamps=[]
    for name in ('day','rain','night'):
        site=scene.objects['SET · '+name]
        actors={o.name.split(' · ')[1].split('.')[0]:o for o in site.children if o.name.startswith('ACTOR · ')}
        hero=actors['Deepu'].children_recursive
        # The streak and the recessed D are faces within the sculpted meshes.
        # Check that polygons actually use the intended swatches.
        for label,swatch in (('Gold | D pendant','Bullion'),('Hair | sculpted','Cyan')):
            part,=[o for o in hero if o.type=='MESH' and o.name.startswith(label)]
            slots={i for i,slot in enumerate(part.material_slots) if slot.name.split('.')[0]==swatch}
            assert not part.hide_render and slots and any(p.material_index in slots for p in part.data.polygons)
        ira=actors['Ira']
        maps={}
        for prefix,surface,count in [('Torso','torso',2),('Shorts','leg',1)]:
            garment=next(o for o in ira.children_recursive if o.name.startswith(prefix))
            cloth,=[slot.material for slot in garment.material_slots if slot.name.startswith('orchid · '+surface)]
            assert cloth.get('ast_finish')=='cloth' and garment.data.uv_layers
            maps[prefix]=sorted(hashlib.sha256(n.image.packed_file.data).hexdigest()
                                for n in cloth.node_tree.nodes if n.type=='TEX_IMAGE')
            assert len(maps[prefix])==count
        refs=[(o.name.split('.')[0],tuple(round(v,4) for v in o.location),len(o.data.vertices))
              for o in site.children_recursive if o.type=='MESH' and o.name.startswith(('Paver','Stucco','Awning','Window frame'))]
        assert len(refs)>250
        references.append((sorted(refs),maps,dict(ira.items()),sorted((o.data.name.split('.')[0],len(o.data.vertices))
                           for o in ira.children_recursive if o.type=='MESH')))
        paving=next(o for o in site.children if o.name.startswith('Paver')).material_slots[0].material
        assert bool(paving.get('ast_wet'))==(name=='rain')
        if name=='night':assert paving['ast_haze']>.6
        light=next(o for o in site.children if o.get('ast_light')=='key')
        lamps.append(light.data.size)
        if name=='rain':focus_actors=actors
    assert references[0]==references[1]==references[2], 'Set, clothing or NPC changed'
    assert lamps[1]>lamps[0]
    rack,=[s for s in plan['shots'] if s['move']=='rack']
    proof=load(dest/'word-proof.json')['words'][rack['id']-1]
    depths=[]
    for f,who in ((rack['f'],'Ira'),(rack['stop']-1,'Deepu')):
        scene.frame_set(f)
        cam=scene.camera
        assert cam['word_id']==rack['id'] and cam.data.dof.use_dof
        depth=eye_depth(scene,focus_actors[who])
        assert abs(cam.data.dof.focus_distance-depth)<.0002,(who,depth,cam.data.dof.focus_distance)
        rays=proof['sightlines'][str(f)]['eyes:'+who]
        assert rays['visible']>=2,(who,f,rays)
        depths.append(round(depth,5))
    assert depths[1]-depths[0]>.6,depths
    return scene,dict(focus_m=depths,key_size_m=[round(v,3) for v in lamps],street_meshes=len(references[0][0]),
                      wardrobe='orchid',locations=3,packed_images=sum(im.source=='FILE' for im in bpy.data.images))


def check(kind, dest):
    for cached in (material,geometry,printed):
        cached.cache_clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    if kind=='group':
        s,t=load('story.json'),load('voice/timing.json')
    else:
        s,t=make(kind)
    s.update(cut_mode='word',motion_fx='auto')
    plan=compile_plan(s,t)
    plan['revision']=hashlib.sha256(json.dumps([s,t],sort_keys=True).encode()).hexdigest()[:20]
    rows=list(frames(s,plan))
    request=planned(plan,rows,s)
    configure(scene,s,SimpleNamespace(device='cpu'))
    dest.mkdir(parents=True,exist_ok=True)
    write(dest/'plan.json',plan)
    write(dest/'pace.json',request)
    write(dest/'shot-list.json',cut_list(plan))
    build(scene,s,plan,dest)
    report=load(dest/'pace-bake.json')
    framing=load(dest/'framing.json')
    poses=[json.loads(line) for line in (dest/'performance.jsonl').read_text().splitlines()]
    proof=load(dest/'word-proof.json')['words']
    assert report['word_proof_sha256']==digest(dest/'word-proof.json')==scene['ast_word_proof_sha256']
    assert report['sightline_frames']==sum(len(i['sightlines']) for i in proof)
    assert all(str(w['hit']) in w['sightlines'] and str(w['last']) in w['sightlines'] for w in proof)
    assert all(min(w['min_floor_mm'].values(),default=0)>=-5 for w in proof)
    assert all(min(w['min_support_mm'].values(),default=0)>=-5 for w in proof)
    assert not any('camera-only movement' in w['review'] for w in proof)
    assert report['prop_frames']==sum(len(row['objects']) for row in poses)
    for word in proof:
        for f,hands in word['contact_hands'].items():
            for hand in hands:
                probes=word['sightlines'][f][hand]
                assert probes['probes']==21
                assert probes['visible']>=2,(kind,f,hand,probes)
        if pair:=plan['shots'][word['id']-1].get('detail_hand'):
            probes=word['sightlines'][str(word['last'])][':'.join(reversed(pair))]
            assert probes['visible']>=2,(kind,word['id'],pair,probes)
    if kind in ('snack','cups','transfer','mystery','journey'):
        assert min(v for w in proof for v in w['min_support_mm'].values())>=-.01
    if kind=='quick-links':
        assert report['rapid']==[2,3,4,5,8,9,10] and report['matched']==[3,4,5,8,9,10]
        assert not report['match_drift'] and not report['axis_crossings']
        for ids in ((2,3,4,5),(7,8,9,10)):
            assert len({framing[i-1]['lens_divisor'] for i in ids})==1
    for item in bpy.data.materials:
        if item.get('ast_grain') or item.get('ast_prop_finish'):
            shader=item.node_tree.nodes.get('Principled BSDF')
            assert all(shader.inputs[k].is_linked for k in ('Base Color','Normal','Roughness')),item.name
            assert shader.inputs['Normal'].links[0].from_node.type=='BUMP'
            if item.get('ast_prop_finish'):assert abs(item.roughness-DETAIL[item['ast_finish']][1])<.0001
            if item.get('ast_grain'):assert item.roughness>=.5
    assert report['errors']==[] and len(rows)==len(poses)==plan['frames']
    assert len(plan['words'])==len({m.camera.name for m in scene.timeline_markers if m.camera})
    extra={}
    if kind=='rain-focus':
        scene,extra=rain_focus(scene,plan,dest)
    if kind=='word-cuts':
        assert not request['errors'] and not plan['needs_direction']
        assert len(plan['words'])==13 and len(plan['takes'])==5 and plan['frames']==150
        assert report['summary']['moving_shots']==13 and report['summary']['aerials']==1
        assert 11 in report['locket_words']
        assert not report['inspect_words']
        assert scene.objects['Floor'].material_slots[0].material.get('ast_pitch')
        assert len(scene.objects['Turf · short blades'].data.polygons)>20000
        assert len(scene.objects['Net · woven cords'].data.splines)>60
        assert all(proof[i-1]['sightlines'][str(proof[i-1]['hit'])]['prop:ball']['visible'] for i in (1,6,7,8,9,10))
        assert all(proof[i-1]['min_short_side_px']['prop:ball']>=80 for i in range(1,11))
        assert all(proof[i-1]['min_short_side_px']['prop:ball']>=200 for i in (6,9))
        for index,labels in [(7,('eyes:Deepu','eyes:Riya','right:Riya','left:Deepu','prop:ball')),
                             (8,('eyes:Deepu','eyes:Riya','prop:ball')),
                             (10,('eyes:Riya','right:Riya','prop:ball')),
                             (12,('eyes:Deepu','left:Deepu','right:Deepu','locket:Deepu')),
                             (13,('eyes:Deepu','left:Deepu','right:Deepu','locket:Deepu'))]:
            word=proof[index-1]
            hits=word['sightlines'][str(word['hit'])]
            assert all(hits[label]['visible']>=3 for label in labels),(index,hits)
        assert proof[8]['mesh_motion_mm']>0 and 'hands:Riya' in proof[8]['min_short_side_px']
        assert len(plan['motion_fx'])==8 and {'leather','rubber'}<={m.get('ast_prop_finish') for m in bpy.data.materials}
        assert {'skin','hair','leather','rubber','cloth'}<={m.get('ast_grain') for m in bpy.data.materials}
        assert not any(m.get('ast_grain') for m in bpy.data.materials if m.get('ast_finish') in ('gold','eye'))
        trail,=[e for e in load(dest/'motion-bake.json') if e['kind']=='trail']
        assert len(trail['samples'])==28 and len(trail['cameras'])==3
        assert all(scene.get(k)==v for k,v in [('ast_hero_look','deepu-racer'),('ast_look','natural')])
        camera_view(scene)
        bpy.ops.file.pack_all()
        name=dest/'scene.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(name),compress=True)
        write(dest/'bake.json',dict(revision=plan['revision'],sha256=digest(name),
              blender=bpy.app.version_string.split()[0],word_proof_sha256=report['word_proof_sha256']))
        req=make_request(dest,plan,864,24,'1:150')
        archive=pack(dest,req)
        assert digest(extract(archive,dest/'unpacked')/'scene.blend')==req['blend_sha256']
        for bad in (dict(blend_sha256='0'*64),dict(blender='0.0'),dict(revision='1'*20)):
            try:approved_scene(dest,plan,{**req,**bad})
            except ValueError:pass
            else:raise AssertionError('Changed scene accepted')
        scene,cameras=approved_scene(dest,plan,req)
        assert len(cameras)==13
        assert not bpy.data.libraries and not bpy.data.texts
        assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
        assert any('D pendant' in o.name for o in scene.objects)
        extra.update(packed_images=sum(im.source=='FILE' for im in bpy.data.images))
    if kind in ('word-cuts','relay'):
        extra.update(check_pass(scene,plan,poses,dest))
    seen=set()
    prop_frames=0
    for row,pose in zip(rows,poses,strict=True):
        f=row['frame']
        scene.frame_set(f)
        shot=plan['shots'][row['shot']-1]
        camera=scene.camera
        assert int(camera.name.split(' ')[0])==shot['id']==row['visual']==pose['shot'],(f,camera.name)
        assert pose['take']==shot['take']==row['take']
        seen.add(camera.name)
        expected=framing[row['shot']-1]['frames'][f-shot['f']]
        origin=scene.objects['SET · '+row['place']].matrix_world.translation
        assert (camera.location-origin-Vector(expected['at'])).length<.00012
        assert abs(abs(camera.rotation_quaternion.dot(rotation(expected)))-1)<2e-6
        assert abs(camera.data.lens-expected['lens'])<.00002
        assert abs(camera.data.dof.focus_distance-expected['focus'])<.00002
        if 'focus_prop' in shot:
            point=origin+Vector(pose['objects'][shot['focus_prop']]['at'])
            projected=world_to_camera_view(scene,camera,point)
            assert projected.z>.035 and -.05<projected.x<1.05 and -.05<projected.y<1.05,(f,projected)
            prop_frames+=1
        if kind=='word-cuts':
            ball=scene.objects['Ball']
            centre=ball.matrix_world.translation
            pivot=scene.objects['Ball spin']
            assert (centre-pivot.matrix_world.translation).length<1e-6
            measured=pose['objects']['ball']
            assert (centre-origin-Vector(measured['centre'])).length<1e-5
            if f<=81 or f>=109:
                actor,hand=('Deepu','left') if f<=81 else ('Riya','right')
                gap=palm_distance(scene,actor,hand,centre)
                assert -.0015<=gap<=.001 and abs(gap*1000-measured['palm_gap_mm'])<.01,(f,gap)
            if 81<=f<=109:
                a,b=[poses[n-1]['objects']['ball']['centre'] for n in (81,109)]
                assert math.dist(arc(a,b,(f-81)/28),measured['centre'])<.00001
                target=poses[min(109,f+2)-1]['objects']['ball']['centre']
                for actor in ('Deepu','Riya'):
                    face=pose['actors'][actor]
                    assert math.dist(face['tracking_target'],target)<1e-5,(f,actor)
                    head=scene.objects[actor+' · head']
                    assert abs(math.degrees(head.rotation_euler.z)-face['turn'])<1e-4
                    assert abs(math.degrees(head.rotation_euler.x)-face['pitch'])<1e-4
            spin=min(28,max(0,f-81))*.273
            assert abs(pose['objects']['ball']['spin']-spin)<1e-5
            assert abs(pivot.rotation_euler.y-spin)<1e-5
            if 81<=f<109:
                assert (centre-origin-Vector(trail['samples'][f-81])).length<.00002
                assert all(pose['actors'][who]['tracking']=='ball' for who in ('Deepu','Riya'))
            if shot.get('focus_prop')=='ball':
                pixel=world_to_camera_view(scene,camera,centre)
                assert math.dist((pixel.x,pixel.y),(.5,.5))<.006,(f,pixel)
            if f<81:assert pose['objects']['ball']['owner']==['Deepu','left']
            elif f<109:assert pose['objects']['ball']['owner'] is None
            else:assert pose['objects']['ball']['owner']==['Riya','right']
            if f in (131,139):assert pose['contacts'][0]['action']=='clap'
    contacts=[x['error_m'] for p in poses for x in p['contacts']]
    assert len(seen)==len(plan['words']) and max(contacts,default=0)<.002
    if kind=='transfer':
        assert len(contacts)==3
        assert plan['props']['set']['parcel']['sling']
        assert 'Carrying handle' in scene.objects and 'Woven cord' in scene.objects
        assert proof[2]['mesh_motion_mm']>0 and 'hands:Dev' in proof[2]['min_short_side_px']
        for e in plan['events']:
            assert poses[e['frame']-1]['objects']['parcel']['owner']==e['owner']
    return dict(words=len(seen),frames=len(rows),takes=len(plan['takes']),contacts=len(contacts),
                max_contact_mm=round(1000*max(contacts,default=0),5),prop_frames=prop_frames,
                drone=len(report['aerials']),moving=report['summary']['moving_shots'],review=request['errors'],
                effects=len(plan['motion_fx']),sightline_frames=report['sightline_frames'],
                keyed_prop_frames=report['prop_frames'],
                inspect_words=report['inspect_words'],**extra)


if __name__=='__main__':
    out,*cases=sys.argv[sys.argv.index('--')+1:]
    path=Path(out).resolve()
    assert not path.is_relative_to(root)
    results={}
    for case in cases or ['word-cuts','quick-links','rain-focus',*STUDIES,'group']:
        try:
            results[case]=check(case,path/case)
        except Exception as exc:
            traceback.print_exc()
            results[case]=dict(error=str(exc))
        print(case,results[case],flush=True)
    write(path/'checks.json',results)
    assert all('error' not in x for x in results.values()),results
