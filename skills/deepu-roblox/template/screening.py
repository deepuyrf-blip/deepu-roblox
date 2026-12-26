"""Validate preview provenance, timestamps and decoded picture content before review."""
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile
import json
import math
import re
import shutil
import subprocess
import tempfile
import motion
from direct import FPS,require,write

def timestamps(points,count,fps):
    require(len(points)==count,'Unexpected number of decoded pictures')
    for i,value in enumerate(points):
        require(math.isfinite(float(value)) and abs(float(value)-i/fps)<.0015,f'Bad frame timestamp at picture {i+1}')

def probe(path,size,count,fps=30):
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams',
        '-show_frames','-show_entries','stream=width,height,avg_frame_rate,duration:frame=best_effort_timestamp_time',
        '-of','json',str(path)]))
    require(len(stream.get('streams',[]))==1,'Expected one picture track')
    v=stream['streams'][0]
    require([v['width'],v['height']]==list(size) and Fraction(v['avg_frame_rate'])==fps,'Unexpected video size/fps')
    require(abs(float(v['duration'])-count/fps)<.01,'Unexpected picture duration')
    timestamps([f['best_effort_timestamp_time'] for f in stream['frames']],count,fps)

def inspect_frames(raw,count,first,cuts,word_cuts=False):
    # These are review hints. Slow movement, night and deliberate holds need a human decision.
    stride=90*160
    require(len(raw)==count*stride,'Incomplete picture decode')
    prev=None
    holds=[];dark=[];white=[];jumps=[];start=None
    missed=[];flashes=[];duplicates=[];prev_mean=None
    for i in range(count):
        frame=first+i
        y=raw[i*stride:(i+1)*stride]
        if max(y)<14:dark.append(frame)
        if min(y)>242:white.append(frame)
        if word_cuts:
            mean=sum(y)/stride
            if prev is not None and y==prev:duplicates.append(frame)
            if prev is not None and frame in cuts:
                if sum(abs(a-b) for a,b in zip(prev,y))/stride<.5:missed.append(frame)
                if abs(mean-prev_mean)>72:flashes.append(frame)
            prev_mean=mean
        if prev is not None and frame not in cuts:
            delta=sum(abs(a-b) for a,b in zip(prev,y))/stride
            if delta>55:jumps.append(frame)
            if delta<.15:
                if start is None:start=frame-1
            elif start is not None:
                if frame-start>=8:holds.append([start,frame-1])
                start=None
        elif start is not None:
            if frame-start>=8:holds.append([start,frame-1])
            start=None
        prev=y
    if start is not None and first+count-start>=8:holds.append([start,first+count-1])
    review=dict(dark=dark,white=white,holds=holds,abrupt_changes=jumps)
    if word_cuts:review.update(weak_word_cuts=missed,brightness_jumps=flashes,identical_frames=duplicates)
    return review

def screen(path,size,count,first,cuts,word_cuts=False):
    probe(path,size,count)
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-map','0:v:0','-an',
        '-vf','scale=90:160:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-'])
    findings=inspect_frames(raw,count,first,set(cuts),word_cuts)
    if findings.get('identical_frames'):
        # Small movements can disappear in a luma thumbnail. Block only
        # confirmed repeats of the complete decoded picture, including colour.
        hashes=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),
                '-map','0:v:0','-an','-fps_mode','passthrough','-f','framehash','-hash','sha256','-'],text=True)
        images=[r.split(',')[-1].strip() for r in hashes.splitlines() if r and not r.startswith('#')]
        require(len(images)==count,'Incomplete decoded frame hash report')
        findings['identical_frames']=[i+first for i in range(1,count) if images[i-1]==images[i]]
    return findings

