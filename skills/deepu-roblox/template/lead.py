"""Cast Deepu once per film. Keep the script's own role names and timing intact."""
from hashlib import sha256
from deepu import CONFLICTS
from casting import DEEPU

NAMES=DEEPU|{'deepu d'}
LOOKS=('deepu-teal','deepu-varsity','deepu-street','deepu-racer','deepu-royal')

def role_key(name):
    return sha256(name.strip().casefold().encode('utf8')).hexdigest()[:20]

def last_look(history):
    """Read old clothing signatures without rewriting an existing channel's history."""
    for entry in reversed(history):
        sig=entry.get('signature',{})
        if 'hero_look' in sig:
            if sig['hero_look'] in LOOKS:return sig['hero_look']
            continue
        clothes=sig.get('clothes','')
        if isinstance(clothes,str):
            old=[k for k in clothes.split(',') if k in LOOKS]
            if len(old)==1:return old[0]
    return None

def select(brief,names,subjects,history,serial,inferred):
    """Return (role, outfit). Only new projects consume a turn, never re-renders."""
    cast=brief.get('cast',{})
    requested=brief.get('lead','auto')
    supplied=[n for n in names if 'avatar' in cast.get(n,{})]
    if len(supplied)>1:
        raise ValueError('Cast one Deepu. Use npc for the other actors.')
    if requested is False:
        if supplied or brief.get('hero_look') or brief.get('continue_look'):
            raise ValueError('lead:false conflicts with a Deepu outfit')
        return None,None
    if requested!='auto' and requested not in names:
        raise ValueError('lead must be an existing role ID, "auto" or false')
    def eligible(name):
        return name in names and not CONFLICTS.intersection(cast.get(name,{}))
    if supplied:
        name=supplied[0]
        if cast[name]['avatar'] not in LOOKS:raise ValueError('Choose a valid Deepu avatar')
        if requested not in ('auto',name):raise ValueError('lead conflicts with the supplied avatar')
    elif requested!='auto':
        name=requested
        if not eligible(name):raise ValueError('The lead has an NPC, garment or supplied model. Use a Deepu avatar.')
    else:
        named=[n for n in names if n.strip().casefold() in NAMES
               or str(cast.get(n,{}).get('identity','')).casefold() in NAMES]
        if named and not any(eligible(n) for n in named):
            raise ValueError('Deepu needs a hero outfit. Remove conflicting NPC or appearance fields.')
        remembered=next((h['signature']['lead_role'] for h in reversed(history)
                         if serial and h.get('series')==serial and h.get('signature',{}).get('lead_role')),None)
        previous=[n for n in names if role_key(n)==remembered]
        focus=[s['who'] for r in brief.get('lines',[]) if isinstance(r,dict)
               for s in r.get('shots',[]) if s.get('who')]
        # Keep first-person stories with their narrator even when a parent speaks first.
        narrator=['Lead'] if 'Lead' in names and 'Lead' not in cast else []
        order=[n for n in [subjects[0],*focus,*subjects] if n]+names
        ranked=named+previous+narrator+[n for n in order if n not in inferred]+order
        name=next((n for n in ranked if eligible(n)),None)
        if name is None:
            # Keep an all-custom cast intact; an unassigned line belongs to Deepu.
            name='Deepu'
            names.insert(0,name)
    locked=cast.get(name,{}).get('avatar')
    choice=brief.get('hero_look')
    if locked and choice and locked!=choice:raise ValueError('hero_look conflicts with cast avatar')
    if choice is not None and choice not in LOOKS:raise ValueError('hero_look: use '+', '.join(LOOKS))
    inherited=brief.get('_prior_outfit')
    if brief.get('continue_look'):
        if inherited not in LOOKS:raise ValueError('continue_look requires --cast-from with a Deepu outfit')
        if (locked or choice) and (locked or choice)!=inherited:
            raise ValueError('continue_look conflicts with the requested outfit')
        return name,inherited
    if locked or choice:return name,locked or choice
    last=last_look(history) or inherited
    i=(LOOKS.index(last)+1)%len(LOOKS) if last in LOOKS else 0
    # Importing a project from another machine can give two different prior looks.
    if LOOKS[i]==inherited:i=(i+1)%len(LOOKS)
    return name,LOOKS[i]

def validate(story):
    """Validate the selected lead while preserving older hand-authored casts."""
    if 'lead' not in story:return
    lead=story['lead']
    heroes=[n for n,c in story['cast'].items() if 'avatar' in c]
    if lead is False and not heroes:return
    if heroes!=[lead] or not isinstance(lead,str) or story['cast'][lead]['avatar'] not in LOOKS:
        raise ValueError('The lead must be the single Deepu D avatar')
    if not any(lead in p.get('actors',story['cast']) for p in story['places'].values()):
        raise ValueError('Deepu is missing from every set')

def framed(name,shot):
    """Match the subject rules used by the Blender framing pass."""
    angle=shot['camera']
    if angle in ('macro','insert','ground'):return False
    if 'keep' in shot:return name in shot['keep']
    if angle in ('wide','group','extreme-wide','top','bird','drone'):return name in shot['positions']
    if angle=='two':return name in (shot['who'],shot['listener'])
    a=shot.get('subject',shot['who'])
    other=shot['listener'] if a!=shot['listener'] else shot['who']
    return name==(other if angle=='reverse-ots' else a)
