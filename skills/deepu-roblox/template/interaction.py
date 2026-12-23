"""Shared motion curves for the performer, the prop and the contact report."""
import math
from direct import ease,require

def arc(a,b,u):
    """The same set-local arc drives the ball and the eyes following it."""
    u=max(0,min(1,u))
    x,y,z=[p+(q-p)*u for p,q in zip(a,b)]
    return [x,y,z+3.1*u*(1-u)]

def follow_flight(q,shot,row,name,size):
    f=row['frame']
    if not shot.get('follow_flight',True):return
    for event in shot.get('flights',()):
        if name not in (event['thrower'],event['catcher']):continue
        start,end=event['start'],event['end']
        strength=ease((f-start+6)/6)*ease((end+9-f)/8)
        if strength<=0:continue
        x,y,z=row['points'][name]
        def look(frame):
            px,py,pz=arc(event['a'],event['b'],(frame-start)/(end-start))
            dx,dy=px-x,py-y-.118
            yaw=(math.degrees(math.atan2(dx,-dy))-q['yaw']+180)%360-180
            pitch=math.degrees(math.atan2(z+1.90*size-pz-.113,max(.32,math.hypot(dx,dy))))
            return yaw,pitch
        # Look slightly ahead of the catch; head and shoulders lag the eyes.
        eye,_=look(f+2)
        yaw,pitch=look(f-1)
        turn=max(-46,min(46,yaw*.65))
        for channel,goal in (('turn',turn),('pitch',max(-22,min(25,pitch*.73))-q['lean']*.67),
                             ('gaze',max(-1,min(1,(eye-turn)/31)))):
            q[channel]+=strength*(goal-q[channel])
        q['tracking']=event['key']
        if name==event['catcher']:
            # Anticipate with the eyes; absorb the catch over the next several frames.
            q['lean']-=5*ease((f-end)/4)*ease((end+10-f)/6)
            if start<=f<=end:q['attentive']=True
        break

def mirror(q):
    for a,b in (('right','left'),('elbowR','elbowL'),('spreadR','spreadL'),('wristR','wristL')):
        q[a],q[b]=q[b],q[a]
    q['twist']=-q['twist']
    q['tilt']=-q['tilt']

def counted_claps(spec):
    """Keep the stressed word as a contact and fit distinct beats around it."""
    count=spec['clap_count']
    require(type(count)==int and 1<=count<=10,'clap_count must be an integer from 1 to 10')
    require('clap_on' not in spec,'Choose either clap_count or clap_on')
    f=spec['hit']
    for gap in range(14,5,-1):
        before=(f-spec['f'])//gap
        after=(spec['stop']-1-f)//gap
        if before+after+1>=count:
            first=f-max(0,count-1-after)*gap
            return [first+i*gap for i in range(count)]
    raise ValueError('Too little time for the requested clap count; extend the shot or hand-direct it')

def plan_claps(story,plan,shot,own):
    """One distinct close/open cycle per specified word, including repeats."""
    entries=[]
    if shot['action']=='clap':
        entries.extend((name,shot) for name in [shot['who'],*shot.get('chorus',[])])
    entries.extend((name,t) for name,t in shot['tracks'].items() if t['action']=='clap')
    if not entries:return
    group=plan['words'][shot['first']-1:shot['last']]
    words={w['local']:w for w in group}
    for name,spec in entries:
        require(not any(v[0]==name for v in own.values()),name+': release both hands before clapping')
        ids=spec.get('clap_on',[next(w['local'] for w in group if w['f']==spec['hit'])])
        require(isinstance(ids,list) and ids and all(type(i)==int and i in words for i in ids) and
                ids==sorted(set(ids)),name+': clap_on needs ordered word numbers in this shot')
        ids_by_frame={words[i]['f']:words[i] for i in ids}
        if 'clap_count' in spec:
            ids_by_frame={f:ids_by_frame.get(f) for f in counted_claps(spec)}
        times=list(ids_by_frame)
        require(spec['hit'] in times and all(spec['f']<=f<spec['stop'] for f in times),
                name+': keep clap_on inside the performance and include the hit word')
        require(all(b-a>=6 for a,b in zip(times,times[1:])),name+': leave at least six frames between claps')
        shot.setdefault('clap_frames',{})[name]=times
        for f,w in ids_by_frame.items():
            if ((w and 'sfx' in w['cue']) or 'sfx' in spec or not story.get('auto_sfx',True)
                or any(x['frame']==f for x in plan['sfx']+story.get('foley',[]))):continue
            plan['sfx'].append(dict(frame=f,word=w['id'] if w else None,effect='snap',volume=.13))

def clap_pose(q,shot,name,f):
    times=shot.get('clap_frames',{}).get(name)
    if not times:return
    hit=min(times,key=lambda x:abs(x-f))
    d=f-hit
    reach=ease((d+12)/7)*ease((13-d)/8)
    if not reach:return
    # The adapters replace the nominal half-width with the rig's palm surface.
    width=.196+.253*ease(abs(d)/(5 if d<=0 else 4))
    q['clapping']=dict(hit=hit,width=width,reach=reach)
    q['lean']+=reach*(3*math.cos(d*.4)-1)
    q['twist']*=1-reach

def lift_clear(q,plan,s,row,name,size):
    """Lift off a generated support before moving horizontally to a second hand."""
    from business import owner_at,relative
    f=row['frame']
    if not s.get('clear_supports',True) or q['seated'] or q['fallen']:return
    for key,spec in plan['props'][s['place']].items():
        if not spec.get('support') and not spec.get('supports'):continue
        owner,_=owner_at(plan,s['place'],key,f)
        if not owner or owner[0]!=name or s.get('held')==key and s['action'] not in ('carry','lift_box'):continue
        hand=owner[1]
        current=q['targets'].get(hand)
        if current and current['weight']>=.9999:continue
        if q['action'] in ('throw','drop','drive','climb','swim','fall'):continue
        pos=row['points'][name]
        h=pos[2]+(1.39+.016*math.sin(.135*f))*size
        rest=relative(pos,q['yaw'],(.617 if hand=='left' else -.617)*size,.424*size,h)
        sites=([spec['at']] if spec.get('support') and spec.get('at') else [])+spec.get('supports',[])
        close=min(sites,key=lambda p:math.dist(p[:2],rest[:2]))
        distance=math.dist(close[:2],rest[:2])
        influence=ease((.88-distance)/.28)
        if influence<=0:continue
        rest[2]=max(rest[2],close[2]+.085*size)
        if current:
            weight=current['weight']
            rest=[a+weight*(b-a) for a,b in zip(rest,current['target'])]
            influence+=weight*(1-influence)
        q['targets'][hand]=dict(target=rest,weight=influence,clearance=True)
