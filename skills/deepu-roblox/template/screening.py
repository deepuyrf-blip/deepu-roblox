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
from direct import require,write

def timestamps(points,count,fps):
    require(len(points)==count,'Unexpected number of decoded pictures')
    for i,value in enumerate(points):
        require(abs(float(value)-i/fps)<.0015,f'Bad frame timestamp at picture {i+1}')

def probe(path,size,count,fps=30):
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams',
        '-show_frames','-show_entries','stream=width,height,avg_frame_rate,duration:frame=best_effort_timestamp_time',
        '-of','json',str(path)]))
    require(len(stream.get('streams',[]))==1,'Expected one picture track')
    v=stream['streams'][0]
    require([v['width'],v['height']]==list(size) and Fraction(v['avg_frame_rate'])==fps,'Unexpected video size/fps')
    require(abs(float(v['duration'])-count/fps)<.01,'Unexpected picture duration')
    timestamps([f['best_effort_timestamp_time'] for f in stream['frames']],count,fps)

def inspect_frames(raw,count,first,cuts):
    # These are review hints. Slow movement, night and deliberate holds need a human decision.
    stride=90*160
    require(len(raw)==count*stride,'Incomplete picture decode')
    prev=None
    holds=[];dark=[];white=[];jumps=[];start=None
    for i in range(count):
        frame=first+i
        y=raw[i*stride:(i+1)*stride]
        if max(y)<14:dark.append(frame)
        if min(y)>242:white.append(frame)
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
    return dict(dark=dark,white=white,holds=holds,abrupt_changes=jumps)

def screen(path,size,count,first,cuts):
    probe(path,size,count)
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-map','0:v:0','-an',
        '-vf','scale=90:160:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-'])
    return inspect_frames(raw,count,first,set(cuts))

def provenance(report,dest,plan):
    req=motion.validate(report['request'])
    job=motion.job_id(req)
    require(job==report['job'] and req['revision']==plan['revision'],'Wrong preview revision or request')
    original=dest/('motion-'+job[:16]+'.json')
    require(original.is_file() and motion.load(original)==req,'Unknown motion bundle: use its original project')
    require((dest/'scene.blend').is_file() and motion.digest(dest/'scene.blend')==req['blend_sha256'],
            'Packed Blender scene changed. Use the matching original scene for review.')
    require(req['cuts']==[s['f'] for s in plan['shots']] and req['total']==plan['frames'],'Timeline changed')
    require(report['buffer']==[req['width'],req['width']*16//9],'Preview buffer mismatch')
    require(req['engine']==plan.get('engine','cycles'),'Project engine changed')
    if req['engine']=='eevee':
        require(report.get('denoiser')=='TAA' and report.get('quality')==req['samples'],'Unexpected EEVEE sample count')
        require(re.fullmatch(r'EEVEE: .+',report['backend']),'Expected the EEVEE GPU report')
    else:
        require(report.get('denoiser')=='OPENIMAGEDENOISE' and report.get('quality')=='BALANCED','Unexpected denoise settings')
        require(re.fullmatch(r'(OPTIX|CUDA|HIP|ONEAPI|METAL): .+',report['backend']),'Expected a reported Cycles GPU')
    hashes=report['source_hashes']
    n=req['end']-req['start']+1
    require(set(hashes)=={str(i) for i in range(req['start'],req['end']+1)} and
            all(re.fullmatch('[a-f0-9]{64}',x) for x in hashes.values()),'Missing source frame hashes')
    require(type(report['resumed'])==int and 0<=report['resumed']<=n and len(report['frame_seconds'])==n-report['resumed']
            and all(math.isfinite(t) and t>=0 for t in report['frame_seconds']),'Incomplete GPU timing report')
    return req

def accept(archive,dest,plan):
    with ZipFile(archive) as z,tempfile.TemporaryDirectory(dir=dest) as tmp:
        require(sorted(z.namelist())==['preview.mp4','render.json'],'Select a preview result ZIP')
        require(z.getinfo('render.json').file_size<=128*2**20 and z.getinfo('preview.mp4').file_size<2**32,'Oversize result')
        report=json.loads(z.read('render.json'))
        req=provenance(report,dest,plan)
        movie=Path(tmp)/'preview.mp4'
        with z.open('preview.mp4') as src,movie.open('wb') as out:shutil.copyfileobj(src,out)
        require(motion.digest(movie)==report['video_sha256'],'Preview hash mismatch')
        report['review']=screen(movie,report['buffer'],req['end']-req['start']+1,req['start'],req['cuts'])
        folder=dest/('review-'+report['job'][:16])
        folder.mkdir(exist_ok=True)
        movie.replace(folder/'preview.mp4')
        write(folder/'screening.json',report)
        print('Decoded:',folder/'preview.mp4',report['backend'],report['review'])
        return folder,report
