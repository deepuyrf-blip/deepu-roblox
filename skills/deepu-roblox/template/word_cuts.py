"""Cut the picture on spoken onsets. Keep feet, hands and narration on the take clock."""
from bisect import bisect_right
from math import atan2, degrees, isfinite, sin, radians

import natural
from direct import ANGLES, MOVES, EASE, POSE, camera, require
from intent import clean, BY_WORD, LINKS, NEGATE, TURNS, QUESTIONS, PAIR_WORDS
from lead import framed
from space import OUTDOOR


MODES = ('word', 'authored')
VIEW = ('camera', 'move', 'az', 'el', 'roll', 'span', 'lens', 'fstop', 'speed',
        'ease', 'target', 'subject', 'focus_prop', 'safe_margin', 'auto_fit',
        'protect_hands', 'keep', 'show_props', 'lead_room')
PAIR = {'two', 'ots', 'reverse-ots', 'pov'}
FLY = ('drone-in','drone-rise','drone-pass')
BODY = {'jump', 'climb', 'dance', 'fall', 'stand', 'sit', 'get_up', 'stomp', 'kick'}
TRAVEL = {'run', 'walk', 'sneak', 'drive', 'swim'}
FACE = {'shock', 'no', 'cry', 'smile', 'laugh', 'question', 'think', 'listen',
        'shiver', 'look_back', 'notice', 'whisper', 'slump', 'nod'}
PROOF = {'give', 'catch', 'throw', 'handshake', 'high_five', 'pickup', 'grab',
         'drop', 'place', 'open', 'close', 'receive', 'clap', 'lift_box'}
LOCATIONS = set('town city world village sky road street field park stadium forest school '
                'duniya shehar shahar gaon aasmaan sadak maidan jungle upar aasman '
                'शहर गाँव गांव दुनिया आसमान सड़क मैदान जंगल ऊपर आसमान'.split())
CONNECTORS = LINKS | set('ne ki ke ka ko se bhi hai tha thi the me mein ab ek is par '
                         'ने की के का को से भी है था थी थे में अब एक इस और तो ही पर '
                         'a an the of in on is was to from with it his her that'.split())


def mode(story):
    value = story.get('cut_mode', 'word')
    require(value in MODES, 'cut_mode: word or authored')
    require(value=='word' or not story.get('voice'), 'Use cut_mode:word with an original recording')
    return value


def camera_request(cut):
    return {k: cut[k] for k in VIEW if k in cut}


def requested_view(cut):
    """A generated suggestion may be edited after design. An edit becomes an explicit mark."""
    view = camera_request(cut)
    if 'auto_view' in cut and cut['auto_view'] == view:
        return {}
    return view


def word_view(cue):
    overrides = cue.get('view', {})
    require(isinstance(overrides, dict) and set(overrides) <= set(VIEW),
            'cue.view: supply only camera settings; use cue.do for a change of action')
    return {**camera_request(cue), **overrides}


def acting_keys(w, s):
    """Extra body and gaze marks inside one word camera, including recorded silences."""
    cue=w['cue']
    if 'keys' not in cue:return
    tag=f"Word {w['id']}: "
    keys=cue['keys']
    require(isinstance(keys,list) and keys,tag+'keys needs ordered pose marks')
    prev=s['f']-1
    for k in keys:
        require(isinstance(k,dict) and set(k)<={'offset','pose','actor','job'} and
                type(k.get('offset')) is int and k['offset']!=0 and
                isinstance(k.get('job'),str) and k['job'].strip(),tag+'use offset, job and pose; offset 0 uses cue.pose')
        f=w['f']+k['offset']
        require(prev<f<s['stop'],tag+'order extra keys inside this camera, including its pause')
        prev=f
        actor=k.get('actor',cue.get('actor',s['who']))
        require(actor in s['positions'],tag+'extra key actor is absent')
        pose=k.get('pose')
        require(isinstance(pose,dict) and pose and set(pose)<=set(POSE) and
                all(type(v) in (int,float) and isfinite(v) for v in pose.values()),tag+'invalid extra pose')
        w.setdefault('acting_keys',[]).append(dict(frame=f,actor=actor,pose=pose,job=k['job']))


