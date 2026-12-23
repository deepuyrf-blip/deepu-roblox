"""Modular NPC selection, palette and facial animation. No Blender dependency."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from random import Random
import re

HERE=Path(__file__).resolve().parent
KIT=HERE/'kits/npc' if (HERE/'kits/npc').is_dir() else HERE.parent
LIBRARY=KIT/'NPC-Parts.blend'
FEATURES=('hair','eyes','nose','mouth')
STYLES=('Spikes','Side sweep','Coils','Curtains','Quiff','High pony','Bob','Waves','Twin buns','Braid')
SKINS=('f7bf93','e5a371','c27d56','a16343','834d36','643d2d','d69569','efb18b')
HAIR=('261c23','493024','201f28','352524','6c4028','261d1a','995839','4b3028','38252b')
IRIS=('694837','896144','523b33','392c2b','536768','5b4840','6f7844')
SHIRTS=('147c80','3675ae','ba4c53','d89627','436c56','ab5242','587fbe','745ba0','467d8b','a35677')
PANTS=('28384c','42475a','3d4146','51443c','57584c','253049','384965')
SHOES=('474554','ecdec6','463e3e','283345','704437','e3dfdb')
UNIFORMS={'badge':('324565','243248'),'medical':('bce0db','497c83'),'chef':('e9e3d2','524e48'),
          'helmet':('be492b','32333b'),'tie':('d9deeb','36374d')}
LONG={'mom','aunt','grandma','old lady','sister','little sister','teen girl','baby sister','goth girl',
      'cozy girl','e-girl','y2k girl','businesswoman','lunch lady'}
SHORT={'dad','flannel dad','uncle','grandpa','old man','brother','little brother','baby brother','cozy boy','e-boy'}

@lru_cache(None)
def catalog():
    return json.loads((KIT/'index.json').read_text(encoding='utf8'))['parts']

def verify():
    info=LIBRARY.stat()
    manifest=(KIT/'index.json').stat()
    return _verified(info.st_mtime_ns,info.st_ctime_ns,manifest.st_mtime_ns,manifest.st_ctime_ns)

@lru_cache(maxsize=4)
def _verified(*stamp):
    info=json.loads((KIT/'index.json').read_text(encoding='utf8'))
    if hashlib.sha256(LIBRARY.read_bytes()).hexdigest()!=info['sha256']:
        raise ValueError('NPC-Parts.blend: wrong version for index.json')
    for feature in FEATURES:
        for i in range(1,11):
            if f'{feature.title()}.{i:02d}' not in info['parts']:
                raise ValueError(f'Missing NPC {feature} {i}')
    return True

def seed_for(*identity):
    data=json.dumps(identity,ensure_ascii=False,separators=(',',':')).encode()
    return int(hashlib.sha256(data).hexdigest()[:8],16)

def enabled(spec):
    if 'npc' in spec:return True
    return not (spec.get('avatar') or spec.get('model'))

def choose(role,seed,selection=None,used=()):
    """Fixed numbered preset or independently swappable choices; 0 means bald."""
    if type(selection) is int:
        selection=dict.fromkeys(FEATURES,selection)
    if selection is None:selection={}
    if not isinstance(selection,dict) or set(selection)-set(FEATURES)-{'seed'}:
        raise ValueError('npc: use 1–10 or {hair, eyes, nose, mouth, seed}')
    seed=selection.get('seed',seed)
    if type(seed) is not int or not 0<=seed<=2**32-1:raise ValueError('npc.seed: use an unsigned 32-bit number')
    rng=Random(seed)
    pool=range(6,11) if role in LONG else range(1,6) if role in SHORT else range(1,11)
    # Closed smiling eyes are an intentional expression, reserved for explicit selection.
    result=dict(hair=0 if role=='bald principal' else rng.choice([k for k in pool if k not in used] or list(pool)),
                eyes=rng.choice([1,2,3,4,5,6,8,9,10]),nose=rng.randint(1,10),
                mouth=rng.choice([1,2,3,5,6,7,8]),seed=seed)
    result.update(selection)
    for key in FEATURES:
        lo=0 if key=='hair' else 1
        if type(result[key]) is not int or not lo<=result[key]<=10:
            raise ValueError(f'npc.{key}: use {lo}–10')
    return result

def resolve(spec,name=''):
    if spec.get('model') or spec.get('avatar'):
        raise ValueError('Use npc alone, or select a custom model or avatar')
    if any(spec.get(k) is not None for k in ('hair_id','hair_offset','style','outfit')):
        raise ValueError('Select npc.hair (0–10) and wardrobe or shirt/pants colours on a modular actor')
    for key in ('skin','shirt','hair','iris','pants','shoe','trim'):
        if key in spec and (not isinstance(spec[key],str) or not re.fullmatch('[0-9a-fA-F]{6}',spec[key])):
            raise ValueError(f'NPC {key}: use six hex digits')
    return choose(spec.get('role'),seed_for(spec.get('identity',name)),spec.get('npc'))

def mix(a,b,t):
    return ''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (0,2,4))

def linear(code):
    vals=[int(code[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in vals)+(1.,)

def palette(spec,parts,detail='',scene_colors=None):
    """Called when dressing a new scene. No palette is written to any master."""
    r=Random(parts['seed']^0x13F976)
    role=spec.get('role','')
    skin=spec.get('skin',r.choice(SKINS))
    hair=spec.get('hair',r.choice(HAIR) if role not in {'grandpa','grandma','old lady','old man'}
                  else r.choice(('83756e','cdc1b6','736e6d')))
    top,pants=UNIFORMS.get(detail,(r.choice(scene_colors or SHIRTS),r.choice(PANTS)))
    top=spec.get('shirt',top)
    bottom=spec.get('pants',pants)
    accent=spec.get('trim',mix(top,'fff5df',.72))
    return dict(Skin=skin,Shadow=mix(skin,'401f22',.45),Freckles=mix(skin,'582518',.59),
                Hair=hair,Locks=mix(hair,'cfa895',.115),Streak=mix(hair,'e7b480',.47),Tie=top,
                Brows=mix(hair,'1b1315',.28),Iris=spec.get('iris',r.choice(IRIS)),Pupil='15101b',
                Rim='2a1b21',Glint='fffefd',Sclera='fff8ef',Tooth='fff8ea',
                Cavity='391827',Lip=mix(skin,'63262b',.65),Tongue='d26d73',Metal='c4c5c8',
                Shirt=top,Seam=mix(top,'120e25',.26),Thread=accent,Shorts=bottom,
                Pocket=mix(bottom,'fff3e5',.095),Shoe=spec.get('shoe',r.choice(SHOES)),
                Sole='eee7d8',Accent=accent)

def weights(q,speaking=True):
    f=q['face']
    blink=max(0.,min(1.,1-q['blink']))
    gaze=max(-1.,min(1.,q.get('gaze',0)))*(1-blink)
    shock=f in ('shock','surprise','fear','scared')
    sad=f in ('sad','cry','tear','worried','frown','fear')
    angry=f in ('angry','mad','squint','determined')
    if f in ('squint','laugh'):blink=max(blink,.48)
    eyes={'Blink':blink,'Gaze.L':max(gaze,0),'Gaze.R':max(-gaze,0),
          'Wide':float(shock)*(1-blink),'Angry':float(angry),'Worried':float(sad),
          'Lift':min(1,max(.84 if shock else 0.,q.get('brow',0)))}
    if f=='wink':eyes['Wink.R']=1-blink
    voice=q.get('viseme','rest').title() if speaking else 'Rest'
    if voice=='Closed':mouth={'Closed':1.}
    elif voice!='Rest':
        strength=max(.3,min(1.,q.get('mouth',0)*1.24+.17))
        mouth={voice:strength,'Closed':1.-strength}
    elif speaking and any(q.get(key) for key in ('voiced','phonetic','between_words')):mouth={'Rest':1.}
    elif f=='laugh':mouth={'Laugh':1.}
    elif f in ('smirk','proud','happy','smile','wink','grin','star','epic'):mouth={'Smile':.28}
    elif f in ('fear','scared'):mouth={'Fear':1.}
    elif shock:mouth={'O':1.}
    elif angry:mouth={'Teeth':1.}
    elif sad:mouth={'Sad':1.}
    else:mouth={'Rest':1.}
    return {'eyes':eyes,'mouth':mouth}
