"""Portable actor presets. The project copies kits/ and fingerprints its contents."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json

ROOT=Path(__file__).resolve().parent
INDEX=ROOT/'kits/deepu/index.json'
CONFLICTS={'model','npc','armature','bones','morphs','grips','parts','model_scale','model_at',
           'model_rot','wardrobe','skin','hair_id','hair_offset','shirt_id','pants_id',
           'shirt','pants','hair','outfit','style','iris','shoe','trim'}

@lru_cache(None)
def read():
    return json.loads(INDEX.read_text(encoding='utf8'))

def catalog():
    return read()['avatars']

@lru_cache(maxsize=12)
def _digest(path,mtime,ctime,size):
    # Recheck when any rig changes; the planner may try fourteen camera variants per story.
    return hashlib.sha256(path.read_bytes()).hexdigest()

def resolve(actor):
    key=actor['avatar']
    if not isinstance(key,str) or key not in catalog():
        raise ValueError(f"Unknown avatar {key!r}; choose "+', '.join(catalog()))
    conflicts=CONFLICTS.intersection(actor)
    if conflicts:raise ValueError(f"{key}: remove conflicting fields: "+', '.join(sorted(conflicts)))
    preset=catalog()[key]
    path=ROOT/'kits/deepu'/(key+'.blend')
    if path.relative_to(ROOT).as_posix()!=preset['file'] or not path.is_file():
        raise ValueError(f"{key}: missing bundled Blender rig")
    st=path.stat()
    if _digest(path,st.st_mtime_ns,st.st_ctime_ns,st.st_size)!=preset['sha256']:
        raise ValueError(f"{key}: asset changed; check the rig and regenerate its manifest")
    return dict(actor,model=preset['file'],**read()['rig'])

def face_weights(q):
    """The Basis is the open reference grin. Speech replaces it with convex shape blends."""
    face=q['face']
    blink=max(0,min(1,1-q['blink']))
    gaze=max(-1,min(1,q.get('gaze',0)))
    shocked=face in ('shock','surprise','scared','fear')
    sad=face in ('worried','sad','cry','tear','frown','fear')
    angry=face in ('angry','mad','squint','determined')
    happy=face in ('smile','happy','laugh','grin','star','epic')
    w=dict(blink=blink,lookL=max(0,gaze),lookR=max(0,-gaze),
           wide=(1-blink)*float(shocked),brow=max(.86 if shocked else 0,q.get('brow',0)),
           worry=float(sad),relax=0 if angry or sad or happy else .85,furrow=float(angry))
    if face in ('squint','laugh'):w['blink']=max(blink,.54)
    key=q['viseme']
    if key=='closed':w['closed']=1
    elif key!='rest':
        v=max(.24,min(1,q['mouth']*1.25+.16))
        w['mouth' if key=='a' else key]=v
        w['closed']=1-v
    elif q.get('voiced') or q.get('phonetic') or q.get('between_words'):w['rest']=1
    elif shocked:w['o']=1
    elif sad:w['frown']=1
    elif angry:w['shout' if face=='angry' else 'teeth']=1
    elif face=='laugh':w['laugh']=1
    elif face in ('proud','smirk','wink'):w['smirk']=1
    elif not happy:w['rest']=1
    return w
