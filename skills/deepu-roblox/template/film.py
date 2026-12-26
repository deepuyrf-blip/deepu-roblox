"""Blender entry point. Invoked by studio.py in a fresh factory session."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
from direct import FPS, frames, load, require, write, takes
from performance import acting, cue_keys
from stage import build_set, obj, character_grain
from cast import Player, crowd
from objects import Objects
from framing import Framing,rotation
from motion_fx_blender import MotionEffects
from natural_stage import sky,set_sky
import natural


def configure(scene,story,args):
    require(bpy.app.version >= (4,5,0),"Use Blender 4.5 LTS or newer")
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    bpy.context.preferences.filepaths.save_version = 0
    r = scene.render
    natural.validate(story)
    eevee='BLENDER_EEVEE_NEXT' if bpy.app.version<(5,0,0) else 'BLENDER_EEVEE'
    r.engine = {"cycles":"CYCLES","eevee":eevee}[story.get("engine","eevee")]
    scene['ast_look']=natural.LOOK
    if story.get('lead'):
        scene['ast_lead']=story['lead']
        scene['ast_hero_look']=story['cast'][story['lead']]['avatar']
    r.resolution_x,r.resolution_y,r.resolution_percentage = 1080,1920,100
    r.fps,r.fps_base = FPS,1
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 20
    r.film_transparent = False
    shutter=story.get('shutter',natural.SHUTTER)
    r.use_motion_blur=shutter>0
    r.motion_blur_shutter=shutter
    scene.view_settings.view_transform=natural.transform(story)
    scene.view_settings.look="AgX - Medium High Contrast" if natural.transform(story)=='AgX' else 'None'
    scene.view_settings.exposure=story.get("exposure",natural.EXPOSURE)
    scene.cycles.samples = story.get("samples",24)
    scene.cycles.use_denoising = True
    scene.cycles.denoising_use_gpu=True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=2
    scene.cycles.sample_clamp_indirect=5
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .025
    if r.engine==eevee:
        scene.eevee.taa_render_samples = story.get("samples",24)
        scene.eevee.use_shadows=True
        scene.eevee.shadow_ray_count=3
        scene.eevee.shadow_step_count=8
        if hasattr(scene.eevee,'use_fast_gi'):
            # Short-range contact darkening under shoes, cuffs and hair.
            scene.eevee.use_raytracing=True
            scene.eevee.use_fast_gi=True
            scene.eevee.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
            scene.eevee.fast_gi_distance=.34
            scene.eevee.fast_gi_quality=.74
        if getattr(args,'mode',None) in ('frames','preview'):
            from motion import eevee_device
            return eevee_device()
        return 'EEVEE'
    if args.device=="cpu":
        scene.cycles.device="CPU"
        return "CPU"
    from motion import gpu
    return gpu(scene,bpy.app.version_string.split()[0])


def key_camera(cam,pose,offset,f):
    eye=Vector(pose["at"])
    cam.location=eye+Vector((offset,0,0))
    cam.rotation_mode="QUATERNION"
    rot=rotation(pose)
    if cam.rotation_quaternion.dot(rot)<0:
        rot.negate()
    cam.rotation_quaternion=rot
    cam.data.lens=pose["lens"]
    cam.data.dof.focus_distance=pose["focus"]
    cam.data.dof.aperture_fstop=pose["fstop"]
    cam.keyframe_insert("location",frame=f)
    cam.keyframe_insert("rotation_quaternion",frame=f)
    cam.data.keyframe_insert("lens",frame=f)
    cam.data.dof.keyframe_insert("focus_distance",frame=f)
    return rot


def performances(scene,story,plan,actors,props,cues):
    """Solve the cast once. A thrown ball needs its receiving palm before its flight."""
    buffered=any(p.balls.events for p in props.values())
    poses=[]
    for row in frames(story,plan):
        f,place=row['frame'],row['place']
        s=takes(plan)[row['take']-1]
        balls=props[place].balls
        all_poses={}
        for name,actor in actors[place].items():
            q=acting(name,row,plan,story,cues)
            if hasattr(actor,'npc'):
                from business import owner_at
                q['npc_grips']=[owner[1] for key in plan['props'][place]
                                if (owner:=owner_at(plan,place,key,f)[0]) and owner[0]==name]
                if balls.events:
                    q['open_palms']=[hand for _,n,hand in balls.grips(f) if n==name]
            actor.key(row["points"][name],q,f,s if s.get('held') and s['who']==name else None)
            all_poses[name]=q
        if not buffered:
            yield row,all_poses
        else:
            if balls.events:
                bpy.context.view_layer.update()
                balls.measure(props[place].root,f,all_poses)
            poses.append(all_poses)
    if buffered:
        for p in props.values():cues.flight_centres.update(p.balls.flight())
        # End poses contain the old gaze. Recompute only the affected faces,
        # including blends into the next action, with authored keys still last.
        cues.endposes.clear()
        watching={}
        for s in takes(plan):
            for event in s.get('flights',()):
                if (s['place'],event['key'],event['start']) in cues.flight_centres:
                    watching.setdefault(s['place'],set()).update((event['thrower'],event['catcher']))
        for row,all_poses in zip(frames(story,plan),poses,strict=True):
            place,f=row['place'],row['frame']
            scene.frame_set(f)
            for name in watching.get(place,()):
                q=all_poses[name]
                look=acting(name,row,plan,story,cues)
                if 'tracking_target' in look:q['tracking_target']=look['tracking_target']
                channels=('turn','pitch','gaze')
                if any(q[k]!=look[k] for k in channels):
                    q.update({k:look[k] for k in channels})
                    actors[place][name].key_gaze(q,f)
            yield row,all_poses


def build(scene,story,plan,dest):
    require(scene.get('ast_look')==plan.get('look')==natural.validate(story),'Re-plan this project for the Natural scene')
    colors = sky(scene)
    scene.frame_start,scene.frame_end=1,plan["frames"]
    scene['ast_cut_mode']=plan.get('cut_mode','authored')
    if plan.get('revision'):scene['ast_revision']=plan['revision']
    stages,actors,cams = {},{},{}
    props,guards={},{}
    effects=MotionEffects(story,plan)
    cues=cue_keys(plan)
    for i,(place,p) in enumerate(story["places"].items()):
        seed=story.get("seed",24)
        if p['set']=='street' and 'driving_lane' not in p and any(
                s['place']==place and s['action']=='drive' for s in plan['shots']):
            p=dict(p,driving_lane=True)
        root=build_set(place,p,i,seed,plan['frames'])
        stages[place]=root.location.x
        actors[place]={n:Player(root,n,story["cast"][n]) for n in p.get("actors",story["cast"])}
        props[place]=Objects(root,actors[place],story,plan,place)
        guards[place]=Framing(root,actors[place],props[place],p)
        crowd(root,p,plan,place,seed+83*i)
    if plan.get('cut_mode')=='word':character_grain(actors)
    for s in plan["shots"]:
        name=f'{s["id"]:03d} · {s["camera"]} / {s["move"]}'
        data=bpy.data.cameras.new(name)
        data.sensor_fit="VERTICAL"
        data.sensor_height=36
        data.clip_start=.035
        data.clip_end=68
        data.dof.use_dof=natural.defocus(s)
        data.dof.aperture_blades=9
        cam=obj(None,name,data=data)
        if 'take' in s:
            cam['word_id']=s['id']
            cam['take_id']=s['take']
            cam['purpose']=s['purpose']
            cam['subject']=s['subject']
            cam['job']=plan['words'][s['id']-1]['cue']['job']
            cam['place']=s['place']
            prompt=plan['takes'][s['take']-1].get('prompt')
            if isinstance(prompt,str) and prompt.strip():cam['scene_prompt']=prompt
        cams[s["id"]]=cam
        marker=scene.timeline_markers.new(name,frame=s["f"])
        marker.camera=cam
        site=story["places"][s["place"]]
        for f in (s["f"],s["stop"]-1):
            set_sky(colors,site,f)
    scene.camera=cams[1]
    for w in plan["words"]:
        scene.timeline_markers.new(f'W{w["id"]:03d} · {w["word"]}',frame=w["f"])
    mileage={}
    for s in takes(plan):
        if s['action']=='drive':
            k=s['place'],s['who']
            s['odometer']=mileage.get(k,0)
            mileage[k]=s['odometer']+s['distance']
    paths = dest/"performance.jsonl"
    with paths.open("w",encoding="utf-8") as fp:
        for row,all_poses in performances(scene,story,plan,actors,props,cues):
            f,n,place=row["frame"],row["shot"],row["place"]
            s=takes(plan)[row['take']-1]
            view=plan["shots"][n-1]
            report=props[place].key(row,s,all_poses)
            guards[place].take(view,row,report)
            effects.sample(row,props[place],report)
            fp.write(json.dumps(dict(frame=f,shot=n,take=s['id'],points=row['points'],actors=all_poses,**report),
                                separators=(",",":"),allow_nan=False)+"\n")
    start=0
    for i,s in enumerate(plan['shots']):
        if i+1==len(plan['shots']) or not plan['shots'][i+1].get('matched'):
            guards[s['place']].match(plan['shots'][start:i+1])
            start=i+1
    framing=[guards[s['place']].apply(s,cams[s['id']],stages[s['place']],key_camera) for s in plan['shots']]
    write(dest/'framing.json',framing)
    write(dest/'natural-look.json',dict(look=scene['ast_look'],revision=plan.get('revision'),
          transform=scene.view_settings.view_transform,contrast=scene.view_settings.look,
          exposure=round(scene.view_settings.exposure,4),shutter=round(scene.render.motion_blur_shutter,4),
          sets={k:dict(time=p.get('time','day'),weather=p.get('weather','clear'),sky=natural.palette(p),
                    lights=[dict(role=o['ast_light'],type=o.data.type,power=round(o.data.energy,3),
                               position=list(o.location),color=list(o.data.color),shadow=o.data.use_shadow)
                            for o in scene.objects['SET · '+k].children_recursive if 'ast_light' in o])
                for k,p in story['places'].items()},
          cameras=[dict(shot=k,depth_of_field=cam.data.dof.use_dof,fstop=round(cam.data.dof.aperture_fstop,3))
                   for k,cam in cams.items()]))
    effects.bake(scene,props,cams,framing,dest)
    if plan.get('cut_mode')=='word':
        from pace import audit_bake
        report=audit_bake(plan,framing,scene,cams,dest,actors,props)
        write(dest/'pace-bake.json',report)
        require(not report['errors'],'Word camera check failed: '+str(report['errors'][:4]))
        scene['ast_word_proof_sha256']=report['word_proof_sha256']
        print('WORD CAMERAS:',report['summary'],flush=True)
    scene.frame_set(1)
    if plan.get('cut_mode')!='word':
        for s in plan["shots"]:
            scene.frame_set(s["hit"])
            require(scene.camera==cams[s["id"]],f"Camera cut failed on {s['id']}")
    scene.frame_set(1)
    return cams


def camera_view(scene):
    """Open the packed project on its first shot, with the rig controls hidden."""
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            v=area.spaces.active
            v.overlay.show_overlays=False
            v.shading.type='SOLID'
            v.shading.light='STUDIO'
            v.shading.color_type='MATERIAL'
            v.shading.show_cavity=True
            v.use_local_camera=False
            v.camera=scene.camera
            v.region_3d.view_perspective='CAMERA'
            v.region_3d.view_camera_zoom=0

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def approved_scene(dest,plan,req):
    """Use the packed scene the viewer actually saw; never rebuild animation on a worker."""
    from motion import digest
    path=dest/'scene.blend'
    require(digest(path)==req['blend_sha256'] and req['revision']==plan['revision'] and
            bpy.app.version_string.split()[0]==req['blender'], 'Use the exact inspected scene and Blender version')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    render=scene.render
    require(scene.get('ast_revision')==plan['revision'] and scene.get('ast_cut_mode')=='word'
            and scene.get('ast_look')=='natural' and scene.view_settings.view_transform==natural.transform(plan)
            and scene.get('ast_word_proof_sha256')==digest(dest/'word-proof.json'),
            'Packed scene identity or colour settings changed')
    require(not bpy.data.libraries and all(i.packed_file for i in bpy.data.images if i.source=='FILE'),
            'Pack all external assets before approval')
    require((scene.frame_start,scene.frame_end,render.fps,render.fps_base)==(1,plan['frames'],FPS,1)
            and (render.resolution_x,render.resolution_y,render.resolution_percentage)==(1080,1920,100)
            and not render.use_border,'Master requires the approved native Full HD timeline')
    engine='eevee' if render.engine.startswith('BLENDER_EEVEE') else 'cycles' if render.engine=='CYCLES' else None
    require(engine==req['engine']==plan['engine'],'Restore the approved render engine')
    samples=scene.eevee.taa_render_samples if engine=='eevee' else scene.cycles.samples
    require(samples>=24,'Master needs at least 24 samples')
    markers=sorted((m.frame,m.camera) for m in scene.timeline_markers if m.camera)
    require([f for f,_ in markers]==req['cuts']==[s['f'] for s in plan['shots']],'Wrong camera timeline')
    cams={}
    for (_,camera),shot in zip(markers,plan['shots']):
        require(camera.get('word_id')==shot['id'] and camera.get('take_id')==shot['take']
                and camera.get('subject')==shot['subject'],'Camera does not belong to this word')
        cams[shot['id']]=camera
    require(len(cams)==len(plan['words'])==len({c.name for c in cams.values()}),'Missing camera')
    render.use_persistent_data=True
    return scene,cams


def render(scene,plan,dest,args,cams,backend):
    preview=args.mode=="preview"
    out=dest/("preview" if preview else "frames")
    if preview:
        scene.render.resolution_x=args.width
        scene.render.resolution_y=args.width*16//9
        scene.cycles.samples=args.samples
        if scene.render.engine.startswith("BLENDER_EEVEE"):
            scene.eevee.taa_render_samples=args.samples
        requested=sorted(set(map(int,args.select.split(","))))
    else:
        from workers import assignment
        out,requested=assignment(plan,dest,args.worker,args.span)
    out.mkdir(parents=True,exist_ok=True)
    print("RENDER",backend,scene.render.resolution_x,scene.render.resolution_y,flush=True)
    status=out/"checkpoint.json"
    saved=load(status) if status.exists() and not preview else {}
    done=saved.get("hashes",{})
    conf=[plan["revision"],bpy.app.version_string,scene.render.engine]
    if not preview:conf.append(args.scene_sha256)
    require(not saved or saved["config"]==conf,"Resume mismatch; start a separate revision")
    elapsed,drawn=0,0
    if not preview:
        todo=[f for f in requested if not (str(f) in done and (out/f'{f:06d}.png').is_file()
              and done[str(f)]==digest(out/f'{f:06d}.png'))]
        resumed=len(requested)-len(todo)
        label=args.worker or 'frames'
        print(f"{label}: {resumed}/{len(requested)} frames verified",flush=True)
    else:todo=requested
    shot=0
    for f in todo:
        require(1 <= f <= plan["frames"],"Frame out of bounds")
        path=out/f"{f:06d}.png"
        while plan["shots"][shot]["stop"]<=f:
            shot+=1
        s=plan["shots"][shot]
        scene.frame_set(f)
        require(scene.camera==cams[s["id"]],f"Frame {f}: inactive camera")
        scene.render.use_motion_blur=f not in (s["f"],s["stop"]-1) and scene.render.motion_blur_shutter>0
        temp=out/f".tmp-{f:06d}.png"
        scene.render.filepath=str(temp)
        tick=time.monotonic()
        from motion import good_png
        temp.unlink(missing_ok=True)
        status_code=bpy.ops.render.render(write_still=True)
        require('FINISHED' in status_code and good_png(temp,(scene.render.resolution_x,scene.render.resolution_y)),
                f"Failed to write native frame {f}")
        temp.replace(path)
        done[str(f)]=digest(path)
        elapsed+=time.monotonic()-tick
        drawn+=1
        if not preview:
            tmp=out/".checkpoint"
            write(tmp,dict(config=conf,device=backend,hashes=done))
            tmp.replace(status)
            if resumed+drawn==math.ceil(len(requested)/2):
                write((out if args.worker else dest)/"halfway.json",dict(config=conf,last=f,hashes=done))
                print("HALFWAY: persist frames and project to durable storage",flush=True)
            if drawn==1 or drawn%15==0 or drawn==len(todo):
                print(f"{label}: {resumed+drawn}/{len(requested)} frames · F{f} · ETA {(len(todo)-drawn)*elapsed/drawn/60:.1f} min",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["check","bake","preview","frames"])
    parser.add_argument("out",type=Path)
    parser.add_argument("--device",choices=["cpu","gpu"],default="cpu")
    parser.add_argument("--select",default="1")
    parser.add_argument("--worker")
    parser.add_argument("--range",dest="span")
    parser.add_argument("--width",type=int,default=864)
    parser.add_argument("--samples",type=int,default=24)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    dest=args.out.resolve()
    plan=load(dest/"plan.json")
    story=load("story.json")
    if args.mode in ('frames','preview'):
        require(args.device=='gpu','Rendering requires the selected GPU runtime')
    if args.mode=="frames":
        require(plan["master_ready"] and not story.get("demo"),"Use studio.py with a locked voice for master")
        from pace import signoff
        require(plan.get('cut_mode')=='word','Rebuild production with a timed camera marker for each spoken occurrence')
        req=signoff(plan,dest,load(dest/'review.json'))
        scene,cams=approved_scene(dest,plan,req)
        from motion import gpu
        args.scene_sha256=req['blend_sha256']
        return render(scene,plan,dest,args,cams,gpu(scene,req['blender']))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    backend=configure(scene,story,args)
    cams=build(scene,story,plan,dest)
    print(f"CHECK: {len(cams)} cameras · {plan['frames']} frames · {len(bpy.data.objects)} objects",flush=True)
    if args.mode=="bake":
        camera_view(scene)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/"scene.blend"),compress=True)
    if args.mode=="preview":
        render(scene,plan,dest,args,cams,backend)


if __name__=="__main__":
    main()
