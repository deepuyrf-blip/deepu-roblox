"""Sparse visibility checks on posed Blender meshes. No image generation."""
from collections import Counter

import bpy
from bpy_extras.object_utils import world_to_camera_view

from direct import require
from lead import framed


def samples(scene, graph, objects, count=7):
    """Trace to vertices on the evaluated surface and count first hits on the same part.

    A bounding rectangle alone can put a gift squarely inside the image while a
    shoulder covers it. Probe the main mesh and accept its own trim as a hit.
    Ray misses on silhouettes count as unknown, never as a confirmed sightline.
    """
    camera=scene.camera
    origin=camera.matrix_world.translation
    targets={o for o in objects if o.type=='MESH' and not o.hide_render}
    blocked=Counter()
    visible=0
    # The main shell is usually the biggest part. Include several separate
    # pieces for sparse objects (keys, glasses, paired eyes and open boxes).
    meshes=sorted((o.evaluated_get(graph) for o in targets),key=lambda o:o.name)
    meshes=[o for o in meshes if len(o.data.vertices)]
    meshes.sort(key=lambda o:sum(o.dimensions),reverse=True)
    if not meshes:return dict(visible=0,probes=0,blocked={'no mesh':1})
    for i in range(count):
        mesh=meshes[0 if i<4 else (i-3)%min(4,len(meshes))]
        vertices=mesh.data.vertices
        v=vertices[int((i+.5)*len(vertices)/count)]
        point=mesh.matrix_world@v.co
        u,v,z=world_to_camera_view(scene,camera,point)
        if not (camera.data.clip_start<z<camera.data.clip_end and 0<u<1 and 0<v<1):
            blocked['outside']+=1
            continue
        ray=point-origin
        hit,_,_,_,first,_=scene.ray_cast(graph,origin,ray.normalized(),distance=ray.length+.002)
        if hit and first in targets:visible+=1
        else:blocked[first.name if hit else 'edge']+=1
    return dict(visible=visible,probes=count,blocked=dict(blocked))


def inspect(scene,plan,cameras,actors,props,evidence):
    """Check the active camera at the spoken hit and the end of each cut."""
    cache={}
    for place,cast in actors.items():
        for name,actor in cast.items():
            meshes=[o for o in actor.base.children_recursive if o.type=='MESH']
            groups={}
            for label,prefixes in [('eyes',('Face | eye.','Eyes.')),
                                   ('mouth',('Face | speech','Mouth.')),
                                   ('locket',('Gold | D pendant',)),
                                   ('left',('Hand','Palm')),('right',('Hand','Palm'))]:
                parts=[o for o in meshes if o.name.startswith(prefixes)]
                if label in ('left','right'):
                    parts=[o for o in parts if ('.R' if label=='right' else '.L') in o.name]
                if parts:groups[label+':'+name]=parts
            cache[place,name]=groups
    frames=0
    for s,row in zip(plan['shots'],evidence,strict=True):
        site=s['place']
        targets={}
        for name in actors[site]:
            if framed(name,s):
                for label,parts in cache[site,name].items():
                    part=label.split(':',1)[0]
                    if part in ('eyes','mouth','locket') or s.get('protect_hands'):
                        targets[label]=parts
        if 'detail_hand' in s:
            name,hand=s['detail_hand']
            label=hand+':'+name
            if label in cache[site,name]:targets[label]=cache[site,name][label]
        for hands in row['contact_hands'].values():
            for label in hands:
                name=label.split(':',1)[1]
                if label in cache[site,name]:targets[label]=cache[site,name][label]
        for key in s.get('show_props',[]):
            targets['prop:'+key]=props[site].props[key].children_recursive
        probes=row['sightlines']={}
        for f in sorted({s['hit'],s['stop']-1,*row['contacts']}):
            scene.frame_set(f)
            require(scene.camera==cameras[s['id']],f'F{f}: camera cut failed for word {s["id"]}')
            graph=bpy.context.evaluated_depsgraph_get()
            grips=set(row['contact_hands'].get(str(f),()))
            if 'detail_hand' in s:grips.add(':'.join(reversed(s['detail_hand'])))
            probes[str(f)]={k:samples(scene,graph,parts,21 if k in grips else 7) for k,parts in targets.items()}
            for label in sorted(grips):
                # The palm can enter an insert late. Inspect the final approach
                # and every actual contact, even for an off-axis second player.
                if f not in row['contacts'] and f!=s['stop']-1:continue
                mark=probes[str(f)].get(label)
                if not mark or mark['visible']<2:
                    row['review'].append(f'check gripping hand: {label} F{f}')
            frames+=1
        if s['move']=='rack':
            # The camera can solve a perfect focus distance to a face that is
            # turned away. Check the actual first and last subjects separately.
            first=s['subject']
            second=s['listener'] if first!=s['listener'] else s['who']
            if s['camera']=='reverse-ots':first,second=second,first
            for f,name in ((s['hit'],first),(s['stop']-1,second)):
                if f==s['hit'] and 'target' in s:continue
                eyes=probes[str(f)].get('eyes:'+name)
                if not eyes or eyes['visible']<2:
                    row['review'].append(f'check focus on eyes: {name} F{f}')
        for label,mark in probes[str(s['hit'])].items():
            part,name=label.split(':',1)
            if part=='prop' and not mark['visible']:
                row['review'].append('check blocked prop: '+name)
            elif part=='eyes' and name==s['subject'] and not mark['visible'] and s['purpose'] in (
                    'reaction','negation','identity','turn','emphasis','result'):
                row['review'].append('check blocked eyes: '+name)
            elif part=='mouth' and name==s['speaker'] and not mark['visible'] and s['camera'] in (
                    'medium','medium-close','reaction','close','eye','three-quarter'):
                row['review'].append('check speaking mouth: '+name)
        for label in targets:
            if label.startswith('prop:') and probes[str(s['hit'])][label]['visible'] and not probes[str(s['stop']-1)][label]['visible']:
                row['review'].append('check prop at cut: '+label[5:])
    scene.frame_set(1)
    return frames
