"""Script-aware direction for independent stories and continuing series.

python3 design.py script.txt --reserve
python3 design.py brief.json --series patang --take 2 --history ../show-history.json

Only scripts passed on the command line are read. A reserve saves categorical
signatures and digests on this machine. Timings and final approval are separate.
"""
import argparse
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
from random import Random
from functools import lru_cache
from copy import deepcopy
from direct import ACTIONS, SETS, require, load, write
from intent import clean,parse,clauses,quantities,NEGATE,is_pair,CLAP_TERMS,clap_count
from casting import cast_sheet,subjects as clause_subjects
import natural
from roles import ROLES,locals_for
import npc
import lead
from space import INDOOR

LOCATIONS={
 'classroom':'classroom teacher exam homework class परीक्षा क्लास कक्षा टीचर अध्यापक',
 'school':'school skool विद्यालय स्कूल',
 'cafeteria':'cafeteria canteen lunch टिफिन कैंटीन',
 'hallway':'hallway corridor lockers गलियारा',
 'library':'library librarian किताबें लाइब्रेरी पुस्तकालय',
 'office':'office boss meeting दफ्तर ऑफिस बॉस',
 'bedroom':'bedroom bed sleeping blanket kamra kamre बिस्तर कमरा कमरे सोया',
 'living':'home ghar sofa family couch drawingroom घर परिवार सोफा',
 'bathroom':'bathroom shower sink नहाने बाथरूम',
 'kitchen':'kitchen rasoi chef cooking stove रसोई चूल्हा किचन',
 'diner':'restaurant cafe pizza waiter diner रेस्टोरेंट होटल कैफे',
 'market':'bazaar bazar market shop dukaan dukan sabzi vegetable बाजार बाज़ार दुकान सब्जी',
 'forest':'forest jungle woods जंगल पेड़',
 'hills':'mountain hill hills pahad pahadi पहाड़ पहाड़ी',
 'beach':'sea ocean beach samundar samandar समुद्र समंदर',
 'sports':'match game cricket stadium football मैदान क्रिकेट स्टेडियम मैच',
 'park':'park garden playground swing बगीचा पार्क झूला',
 'campus':'college campus university कॉलेज कैंपस',
 'space':'space rocket astronaut planet moon अंतरिक्ष चांद चाँद रॉकेट',
 'oldtown':'oldtown haveli fort mahal किला हवेली महल',
 'meadow':'khet farm meadow village gaon field खेत गाँव गांव',
 'plaza':'plaza fountain square chowk photo चौक फव्वारा',
 'street':'street road sadak car truck bus traffic gaadi gadi सड़क कार गाड़ी बस',
 'city':'city town shehar shahar kasba kasbe शहर नगर कस्बे',
 'downtown':'downtown metro tower skyscraper मेट्रो इमारत',
 'suburb':'colony mohalla neighbourhood मोहल्ला कॉलोनी'
}
GENRES={
 'mystery':'gayab strange secret missing mystery chor haunted bhoot ghost chori dar raaz suspense रात राज रहस्य चोरी चोर गायब डर भूत',
 'school':'class teacher school परीक्षा स्कूल homework',
 'family':'maa mummy papa dad sister mom dadi family ghar माँ मां पापा दादी भाई बहन मम्मी',
 'adventure':'jung adventure run jump rescue chase mountain जंगल भागा दौड़ पहाड़ बचाया',
 'sport':'score match stadium cricket football champion जीता गोल मैच क्रिकेट',
 'comedy':'haha prank joke funny hansa comedy हंसा हँसा मजाक मज़ाक',
 'emotion':'sad alone cry lost roya miss अकेला रोया उदास',
 'rule':'town rule allowed prohibited illegal forbidden नियम मना शहर',
}
PALETTES={
 'sunrise':['f5a839','208aaa','e74758','f7e7c9','5663ad'],
 'ocean':['269eb9','ed7052','ffbc56','77bd9f','4d7099'],
 'berry':['c85072','8055ab','ffb251','43adb7','d3deb2'],
 'mint':['4fb2a6','efa746','ec6261','587cc2','a0c26c'],
 'copper':['d97b46','76a2b0','a44847','d7b678','6c9887'],
 'orchard':['517d63','e0ab56','a84f46','71a0b2','f1e7cf'],
 'twilight':['685c9d','b15479','357590','db8a49','5e849e'],
 'candy':['e95b65','6fafdc','e3b742','8269b3','3ba7a4'],
}
RHYTHM={'mystery':.84,'family':.94,'sport':1.24,'rule':1.0,'adventure':1.14,'school':1.02,'comedy':1.15,'emotion':.73}
SEALED={'avatar','npc','hair','iris','trim','shoe','model','parts','bones','morphs','grips','model_scale','model_at','model_rot','armature','wardrobe','skin',
        'size','role','shirt_id','pants_id','shirt','pants','speaking','identity','names','accessory'}
SKINS=npc.SKINS
OPEN=[('wide','drone-in'),('group','arc-left'),('full','push'),('three-quarter','pull'),('medium','truck-left'),('wide','crane-down')]
TALK=[('medium','push'),('cowboy','truck-left'),('three-quarter','pull'),('eye','locked'),('medium-close','arc-left'),('medium','handheld'),('close','pedestal-up')]
MOOD_FACES={'mystery':['worried','squint','determined','stare'],'emotion':['sad','worried','neutral','frown'],
            'adventure':['determined','neutral','proud'],'comedy':['smirk','smile','neutral','happy'],
            'school':['neutral','smile','think','worried'],'family':['smile','neutral','happy'],
            'sport':['determined','proud','smile'],'rule':['neutral','worried','smirk']}
REACT={'jump':'happy','cry':'worried','wave':'smile','give':'happy','point':'confused',
        'fight':'scared','laugh':'smile','cheer':'happy','no':'worried','open':'surprise'}