def evidence(take, word, plan):
    """Determine the subject and the visual job independently of the speaker."""
    cue = word['cue']
    actor = cue.get('actor', take['who'])
    token = clean(word['word'])
    props = plan['props'][take['place']]
    kind = BY_WORD.get(token)
    key = take.get('prop') or take.get('held')
    proof = word['evidence'].get('matching_props', [])
    person = next((n for n in take['positions'] if clean(n) == token), None)
    if kind:
        from continuity import state
        available = [k for k, spec in props.items() if spec['kind'] == kind and
                     state(plan, take['place'], k, word['f'])[0]]
        if key not in available:
            key = available[0] if len(available) == 1 else None
        if len(available) > 1 and (take.get('also_pickup') or take.get('also_release')):
            proof = available
    act = take['action']
    f = word['f']
    if token in PAIR_WORDS and (take.get('also_pickup') or take.get('also_release')):
        proof = [key, *take.get('also_pickup', ()), *take.get('also_release', ())]
    elif token in PAIR_WORDS and not proof:
        from business import owner_at
        carried = [k for k in props if (owner:=owner_at(plan,take['place'],k,word['f'])[0])
                   and owner[0]==actor]
        if len(carried)==2:proof=carried
    if cue.get('quantity') or len(proof) > 1:
        return 'count', actor, proof
    if token in NEGATE:
        return 'negation', actor, []
    if f==take['hit'] and key and act in ('eat','eat_at_face','drink'):
        return 'bite' if act!='drink' else 'sip',actor,[key]
    if f in take.get('clap_frames', {}).get(actor, ()) or f == take['hit'] and act in PROOF:
        if key and key in props and props[key]['kind']=='door':
            return 'door',actor,[key]
        return 'contact', actor, ([key,*take.get('also_pickup',()),*take.get('also_release',())] if key else [])
    if kind=='door' and key:
        return 'door',actor,[key]
    if key and act in ('open','close') and f>take['hit'] and props[key]['kind']=='door':
        return 'door',actor,[key]
    if kind and key and kind != 'door':
        return 'object', actor, [key]
    for event in take.get('flights', ()):
        if event['start'] <= f < event['end']:
            return 'flight', actor, [event['key']]
    if act in ('stop','point','wave','reach','show') and any(
            k in cue.get('pose',{}) for k in ('left','right','spread','elbowL','elbowR')):
        return 'gesture', actor, []
    if f == take['hit']:
        if act in TRAVEL or act in BODY:
            return 'movement', actor, []
        if act in FACE or token in QUESTIONS:
            return 'reaction', actor, []
        if act in ('point', 'wave', 'stop', 'reach', 'show', 'reveal', 'custom'):
            return 'gesture', actor, []
        return 'emphasis', actor, []
    if token in LOCATIONS:
        return 'geography', actor, []
    if person:
        return 'identity', cue.get('actor', person), []
    if token in TURNS or token in QUESTIONS:
        return 'turn', actor, []
    if act in TRAVEL:
        return 'travel', actor, []
    if act=='give' and f<take['hit'] and take['listener'] and token in ('ko','को','to'):
        return 'approach', actor, [key] if key else []
    if token in CONNECTORS:
        return 'link', actor, []
    if f > take['hit']:
        return 'result', actor, []
    return 'anticipation', actor, []


def reveal(mark):
    """A quick establishing move must still show the first piece of evidence."""
    if mark['length']<6 or set(mark['view'])-{'keep','speed','safe_margin','ease','show_props'}:
        return False
    if mark['take']['action']=='clap' or mark['proof']:return False
    return (mark['role'] in ('geography','travel','identity','anticipation','link','emphasis') or
            mark['role']=='movement' and mark['take']['action'] in TRAVEL)


