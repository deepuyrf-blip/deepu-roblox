"""Word titles, timed Foley and original narration. Feed only Blender-rendered frames."""
from fractions import Fraction
import json
import math
import wave
from pathlib import Path
import re
import subprocess
from direct import FPS, load, require, write
from voice import sha

# Measured transient or accent, in milliseconds from the start of the bundled WAV.
# Key by content: a replacement file with the same name must never inherit the offset.
ACCENTS={
    '3283800de7159d7f553cda82be67ba827c45597a9fc0456d065b398aae47e689':113.4,
    '7521b89da4e83ab2261dc832c290c09b3ee1f0e318f2382f95515deb33a31001':76.3,
    'daaecfd0e2c89753db849df0801e68000e17cb647fd2036ff20b580bd73e75de':48.2,
    '41d5c2e479ac6b085913c88636a170495b8d3f86836e142c6c78dfaa50f17119':102.,
    '172bc1e0402702f87319ba8273b6768b476364a04248aeb8dbcd1a7c65c43798':665.,
    'eb534f97f5fdfe7300b94a32824815f779c2027f0cfe05d3a6522d28711bf430':65.9,
    '080d22354f10fb1fa40f3ef6c39de45152abf2746d097e4368040648be09f5b5':80.4,
    'c1de39cd344542c7263f19ef91fcc65fd1b4867d335c178726079ead236e1463':19.2,
    'c4a34d42658098a143ee17e75e5c1fe576b5dad12bf1f17b4d9879f9ff090001':96.,
    'ef3171d43add0b7c016cf00dfe531f3ce635f61f4f4ef06e181f5912efb3294e':81.,
    '6394c5ad8f07b149751cf96b8825539d458e2f3c22bd8bbbe60468d1edde5ed1':116.,
}

def accent(event,default,duration):
    ms=event.get('sync_ms',default)
    require(type(ms) in (float,int) and math.isfinite(ms) and 0<=ms<duration*1000,
            'The sync_ms marker must be inside the effect')
    offset=round(ms*48)
    frame=event['frame']
    shift=(frame-1)*(48000//FPS)-offset
    return dict(effect=event['effect'],frame=frame,accent_sample=offset,
                delay_samples=max(0,shift),trim_samples=max(0,-shift))

def cue_points(events):
    """Validate markers during planning, before any GPU work, and again on mix."""
    info={}
    points=[]
    for event in events:
        effect=event['effect']
        if effect not in info:
            path=Path('audio/sfx-kit')/(effect+'.wav')
            try:
                with wave.open(str(path),'rb') as sound:
                    duration=sound.getnframes()/sound.getframerate()
            except wave.Error:
                # Some user-supplied floating-point WAVs need FFmpeg.
                duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries',
                    'format=duration','-of','default=nw=1:nk=1',str(path)]))
            info[effect]=(ACCENTS.get(sha(path),0),duration)
        points.append(accent(event,*info[effect]))
    return points


def ass_time(frame):
    # libass evaluates in ms: floor a frame onset to the preceding centisecond.
    cs=(frame-1)*100//FPS
    return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"


def captions(dest,plan):
    lines=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920",
           "ScaledBorderAndShadow: yes","WrapStyle: 2","[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: Main,Montserrat,108,&H0048EDFF,&H00FFFFFF,&H00241417,&H70000000,-1,0,0,0,100,100,0,0,1,7,4,2,55,55,385,1",
           "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for w in plan["words"]:
        token=w["word"]
        require(not re.search(r"[{}\\\r\n]",token),"Escape ASS control characters in caption handler")
        font = r"\fnNoto Sans Devanagari" if re.search("[\u0900-\u097f]",token) else ""
        size=min(108, int(1410/max(1,len(token))))
        text="{"+font+rf"\fs{size}"+"}"+token
        lines.append(f'Dialogue: 0,{ass_time(w["f"])},{ass_time(w["stop"])},Main,,0,0,0,,{text}')
    (dest/"captions.ass").write_text("\n".join(lines)+"\n",encoding="utf-8")


