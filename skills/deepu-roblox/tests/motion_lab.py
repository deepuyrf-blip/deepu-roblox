"""Blender data check: open a packed motion study and verify every keyed frame."""
from pathlib import Path
import sys
from collections import defaultdict
from math import dist
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'template'))
from direct import compile_plan,frames,write
from framing import rotation
from motion_fx import CAMERA,KINDS
from studies import make


def clap_center(scene):
    torso=scene.objects['Deepu · pelvis']
    deps=bpy.context.evaluated_depsgraph_get()
    tips=[]
    for side,extreme in (('R',np.argmax),('L',np.argmin)):
        palm=next(o for o in scene.objects if o.name.startswith('Hand | palm and digits.'+side))
        ev=palm.evaluated_get(deps)
        vertices=np.empty((len(ev.data.vertices),3),dtype=np.float32)
        ev.data.vertices.foreach_get('co',vertices.ravel())
        mat=np.asarray(torso.matrix_world.inverted()@ev.matrix_world)
        i=extreme(vertices@mat[0,:3]+mat[0,3])
        tips.append(ev.matrix_world@Vector(vertices[i]))
    return tips[0].lerp(tips[1],.5),(tips[1]-tips[0]).length


def check(file):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    s,t=make('motion-fx')
    plan=compile_plan(s,t)
    rows=list(frames(s,plan))
    plain=list(frames(s,compile_plan(dict(s,motion_fx='off'),t)))
    assert len(rows)==scene.frame_end==150 and scene.render.fps==30
    assert scene.get('ast_hero_look')=='deepu-racer' and scene.get('ast_lead')=='Deepu'
    assert scene['ast_look']=='natural' and scene.view_settings.view_transform=='AgX'
    assert scene.objects['ACTOR · Riya']['npc_eyes']==3
    assert not bpy.data.libraries and not bpy.data.texts
    images=[im for im in bpy.data.images if im.source=='FILE']
    assert images and all(im.packed_file for im in images)
    events=plan['motion_fx']
    assert len(events)==scene['ast_motion_events'] and {e['kind'] for e in events}==set(KINDS)-{'focus_pull'}
    assert sorted(m.frame for m in scene.timeline_markers if m.name.startswith('FX '))==sorted(e['f'] for e in events)
    parts=defaultdict(list)
    for ob in scene.objects:
        if 'ast_fx_id' in ob:parts[ob['ast_fx_id']].append(ob)
    assert set(parts)=={e['id'] for e in events if e['kind'] not in CAMERA}
    groups={i:group[0].parent for i,group in parts.items()}
    peak=defaultdict(float)
    lens_fit=defaultdict(list)
    radius=[];trail_error=[];clap_gap=[];spark_error=[];frames_with_geometry=0
    for row,base in zip(rows,plain):
        f=row['frame']
        scene.frame_set(f)
        cam=scene.camera
        assert int(cam.name[:3])==row['shot'],(f,cam.name)
        desired=row['camera'];original=base['camera']
        assert dist(cam.location,desired['at'])<1e-5,(f,list(cam.location),desired)
        assert abs(abs(rotation(desired).dot(cam.rotation_quaternion))-1)<2e-6
        lens_fit[row['shot']].append(desired['lens']/cam.data.lens)
        peak['zoom_pct']=max(peak['zoom_pct'],100*(desired['lens']/original['lens']-1))
        peak['shake_mm']=max(peak['shake_mm'],1000*dist(original['at'],cam.location))
        seen=False
        for i,objects in parts.items():
            active=i in row['motion_fx']
            assert all((not ob.hide_render)==active and (not ob.hide_viewport)==active for ob in objects),(f,i)
            if not active:continue
            kind=events[i-1]['kind']
            seen=True
            def uv(point):
                v=world_to_camera_view(scene,cam,point)
                assert v.z>cam.data.clip_start
                return v.x*1080,v.y*1920
            if kind in ('speed_lines','trail'):
                for ob in objects:
                    pts=ob.data.splines[0].points
                    head=ob.matrix_world@pts[0].co.xyz
                    if kind=='trail':
                        error=dist(head,scene.objects['Ball'].matrix_world.translation)
                        assert error<1e-5,(f,error)
                        trail_error.append(error)
                    if pts[0].radius<.1:continue
                    a,b=uv(head),uv(ob.matrix_world@pts[-1].co.xyz)
                    if 0<a[0]<1080 and 0<a[1]<1920:peak[kind+'_px']=max(peak[kind+'_px'],dist(a,b))
            else:
                centre=groups[i].matrix_world.translation
                x,y=uv(centre)
                assert 0<x<1080 and 0<y<1920,(f,kind,x,y)
                if kind=='shockwave':
                    radius.append(objects[0].scale.x)
                    assert (centre-scene.objects['ACTOR · Deepu'].matrix_world.translation).length<1e-5
                if kind=='dust':
                    assert all(o.location.z>=.789*o.scale.z for o in objects)
                    peak['dust_height_m']=max(peak['dust_height_m'],*(o.location.z for o in objects))
                if kind=='sparks' and f==events[i-1]['f']:
                    palms,gap=clap_center(scene)
                    clap_gap.append(gap)
                    spark_error.append(dist(centre,palms))
                    assert gap<.002 and spark_error[-1]<.002,(f,gap,spark_error)
        frames_with_geometry+=int(seen)
    assert all(max(v)-min(v)<1e-5 for v in lens_fit.values())
    assert len(radius)>=6 and all(b>a for a,b in zip(radius,radius[1:]))
    assert len(clap_gap)==2 and len(trail_error)==28
    assert 3<peak['zoom_pct']<10 and 1<peak['shake_mm']<60
    assert min(peak['speed_lines_px'],peak['trail_px'])>25 and peak['dust_height_m']>.1,peak
    return dict(scope='Blender keys, in-camera projection and visibility flags. No pixel rendering.',
                blender=bpy.app.version_string,frames=len(rows),cameras=len(lens_fit),events=len(events),
                kinds=[k for k in KINDS if any(e['kind']==k for e in events)],
                elements=sum(map(len,parts.values())),packed_images=len(images),
                frames_with_geometry=frames_with_geometry,trail_frames=len(trail_error),
                peak={k:round(v,4) for k,v in peak.items()},
                max_trail_error_mm=round(max(trail_error)*1000,6),
                max_clap_gap_mm=round(max(clap_gap)*1000,6),
                max_spark_error_mm=round(max(spark_error)*1000,6))


if __name__=='__main__':
    src,dest=sys.argv[sys.argv.index('--')+1:]
    report=check(Path(src).resolve(strict=True))
    write(Path(dest).resolve(),report)
    print(report,flush=True)