def aerials(story, marks):
    """Choose readable exterior reveals without stealing a grip, a count or a rapid syllable."""
    selected = set()
    last = -1000
    for i, mark in enumerate(marks):
        take = mark['take']
        if story['places'][take['place']]['set'] not in OUTDOOR:
            continue
        if mark['view'].get('camera') == 'drone':
            selected.add(i)
            last = mark['f']
            continue
        if mark['f'] - last < 210:
            continue
        if not selected:
            # Prefer the first safe word of the first exterior, even when a
            # location noun occurs later. Respect an authored reveal nearby.
            for j in range(i,len(marks)):
                m=marks[j]
                if m['take']['place']!=take['place'] or m['f']-mark['f']>120:break
                if m['view'].get('camera')=='drone':break
                if not reveal(m):continue
                if len(marks)<=3 and m['take']['listener'] and m['take']['action'] in ('talk','question','listen'):
                    continue
                if any(n['view'].get('camera')=='drone' and n['take']['place']==take['place']
                       and n['f']-m['f']<=60 for n in marks[j+1:j+11]):break
                selected.add(j)
                last=m['f']
                break
            if selected:continue
        # Within one continuous exterior, establish once; revisit for a new route or location.
        if i and marks[i-1]['take']['place'] == take['place'] and mark['role'] != 'geography' and \
                not (mark['role'] == 'travel' and mark['f'] - last >= 360):
            continue
        candidates = []
        for j in range(i, len(marks)):
            m = marks[j]
            if m['take']['place'] != take['place'] or m['f'] - mark['f'] > 120:
                break
            if m['view'].get('camera') == 'drone':
                candidates = []
                break
            if not reveal(m):
                continue
            if len(marks)<4 and m['role'] not in ('geography','travel'):
                continue
            rank = {'geography': 55, 'travel': 28, 'anticipation': 14, 'link': 7}.get(m['role'], 0)
            if j==0 and m['role'] not in ('geography','travel','identity'):
                rank-=24
            # Let a catch or handoff read in the next word. Establish on the
            # first actor rather than saving the only aerial for a final "it".
            if m['role']=='identity' and j==i:rank+=9
            if j==len(marks)-1 and m['role'] in ('result','link'):rank-=30
            candidates.append((rank + min(16, m['length']) * 2 - (m['f'] - mark['f']) * .35, -j))
        if candidates:
            j = -max(candidates)[1]
            selected.add(j)
            last = marks[j]['f']
    return selected


def choices(mark):
    """Shot sizes follow what has to remain readable at phone size."""
    take, role = mark['take'], mark['role']
    actor, other = take['who'], take['listener']
    pair = other and mark['subject'] in (actor, other)
    act = take['action']
    if role == 'aerial':
        return [('drone', m) for m in FLY]
    if role == 'object':
        return [('insert', 'truck-right'), ('insert', 'push'), ('insert', 'arc-left')]
    if role in ('bite','sip'):
        return [('medium-close','truck-left'),('close','pull')]
    if role == 'flight':
        return [('two', 'truck-right'), ('high', 'crane-down'), ('wide', 'arc-left')] if pair else [('full', 'lead')]
    if role == 'approach' and pair:
        return [('two','truck-left'),('two','arc-left')]
    if role=='door':
        return [('full','truck-left'),('full','arc-right')]
    if role == 'contact':
        if pair and act in ('give', 'throw', 'catch', 'high_five', 'handshake'):
            return [('two', 'arc-right'), ('two', 'truck-left'), ('two', 'push')]
        return [('cowboy', 'push'), ('medium', 'arc-right'), ('full', 'truck-left')]
    if role == 'count':
        return [('cowboy', 'pull'), ('full', 'arc-right'), ('medium', 'truck-left')]
    if role in ('reaction', 'negation', 'turn'):
        return [('reaction', 'push'), ('close', 'arc-left'), ('eye', 'truck-right'), ('medium-close', 'pull')]
    if role == 'geography':
        return [('wide', 'crane-down'), ('high', 'truck-right'), ('full', 'arc-left')]
    if role in ('movement', 'travel'):
        if act in TRAVEL:
            return [('full', 'follow'), ('low', 'lead'), ('three-quarter', 'truck-right'),
                    ('high', 'crane-down')] if role=='travel' else [('full','follow'),('low','lead')]
        return [('full', 'crane-up' if act == 'jump' else 'truck-left'), ('high', 'arc-right'), ('full', 'pull')]
    if role == 'gesture':
        return [('cowboy', 'arc-left'), ('medium', 'push'), ('full', 'pedestal-up')]
    if role == 'result' and pair and act in ('give', 'high_five', 'question', 'talk', 'handshake'):
        return [('reaction', 'pull'), ('two', 'arc-left'), ('medium-close', 'truck-left')]
    if role == 'identity':
        if pair and act in ('talk','question','listen','whisper') and mark['word']['id']==take['first']:
            return [('two','truck-right'),('two','arc-left')]
        return [('medium-close', 'truck-left'), ('three-quarter', 'push'), ('medium', 'arc-right')]
    if role == 'link':
        return [('three-quarter', 'truck-left'), ('medium', 'arc-right'), ('cowboy', 'truck-right'),
                ('medium-close', 'pedestal-up')]
    if pair and act in ('talk', 'think', 'listen', 'nod', 'question', 'no'):
        return [('two', 'truck-right'), ('medium', 'arc-left'), ('close', 'push'), ('ots', 'push')]
    if act in BODY or take.get('chorus'):
        return [('full', 'arc-left'), ('high', 'crane-down'), ('wide', 'truck-right')]
    return [('medium', 'truck-right'), ('three-quarter', 'arc-left'), ('cowboy', 'pull'),
            ('medium-close', 'push'), ('eye', 'arc-right')]


