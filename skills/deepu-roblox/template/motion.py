"""Standalone GPU preview runner. The generated notebook contains this exact source.

The two allowed upload members are a packed Blender file and a JSON request.
Master production stays in film.py. Never load scripts from the input archive.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
from zipfile import ZipFile, ZIP_STORED

FPS=30
VERSION='4.5.9'
VERSIONS=(VERSION,'5.2.3')
FORMAT='ast-motion-2'

def check(ok,reason):
    if not ok:raise ValueError(reason)

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as fp:
        for chunk in iter(lambda:fp.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding='utf8'))

def save(path,value):
    tmp=path.with_suffix(path.suffix+'.part')
    tmp.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf8')
    tmp.replace(path)

def validate(r):
    check(r.get('format')==FORMAT and r.get('blender') in VERSIONS and r.get('fps')==FPS,'Wrong preview format, Blender or fps')
    check(r.get('engine') in ('cycles','eevee'),'Unsupported render engine')
    check(set(r)=={'revision','blend_sha256','runner_sha256','format','blender','engine','fps','start','end','total','cuts','width','samples'},
          'Incomplete or unexpected preview options')
    for key,n in [('revision',20),('blend_sha256',64),('runner_sha256',64)]:
        check(re.fullmatch('[0-9a-f]{%s}'%n,r[key]),'Bad '+key)
    check(all(type(r[k])==int for k in ('start','end','total','samples','width')),'Use integer frames, samples and width')
    check(1<=r['start']<=r['end']<=r['total']<=1000000,'Range must be inside this scene')
    check(r['width'] in (270,360,540,720,864,1080) and 1<=r['samples']<=256,'Invalid preview resolution or samples')
    check(isinstance(r['cuts'],list) and r['cuts'] and r['cuts'][0]==1 and
          all(type(f)==int and 1<=f<=r['total'] for f in r['cuts']) and r['cuts']==sorted(set(r['cuts'])),'Bad camera cuts')
    check(r['runner_sha256']==digest(__file__),'Preview runner changed; use the notebook from this project')
    return r

def job_id(request):
    return hashlib.sha256(json.dumps(request,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def ranges(first,last,workers):
    """Even, inclusive ranges. Keep global frame numbers at every boundary."""
    n=last-first+1
    check(type(workers) is int and 1<=workers<=n,'Use one active GPU per range, at most one per frame')
    size,extra=divmod(n,workers)
    out=[]
    for i in range(workers):
        stop=first+size+int(i<extra)
        out.append((first,stop-1))
        first=stop
    return out

def part_request(req,part):
    index,count=part
    check(type(index) is type(count) is int and 1<=index<=count and count>=2 and
          req['end']-req['start']<150,'Invalid preview worker or length')
    a,b=ranges(req['start'],req['end'],count)[index-1]
    return dict(req,start=a,end=b)

def request(dest,plan,width,samples,span=None):
    scene=dest/'scene.blend'
    check(scene.is_file(),'Bake the scene before packaging')
    first,last=plan.get('preview_range',[1,plan['frames']])
    if span:
        check(re.fullmatch(r'\d+:\d+',span),'Use --range START:END (inclusive frame numbers)')
        first,last=map(int,span.split(':'))
    if plan.get('cut_mode')=='word':
        check(last-first+1<=150,'Preview up to five seconds at a time')
        check(len(plan['shots'])==len(plan['words']) and all(
            s['id']==s['first']==s['last']==w['shot']==w['id'] and s['f']==(1 if i==0 else w['f'])
            for i,(s,w) in enumerate(zip(plan['shots'],plan['words']))),'Missing word cameras')
        report=load(dest/'pace-bake.json')
        check(report['revision']==plan['revision'] and not report['errors'] and
              report['camera_keys_checked']==report['performance_rows']==plan['frames'] and
              report['word_proof_sha256']==digest(dest/'word-proof.json'),
              'Bake and verify all word cameras and performance before preview')
        baked=load(dest/'bake.json')
        check(baked['revision']==plan['revision'] and baked['sha256']==digest(scene) and
              baked['word_proof_sha256']==report['word_proof_sha256'],
              'Packed scene changed after the word camera check')
    version=load(dest/'bake.json').get('blender',VERSION) if (dest/'bake.json').is_file() else VERSION
    check(version in VERSIONS,'Use Blender '+ ' or '.join(VERSIONS)+' to bake a Colab bundle')
    return validate(dict(format=FORMAT,blender=version,engine=plan.get('engine','cycles'),fps=FPS,revision=plan['revision'],
                         start=first,end=last,total=plan['frames'],cuts=[s['f'] for s in plan['shots']],
                         width=width,samples=samples,blend_sha256=digest(scene),runner_sha256=digest(__file__)))

def pack(dest,req):
    validate(req)
    scene=dest/'scene.blend'
    check(digest(scene)==req['blend_sha256'],'Scene changed during packaging')
    name='motion-'+job_id(req)[:16]
    tmp=dest/(name+'.part')
    with ZipFile(tmp,'w',compression=ZIP_STORED) as z:
        z.write(scene,'scene.blend')
        z.writestr('request.json',json.dumps(req,sort_keys=True))
    result=dest/(name+'.zip')
    tmp.replace(result)
    save(dest/(name+'.json'),req)
    return result

def extract(archive,root,part=None):
    with ZipFile(archive) as z:
        check(sorted(z.namelist())==['request.json','scene.blend'],'Upload only a motion input ZIP')
        check(z.getinfo('request.json').file_size<=2**20 and z.getinfo('scene.blend').file_size<=2**31,'Oversize input')
        req=validate(json.loads(z.read('request.json')))
        if part:
            req=part_request(req,part)
            root=root/f'acct-{part[0]}'
        dest=root/job_id(req)
        dest.mkdir(parents=True,exist_ok=True)
        scene=dest/'scene.blend'
        if not scene.is_file() or digest(scene)!=req['blend_sha256']:
            tmp=dest/'scene.part'
            with z.open('scene.blend') as src,tmp.open('wb') as out:
                for chunk in iter(lambda:src.read(1<<20),b''):out.write(chunk)
            check(digest(tmp)==req['blend_sha256'],'Upload incomplete or wrong scene')
            tmp.replace(scene)
        save(dest/'request.json',req)
    return dest

def good_png(path,size,expected=None):
    if not path.is_file() or path.stat().st_size<129:return False
    with path.open('rb') as fp:
        h=fp.read(24)
        fp.seek(-12,2)
        if fp.read()!=b'\0\0\0\0IEND\xaeB`\x82':return False
    return (h[:8]==b'\x89PNG\r\n\x1a\n' and h[12:16]==b'IHDR' and
            struct.unpack('>II',h[16:24])==tuple(size) and (expected is None or digest(path)==expected))

def resumable(folder,req,backend):
    path=folder/'checkpoint.json'
    config=dict(job=job_id(req),backend=backend)
    point=load(path) if path.exists() else dict(config=config,hashes={})
    check(point['config']==config,'Different scene, settings or GPU backend; choose a clean preview folder')
    size=(req['width'],req['width']*16//9)
    intact={}
    for f in range(req['start'],req['end']+1):
        sha=point['hashes'].get(str(f))
        if sha and good_png(folder/f'{f:06d}.png',size,sha):intact[str(f)]=sha
    point['hashes']=intact
    return point

def eevee_device():
    """Background Blender has no gpu.platform API. Require a physical NVIDIA EGL provider."""
    import ctypes
    try:
        names=subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip()
        check(names and os.getenv('LIBGL_ALWAYS_SOFTWARE','').lower() not in ('1','true','yes'),'Hardware GL required')
        ctypes.CDLL('libEGL_nvidia.so.0')
        providers=list(Path('/usr/share/glvnd/egl_vendor.d').glob('*nvidia*.json'))
        check(providers,'The selected runtime has no NVIDIA EGL provider')
        os.environ['__EGL_VENDOR_LIBRARY_FILENAMES']=str(providers[0])
        return 'EEVEE: '+', '.join(names.splitlines())
    except (OSError,subprocess.CalledProcessError) as exc:
        raise RuntimeError('EEVEE needs an NVIDIA graphics runtime with EGL; this session cannot render EEVEE.') from exc

def confirm_oidn(scene,prefs):
    """Check Blender's selected GPU capabilities, separately from the render backend."""
    check(callable(getattr(prefs,'has_oidn_gpu_devices',None)) and prefs.has_oidn_gpu_devices(),
          'Selected GPU lacks confirmed OpenImageDenoise acceleration. Check the Blender build and GPU.')
    scene.cycles.device='GPU'
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu=True
    scene.cycles.denoising_quality='BALANCED'
    check(scene.cycles.device=='GPU' and scene.cycles.use_denoising and scene.cycles.denoising_use_gpu and
          scene.cycles.denoiser=='OPENIMAGEDENOISE','GPU denoising settings were not retained')

