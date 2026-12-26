"""Manage independent frame ranges and validate all GPU outputs before encoding."""
import re
import shutil
from direct import load,require,write
from motion import good_png

def assignment(plan,dest,worker,span):
    folder=dest/'frames'
    if worker is not None:
        require(re.fullmatch(r'acct-[1-9]\d*',worker) and span,'Use --worker acct-1 with --range START:END')
        folder=folder/worker
    a,b=1,plan['frames']
    if span is not None:
        require(re.fullmatch(r'\d+:\d+',span),'Use --range START:END')
        a,b=map(int,span.split(':'))
        require(1<=a<=b<=plan['frames'],'Frame range outside the approved timeline')
    return folder,range(a,b+1)

def approved_config(config,plan,request):
    require(request and isinstance(config,list) and len(config)==4 and
            config[0]==request['revision']==plan['revision'] and config[3]==request['blend_sha256'] and
            config[1].split()[:1]==[request['blender']] and request['engine']==plan['engine'] and
            config[2] in (('BLENDER_EEVEE','BLENDER_EEVEE_NEXT') if request['engine']=='eevee' else ('CYCLES',)),
            'Master frames must come from the inspected Blender file, engine and version')


def collect(dest,plan,request=None):
    """Stage the ordered sequence only once all per-account files and hashes agree."""
    root=dest/'frames'
    workers=sorted(d for d in root.glob('acct-*') if d.is_dir())
    if not workers:return
    found={}
    config=None
    for folder in workers:
        point=load(folder/'checkpoint.json')
        if config is None:config=point['config']
        require(isinstance(config,list) and len(config)==(4 if plan.get('cut_mode')=='word' else 3)
                and point['config']==config and config[0]==plan['revision'],
                'Mixed Blender builds, engines or revisions')
        require(config[2] in (('BLENDER_EEVEE','BLENDER_EEVEE_NEXT') if plan['engine']=='eevee' else ('CYCLES',)),
                'Frame engine differs from the approved scene')
        if plan.get('cut_mode')=='word':approved_config(config,plan,request)
        for key,sha in point['hashes'].items():
            require(key.isdecimal() and str(int(key))==key and 1<=int(key)<=plan['frames'],'Bad worker frame number')
            path=folder/f'{int(key):06d}.png'
            require(key not in found,f'Frame {key} assigned to two workers')
            require(isinstance(sha,str) and len(sha)==64 and good_png(path,(1080,1920),sha),
                    f'{folder.name}: missing or corrupt frame {key}')
            found[key]=(path,sha)
    for i in range(1,plan['frames']+1):
        require(str(i) in found,f'Missing worker frame {i}')
        src,sha=found[str(i)]
        if plan.get('cut_mode')=='word' and i>1:
            require(sha!=found[str(i-1)][1],f'Identical source pictures at frames {i-1} and {i}')
        dst=root/src.name
        require(not dst.exists() or good_png(dst,(1080,1920),sha),f'Conflicting master frame {i}')
    for src,sha in found.values():
        dst=root/src.name
        if dst.exists():continue
        tmp=dst.with_suffix('.part')
        shutil.copyfile(src,tmp)
        require(good_png(tmp,(1080,1920),sha),'Corrupt local copy: '+src.name)
        tmp.replace(dst)
    tmp=root/'.checkpoint'
    write(tmp,dict(config=config,device=[f.name for f in workers],hashes={k:item[1] for k,item in found.items()}))
    tmp.replace(root/'checkpoint.json')
