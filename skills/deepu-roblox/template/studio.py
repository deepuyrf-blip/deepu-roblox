#!/usr/bin/env python3
"""One project per working copy. All command paths are relative to this file."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode=True
from direct import ANGLES, MOVES, compile_plan, frames, load, require, write
import voice
import master
import speech

ROOT=Path(__file__).resolve().parent


def inputs(story,plan):
    files=set(Path(".").glob("*.py"))|{Path("VERSION"),Path("story.json"),Path("voice/timing.json")}
    if Path('source-lines.json').is_file():
        files.add(Path('source-lines.json'))
        require(load('source-lines.json')==[b['line'] for b in story['beats']],'Script changed: reconcile the approved source lines before proceeding')
    files.update(Path("fonts").glob("*.ttf"))
    for library in ("textures","outfits","kits","vehicles"):
        files.update(p for p in Path(library).rglob("*") if p.is_file())
    for name in ("music","voice"):
        if story.get(name):
            files.add(Path(story[name]))
    files.update(Path(x) for x in story.get('speaker_tracks',{}).values())
    if isinstance(story.get('phonemes'),str):files.add(Path(story['phonemes']))
    files.update(Path(x['file']) for x in story.get('score',[]))
    for c in story["cast"].values():
        if c.get("model"):
            files.add(Path(c["model"]))
        files.update(Path(p["file"]) for p in c.get("props",[]))
    for p in story["places"].values():
        files.update(Path(a["file"]) for a in p.get("assets",[]))
        files.update(Path(a["file"]) for a in p.get("props",{}).values() if a.get('file'))
    for asset in list(files):
        if asset.suffix.lower()==".gltf":
            data=load(asset)
            for ref in data.get("buffers",[])+data.get("images",[]):
                if ref.get("uri") and not ref["uri"].startswith("data:"):
                    files.add(asset.parent/ref["uri"])
    files.update(Path("audio/sfx-kit")/(e["effect"]+".wav") for e in plan["sfx"])
    files.update(p for p in Path("custom").rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    for p in files:
        require(p.is_file() and p.resolve().is_relative_to(ROOT),f"Missing or non-project input: {p}")
    return {p.as_posix():voice.sha(p) for p in sorted(files)}


def prepare(story):
    require(not (story.get('voice') and story.get('demo')),
            'Use demo only for silent studies. Remove demo and align the original recording.')
    timing=load("voice/timing.json")
    plan=compile_plan(story,timing)
    manifest=inputs(story,plan)
    accents=master.cue_points(plan['sfx'])
    rev=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()[:20]
    dest=Path("out")/rev
    dest.mkdir(parents=True,exist_ok=True)
    plan["revision"]=rev
    speech.add_tracks(story,plan)
    locked=voice.locked(story,timing,plan)
    if story.get('voice'):
        plan['voice_sha256']=manifest[Path(story['voice']).as_posix()]
    timeline=frames(story,plan)
    if plan['cut_mode']=='word':
        import pace,scene_prompts
        timeline=list(timeline)
        report=pace.planned(plan,timeline,story)
        sheet,missing=scene_prompts.timed(story,plan)
        (dest/'scene-prompts.md').write_text(sheet,encoding='utf8')
        report['scene_prompts']={'takes':len(plan['takes']),'needs_writing':missing}
        if missing and not story.get('demo'):
            report['errors'].append('Write a distinct scene prompt for each action before staging: '+str(missing[:12]))
        print('Scene prompts:',dest/'scene-prompts.md')
        write(dest/'pace.json',report)
        write(dest/'shot-list.json',pace.cut_list(plan))
        plan['needs_direction'].extend(report['errors'])
        plan['pace']=report['summary']
        plan['preview_range']=report['preview_range']
        print('Word shots:',plan['pace'])
        print('Moving preview:',':'.join(map(str,report['preview_range'])))
        if report['rapid']:print('Inspect short cuts (word IDs):',report['rapid'])
    elif not story.get('demo'):
        plan['needs_direction'].append('Use cut_mode:word for production. Authored legacy timing is for silent studies.')
    plan["master_ready"]=locked and not story.get('draft') and not plan['needs_direction'] and all(
        beat.get("cues") and beat.get("shots") for beat in story["beats"])
    with (dest/"frames.jsonl").open("w",encoding="utf-8") as fp:
        for row in timeline:
            fp.write(json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")
    write(dest/"plan.json",plan)
    write(dest/"inputs.json",manifest)
    write(dest/"words.json",plan["words"])
    write(dest/"sfx-plan.json",plan["sfx"])
    write(dest/'motion-fx.json',dict(mode=plan['motion_mode'],revision=rev,events=plan['motion_fx']))
    write(dest/'mix-cues.json',dict(sample_rate=48000,effects=accents))
    if plan.get('transitions'):write(dest/'continuity.json',plan['transitions'])
    if story.get("captions",True):
        master.captions(dest,plan)
    print(f"{dest}: {len(story['beats'])} lines | {len(plan['words'])} words | {len(plan['shots'])} shots | {plan['frames']} frames")
    print(f"Motion FX: {plan['motion_mode']} · {len(plan['motion_fx'])} events · motion-fx.json")
    for note in plan["review"]:
        print("REVIEW:",note)
    for issue in plan['needs_direction']:print('DIRECT:',issue)
    if story.get('draft'):print('DRAFT · confirm cast, cue meaning, blocking and timing before removing draft.')
    return plan,dest


def proof_sheet(dest, numbers,cols=4):
    from PIL import Image, ImageDraw, ImageFont
    cols=min(cols,len(numbers))
    sheet=Image.new("RGB",(24+cols*284,32+((len(numbers)+cols-1)//cols)*516),"#101524")
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("fonts/Montserrat-Bold.ttf",15)
    for i,n in enumerate(numbers):
        x,y=20+i%cols*284,18+i//cols*516
        with Image.open(dest/f"preview/{n:06d}.png") as im:
            sheet.paste(im.convert("RGB").resize((270,480),Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+485),f"F{n:04d}    {(n-1)/30:05.2f}s",font=font,fill="#ffdb75")
    sheet.save(dest/"sheet.jpg",quality=94,subsampling=0)
    print("Stills:",dest/"sheet.jpg")


def blender(args,plan,dest):
    executable=os.environ.get("BLENDER","blender")
    require(shutil.which(executable),"Set BLENDER to the Blender executable (4.5 LTS or newer)")
    device=args.device or ("gpu" if args.mode in ("preview","frames") else "cpu")
    if args.mode in ('preview','frames'):require(device=='gpu','Use the selected GPU render session')
    # A caller can set cwd without changing $PWD. Blender resolves relative scripts via $PWD.
    cmd=[executable,"-b","--factory-startup","--disable-autoexec","--python-exit-code","1","-P",str(ROOT/"film.py"),
         "--",args.mode,str(dest.resolve()),"--device",device]
    if args.mode=='frames':
        from workers import assignment
        assignment(plan,dest,args.worker,args.span)
        if args.worker:cmd+=['--worker',args.worker]
        if args.span:cmd+=['--range',args.span]
    if args.mode=="preview":
        if args.select:numbers=sorted({int(n) for n in args.select.split(",")})
        elif plan.get('cut_mode')=='word':
            a,b=plan['preview_range']
            numbers=sorted({a,(a+b)//2,b})
        else:
            numbers=sorted({f for shot in plan["shots"] for f in (shot["f"],shot["hit"],shot["stop"]-1)})
        require(min(numbers)>0 and max(numbers)<=plan["frames"] and args.samples>0,"Bad preview request")
        cmd+=["--select",",".join(map(str,numbers)),"--width",str(args.width),"--samples",str(args.samples)]
    lock=Path("out/.blender.lock")
    try:
        fp=lock.open("x")
    except FileExistsError:
        raise ValueError(f"Project locked by PID {lock.read_text()}; verify that process before clearing a stale lock.")
    try:
        with fp:
            fp.write(str(os.getpid()))
        subprocess.run(cmd,check=True,cwd=ROOT,env=dict(os.environ,PWD=str(ROOT)))
    finally:
        lock.unlink(missing_ok=True)
    if args.mode=="preview":
        proof_sheet(dest,numbers)
    if args.mode=="bake":
        version=subprocess.check_output([executable,'--version'],text=True).splitlines()[0].split()[1]
        stamp=dict(revision=plan['revision'],sha256=voice.sha(dest/'scene.blend'),blender=version)
        if plan.get('cut_mode')=='word':
            stamp['word_proof_sha256']=voice.sha(dest/'word-proof.json')
        write(dest/'bake.json',stamp)


def main():
    os.chdir(ROOT)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("doctor","prompts","align","plan","check","bake","preview","frames","finish","verify","catalog",
                                        "bundle","motion","review-motion","lipcheck"))
    parser.add_argument("--select",help="preview: comma-separated 1-based frames")
    parser.add_argument("--width",type=int,choices=[270,360,540,720,864,1080],default=864)
    parser.add_argument("--range",dest="span",help="motion, bundle or frames: inclusive source range, e.g. 38:52")
    parser.add_argument("--worker",help="frames only: separate account folder, e.g. acct-2; requires --range")
    parser.add_argument("--workers",type=int,default=1,help="bundle: one numbered notebook per live preview GPU")
    parser.add_argument("--input",type=Path,help="review-motion: matching result ZIP or folder of numbered worker ZIPs")
    parser.add_argument("--samples",type=int,default=24,help="preview only")
    parser.add_argument("--device",choices=("cpu","gpu"))
    parser.add_argument("--transcript",help="align: optional ordered ASR word JSON array")
    parser.add_argument("--model",default="small")
    args=parser.parse_args()
    if args.span is not None:require(args.mode in ('frames','bundle','motion') and args.span,'Use --range with frames, bundle or motion')
    if args.worker is not None:require(args.mode=='frames','Use --worker with frames')
    if args.workers!=1:require(args.mode=='bundle' and 2<=args.workers<=150,'Use --workers with bundle and a valid GPU count')
    if args.select is not None:require(args.mode=='preview','Use --select with preview; use --range for master frames')
    if args.mode=="doctor":
        import importlib.util
        for tool in (os.environ.get("BLENDER","blender"),"ffmpeg","ffprobe"):
            require(shutil.which(tool),f"Install {tool}")
            print(subprocess.check_output([tool,"--version" if "blender" in tool.lower() else "-version"],text=True).splitlines()[0])
        for mod in ("PIL","faster_whisper"):
            print(mod,"found" if importlib.util.find_spec(mod) else "optional dependency missing")
        return
    if args.mode=="catalog":
        import deepu,npc
        print('Deepu D:',', '.join(deepu.catalog()))
        print('Neutral NPC parts:',len(npc.catalog()),'· look: natural · EEVEE Next · 24 samples')
        from direct import ACTIONS,FACES,SETS,POSE
        from roles import ROLES
        from gestures import LOOPS
        from business import KINDS
        from motion_fx import KINDS as MOTION_FX
        print("Motion FX:",", ".join(MOTION_FX))
        print("Angles:",", ".join(ANGLES),"\nMoves:",", ".join(MOVES))
        for label,items in [('Actions',ACTIONS),('Loops',LOOPS),('Channels',POSE),('Faces',FACES),('Environments',SETS),('Roles',ROLES),('Props',KINDS)]:
            print(f'{label} ({len(items)}):',', '.join(sorted(items)))
        return
    story=load("story.json")
    if args.mode=='prompts':
        import scene_prompts
        if Path('source-lines.json').is_file():
            require(load('source-lines.json')==[b['line'] for b in story['beats']],
                    'Script changed: reconcile the approved source lines before writing prompts')
        path,missing=scene_prompts.write_draft(story,ROOT)
        print('Scene prompts:',path,'· needs writing:',missing)
        return
    if args.mode=="align":
        voice.align(story,args.transcript,args.model)
        return
    plan,dest=prepare(story)
    if args.mode in ('check','bake') and not story.get('demo'):
        require(plan['cut_mode']=='word','Use cut_mode:word and write the scene prompts before the Blender build')
        require(not load(dest/'pace.json')['scene_prompts']['needs_writing'],
                'Write missing scene prompts in story.json before the Blender build')
    if args.mode in ('bundle','motion','preview') and not story.get('demo'):
        require(plan['cut_mode']=='word' and plan['master_ready'],
                'Lock the voice and resolve direction and word coverage before spending GPU time')
    if args.mode=="lipcheck":
        from lipcheck import audit
        report=audit(story,plan,dest)
        print('Lip timing:',dest/'lip-sync.json',report['summary'])
        return
    if args.mode in ('bundle','motion'):
        import motion,preview_colab
        require(args.device!='cpu','Motion previews require the chosen GPU runtime')
        if args.mode=='motion':require(args.device=='gpu','Use motion --device gpu on the approved render machine')
        require(1<=args.samples<=256,'Preview samples: 1–256')
        # A fresh Blender save can change the packed bytes even for identical inputs.
        # Retain a verified bake across range requests and resume invocations.
        scene=dest/'scene.blend'
        stamp=dest/'bake.json'
        baked=load(stamp) if stamp.is_file() else {}
        valid_evidence=plan.get('cut_mode')!='word' or ((dest/'word-proof.json').is_file() and
                       baked.get('word_proof_sha256')==voice.sha(dest/'word-proof.json'))
        if (valid_evidence and scene.is_file() and baked.get('revision')==plan['revision'] and baked.get('blender') in motion.VERSIONS
                and baked.get('sha256')==voice.sha(scene)):
            print('Reusing verified packed scene:',scene)
        else:
            blender(argparse.Namespace(mode='bake',device='cpu'),plan,dest)
        req=motion.request(dest,plan,args.width,args.samples,args.span)
        package=motion.pack(dest,req)
        notebooks=preview_colab.notebooks(dest,req,args.workers)
        print('Motion input:',package,'· Colab:',notebooks)
        if args.mode=='bundle':return
        args.input=motion.run(package,dest/'motion',os.environ.get('BLENDER','blender'))
        args.mode='review-motion'
    if args.mode=='review-motion':
        from screening import accept
        require(args.input and (args.input.is_file() or args.input.is_dir()),'Specify the result ZIP or worker folder with --input')
        accept(args.input,dest,plan,story)
        return
    if args.mode in ("frames","finish"):
        require(plan["master_ready"],"Master blocked: lock a real voice, resolve direction flags, author shot and word cues and clear demo/draft.")
        review=load(dest/"review.json") if (dest/"review.json").is_file() else {}
        if args.mode=='frames':
            from pace import signoff
            signoff(plan,dest,review)
    if args.mode=="finish":
        master.finish(story,plan,dest)
    elif args.mode=="verify":
        report=master.verify(dest/"master.mp4",plan)
        require(report==load(dest/"verification.json"),"Master differs from original export")
        print(report)
    elif args.mode!="plan":
        blender(args,plan,dest)


if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,FileNotFoundError,subprocess.CalledProcessError) as e:
        raise SystemExit(f"STOP: {e}") from e