def mix(story,plan,dest):
    """Sidechain-duck the bed; reuse effect files via independent delayed branches."""
    cmd=["ffmpeg","-nostdin","-v","error","-y","-i",story["voice"]]
    graph=[]
    beds=list(story.get('score',[]))
    if story.get('music'):beds.insert(0,dict(file=story['music'],volume=.12,fade=.15))
    original="[0:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS"
    graph.append(original+(",asplit=2[vo][key]" if beds else "[vo]"))
    streams=["[vo]"]
    inputs=1
    for j,item in enumerate(beds):
        start=item.get('start',0.)
        end=item.get('end',plan['duration'])
        vol=item.get('volume',.12)
        fade=min(item.get('fade',.25),(end-start)/2)
        require(0<=start<end<=plan['duration'] and 0<=vol<=1 and fade>=0,'Check score start/end, gain and fade')
        # Loop the bounded audio buffer inside the graph. Multiple looping input
        # demuxers can deadlock at EOF on FFmpeg 6.0 even after the mix is written.
        length=round(end*48000)-round(start*48000)
        require(0<length<=2147483647,'Score interval outside the supported sample range')
        cmd+=["-i",item['file']]
        edge=f",afade=t=in:d={fade},afade=t=out:st={end-start-fade}:d={fade}" if fade else ""
        graph.append(f"[{inputs}:a:0]aresample=48000,aloop=loop=-1:size={length},atrim=end_sample={length},"
                     f"asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,volume={float(vol)}{edge},"
                     f"adelay={round(start*48000)}S:all=1[b{j}]")
        inputs+=1
    if beds:
        # A cue can stop before the narrator. Feed silence until both streams end
        # so sidechaincompress drains the key instead of stalling the voice split.
        samples=round(plan['duration']*48000)
        graph.append(''.join(f'[b{j}]' for j in range(len(beds)))+
                     f"amix=inputs={len(beds)}:duration=longest:normalize=0,apad=whole_len={samples}[bed]")
        graph.append("[bed][key]sidechaincompress=threshold=0.027:ratio=6:attack=12:release=250[low]")
        streams.append("[low]")
    events=plan["sfx"]
    points=cue_points(events)
    for effect in sorted({e["effect"] for e in events}):
        path=Path('audio/sfx-kit')/(effect+'.wav')
        cmd+=["-i",str(path)]
        which=[i for i,e in enumerate(events) if e["effect"]==effect]
        split="".join(f"[e{i}]" for i in which)
        graph.append(f"[{inputs}:a]aresample=48000,asplit={len(which)}{split}")
        for i in which:
            cue=points[i]
            before=cue['trim_samples']
            shift=cue['delay_samples']
            graph.append(f"[e{i}]atrim=start_sample={before},asetpts=PTS-STARTPTS,volume={float(events[i].get('volume',.15))},adelay={shift}S:all=1[fx{i}]")
            streams.append(f"[fx{i}]")
        inputs+=1
    graph.append("".join(streams)+f"amix=inputs={len(streams)}:duration=first:normalize=0,alimiter=limit=0.92:level=false:latency=true,apad,atrim=end_sample={int(round(plan['duration']*48000))}[mix]")
    graph_path=dest/"mix.filter"
    graph_path.write_text(";\n".join(graph),encoding="utf-8")
    cmd+=["-filter_complex_script",str(graph_path),"-map","[mix]","-ar","48000","-c:a","pcm_s24le",str(dest/"mix.wav")]
    subprocess.run(cmd,check=True,timeout=max(60,plan['duration']*3))
    write(dest/'mix-cues.json',dict(sample_rate=48000,effects=points))