DOUBLE=[('two','arc-right'),('two','push'),('two','locked'),('two','truck-right')]
BODY=[('full','pull'),('wide','arc-left'),('full','crane-up'),('wide','push'),('full','locked')]
REACTION=[('reaction','impact'),('close','push'),('eye','arc-right'),('medium-close','locked'),('reaction','pull')]
TRAVEL=[('wide','follow'),('full','follow'),('wide','lead'),('full','truck-right')]
KINEMATIC={'walk','run','drive','swim','sneak','climb','fall','get_up'}
CONTACT={'give','handshake','high_five','hug'}
MOODS={'mystery':('night','golden'),'emotion':('golden','day','night'),'adventure':('golden','day')}
LANG={'hi','en'}
WET={'rain':'rain raining barsaat baarish barish बारिश बरसात','snow':'snow snowing barf बर्फ बर्फ़',
     'mist':'fog mist foggy kohra dhund धुंध कोहरा','leaves':'autumn patjhad पतझड़','clear':'sunny clear dhoop धूप'}
DAY={'night':'night midnight raat raatko रात आधीरात','golden':'evening sunset dusk shaam शाम सूर्यास्त',
     'day':'morning day noon subah din dopahar सुबह दिन दोपहर'}
EMOTIONS={'angry':'angry furious rage gussa naraz गुस्सा नाराज़ नाराज',
          'sad':'sad upset disappointed udaas udas दुखी उदास',
          'happy':'khush happy delighted खुश खुशी',
          'scared':'scared afraid terrified dara dari डर डरा डरी',
          'worried':'worried nervous pareshan परेशान घबराया घबराई',
          'surprise':'surprised stunned hairan हैरान चौंका चौंकी',
          'love':'love pyar pyaar प्यार','sleep':'asleep सोया सोई'}
EMOTE_ACTION={'angry':'rant_fist','sad':'slump','happy':'smile','scared':'shiver','worried':'think',
              'surprise':'shock','love':'adore_chin','sleep':'sleep'}
SOFT_LOCATION=set('teacher homework exam lunch librarian boss meeting sleeping sofa couch family chef cooking waiter shop game photo traffic car truck gaadi gadi bus टीचर अध्यापक परीक्षा परिवार टिफिन सोया सोफा बॉस गाड़ी कार बस'.split())
GROUP=frozenset('everyone everybody all sab sabhi सब सभी'.split())
SHARED={'jump','cheer','dance','clap','wave','laugh','smile','nod'}

def stage_pair(cut,tokens,present,who,partner,rng):
    """'Both laughed' includes the second actor, without recruiting the extras."""
    if len(present)!=2 or not partner or not is_pair(tokens) or cut['action'] not in SHARED:return
    if any(kind in tokens for kind in ('hands','haath','हाथ','हाथों')):return
    camera,move=rng.choice(DOUBLE)
    cut.update(chorus=[partner],camera=camera,move=move,
               reaction={'laugh':'laugh','smile':'smile'}.get(cut['action'],'happy'))
    cut.pop('az',None)

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

@lru_cache(None)
def terms(words):
    return {clean(t) for t in words.split()}

def infer(tokens,bank):
    scores=[(len(set(tokens)&terms(words)),-j,k) for j,(k,words) in enumerate(bank.items())]
    count,_,name=max(scores)
    return name if count else None

def lines_of(brief):
    if isinstance(brief,str):brief={'lines':brief.splitlines()}
    lines=[{'text':r} if isinstance(r,str) else deepcopy(r) for r in brief['lines'] if not isinstance(r,str) or r.strip()]
    require(lines and all(r['text'].strip() for r in lines),'Provide at least one recording line')
    return lines

def place_hint(tokens,first):
    """A job title can suggest an initial location; later dialogue should not move the set."""
    strong=[t for t in tokens if t not in SOFT_LOCATION]
    return infer(strong,LOCATIONS) or (infer(tokens,LOCATIONS) if first else None)

def inherited_cast(brief,source):
    """Import confirmed identities while leaving blocking, cameos and locations in this episode."""
    brief={'lines':brief.splitlines()} if isinstance(brief,str) else deepcopy(brief)
    people=source['cast']
    previous=[(n,p['avatar']) for n,p in people.items() if p.get('avatar') in lead.LOOKS]
    if len(previous)==1:
        brief['_prior_outfit']=previous[0][1]
    by_id={key:x for name,x in people.items() for key in (x.get('identity',name),name)}
    lines=lines_of(brief)
    tokens=[[clean(w) for w in row['text'].split()] for row in lines]
    names,_,_,_,_=cast_sheet(lines,tokens,brief,LOCATIONS,ACTIONS)
    all_words={t for row in tokens for t in row}
    for name,person in people.items():
        if clean(name) in all_words or any(clean(a) in all_words for a in person.get('names',[])):
            if name not in names:names.append(name)
    actors=brief.setdefault('cast',{})
    for name in names:
        new=actors.get(name,{})
        old=by_id.get(new.get('identity',name))
        if old is None:continue
        saved={k:deepcopy(v) for k,v in old.items() if k in SEALED}
        if brief.get('lead')==name and not saved.get('avatar'):
            saved={k:v for k,v in saved.items() if k in ('names','role','speaking')}
        if saved.get('avatar') and 'avatar' not in new:
            saved={k:v for k,v in saved.items() if k in ('identity','names','role','size','speaking')}
            if ('lead' not in brief and not lead.CONFLICTS.intersection(new)
                    and not any('avatar' in c for c in actors.values())):
                brief['lead']=name
            elif brief.get('lead') not in (None,'auto',name) or lead.CONFLICTS.intersection(new):
                saved.pop('identity',None)
        if (new.get('avatar') and not saved.get('avatar') or saved.get('avatar') and new.get('wardrobe')
                or 'npc' in new and ('avatar' in saved or saved.get('model'))):
            saved={k:v for k,v in saved.items() if k in ('identity','names','role','size')}
        if isinstance(new.get('npc'),dict) and isinstance(saved.get('npc'),dict):
            new=dict(new,npc={**saved['npc'],**new['npc']})
        if new.get('model') and new['model']!=saved.get('model'):
            saved={k:v for k,v in saved.items() if k in ('identity','names','role')}
        if new.get('wardrobe') and new['wardrobe']!=saved.get('wardrobe'):
            for k in ('shirt_id','pants_id','shirt','pants'):saved.pop(k,None)
        actors[name]={**saved,**new}
    # Declaring a partial cast disables name guessing. Keep new episode characters too.
    if actors:
        for name in names:actors.setdefault(name,{})
    return brief