def choose_view(m, previous, seed):
    """Avoid adjacent repeats, favour motivated changes and keep quick pickups on axis."""
    options = choices(m)
    n = len(previous)
    if m['role']=='aerial':
        # Vary the path across establishes without random jitter between frames.
        count = sum(s['camera']=='drone' for s in previous)
        return options[count % len(options)]
    cursor = (seed + n * 7 + m['take']['id'] * 3) % len(options)
    options = options[cursor:] + options[:cursor]
    def penalty(pair):
        angle, move = pair
        return sum((8 if angle == s['camera'] else 0) + (5 if move == s['move'] else 0)
                   for s in previous[-1:]) + sum(1 for s in previous[-5:] if angle == s['camera'])
    return min(options, key=penalty)


def validate_view(s, place, props):
    tag = f"Word {s['id']}: "
    angle, move = s['camera'], s['move']
    require(angle in ANGLES and move in MOVES and s['ease'] in EASE, tag + 'invalid camera, move or ease')
    require(s['subject'] in s['positions'], tag + 'camera subject is absent')
    require((angle not in PAIR and move != 'rack') or s['listener'] and
            s['subject'] in (s['who'], s['listener']), tag + 'camera requires a pair')
    if move=='rack':
        require(s['stop']-s['f']>=4,tag+'a rack needs at least four frames to show both focus marks')
        require({s['who'],s['listener']}<=set(s.get('keep',[])),tag+'keep both rack subjects in frame')
    require(angle != 'drone' or place['set'] in OUTDOOR, tag + 'use a crane or high shot indoors')
    require(angle != 'drone' or (move in FLY and s['stop'] - s['f'] >= 6),
            tag + 'a drone needs a moving aerial path and at least six frames')
    require(move not in FLY or angle=='drone', tag+'aerial movement needs a drone camera outdoors')
    require('target' in s or angle not in ('macro', 'insert'), tag + 'provide a target or focus_prop')
    if 'target' in s:
        p = s['target']
        require(isinstance(p, (tuple, list)) and len(p) == 3 and all(type(v) in (float, int) and
                isfinite(v) for v in p), tag + 'invalid focus target')
    if 'focus_prop' in s:
        require(s['focus_prop'] in props, tag + 'missing focus prop')
    if 'lead_room' in s:
        require('target' not in s and angle not in PAIR and len(s.get('keep',()))<=1,
                tag+'lead_room needs a single subject without a fixed or moving target')
    if 'show_props' in s:
        require(isinstance(s['show_props'],list) and all(k in props for k in s['show_props']),
                tag+'missing visible prop')
    for key in ('auto_fit','protect_hands'):
        if key in s:require(type(s[key]) is bool,tag+key+' must be a boolean')
    if 'keep' in s:
        require(isinstance(s['keep'], list) and s['keep'] and all(k in s['positions'] for k in s['keep']),
                tag + 'missing framing subject')
    for key, lo, hi in [('az', -360, 360), ('el', -85, 89.5), ('roll', -180, 180), ('speed', .1, 3),
                        ('lens', 12, 200), ('span', .01, 200), ('fstop', .7, 32), ('safe_margin', 0, .2999),
                        ('lead_room',-.24,.24)]:
        if key in s:
            v = s[key]
            require(type(v) in (float, int) and isfinite(v) and lo <= v <= hi, tag + 'invalid ' + key)