def receipts(report,req,word_cuts):
    """Validate both a whole preview and any single worker's slice."""
    require(report['request']==req and report['job']==motion.job_id(req),'Mismatched preview receipt')
    require(report['buffer']==[req['width'],req['width']*16//9],'Preview buffer mismatch')
    if req['engine']=='eevee':
        require(report.get('denoiser')=='TAA' and report.get('quality')==req['samples'],'Unexpected EEVEE sample count')
        require(re.fullmatch(r'EEVEE: .+',report['backend']),'Expected the EEVEE GPU report')
    else:
        require(report.get('denoiser')=='OPENIMAGEDENOISE' and report.get('quality')=='BALANCED','Unexpected denoise settings')
        require(not word_cuts or report.get('oidn_gpu') is True,'Missing Cycles GPU denoising confirmation')
        require(re.fullmatch(r'(OPTIX|CUDA|HIP|ONEAPI|METAL): .+',report['backend']),'Expected a reported Cycles GPU')
    hashes=report['source_hashes']
    n=req['end']-req['start']+1
    require(set(hashes)=={str(i) for i in range(req['start'],req['end']+1)} and
            all(re.fullmatch('[a-f0-9]{64}',x) for x in hashes.values()),'Missing source frame hashes')
    if word_cuts:
        require(all(hashes[str(i-1)]!=hashes[str(i)] for i in range(req['start']+1,req['end']+1)),
                'Duplicate source frame in the moving preview')
    require(type(report['resumed'])==int and 0<=report['resumed']<=n and len(report['frame_seconds'])==n-report['resumed']
            and all(math.isfinite(t) and t>=0 for t in report['frame_seconds']),'Incomplete GPU timing report')


def match_project(req,dest,plan):
    job=motion.job_id(req)
    require(req['revision']==plan['revision'],'Wrong preview revision or request')
    original=dest/('motion-'+job[:16]+'.json')
    require(original.is_file() and motion.load(original)==req,'Unknown motion bundle: use its original project')
    require((dest/'scene.blend').is_file() and motion.digest(dest/'scene.blend')==req['blend_sha256'],
            'Packed Blender scene changed. Use the matching original scene for review.')
    require(req['cuts']==[s['f'] for s in plan['shots']] and req['total']==plan['frames'],'Timeline changed')
    require(req['engine']==plan.get('engine','cycles'),'Project engine changed')


def provenance(report,dest,plan):
    req=motion.validate(report['request'])
    match_project(req,dest,plan)
    words=plan.get('cut_mode')=='word'
    receipts(report,req,words)
    if 'workers' in report:
        parts=report['workers']
        require(isinstance(parts,list) and len(parts)>=2,'Missing preview workers')
        for i,child in enumerate(parts,1):
            sub=motion.part_request(req,(i,len(parts)))
            receipts(child,sub,words)
            require(all(report['source_hashes'][k]==h for k,h in child['source_hashes'].items()),
                    'Worker frame hashes differ from merged preview')
        require(report['resumed']==sum(p['resumed'] for p in parts) and
                report['frame_seconds']==[v for p in parts for v in p['frame_seconds']],
                'Merged timing differs from worker receipts')
    return req


def read_part(z,folder,dest,plan,*,expected=None,workers=None,count=None):
    """Verify an account's result immediately, even while the other GPUs work."""
    from PIL import Image
    require('render.json' in z.namelist() and z.getinfo('render.json').file_size<=4*2**20,
            'Missing or oversized worker receipt')
    report=json.loads(z.read('render.json'))
    require('part' in report and 'parent' in report,'Select numbered preview parts only')
    part=report.pop('part')
    require(isinstance(part,list) and len(part)==2 and (count is None or part[1]==count),'Missing preview worker')
    full=motion.validate(report.pop('parent'))
    sub=motion.part_request(full,part)
    if expected is None:match_project(full,dest,plan)
    else:require(full==expected,'Mixed worker scenes or settings')
    index=part[0]
    require(workers is None or index not in workers,'Duplicate preview worker')
    receipts(report,sub,plan.get('cut_mode')=='word')
    names=[f'{f:06d}.png' for f in range(sub['start'],sub['end']+1)]
    require(sorted(z.namelist())==sorted(['render.json',*names]),'Unexpected worker frame members')
    for f,name in enumerate(names,sub['start']):
        require(z.getinfo(name).file_size<=full['width']**2*10,'Oversize preview frame')
        target=folder/name
        with z.open(name) as src,target.open('xb') as out:shutil.copyfileobj(src,out)
        require(motion.good_png(target,report['buffer'],report['source_hashes'][str(f)]),
                f'acct-{index}: corrupt preview frame {f}')
        # A matching hash cannot establish that a GPU wrote a decodable file.
        with Image.open(target) as image:
            require(image.format=='PNG' and image.mode=='RGB',f'acct-{index}: incorrect image format at F{f}')
            image.load()
    print(f'acct-{index}: {len(names)}/{len(names)} verified, F{sub["start"]}–{sub["end"]}')
    return full,index,report


def assemble(source,folder,dest,plan):
    """Read only expected PNG members. Verify each slice before one ordered encode."""
    paths=sorted(source.glob('*.zip'))
    require(2<=len(paths)<=150,'Use a clean folder with all of the preview worker ZIPs')
    workers={}
    full=None
    for path in paths:
        with ZipFile(path) as z:
            full,index,report=read_part(z,folder,dest,plan,expected=full,workers=workers,count=len(paths))
            workers[index]=report
    ordered=[workers[i] for i in range(1,len(workers)+1)]
    summary={k:ordered[0][k] for k in ('denoiser','quality','buffer','backend','oidn_gpu') if k in ordered[0]}
    summary.update(request=full,job=motion.job_id(full),workers=ordered,
                   resumed=sum(r['resumed'] for r in ordered),
                   frame_seconds=[v for r in ordered for v in r['frame_seconds']],
                   source_hashes={k:h for r in ordered for k,h in r['source_hashes'].items()})
    provenance(summary,dest,plan)
    return motion.encode(folder,summary)

def with_sound(folder,report,story,plan):
    """Match clean preview frames to the local recording and mix at exact 48 kHz samples."""
    import master
    req=report['request']
    require(motion.digest(story['voice'])==plan['voice_sha256'],'Original recording changed since planning')
    start=(req['start']-1)*48000//FPS
    stop=min(req['end']*48000//FPS,round(plan['duration']*48000))
    require(stop>start,'Missing sound for this frame range')
    out=folder/'watch.mp4'
    # Keep recording and music out of the render bundle. Cut *after* mixing so
    # effect tails, bed ducking and pauses at the first selected frame survive.
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        master.mix(story,plan,Path(tmp))
        subprocess.run(['ffmpeg','-y','-v','error','-xerror','-nostdin','-i',str(folder/'preview.mp4'),
            '-i',str(Path(tmp)/'mix.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy',
            '-af',f'atrim=start_sample={start}:end_sample={stop},asetpts=PTS-STARTPTS',
            '-ar','48000','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)],check=True)
    probe(out,report['buffer'],req['end']-req['start']+1)
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
           '-show_entries','stream=sample_rate,start_time,duration','-of','json',str(out)]))['streams']
    require(len(stream)==1 and int(stream[0]['sample_rate'])==48000 and abs(float(stream[0]['start_time']))<.002
            and abs(float(stream[0]['duration'])-(stop-start)/48000)<.003,'Preview sound out of sync')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(out),'-map','0:a:0','-f','null','-'],check=True)
    require(motion.digest(story['voice'])==plan['voice_sha256'],'Original recording changed during preview mix')
    return dict(sha256=motion.digest(out),voice_sha256=plan['voice_sha256'],
                rate=48000,first_sample=start,stop_sample=stop)


def accept(archive,dest,plan,story=None):
    if Path(archive).is_dir():
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            combined=assemble(Path(archive),Path(tmp),dest,plan)
            return accept(combined,dest,plan,story)
    with ZipFile(archive) as z,tempfile.TemporaryDirectory(dir=dest) as tmp:
        if 'preview.mp4' not in z.namelist() and 'render.json' in z.namelist():
            _,index,part=read_part(z,Path(tmp),dest,plan)
            print(f'Disconnect acct-{index} now. Keep this ZIP and review the full folder after all parts arrive.')
            return None,part
        require(sorted(z.namelist())==['preview.mp4','render.json'],'Select a preview result ZIP')
        require(z.getinfo('render.json').file_size<=128*2**20 and z.getinfo('preview.mp4').file_size<2**32,'Oversize result')
        report=json.loads(z.read('render.json'))
        req=provenance(report,dest,plan)
        movie=Path(tmp)/'preview.mp4'
        with z.open('preview.mp4') as src,movie.open('wb') as out:shutil.copyfileobj(src,out)
        require(motion.digest(movie)==report['video_sha256'],'Preview hash mismatch')
        from glide import cuts
        report['review']=screen(movie,report['buffer'],req['end']-req['start']+1,req['start'],cuts(plan),plan.get('cut_mode')=='word')
        report.pop('sound',None)
        if story and story.get('voice') and plan.get('cut_mode')=='word':
            report['sound']=with_sound(Path(tmp),report,story,plan)
        folder=dest/('review-'+report['job'][:16])
        folder.mkdir(exist_ok=True)
        movie.replace(folder/'preview.mp4')
        if 'sound' in report:
            (Path(tmp)/'watch.mp4').replace(folder/'watch.mp4')
            from pace import worksheet
            worksheet(plan,dest,folder.name,report)
            print('Watch with original timing and mix:',folder/'watch.mp4')
        write(folder/'screening.json',report)
        print('Decoded:',folder/'preview.mp4',report['backend'],report['review'])
        return folder,report