def choose_act(tokens,act):
    mood=infer(tokens,EMOTIONS) if not set(tokens)&NEGATE else None
    if act=='talk' and mood:act=EMOTE_ACTION[mood]
    return act,mood

def suggest_direction(who,act,camera,cast,rng):
    """Angle the lens toward the player at rest. Do not change an authored axis."""
    spec=cast[who]
    if act in KINEMATIC or camera in ('two','ots','pov','reverse-ots','group','wide','extreme-wide'):return {}
    angle=spec['yaw']
    if abs(angle)>=65:
        az=max(-50,min(50,angle*.47))+rng.choice((-5,0,5))
    else:az=angle*.58+rng.choice((-20,-12,-5,4,13,19,24))
    return dict(az=round(az,1))

def shot_choices(action,idx,partner,genre):
    if action in KINEMATIC:return TRAVEL if action not in ('fall','climb','get_up') else BODY
    if action in CONTACT:return DOUBLE
    if action in ('jump','sit','dance','stomp','pickup','place','throw','open','close','kick','cheer'):return BODY
    if action in ('shock','cry','laugh','no','question'):return REACTION
    if action in ('read','eat','eat_at_face','phone','drink','selfie','tap_screen'):
        return [('cowboy','push'),('medium','locked'),('medium','arc-right'),('medium-close','pull')]
    if action in ('wave','stop','point','clap','shrug','bow'):return BODY[:2]+TALK[:3]
    if action in ('search','shiver','whisper','look_back','notice','slump'):return REACTION[1:]+TALK[1:4]
    if idx==0 and genre=='mystery':return [('three-quarter','push'),('wide','crane-down'),('medium','arc-right'),('cowboy','push')]
    if idx==0 and genre=='emotion':return [('medium-close','push'),('close','locked'),('medium','pull'),('three-quarter','arc-left')]
    if idx==0:return OPEN
    if partner and action in ('talk','think','nod'):return DOUBLE+TALK[:3]
    if genre in ('emotion','mystery'):return TALK[2:]+REACTION[1:3]
    return TALK