def preflight(dest,plan,request=None):
    from workers import collect,approved_config
    collect(dest,plan,request)
    checkpoint=load(dest/"frames/checkpoint.json")
    require(checkpoint["config"][0]==plan["revision"],"Wrong frame revision")
    if plan.get('cut_mode')=='word':
        approved_config(checkpoint['config'],plan,request)
        require(set(checkpoint['hashes'])=={str(i) for i in range(1,plan['frames']+1)},
                'Check source frame coverage against the approved timeline')
        duplicates=[i for i in range(2,plan['frames']+1)
                    if checkpoint['hashes'][str(i)]==checkpoint['hashes'][str(i-1)]]
        require(not duplicates,'Identical source pictures at frames '+str(duplicates[:10]))
    require(not (dest/'frames'/f"{plan['frames']+1:06d}.png").exists(),'Unexpected frame after the approved timeline')
    for i in range(1,plan["frames"]+1):
        path=dest/f"frames/{i:06d}.png"
        require(path.exists() and sha(path)==checkpoint["hashes"].get(str(i)),f"Missing/corrupt frame {i}")
        with path.open("rb") as fp:
            h=fp.read(24)
        require(h[:8]==b"\x89PNG\r\n\x1a\n" and int.from_bytes(h[16:20],"big")==1080
                and int.from_bytes(h[20:24],"big")==1920,f"Non-native buffer {i}")


def verify(path,plan):
    probe=subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",str(path)])
    tracks=json.loads(probe)["streams"]
    v=next(t for t in tracks if t["codec_type"]=="video")
    a=next(t for t in tracks if t["codec_type"]=="audio")
    require((v["width"],v["height"],Fraction(v["avg_frame_rate"]),int(v["nb_read_frames"]))==
            (1080,1920,FPS,plan["frames"]),"Video size, fps or frame count failed")
    require(abs(float(a["duration"])-plan["duration"])<.04 and abs(float(v["duration"])-plan["frames"]/FPS)<.01,
            "Audio/video duration mismatch")
    for stream in (a,v):
        require(abs(float(stream["start_time"]))<.02,"Track start offset")
    subprocess.run(["ffmpeg","-v","error","-xerror","-nostdin","-i",str(path),"-map","0:v","-map","0:a","-f","null","-"],check=True)
    from screening import screen
    review=screen(path,[1080,1920],plan['frames'],1,[s['f'] for s in plan['shots']],plan.get('cut_mode')=='word')
    require(not review.get('identical_frames'),'Repeated decoded master pictures: '+str(review.get('identical_frames',[])[:10]))
    return dict(sha256=sha(path),audio=a["duration"],video=v["duration"],frames=plan["frames"],fps=FPS,revision=plan["revision"],
                picture_review=review)


def finish(story,plan,dest):
    from pace import signoff
    req=signoff(plan,dest,load(dest/'review.json'))
    preflight(dest,plan,req)
    require(sha(story['voice'])==plan['voice_sha256'],'Voice changed before export')
    mix(story,plan,dest)
    require(sha(story['voice'])==plan['voice_sha256'],'Voice changed during export')
    temp=dest/"pending.mp4"
    cmd=["ffmpeg","-nostdin","-y","-v","error","-framerate",str(FPS),"-start_number","1","-i",str(dest/"frames/%06d.png"),
         "-i",str(dest/"mix.wav"),"-map","0:v:0","-map","1:a:0"]
    if story.get("captions",True):
        cmd+=["-vf",f"ass={dest.as_posix()}/captions.ass:fontsdir=fonts:shaping=complex"]
    cmd+=["-c:v","libx264","-crf","16","-preset","medium","-pix_fmt","yuv420p","-c:a","aac",
          "-b:a","192k","-movflags","+faststart",str(temp)]
    subprocess.run(cmd,check=True)
    report=verify(temp,plan)
    temp.replace(dest/"master.mp4")
    write(dest/"verification.json",report)
    print("Decoded and measured:",dest/"master.mp4",report)