def travel_axis(s,t,prev,view):
    """Keep automatic coverage on one side of the actor's line of travel."""
    if t['action'] not in TRAVEL or not t.get('distance') or s['subject']!=t['who']:return
    if s['camera'] not in ANGLES:return
    if s['camera'] in PAIR or 'target' in view or 'focus_prop' in view:return
    start=t['positions'][t['who']]
    direction=degrees(atan2(t['to'][0]-start[0],start[1]-t['to'][1]))
    az=s.get('az',ANGLES[s['camera']][3])
    if prev and prev['take']==t['id'] and 'screen_side' in prev:
        side=prev['screen_side']
    else:
        delta=sin(radians(az-direction))
        side=1 if delta>=0 else -1
    if 'az' not in view and not s['matched']:
        # Follow, low lead and side tracking have different cross-track offsets.
        offset={'follow':32,'lead':19,'drone-in':43,'drone-rise':37,'drone-pass':51,
                'truck-right':56,'truck-left':58}.get(s['move'],42)
        az=(direction+side*offset+180)%360-180
        s['az']=round(az,3)
    s['screen_side']=side


def separate_views(s,prev,story,view):
    """Compare actual exit/entry bearings, including the truck and arc offsets.

    A medium and a close view can end up the same size after fitting hands.
    Separate those angles before the fit. Leave rapid matches, explicit marks,
    aerials, inserts and cuts to a different subject under their own direction.
    """
    if (not prev or 'az' in view or s['matched'] or s['subject']!=prev['subject'] or
        {prev['camera'],s['camera']}&{'ots','reverse-ots','pov','drone','top','bird'} or
        s['purpose'] in ('bite','sip')):
        return
    if s['camera']!=prev['camera'] and ('target' in s or 'target' in prev or
            (s['camera']=='two')!=(prev['camera']=='two')):
        return
    def bearing(shot,f):
        pts={k:[*xy,0] for k,xy in shot['positions'].items()}
        sizes={k:story['cast'][k].get('size',1) for k in pts}
        pose=camera(shot,pts,sizes,f)
        x,y,_=[b-a for a,b in zip(pose['aim'],pose['at'])]
        return degrees(atan2(x,-y)),degrees(atan2(pose['at'][2]-pose['aim'][2],(x*x+y*y)**.5))
    first,up=bearing(s,s['f'])
    last,down=bearing(prev,prev['stop']-1)
    diff=(first-last+180)%360-180
    if abs(diff)>=14 or abs(up-down)>=14:return
    az=s.get('az',ANGLES[s['camera']][3])
    sign=1 if last<0 else -1
    if 'screen_side' in s:
        start=s['positions'][s['who']]
        route=degrees(atan2(s['to'][0]-start[0], start[1]-s['to'][1]))
        side=s['screen_side']
        offset=side*((az-route+180)%360-180)
        sign=side if offset<=39 else -side
        # Preserve a forward three-quarter view and the side of the path.
        adjust=max(15,min(72,offset+side*(sign*22-diff)))-offset
        az+=side*adjust
    else:
        az+=sign*22-diff
    s['az']=round((az+180)%360-180,3)