def layout(cast,names,rng,brief,pair):
    """Keep identity random streams independent of physical staging."""
    shift=round(rng.uniform(-.48,.48),2)
    depth=round(rng.uniform(-.46,.25),2)
    reverse=rng.choice((-1,1)) if len(names)==2 and not pair else 1
    for j,name in enumerate(names):
        person=cast[name]
        src=brief.get('cast',{}).get(name,{})
        x,y=person['at']
        if j>1:
            k=j-2
            x=(-1 if k%2==0 else 1)*(2.64+(k//2%4)*1.68)
            y=-1.17-1.65*(k//8)
        if 'at' not in src:
            person['at']=[round(reverse*x+shift,3),round(y+depth,3)]
        if 'yaw' not in src:
            person['yaw']=reverse*person['yaw'] if len(names)>1 else rng.choice((-22,-16,-8,6,13,18,25))

def repeated(cues,act,rng):
    """A repeated verbal beat gets its own physical accent on every onset."""
    patterns={
        'stop':[(6,101,-5),(102,7,5),(104,112,-3)],
        'wave':[(12,145,3),(29,165,-6),(159,152,4)],
        'cheer':[(114,137,-7),(155,131,6),(159,162,-4)],
        'talk':[(19,40,-5),(45,22,6),(50,53,-2)],
        'dance':[(80,24,-8),(31,96,11),(135,86,-9)],
        'clap':[(72,71,1),(76,73,-6),(68,69,4)],
    }
    if act not in patterns:return
    reverse=rng.choice((False,True)) if act!='stop' else False
    for j,c in enumerate(cues):
        left,right,tilt=patterns[act][j%3]
        if reverse:left,right=right,left
        c['pose']={'left':left,'right':right,'tilt':tilt,'turn':rng.choice([-9,-4,0,5,8])}
        c['job']=f"Accent {j+1}: "+c['job']

def timed_cuts(words,cues,cut,chronology):
    """Return repeated impact shots when their onsets can each sustain a full action."""
    hits=[]
    for j in range(1,len(words)+1):
        component=dict(cut,on=j,hit=j)
        component['move']='locked'
        component['energy']=round(cut['energy']*(1+.04*(j%3)),3)
        hits.append(component)
        cues[j-1]['job']=f"{chronology} {j}: "+words[j-1]
    return hits

def actor_for(name,role,side,rng,facing=False):
    require(role in ROLES,'Unknown role '+role+'; use a cast entry for custom roles')
    style,detail,job=ROLES[role]
    wardrobe,skin,energy=rng.choice(style),rng.choice(SKINS),round(rng.uniform(.87,1.14),2)
    x=side*(.76 if facing else rng.uniform(.91,1.13))
    actor=dict(role=role,wardrobe=wardrobe,skin=skin,
               at=[round(x,3),0 if facing else round(side*rng.uniform(.07,.31),3)],
               yaw=-side*(90 if facing else rng.randint(10,26)),energy=energy)
    if role in ('baby brother','baby sister'):actor['size']=.61
    if role in ('grandma','grandpa'):actor.update(energy=.79)
    if role=='alien':actor.update(skin='79c497')
    if role=='gorilla dad':actor.update(size=1.19)
    if role=='ghost kid':actor.update(skin='b6dbe7')
    return actor

def modality(genre,act,rng):
    if act in ('talk','hold','listen','think','read','walk','give','pickup','sneak','drive'):
        pool=MOOD_FACES[genre]
        face=rng.choice(pool)
        if face=='think':face='confused'
        return face
    return None

def signature(story):
    people=story['cast']; sites=story['places']; shots=[s for b in story['beats'] for s in b['shots']]
    def hair(name,c):
        if c.get('avatar'):return 'Deepu cyan'
        if 'npc' in c:
            spec=c['npc']
            if not isinstance(spec,dict) or 'hair' not in spec:spec=npc.resolve(c,name)
            return str(spec['hair'])
        return 'supplied'
    return {
        'hero_look':people[story['lead']]['avatar'] if story.get('lead') else None,
        'lead_role':lead.role_key(story['lead']) if story.get('lead') else None,
        'cast':digest([(c.get('wardrobe'),c.get('shirt_id'),c.get('pants_id'),c.get('skin'),c.get('model') or c.get('avatar') or c.get('npc'),c.get('size',1)) for _,c in sorted(people.items())])[:16],
        'clothes':','.join(c.get('avatar') or '/'.join(c.get(k) or '' for k in ('wardrobe','shirt_id','pants_id')) for c in people.values()),
        'hair':','.join(hair(n,c) for n,c in people.items()),
        'set':next(iter(sites.values()))['set'],
        'locations':','.join(p['set'] for p in sites.values()),
        'light':next(iter(sites.values())).get('time','day'),
        'palette':next(iter(sites.values())).get('palette','ocean'),
        'opening':shots[0].get('camera','auto')+'/'+shots[0].get('move','auto'),
        'sequence':digest([(s.get('camera'),s.get('move')) for s in shots])[:16],
        'acting':digest([(s.get('action'),s.get('face'),s.get('reaction'),s.get('delivery'),s.get('object')) for s in shots])[:16],
        'blocking':digest([[(round(c['at'][0]*2),round(c['at'][1]*2),round(c.get('yaw',0)/12)) for c in people.values()],
                           [(s.get('to'),s.get('chorus'),list(s.get('tracks',{}))) for s in shots]])[:16],
        'weather':','.join(p.get('weather','clear') for p in sites.values()),
        'dressing':','.join(str(p.get('theme','default')) for p in sites.values()),
        'crowd':','.join(str(p.get('npcs',0)//5) for p in sites.values()),
    }

def similarity(a,b,series=False):
    weights={'cast':4,'clothes':3,'hair':2,'locations':2,'light':1,'palette':3,'opening':4,'sequence':4,'acting':2,'blocking':2,'weather':1,'dressing':2,'crowd':1}
    if series:
        for k in ('cast','clothes','hair'):weights.pop(k)
    return sum(w for k,w in weights.items() if k in a and a[k]==b.get(k))/sum(weights.values())

def design(brief,history=None,take=1,series='',tries=14):
    from motion_fx import mode,strength
    brief={'lines':brief.splitlines()} if isinstance(brief,str) else deepcopy(brief)
    lines=lines_of(brief)
    natural.validate(brief)
    for place in brief.get('places',{}).values():natural.validate(place)
    history=history or []
    require(type(take)==int and take>=1 and type(tries)==int and tries>0,'Use a positive take and candidate count')
    content=digest(brief)
    # Switching accents on the same take must not recast or restage it.
    layout_brief=deepcopy(brief)
    from word_cuts import camera_request,mode as cut_mode
    edit=cut_mode(brief)
    for key in ('look','exposure','shutter','cut_mode'):layout_brief.pop(key,None)
    def strip_fx(data):
        if isinstance(data,dict):
            data.pop('motion_fx',None)
            data.pop('motion_strength',None)
            data.pop('view',None)
            data.pop('prompt',None)
            data.pop('prompts',None)
    strip_fx(layout_brief)
    for row in layout_brief['lines']:
        if not isinstance(row,dict):continue
        strip_fx(row)
        for spec in [*row.get('shots',[]),*row.get('cues',[])]:strip_fx(spec)
    layout_digest=digest(layout_brief)
    series=series or brief.get('series','')
    serial=digest(series)[:18] if series else ''
    tokens=[[clean(t) for t in line['text'].split()] for line in lines]
    whole=[x for row in tokens for x in row]
    genre=brief.get('genre') or infer(whole,GENRES) or 'comedy'
    require(genre in GENRES,'genre: '+', '.join(GENRES))
    local=[r.get('set') or brief.get('places',{}).get(r.get('place'),{}).get('set') or place_hint(t,i==0)
           for i,(r,t) in enumerate(zip(lines,tokens))]
    global_set=brief.get('set') or local[0] or place_hint(whole,True)
    lang=brief.get('lang','hi')
    require(lang in LANG,'Use hi for Hindi or Hinglish, en for English')
    intents=[parse([{'word':w} for w in r['text'].split()],1,len(t)+1,ACTIONS) for r,t in zip(lines,tokens)]
    names,inferred,subjects,listeners,aliases=cast_sheet(lines,tokens,brief,LOCATIONS,ACTIONS)
    require(type(brief.get('continue_look',False)) is bool,'continue_look must be true or false')
    hero,outfit=lead.select(brief,names,subjects,history,serial,inferred)
    groups=[clauses(r['text'],ACTIONS) if not any(k in r for k in ('shots','action','hit')) and len(set(t))>1 else [] for r,t in zip(lines,tokens)]
    # Palms reopen on one continuous take, even when the camera cuts on every clap.
    for i,t in enumerate(tokens):
        if intents[i][0]=='clap' and all(x in CLAP_TERMS for x in t[intents[i][1]-1:]):
            groups[i]=[]
    pair=(any(r.get('action',a) in CONTACT for r,(a,_,_) in zip(lines,intents))
          or any(g[2] in CONTACT for group in groups for g in group)
          or any(c.get('action') in CONTACT for r in lines for c in r.get('shots',[])))
    if len(names)==1 and pair:names.append('Partner' if names[0]!='Partner' else 'Listener')
    require(names and all(isinstance(n,str) and n.strip() for n in names),'Use non-empty cast IDs')
    require(len(names)==len(set(names)),'Each cast ID must be unique')
    if pair and len(names)>2 and not brief.get('cast'):
        for i,group in enumerate(groups):
            pair_match=None
            previous_subject=subjects[i]
            for start,stop,verb,_,_ in group:
                person,other=clause_subjects(tokens[i][start-1:stop-1],aliases,previous_subject)
                if verb in CONTACT and person and other:
                    pair_match=[person,other]
                    break
                previous_subject=person
            if pair_match:
                names=pair_match+[n for n in names if n not in pair_match]
                break
    previous=history[-64:]
    best=None
    for variant in range(tries):
        seed=int(digest([layout_digest,take,variant])[:8],16)
        rng=Random(seed)
        start=global_set or rng.choice({
            'school':['school','classroom','campus','hallway'],'family':['living','kitchen','suburb'],
            'mystery':['oldtown','downtown','street','forest','library'],'sport':['park','sports','campus'],
            'rule':['city','plaza','oldtown','market','suburb']
        }.get(genre,['park','plaza','living','campus','street','market','suburb','city','meadow']))
        cast={}
        for j,name in enumerate(names):
            src=brief.get('cast',{}).get(name,{})
            if name==hero:
                src={'identity':'Deepu','role':inferred.get(name,'teen'),**src,'avatar':outfit}
            actor_rng=Random(int(digest(['series',serial,src.get('identity',name)])[:12],16)) if series else rng
            roles=locals_for(start) if not series else ['kid','teen','friend','local','brother','sister']
            role=src.get('role',inferred.get(name,actor_rng.choice(roles)))
            if role not in ROLES and (src.get('model') or src.get('wardrobe') or src.get('avatar') or 'npc' in src):role='local'
            side=(-1 if j%2==0 else 1) if len(names)>1 else 0
            model=actor_for(name,role,side,actor_rng,pair and j<2)
            if not series and not src.get('model') and 'avatar' not in src and 'wardrobe' not in src:
                # Favor distinct silhouettes for the foreground without altering uniforms.
                options=[v for v in ROLES[role][0] if v not in {c.get('wardrobe') for c in cast.values()}]
                if options and model['wardrobe'] not in options:model['wardrobe']=actor_rng.choice(options)
            if 'avatar' in src:
                from deepu import resolve
                resolve(src)
            if src.get('model') or 'avatar' in src:
                model={k:v for k,v in model.items() if k not in SEALED}
            else:
                # Make the actual feature choices part of the cast, so later sets and
                # cast-from episodes never repick them from their camera or place seed.
                identity=src.get('identity',name)
                locked=npc.seed_for(serial or seed,identity)
                used=[] if series else [a['npc']['hair'] for a in cast.values() if 'npc' in a]
                parts=npc.choose(role,locked,src.get('npc'),used)
                src=dict(src,npc=parts)
                if ('wardrobe' not in src and not (src.get('shirt_id') or src.get('pants_id'))
                        and (src.get('shirt') or src.get('pants') or ROLES[role][1] in ('casual','cap','bun','glasses'))):
                    model['wardrobe']=None
                npc.resolve(src,name)
            model.update(src);cast[name]=model
        layout(cast,names,rng,brief,pair)
        light=brief.get('time') or infer(tokens[0],DAY) or rng.choice(MOODS.get(genre,('day','day','golden')))
        weather=brief.get('weather') or infer(tokens[0],WET) or 'clear'
        palette=brief.get('palette') or rng.choice(list(PALETTES))
        places={}; beats=[]; last=None; current=start; flags=[];subject=hero or names[0];context={};active_site={}
        positions={}
        for i,(r,(a,h,obj)) in enumerate(zip(lines,intents)):
            named=brief.get('places',{}).get(r.get('place'),{})
            current=r.get('set') or named.get('set') or brief.get('set') or local[i] or current
            require(current in SETS,'Unknown place '+current)
            light=r.get('time') or brief.get('time') or infer(tokens[i],DAY) or light
            weather=r.get('weather') or brief.get('weather') or infer(tokens[i],WET) or weather
            where=r.get('place',active_site.get(current,current))
            override=brief.get('places',{}).get(where,{})
            effective_time=override.get('time',light)
            effective_weather=override.get('weather',weather if current not in INDOOR or weather not in ('rain','snow','mist','leaves') else 'clear')
            if 'place' not in r and where in places and (effective_time!=places[where]['time'] or effective_weather!=places[where].get('weather','clear')):
                old=where
                where=current+'-'+effective_time+'-'+effective_weather
                flags.append(f'{i+1}: confirm continuity across the change of time or weather')
                if old in context:context[where]=context[old]
            active_site[current]=where
            if where not in places:
                indoor=current in INDOOR
                crowd=(0 if current in ('living','kitchen','bedroom','bathroom','space') else
                       rng.randint(1,5) if indoor else rng.choice([0,4,7,12,16,24,32,45]))
                scene_rng=Random(int(digest([serial,current,where])[:12],16)) if serial and brief.get('lock_sets') else rng
                look_palette=scene_rng.choice(list(PALETTES)) if scene_rng is not rng and not brief.get('palette') else palette
                places[where]=dict(set=current,time=effective_time,palette=look_palette,npcs=crowd,
                                   theme=scene_rng.choice(['bright','heritage','garden','modern']),
                                   set_seed=scene_rng.randrange(2**31),key_side=rng.choice([-1,1]),key_power=round(rng.uniform(.92,1.09),3))
                if effective_weather!='clear':places[where]['weather']=effective_weather
                if current=='space' and not (r.get('time') or brief.get('time') or infer(tokens[i],DAY)):
                    light=places[where]['time']='night'
                if current=='street':places[where]['traffic']=bool({'traffic','bus','car','truck','road','सड़क','गाड़ी','कार'}&set(tokens[i]))
                places[where].update(brief.get('places',{}).get(where,{}))
                positions[where]={n:places[where].get('at',{}).get(n,person['at']) for n,person in cast.items()}
            require(places[where]['set']==current,f'{where}: use separate place IDs for different sets')
            present=places[where].get('actors',names)
            require(present and all(n in names for n in present),f'{where}: check actors')
            who=subjects[i] or subject
            if len(groups[i])>1 and 'who' not in r:
                who=clause_subjects(tokens[i][:groups[i][0][1]-1],aliases,subject)[0]
            if who not in present and not subjects[i]:who=present[0]
            require(who in present,f'{i+1}: add {who} to {where} or specify who')
            subject=who
            partner=r.get('listener',listeners[i] if listeners[i] in present and listeners[i]!=who else next((x for x in present if x!=who),None))
            act=r.get('action',a)
            parts=groups[i]
            if parts and len(parts)>1:
                _,_,act,h,obj=parts[0]
            focus=tokens[i][:parts[0][1]-1] if parts else tokens[i]
            inferred_act,mood=choose_act(focus,act)
            if 'action' not in r:act=inferred_act
            if 'object' in r:obj=r['object']
            if act in ('give','throw','place','drop','catch','receive','grab','carry') and not obj:
                obj=context.get(where) or (context.get(beats[-1]['place']) if beats and brief.get('travel_props',True) else None)
            if act in ('open','close') and not obj and context.get(where) in ('box','parcel','door'):obj=context[where]
            if obj:context[where]=obj
            pool=shot_choices(act,i,partner,genre)
            camera,move=rng.choice([v for v in pool if v!=last] or pool);last=(camera,move)
            energy=round(RHYTHM[genre]*rng.uniform(.9,1.09),3)
            cut=dict(on=1,hit=r.get('hit',h),action=act,camera=camera,move=move,
                     ease=rng.choice(['sine','ramp','smooth']),speed=round(rng.uniform(.70,1.16)*RHYTHM[genre],2),energy=energy)
            if 'camera' not in r:cut.update(suggest_direction(who,act,camera,cast,rng))
            face=mood or modality(genre,act,rng)
            if face:cut['face']=face
            if partner:
                cut['reaction']=REACT.get(act,rng.choice(['neutral','smile','confused','worried']))
            stage_pair(cut,focus,present,who,partner,rng)
            if act in ('jump','cheer','dance','clap','wave') and set(focus)&GROUP:
                cut.update(chorus=[n for n in present if n!=who],crowd=True,crowd_jump=act=='jump')
                places[where]['npcs']=max(places[where]['npcs'],3) if 'npcs' not in brief.get('places',{}).get(where,{}) else places[where]['npcs']
            if act=='talk':
                cut['delivery']=rng.choice(['open','measured','emphatic','quiet','aside'])
            if act in ('walk','run','drive','sneak','swim') and 'to' not in r:
                x,y=positions[where][who]
                step=rng.uniform(.56,1.42) if act in ('walk','sneak') else rng.uniform(1.45,3.4)
                cut['to']=[x,round(y-step if y-step>=-5.85 else y+step,3)]
                flags.append(f'{i+1}: confirm route, speed and landing coordinates')
            if act in ('talk','custom','reveal') or act in CONTACT or act in ('open','close','pickup','place','give','throw','sit'):
                flags.append(f'{i+1}: block {act} and check resulting state')
            if obj:cut['object']=obj
            for k in ('subject','focus_prop'):
                if k in r:cut[k]=r[k]
            for k in ('camera','move','span','az','el','roll','lens','face','reaction','prop','object','hand','to','to_at','contact','chorus','target','tracks','seat','delivery','metres_per_second','pace','speed','energy','receive_hand','crowd','crowd_jump','safe_margin','protect_hands','also_pickup','also_release','show_props','keep','sfx','rise','ease','fstop','cut_pose','hold_cut','auto_fit','allow_fast','open_profile','support','clap_on','clap_count','clear_supports','follow_flight'):
                if k in r:cut[k]=r[k]
            words=r['text'].split()
            require(1<=cut['hit']<=len(words),'Hit outside line '+str(i+1))
            cues=[{'job':f'{who}: {act}, '+('contact' if j==cut['hit'] else 'lead in' if j<cut['hit'] else 'settle')+' · '+w,'interpret':False} for j,w in enumerate(words,1)]
            if act=='talk':
                swing=rng.randint(12,24) if cut['delivery'] in ('measured','quiet') else rng.randint(33,65)
                cues[cut['hit']-1]['pose']={rng.choice(['left','right']):swing,'tilt':rng.choice([-6,-3,4,7])}
                if len(words)>3:
                    idx=0 if cut['hit']>1 else len(words)-1
                    cues[idx]['pose']={'gaze':rng.choice([-.51,.48]),'turn':rng.choice([-12,9,15])}
            for pos,count,kind in quantities(tokens[i]):
                if count>1:
                    flags.append(f'{i+1}.{pos}: stage and count {count} separate {kind} objects')
                    cues[pos-1]['quantity']={'kind':kind,'count':count}
            cuts=[cut]
            if len(set(tokens[i]))==1 and len(words)>1:
                repeated(cues,act,rng)
                if act in ('jump','stomp','knock','kick','punch','bow','nod','no'):
                    cuts=timed_cuts(words,cues,cut,act)
                    flags.append(f'{i+1}: verify all {len(words)} distinct {act} hits fit the recording')
            if 'to' in cut and not r.get('shots'):positions[where][who]=cut['to']
            for start_word,stop,verb,index,noun in parts[1:]:
                clause=tokens[i][start_word-1:stop-1]
                verb,emotion=choose_act(clause,verb)
                next_who,next_other=clause_subjects(clause,aliases,subject)
                if 'who' in r:next_who=who
                next_other=next_other or (partner if next_who==who else who)
                if next_other==next_who:next_other=next((k for k in present if k!=next_who),None)
                subject=next_who
                if verb in ('give','throw','place','drop','catch','receive','grab','carry') and not noun:noun=context.get(where)
                if verb in ('open','close') and not noun and context.get(where) in ('box','parcel','door'):noun=context[where]
                if noun:context[where]=noun
                pool=shot_choices(verb,i+1,next_other,genre)
                camera,move=rng.choice([v for v in pool if v!=last] or pool)
                last=(camera,move)
                next_cut=dict(on=start_word,hit=index,action=verb,camera=camera,move=move,energy=energy,
                              who=next_who,listener=next_other,speaker=r.get('speaker',next_who if not brief.get('narrated') and cast[next_who].get('speaking',True) else None))
                next_cut.update(suggest_direction(next_who,verb,camera,cast,rng))
                expression=emotion or modality(genre,verb,rng)
                if expression:next_cut['face']=expression
                if next_other:next_cut['reaction']=REACT.get(verb,'neutral')
                stage_pair(next_cut,clause,present,next_who,next_other,rng)
                if verb in ('jump','cheer','dance','clap','wave') and set(clause)&GROUP:
                    next_cut.update(chorus=[n for n in present if n!=next_who],crowd=True,crowd_jump=verb=='jump')
                if noun:next_cut['object']=noun
                if verb in ('walk','run','sneak','swim','drive'):
                    x,y=positions[where][next_who]
                    distance=rng.uniform(.38,1.05) if verb in ('walk','sneak') else rng.uniform(.86,1.74)
                    next_cut['to']=[x,round(y-distance if y-distance>=-5.85 else y+distance,3)]
                    positions[where][next_who]=next_cut['to']
                cuts.append(next_cut)
                for j in range(start_word,stop):
                    cues[j-1]['job']=f"{next_who}: {verb} · {words[j-1]}"
                flags.append(f'{i+1}.{index}: verify action {len(cuts)} ({verb}) and its timing')
            if 'shots' in r:
                cuts=deepcopy(r['shots'])
                require(cuts and cuts[0].get('on')==1,'Explicit shots must start on word 1')
                for j,custom in enumerate(cuts):
                    subject=custom.get('who',who)
                    site=custom.get('place',where)
                    require(isinstance(site,str) and site,f'Line {i+1}: give the shot a place ID')
                    if site not in places:
                        settings=brief.get('places',{}).get(site,{})
                        location=settings.get('set',site)
                        require(location in SETS,f'Line {i+1}: unknown shot place {site!r}; define its set in places')
                        local_weather='clear' if location in INDOOR else weather
                        place_rng=Random(int(digest([serial or seed,location,site])[:12],16))
                        config=dict(set=location,time=light,palette=palette,npcs=0,weather=local_weather,
                                    theme=place_rng.choice(['bright','heritage','garden','modern']),
                                    set_seed=place_rng.randrange(2**31),key_side=places[where].get('key_side',1))
                        config.update(deepcopy(settings))
                        places[site]=config
                        positions[site]={n:config.get('at',{}).get(n,c['at']) for n,c in cast.items()}
                        flags.append(f'{i+1}.{custom["on"]}: match the exit, entrance and prop grip at {site}')
                    require(subject in places[site].get('actors',cast),f'Line {i+1}: add {subject} to {site}')
                    if 'to' in custom:positions[site][subject]=custom['to']
                    if custom.get('object'):context[site]=custom['object']
                    for w in range(custom['on']-1,cuts[j+1]['on']-1 if j+1<len(cuts) else len(words)):
                        cues[w].pop('pose',None)
                        cues[w]['job']=f"{subject}: {custom.get('action','review')} · {words[w]}"
            if 'prompts' in r or 'prompt' in r:
                require(not ('prompts' in r and 'prompt' in r),f'Line {i+1}: use prompt or prompts')
                supplied=r['prompts'] if 'prompts' in r else [r['prompt']]
                require(isinstance(supplied,list) and len(supplied)==len(cuts) and
                        all(isinstance(x,str) and x.strip() for x in supplied),
                        f'Line {i+1}: supply one prompt for each of the {len(cuts)} actions, or specify shots')
                for item,text in zip(cuts,supplied):
                    require(item.get('prompt',text)==text,f'Line {i+1}: conflicting prompts')
                    item['prompt']=text
            for j,item in enumerate(cuts):
                for key in ('motion_fx','motion_strength'):
                    if key in r:item.setdefault(key,deepcopy(r[key]))
                if item.get('action')=='clap' and 'shots' not in r and not {'clap_on','clap_count'}&item.keys():
                    clap_start=item['on']
                    clap_stop=cuts[j+1]['on'] if j+1<len(cuts) else len(words)+1
                    clap_words=tokens[i][clap_start-1:clap_stop-1]
                    hits=[n for n,w in enumerate(clap_words,clap_start) if w in CLAP_TERMS]
                    count=clap_count(clap_words)
                    if len(hits)>1 and item['hit'] in hits:
                        item['clap_on']=hits
                    elif count and count>1:
                        item['clap_count']=count
                    if len(hits)>1 or count:
                        flags.append(f'{i+1}: check clap count, contact frames and recovery against the take')
                for person,tr in item.get('tracks',{}).items():
                    if tr.get('to'):positions[item.get('place',where)][person]=tr['to']
            beats.append(dict(line=r['text'],who=who,listener=partner,speaker=r.get('speaker',who if not brief.get('narrated') and cast[who].get('speaking',True) else None),place=where,
                              shots=cuts,cues=deepcopy(r.get('cues',cues))))
        s=dict(title=brief.get('title','New story'),lang=lang,engine='eevee',samples=24,cut_mode=edit,
               lead=hero or False,look=natural.LOOK,exposure=natural.EXPOSURE,shutter=natural.SHUTTER,
               motion_fx=mode(brief.get('motion_fx','auto')),motion_strength=strength(brief.get('motion_strength',1)),
               seed=seed,draft=True,genre=genre,cast=cast,places=places,beats=beats,travel_props=True)
        if hero and not any(shot.get('who',b['who'])==hero for b in beats for shot in b['shots']):
            # Authored dialogue stays with the speaker. Include the lead's reaction.
            for row,b in zip(lines,beats):
                if hero not in places[b['place']].get('actors',cast):continue
                if 'camera' in row or 'shots' in row or 'keep' in row:continue
                if b.get('listener')==hero:
                    b['shots'][0].update(camera='two')
                else:
                    b['shots'][0].update(camera='group')
                if 'move' not in row:b['shots'][0]['move']='locked'
                if 'az' not in row:b['shots'][0].pop('az',None)
                b['shots'][0]['keep']=list(dict.fromkeys(n for n in (b['who'],b.get('listener'),hero) if n))
                break
            flags.append('Show Deepu reacting with the speaker; preserve the authored action and speech.')
        if edit=='word':
            s['camera_rhythm']=brief.get('camera_rhythm','action' if brief.get('voice') else 'word')
            s['transform']=brief.get('transform','Khronos PBR Neutral' if s['camera_rhythm']=='action' else 'AgX')
            for row,b in zip(lines,beats):
                if 'shots' not in row and not camera_request(row):
                    for shot in b['shots']:
                        shot['auto_view']=deepcopy(camera_request(shot))
            flags.append('Check every spoken mark against the locked recording, including short links, names and repeats.')
        lead.validate(s)
        for k in ('voice','music','captions','speaker_tracks','phonemes','score','foley','aliases','auto_sfx','engine','samples','exposure','shutter','fast_words','travel_props'):
            if k in brief:s[k]=brief[k]
        sig=signature(s)
        scores=[similarity(sig,old['signature'],bool(serial and old.get('series')==serial)) for old in previous]
        freshness=max(scores,default=0)+.12*sum(scores[-12:])/12
        if any(sig['opening']==x['signature'].get('opening') for x in previous[-2:]):freshness+=.4
        if any(sig['palette']==x['signature'].get('palette') for x in previous[-2:]):freshness+=.15
        if best is None or freshness<best[0]:
            best=(freshness,s,dict(source=content,take=take,series=serial,signature=sig,
                     lead=hero,hero_look=outfit,look=s['look'],
                     closest_recent_similarity=round(max(scores,default=0),4),history_size=len(previous),
                     manual_checks=flags,seed=seed))
        if not previous:break
    return best[1],best[2]

def history_path():
    return Path(os.environ.get('AST_HISTORY',Path.home()/'.local/state/ast-studio-v6/history.json')).expanduser()

def reserve(path,entries):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile('w',dir=path.parent,delete=False,encoding='utf8') as tmp:
        # Manual checks belong to the project. Never put scripts, names or paths in shared state.
        json.dump([{k:v[k] for k in ('source','take','series','seed','signature') if k in v}
                   for v in entries[-512:]],tmp,ensure_ascii=False,indent=1)
    os.replace(tmp.name,path)

@contextmanager
def project_history(path,save):
    """Serialize selection and reservation when several jobs share the same history."""
    path=Path(path).expanduser()
    lock=None
    try:
        if save:
            path.parent.mkdir(parents=True,exist_ok=True)
            lock=path.with_name(path.name+'.lock').open('a+b')
            if os.name=='nt':
                import msvcrt
                lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
            else:
                import fcntl
                fcntl.flock(lock,fcntl.LOCK_EX)
        entries=load(path) if path.is_file() else []
        require(isinstance(entries,list) and all(isinstance(v,dict) and isinstance(v.get('signature'),dict) for v in entries),
                'Invalid history: restore it or choose a separate --history path')
        yield entries
        if save:reserve(path,entries)
    finally:
        if lock:lock.close()

def draft_clock(story):
    """Shared illustrative timing only. Production uses the complete original take."""
    from studies import clock
    quick=story.get('cut_mode','word')=='word'
    counts=[max(30 if quick else 54,(9 if quick else 16)*len(b['line'].split())+12) for b in story['beats']]
    return clock(story['beats'],counts)

def project(dest,story,profile,source_lines):
    """Materialize only the selected design. A failed copy leaves no partial project."""
    import shutil,tempfile,scene_prompts
    root=Path(__file__).resolve().parent
    dest=Path(dest).expanduser().resolve()
    require(not dest.is_relative_to(root) and not dest.exists(),'Choose a new directory outside the template')
    require(source_lines==[b['line'] for b in story['beats']],'Source lines differ from this design')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ast-build-',dir=dest.parent) as temp:
        stage=Path(temp)/'project'
        stage.mkdir()
        scene_prompts.write_draft(story,stage)
        for name in ('audio','fonts','kits','outfits','textures','vehicles'):
            shutil.copytree(root/name,stage/name)
        for src in [root/'VERSION',*root.glob('*.py')]:shutil.copy2(src,stage/src.name)
        (stage/'voice').mkdir()
        write(stage/'source-lines.json',source_lines)
        if not story.get('voice'):
            story=dict(story,demo=True)
            write(stage/'voice/timing.json',draft_clock(story))
        write(stage/'story.json',story)
        write(stage/'direction.json',profile)
        require(not dest.exists(),'Project already exists')
        stage.rename(dest)
    return dest/'story.json'

def main():
    from motion_fx import MODES
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('script',type=Path)
    ap.add_argument('--series',default='')
    ap.add_argument('--take',type=int,default=1)
    ap.add_argument('--history',type=Path,default=history_path())
    ap.add_argument('--reserve',action=argparse.BooleanOptionalAction,default=None,
                    help='Remember this design (automatic with --project; use --no-reserve for tests)')
    ap.add_argument('--lead',help='Role ID played by Deepu; keep dialogue and actor labels unchanged')
    ap.add_argument('--hero-look',choices=lead.LOOKS)
    ap.add_argument('--motion-fx',choices=MODES,help='Action accents: auto, manual or off')
    ap.add_argument('--motion-strength',type=float,help='Scale motion effects from 0 to 1.5')
    ap.add_argument('--continue-look',action='store_true',help='Keep the outfit from --cast-from for a continuation')
    ap.add_argument('--cast-from',type=Path,help='Read recurring identities from a checked story.json')
    ap.add_argument('--project',type=Path,help='Create a clean, independent project outside the template')
    args=ap.parse_args()
    path=args.script
    brief=load(path) if path.suffix=='.json' else path.read_text(encoding='utf-8-sig')
    if isinstance(brief,str):brief={'lines':brief.splitlines()}
    if args.lead:brief['lead']=args.lead
    if args.hero_look:brief['hero_look']=args.hero_look
    if args.motion_fx is not None:brief['motion_fx']=args.motion_fx
    if args.motion_strength is not None:brief['motion_strength']=args.motion_strength
    if args.continue_look:brief['continue_look']=True
    if args.reserve is None:args.reserve=bool(args.project)
    if args.cast_from:brief=inherited_cast(brief,load(args.cast_from))
    with project_history(args.history,args.reserve) as history:
        story,profile=design(brief,history,args.take,args.series)
        if args.project:
            out=project(args.project,story,profile,[r['text'] for r in lines_of(brief)])
        else:
            dest=Path('drafts')/(profile['source'][:10]+'-'+str(profile['seed']))
            dest.mkdir(parents=True,exist_ok=True)
            out=dest/'story.json'
            if out.is_file() and load(out)!=story:raise ValueError('Edited draft already exists; choose a different take')
            import scene_prompts
            scene_prompts.write_draft(story,dest)
            write(out,story);write(dest/'direction.json',profile)
        if args.reserve:history.append(profile)
    print('Scene prompts:',out.parent/'scene-prompts.md')
    print('Draft:',out,'\nReview roles, lines, poses and contact before adopting. No recording or project overwritten.')
    if profile['lead']:print('Deepu D:',profile['lead'],profile['hero_look'],profile['look'])
    print('Closest recent similarity:',profile['closest_recent_similarity'], 'against',profile['history_size'],'plans')

if __name__=='__main__':main()