def gpu(scene,version=VERSION):
    import bpy
    check(bpy.app.version_string.split()[0]==version,'Use Blender '+version+' for this runner')
    if scene.render.engine.startswith('BLENDER_EEVEE'):return eevee_device()
    check(scene.render.engine=='CYCLES','Unsupported motion engine')
    prefs=bpy.context.preferences.addons['cycles'].preferences
    found=False
    for name in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
        try:
            prefs.compute_device_type=name
            prefs.refresh_devices()
            for d in prefs.devices:d.use=d.type==name
            names=[d.name for d in prefs.devices if d.use]
        except (TypeError,RuntimeError):continue
        if names:
            found=True
            if not getattr(prefs,'has_oidn_gpu_devices',lambda:False)():continue
            confirm_oidn(scene,prefs)
            print('AST_DENOISER OIDN GPU supported and enabled',flush=True)
            return name+': '+', '.join(names)
    if found:raise RuntimeError('No selected Cycles GPU supports OpenImageDenoise. Check the runtime before rendering.')
    raise RuntimeError('No Cycles GPU. Check the selected runtime.')

def render(folder):
    import bpy
    req=validate(load(folder/'request.json'))
    scene=bpy.context.scene
    check(digest(bpy.data.filepath)==req['blend_sha256'],'Unexpected loaded scene')
    check(scene.frame_start==1 and scene.frame_end==req['total'] and scene.render.fps==FPS and scene.render.fps_base==1,'Wrong timeline')
    check(sorted(m.frame for m in scene.timeline_markers if m.camera)==req['cuts'],'Wrong camera markers')
    if scene.get('ast_cut_mode')=='word':
        markers=sorted((m.frame,m.camera.get('word_id')) for m in scene.timeline_markers if m.camera)
        check(scene.get('ast_revision')==req['revision'] and
              markers==[(f,i) for i,f in enumerate(req['cuts'],1)],'Wrong revision or word camera order')
    missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file]
    check(not missing,'Pack all images: '+str(missing[:4]))
    eevee=scene.render.engine.startswith('BLENDER_EEVEE')
    check(req['engine']==('eevee' if eevee else 'cycles'),'Packed engine differs from request')
    backend=gpu(scene,req['blender'])
    r=scene.render
    size=(req['width'],req['width']*16//9)
    r.resolution_x,r.resolution_y=size
    r.resolution_percentage=100
    r.use_border=False
    r.use_persistent_data=True
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.compression=14
    if eevee:
        scene.eevee.taa_render_samples=req['samples']
    else:
        scene.cycles.samples=req['samples']
    snapshot=resumable(folder,req,backend)
    intact=snapshot['hashes']
    total=req['end']-req['start']+1
    resumed=len(intact)
    print('AST_GPU',backend,'size',size,'resume',resumed,'of',total,flush=True)
    elapsed=[]
    for frame in range(req['start'],req['end']+1):
        if str(frame) in intact:continue
        start=time.monotonic()
        scene.frame_set(frame)
        cam=max((m for m in scene.timeline_markers if m.camera and m.frame<=frame),key=lambda m:m.frame)
        check(scene.camera==cam.camera,'Inactive camera at frame '+str(frame))
        r.use_motion_blur=frame not in req['cuts'] and frame+1 not in req['cuts'] and frame!=req['total'] and r.motion_blur_shutter>0
        temp=folder/f'.pending-{frame:06d}.png'
        temp.unlink(missing_ok=True)
        r.filepath=str(temp)
        status=bpy.ops.render.render(write_still=True)
        check('FINISHED' in status and good_png(temp,size),'Bad GPU frame '+str(frame))
        dest=folder/f'{frame:06d}.png'
        temp.replace(dest)
        intact[str(frame)]=digest(dest)
        save(folder/'checkpoint.json',snapshot)
        elapsed.append(time.monotonic()-start)
        if len(intact)==math.ceil(total/2):
            save(folder/'halfway.json',snapshot)
            print('AST_HALF',len(intact),flush=True)
        if len(elapsed) in (1,3) or len(elapsed)%10==0 or len(intact)==total:
            window=elapsed[-10:] if len(elapsed)>10 else elapsed[1:] or elapsed
            print('AST_FRAME',frame,'complete',len(intact),'of',total,'eta_seconds',round((total-len(intact))*sum(window)/len(window)),flush=True)
    check(len(intact)==total,'Incomplete preview')
    save(folder/'render.json',dict(request=req,job=job_id(req),backend=backend,buffer=list(size),resumed=resumed,
        denoiser='TAA' if eevee else scene.cycles.denoiser,quality=req['samples'] if eevee else scene.cycles.denoising_quality,
        oidn_gpu=None if eevee else bool(scene.cycles.use_denoising and scene.cycles.denoising_use_gpu),
        frame_seconds=[round(t,4) for t in elapsed],source_hashes=intact))

def part_zip(folder,report,full,part):
    """Return lossless numbered PNGs to the editor. No per-worker compression pass."""
    req=part_request(full,part)
    check(report['request']==req and report['job']==job_id(req),'Unexpected worker range')
    name=f"part-{job_id(full)[:16]}-acct-{part[0]}.zip"
    archive=folder/name
    tmp=archive.with_suffix('.part')
    with ZipFile(tmp,'w',ZIP_STORED) as z:
        z.writestr('render.json',json.dumps(dict(report,parent=full,part=part),indent=2))
        for f in range(req['start'],req['end']+1):
            path=folder/f'{f:06d}.png'
            check(good_png(path,report['buffer'],report['source_hashes'][str(f)]),f'Changed worker frame {f}')
            z.write(path,path.name)
    tmp.replace(archive)
    return archive

def encode(folder,report):
    req=report['request']
    count=req['end']-req['start']+1
    movie=folder/'preview.mp4'
    subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-y','-framerate',str(FPS),'-start_number',str(req['start']),
        '-i',str(folder/'%06d.png'),'-frames:v',str(count),'-an','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(movie)],check=True)
    archive=folder/('preview-'+job_id(req)[:16]+'.zip')
    tmp=archive.with_suffix('.part')
    with ZipFile(tmp,'w',ZIP_STORED) as z:
        z.writestr('render.json',json.dumps(dict(report,video_sha256=digest(movie)),indent=2))
        z.write(movie,'preview.mp4')
    tmp.replace(archive)
    return archive

def run(archive,root,blender,part=None):
    folder=extract(archive,root,part).resolve()
    start=time.monotonic()
    cmd=[str(blender),'-b','--factory-startup','--disable-autoexec',str(folder/'scene.blend'),
         '--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(folder)]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace') as proc:
        tail=[]
        for line in proc.stdout:
            tail=(tail+[line])[-24:]
            if line.startswith('AST_'):
                label=f'acct-{part[0]}: ' if part else ''
                print(label+line.strip(),flush=True)
        if proc.wait():raise RuntimeError(''.join(tail))
    report=load(folder/'render.json')
    req=validate(report['request'])
    check(job_id(req)==folder.name,'Wrong report')
    hashes=resumable(folder,req,report['backend'])['hashes']
    check(hashes==report['source_hashes'] and len(hashes)==req['end']-req['start']+1,'Frame changed before encode')
    report['elapsed_seconds']=round(time.monotonic()-start,3)
    if part:
        with ZipFile(archive) as z:full=validate(json.loads(z.read('request.json')))
        archive=part_zip(folder,report,full,part)
    else:archive=encode(folder,report)
    print('AST_PREVIEW',archive.name,archive.stat().st_size,digest(archive),flush=True)
    return archive

if __name__=='__main__':render(Path(sys.argv[sys.argv.index('--')+1]).resolve())