def compose(m, previous, story, plan):
    w, t, v = m['word'], m['take'], m['view']
    role, subject, proof = m['role'], m['subject'], m['proof']
    duration = m['length']
    angle, move = choose_view(m, previous, story.get('seed', 24))
    interior=(not previous and story['places'][t['place']]['set'] not in OUTDOOR and reveal(m))
    if interior:
        angle,move=('two' if t['listener'] and t['action'] in ('talk','question') else 'high'),'crane-down'
    prev = previous[-1] if previous and previous[-1]['place'] == t['place'] else None
    if role == 'result' and t['action'] == 'give' and t['listener'] and 'actor' not in w['cue']:
        subject = t['listener']
    # A very short word stays on the same subject with a small new camera angle.
    # Let a gift, a palm contact or a negation override the matching rule.
    match = (prev and duration <= 4 and not v and prev['subject'] == subject and
             prev['camera'] in (natural.PORTRAITS-PAIR) | {'full','low','two','high'} and
             (prev['camera'] not in PAIR or prev['camera']=='two' and t['listener'] and
              {t['listener'],t['who']}=={prev['who'],prev['listener']}) and
             'target' not in prev and (role in ('link', 'anticipation', 'emphasis', 'identity', 'result', 'travel')
             or role=='turn' and t['action'] in TRAVEL and clean(w['word']) in CONNECTORS))
    if match:
        angle = prev['camera']
        move = 'truck-right' if prev['move'] != 'truck-right' else 'arc-right'
    elif duration<=4 and not v and role=='travel':
        angle,move='full','follow'
    angle = v.get('camera', angle)
    move = v.get('move', 'drone-in' if angle=='drone' and move not in FLY else move)
    if angle != 'drone' and move in FLY and 'move' not in v:
        move = 'crane-down'
    if 'camera' in v and angle in PAIR and 'subject' not in v:
        subject = t['who']
    # Increase the distance covered on the existing clock. Keep brief links,
    # close contacts and multi-camera matches legible at their original size.
    opening=not previous and (angle=='drone' or interior)
    if angle=='drone':strength=2.35 if not previous else 1.95
    elif interior:strength=1.92
    elif match or duration<=4:strength=1.04
    elif role in ('movement','travel','gesture','geography'):strength=1.8
    elif role in ('object','count','contact','bite','sip','reaction','negation','door','flight'):strength=1.28
    else:strength=1.42
    s = {k: t[k] for k in ('line', 'place', 'who', 'listener', 'speaker', 'action', 'positions',
                            'altitude', 'floor', 'to', 'face', 'show_props', 'protect_hands',
                            'also_pickup', 'also_release', 'keep', 'safe_margin') if k in t}
    s.update(id=w['id'], take=t['id'], on=w['local'], first=w['id'], last=w['id'], hit=w['f'],
             f=m['f'], stop=m['f'] + duration, camera=angle, move=move, purpose=role, subject=subject,
             speed=strength, ease='out' if opening else 'smooth', matched=bool(match))
    if interior:s['el']=15 if angle=='two' else 19
    s.update(v)
    if move=='rack' and s['listener']:
        s.setdefault('keep',[s['who'],s['listener']])
    if role in ('bite','sip'):
        # A front-on apple or cup covers the speaking mouth. Look across
        # the lip contact from the free side, with the near eye above it.
        from business import owner_at
        owner=owner_at(plan,t['place'],proof[0],w['f'])[0]
        side=1 if owner and owner[1]=='right' else -1
        s.setdefault('az',(t['headings'][subject]+side*57+180)%360-180)
        s.setdefault('el',9)
    if angle == 'drone':
        s.setdefault('az', {'drone-pass':-21,'drone-rise':13}.get(move,31))
        s.setdefault('el', {'drone-pass':50,'drone-rise':41}.get(move,44))
    if angle in ANGLES and 'az' not in s and angle not in ('ots','reverse-ots','pov'):
        yaw = t['headings'].get(s['subject'], 0)
        # Keep both sides of dialogue on the same side of the action axis.
        az = ANGLES[angle][3]
        if angle in natural.PORTRAITS or angle in ('cowboy', 'full', 'low', 'insert'):
            az = min(52, max(-52, .48 * ((yaw + 180) % 360 - 180) + az * .67))
        if match:
            # Match the actual outgoing bearing, including the previous arc or truck.
            pts = {k: [*xy,0] for k,xy in prev['positions'].items()}
            sizes = {k: story['cast'][k].get('size',1) for k in pts}
            outgoing = camera(prev,pts,sizes,prev['stop']-1)
            dx,dy,_ = [b-a for a,b in zip(outgoing['aim'],outgoing['at'])]
            last = degrees(atan2(dx,-dy))
            # A quick phrase makes one advancing arc. Reversing the truck on
            # every syllable causes a visible back-and-forth wobble.
            step=prev.get('match_step',0)+1
            toward=(yaw-last+180)%360-180
            sign=prev.get('match_sign',prev.get('screen_side',1 if toward>0 else -1))
            baseline=prev.get('match_axis',last)
            # After a long group ease into a pedestal move. Limit the arc so a
            # run never turns into a reverse and a profile stays recognisable.
            s.update(match_axis=baseline,match_step=step,match_sign=sign)
            if step<=4:
                az=(last+sign*(8-.65*step)+180)%360-180
                s['el']=max(-80,min(85,prev.get('el',ANGLES[angle][4])+.95))
                kind='truck' if step%2 else 'arc'
                move=s['move']=kind+('-right' if sign>0 else '-left')
            else:
                az=(baseline+sign*24+180)%360-180
                s['el']=max(-70,min(78,prev.get('el',ANGLES[angle][4])+(3.6 if ((step-5)//4)%2==0 else -3.6)))
                move=s['move']='pedestal-up' if ((step-5)//4)%2==0 else 'pedestal-down'
            if 'span' in prev:s['span']=prev['span']
            if 'lens' in prev:s['lens']=prev['lens']
        elif prev and angle == prev['camera'] and abs(prev.get('az', az) - az) < 10:
            az += 16 if az < 12 else -16
        s['az'] = round(az, 3)
    travel_axis(s,t,prev,v)
    if role == 'object' and angle in ('insert', 'macro') and 'target' not in s:
        s.setdefault('focus_prop', proof[0])
    if 'focus_prop' in s:
        key = s['focus_prop']
        props = plan['props'][t['place']]
        require(isinstance(key,str) and key in props, f"Word {w['id']}: unknown focus prop {key}")
        require('target' not in s, f"Word {w['id']}: choose a fixed target or a moving focus_prop")
        from continuity import state
        require(state(plan, t['place'], key, w['f'])[0], f"Word {w['id']}: {key} is absent")
        # Blender replaces this planning estimate with the current mesh centre every frame.
        s['target'] = props[key].get('at') or [*t['positions'][t['who']], 1.3 + t['floor'][t['who']]]
        s['prop'] = key
        proof = list(dict.fromkeys([*proof,key]))
        # An incoming palm gives a static object insert a beginning and an end.
        # Protect the reaching hand only, so the off hand cannot widen the insert.
        event=t.get('contact_event')
        if (event and event['key']==key and event['action'] in ('pickup','grab','open','close','place','throw','catch')
                and s['f']<event['frame'] and s['stop']>event['frame']-event['lead']):
            s['detail_hand']=[event['who'],event['hand']]
    if t.get('held') and w['f']==t['hit']:
        proof=[*proof,t['held']]
        s.setdefault('protect_hands',True)
    if t.get('prop') and w['f']>t['hit'] and t['action'] in ('open','close','place','drop','give'):
        proof=[*proof,t['prop']]
    if proof:
        require(isinstance(s.get('show_props',[]),list), f"Word {w['id']}: show_props must be a list")
        s['show_props'] = list(dict.fromkeys([*s.get('show_props', []), *proof]))
    if role=='door' and 'target' not in s:
        # Give the door's swing room to clear the actor; the knob is the proof.
        knob=t.get('contact_event',{}).get('target')
        if knob:
            s.setdefault('span',6.8)
            s['target']=[(t['positions'][subject][0]+knob[0])/2,knob[1],knob[2]+.08]
    if role in ('contact', 'count', 'gesture','approach','door') or t['action'] == 'clap':
        s.setdefault('protect_hands', True)
    if role in ('contact','approach') and t['action'] in ('give','handshake','high_five') and t['listener']:
        s.setdefault('keep',[t['who'],t['listener']])
    if t.get('held') and angle not in ('close', 'reaction', 'eye', 'medium-close'):
        s['held'] = t['held']
    if role == 'flight' and t['listener'] and angle not in ('insert','macro'):
        s.setdefault('keep', [t['who'], t['listener']])
    if t.get('chorus') and role in ('movement', 'contact', 'result', 'reaction','emphasis'):
        s.setdefault('keep', [t['who'], *t['chorus']])
    natural.lens(s, angle, move)
    validate_view(s, story['places'][t['place']], plan['props'][t['place']])
    separate_views(s,prev,story,v)
    if (angle in natural.PORTRAITS-PAIR and not s.get('protect_hands') and
            'target' not in s and len(s.get('keep',()))<=1 and 'lead_room' not in s):
        # Leave space in the direction of the gaze. Preserve the screen mark
        # over rapid matched views even as the viewing angle changes.
        bearing=t['headings'].get(s['subject'],0)
        room=.115*sin(radians(bearing-s.get('az',ANGLES[angle][3])))
        s['lead_room']=prev.get('lead_room',0) if match else round(room,4)
    return s


def cut(story, plan):
    """Compile once, after ownership, tracks, claps and effects have been solved."""
    takes = plan['shots']
    words = plan['words']
    marks = []
    for i, w in enumerate(words):
        t = takes[w['shot'] - 1]
        f = w['f'] if i else 1
        stop = words[i+1]['f'] if i+1 < len(words) else plan['frames'] + 1
        role, subject, proof = evidence(t, w, plan)
        v = dict(t['opening_view']) if w['id'] == t['first'] else {}
        override = word_view(w['cue'])
        if 'cut_mode' not in story and story.get('voice') and v.get('move')=='locked' and 'move' not in override:
            # Migrate old line-length stills to a small lateral detail reveal.
            # Explicit cue.view choices and directed word locks are always respected.
            v.update(move='truck-left' if i%2 else 'truck-right',speed=.68)
            plan['review'].append(f"Word {w['id']}: check the former locked view in motion.")
        if 'camera' in override and override['camera']!=v.get('camera'):
            v={k:v[k] for k in ('keep','safe_margin','protect_hands','show_props') if k in v}
        if 'focus_prop' in override:v.pop('target',None)
        if 'target' in override:v.pop('focus_prop',None)
        v.update(override)
        if 'focus_prop' in v and 'camera' not in v:v['camera']='insert'
        w['evidence'].update(action_role=role, action_subject=subject)
        marks.append(dict(word=w, take=t, f=f, length=stop-f, role=role,
                          subject=subject, proof=proof, view=v))
    rhythm=story.get('camera_rhythm','word')
    require(rhythm in ('word','action'),'camera_rhythm must be action or word')
    plan['camera_rhythm']=rhythm
    if rhythm=='action':
        from glide import direct
        shots=direct(marks,story,plan)
    else:
        shots = []
        aerial = aerials(story, marks)
        for i, mark in enumerate(marks):
            if i in aerial:
                mark['role'] = 'aerial'
            shots.append(compose(mark, shots, story, plan))
    for i, mark in enumerate(marks):
        s = shots[i]
        w = mark['word']
        w.update(take=s['take'], shot=s['id'])
        acting_keys(w,s)
        w['evidence'].update(purpose=s['purpose'], subject=s['subject'], camera=s['camera'], move=s['move'])
    plan.update(takes=takes, shots=shots)
    starts = [s['f'] for s in shots]
    for event in [*plan['events'], *plan.get('transitions', ()), *plan['motion_fx']]:
        event['take'] = event['shot']
        f = event.get('frame', event.get('f'))
        event['shot'] = bisect_right(starts, f)
    # Physical phenomena cross edits in set space. Lens effects end at the actual camera cut.
    from motion_fx import CAMERA
    retained = []
    flights = {}
    for event in plan['motion_fx']:
        shot = shots[event['shot']-1]
        if event['kind'] in CAMERA:
            if event['source'] == 'auto' and (shot['move'] in ('locked','rack','whip','impact','dolly-zoom')
                                              or shot['camera'] == 'drone' or
                                              min(event['stop'],shot['stop'])-event['f']<4):
                continue
            event['stop'] = min(event['stop'], shot['stop'])
            if event['stop'] - event['f'] < 2:
                plan['review'].append(f"F{event['f']}: cut too short for {event['kind']}; inspect the action.")
                continue
            if event['kind'] == 'focus_pull':
                if 'fstop' in marks[shot['id']-1]['view'] and shot['fstop']>=8:
                    if event['source']=='auto':continue
                    require(False, f"Word {shot['id']}: a focus pull needs depth of field (fstop < 8)")
                shot['fstop']=min(shot['fstop'],7.1 if shot.get('protect_hands') else 5.6)
        event['last_shot'] = bisect_right(starts, event['stop']-1)
        if event['source']=='auto' and event['kind']=='trail' and 'prop' in event:
            key=(shot['place'],event['prop'],event['actor'],event['color'],event['strength'])
            prev=flights.get(key)
            if prev and prev['stop']==event['f']:
                # Same ball, same flight; a cut to the receiver must not restart the ribbon.
                prev.update(stop=event['stop'],last_shot=event['last_shot'])
                continue
            flights[key]=event
        event['id'] = len(retained) + 1
        retained.append(event)
    plan['motion_fx'] = retained
    if plan['lead']:
        plan['hero_shots'] = [s['id'] for s in shots if framed(plan['lead'], s)]
        if not plan['hero_shots']:
            plan['needs_direction'].append('Show Deepu in a word shot: check subject, keep and framing.')
    from pace import validate
    validate(plan)
