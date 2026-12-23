"""Speech controls: use measured viseme keys first, then a spelling-based fallback."""
import math,unicodedata
from direct import require,clamp

SHAPES=('rest','closed','a','i','e','o','u','f','r','teeth','kiss')
PHONES={'p':'closed','b':'closed','m':'closed','v':'f','w':'u','aa':'a','ah':'a','ae':'a','ay':'a',
        'ih':'i','iy':'i','ee':'i','eh':'e','ey':'e','ow':'o','oh':'o','oo':'u','uw':'u',
        's':'teeth','z':'teeth','sh':'teeth','ch':'teeth','j':'teeth','th':'teeth',
        'l':'r','d':'r','t':'r','n':'r','k':'e','g':'e','h':'a','sil':'rest','pau':'rest','sp':'rest'}
for chars,shape in [('प ब भ म phh bh','closed'),('फ फ़ व','f'),('अ आ ा अः ə ɑ ɑː','a'),
                    ('ई इ ी ि iː','i'),('ए ऐ े ै ɛ','e'),('ओ औ ो ौ ɔ','o'),('उ ऊ ु ू uː','u'),
                    ('र ल न ण ट त ड द थ ध ठ ढ ळ','r'),('क ग ख घ ह ङ','a'),
                    ('श ष स ज़ च छ ज झ','teeth')]:
    PHONES.update({unicodedata.normalize('NFC',symbol):shape for symbol in chars.split()})
def viseme(v):
    key=unicodedata.normalize('NFC',str(v).strip().lower()).rstrip('012')
    key=PHONES.get(key,key)
    require(key in SHAPES,'Unknown mouth key: '+str(v))
    return key

def validate_keys(keys,T):
    prev=0
    for k in keys:
        require(all(type(k[x]) in (float,int) and math.isfinite(k[x]) for x in ('start','end'))
                and prev<=k['start']<k['end']<=T,'Order each speaker’s non-overlapping phoneme times inside the take')
        viseme(k['sound'])
        prev=k['end']

def add_tracks(story,plan):
    """Speech overrides can be inline or a JSON map. Time is global, per speaker."""
    from direct import load
    from voice import audio
    tracks=story.get('phonemes',{})
    if isinstance(tracks,str):tracks=load(tracks)
    require(isinstance(tracks,dict),'phonemes: map each speaker to intervals')
    for name,keys in tracks.items():
        require(name in story['cast'] and story['cast'][name].get('speaking',True),name+': invalid phoneme speaker')
        validate_keys(keys,plan['duration'])
    if tracks:plan['phonemes']=tracks
    for name,path in story.get('speaker_tracks',{}).items():
        require(name in story['cast'] and story['cast'][name].get('speaking',True),name+': invalid stem speaker')
        duration,rms=audio(path)
        require(abs(duration-plan['duration'])<1/30 and len(rms)==plan['frames'],name+': stems must match the full recording clock')
        plan.setdefault('speaker_energy',{})[name]=rms

def guessed(word,phase):
    s=''.join(ch for ch in unicodedata.normalize('NFC',word.lower()) if unicodedata.category(ch)[0] in 'LM')
    clusters=[]
    while s:
        pair=s[:2]
        if pair in ('aa','oo','ee','sh','ch','th','ph','bh','dh','kh'):
            clusters.append({'ph':'f','bh':'closed','dh':'r','kh':'e'}.get(pair,PHONES.get(pair)))
            s=s[2:];continue
        c=s[0];s=s[1:]
        if c in '्ंँ़':continue
        clusters.append(next((v for group,v in [('pbmपबभम','closed'),('fvफ़व','f'),('ouूुोौओउऊ','u'),
            ('iीिइई','i'),('eेैएऐ','e'),('szhजशसषझ','teeth'),('rlntdरलनटतदड','r'),
            ('aआअा','a')] if c in group),'a'))
    if not clusters:return 'rest'
    return clusters[min(len(clusters)-1,int(phase*len(clusters)))]

def cue_speech(name,f,word,plan,q,demo):
    sec=(f-.5)/30
    energy=plan.get('speaker_energy',{}).get(name)
    separate=energy is not None
    if not separate:energy=plan.get('envelope')
    keys=plan.get('phonemes',{}).get(name,[])
    # Keys are validated in order. Binary search keeps long dialogue editable.
    from bisect import bisect_right
    i=bisect_right(keys,sec,key=lambda x:x['start'])-1
    active=keys[i] if i>=0 and sec<keys[i]['end'] else None
    phase=clamp((f-word['f']+.5)/max(1,word['stop']-word['f'])) if word else 0
    speaking=bool(word or active or separate and energy[f-1]>.12)
    if not speaking or not (demo or energy or active):
        q.update(mouth=0.,width=1.,voiced=False,viseme='rest',phonetic=False)
        return
    amp=energy[f-1] if energy else .18+.70*math.sin(math.pi*phase)
    key=viseme(active['sound']) if active else guessed(word['word'],phase) if word else 'a'
    if amp<.075 and not active:key='rest'
    if key in ('rest','closed'):amp=0.
    q.update(mouth=clamp(amp),width=.65 if key in ('u','o','kiss') else 1.16 if key in ('e','i') else 1.,
             voiced=bool(energy),phonetic=bool(active),viseme=key)
