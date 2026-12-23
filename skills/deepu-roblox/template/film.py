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
from direct import FPS, frames, load, require, write
from performance import acting, cue_keys
from stage import build_set, obj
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
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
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
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX","CUDA","HIP","METAL","ONEAPI"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            names=[]
            for d in prefs.devices:
                d.use = d.type==backend
                if d.use:
                    names.append(d.name)
            if names:
                scene.cycles.device = "GPU"
                scene.cycles.denoising_use_gpu=True
                return f"{backend}: {', '.join(names)}"
        except (TypeError,RuntimeError):
            continue
    raise RuntimeError("No Cycles GPU found. Check the selected runtime.")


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


def build(scene,story,plan,dest):
    require(scene.get('ast_look')==plan.get('look')==natural.validate(story),'Re-plan this project for the Natural scene')
    colors = sky(scene)
    scene.frame_start,scene.frame_end=1,plan["frames"]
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
    for s in plan['shots']:
        if s['action']=='drive':
            k=s['place'],s['who']
            s['odometer']=mileage.get(k,0)
            mileage[k]=s['odometer']+s['distance']
    paths = dest/"performance.jsonl"
    with paths.open("w",encoding="utf-8") as fp:
        for row in frames(story,plan):
            f,n,place=row["frame"],row["shot"],row["place"]
            s=plan["shots"][n-1]
            all_poses={}
            for name,actor in actors[place].items():
                q=acting(name,row,plan,story,cues)
                if hasattr(actor,'npc'):
                    from business import owner_at
                    q['npc_grips']=[owner[1] for key in plan['props'][place]
                                    if (owner:=owner_at(plan,place,key,f)[0]) and owner[0]==name]
                actor.key(row["points"][name],q,f,s if s.get('held') and s['who']==name else None)
                all_poses[name]=q
            report=props[place].key(row,s,all_poses)
            guards[place].take(s,row,report)
            effects.sample(row,props[place],report)
            fp.write(json.dumps(dict(frame=f,actors=all_poses,**report),separators=(",",":"))+"\n")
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
    scene.frame_set(1)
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
        bpy.ops.render.render(write_still=True)
        require(temp.exists() and temp.stat().st_size>128,f"Failed to write frame {f}")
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
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    backend=configure(scene,story,args)
    cams=build(scene,story,plan,dest)
    print(f"CHECK: {len(cams)} cameras · {plan['frames']} frames · {len(bpy.data.objects)} objects",flush=True)
    if args.mode=="bake":
        camera_view(scene)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/"scene.blend"),compress=True)
    if args.mode in ("preview","frames"):
        render(scene,plan,dest,args,cams,backend)


if __name__=="__main__":
    main()
