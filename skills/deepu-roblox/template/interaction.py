"""Shared motion curves for the performer, the prop and the contact report."""
import math
from direct import ease,require

BALL_MOUNT=(0,-.118,.113)

def cradle(yaw,hand):
    """Hold the ball forward and above the open palm, with room for the thumb."""
    a=math.radians(yaw+(12 if hand=='left' else -12))
    return (math.sin(a),-math.cos(a),1.34)

def arc(a,b,u):
    """The same set-local arc drives the ball and the eyes following it."""
    u=max(0,min(1,u))
    x,y,z=[p+(q-p)*u for p,q in zip(a,b)]
    return [x,y,z+3.1*u*(1-u)]

def pass_tangents(release,catch,actions,cast):
    """Drive the hands through contact, using the flight direction in set space.

    The precise palm surfaces are measured later in Blender. Estimate their
    centres here so the wrist leads into the same arc even when the two actors
    are facing each other. Preserve explicitly calibrated contact positions.
    """
    duration=release['flight']
    if duration<4:return
    def estimate(event):
        take=actions[event['shot']-1]
        name=event['who']
        reach=cradle(take['headings'][name],event['hand'])
        return [p+.20*d*cast[name].get('size',1) for p,d in zip(event['target'],reach)]
    a,b=estimate(release),estimate(catch)
    for event,u in ((release,0),(catch,1)):
        if 'contact' in actions[event['shot']-1]:continue
        start,stop=(0,1/duration) if u==0 else (1-1/duration,1)
        delta=[y-x for x,y in zip(arc(a,b,start),arc(a,b,stop))]
        limit=.135*cast[event['who']].get('size',1)
        scale=min(1.,limit/max(1e-6,math.hypot(*delta)))
        event['hand_velocity']=[v*scale for v in delta]
        if u:
            # Reach as the ball comes over the top of the arc. Keep all IK
            # inside the receiving take and leave the exact catch unchanged.
            take=actions[event['shot']-1]
            event.update(lead=min(14,event['frame']-take['f']),
                         tail=min(12,take['stop']-1-event['frame']))


def pass_reach(event,t,weight):
    """Accelerate the throw and cushion the catch without changing the hit frame."""
    throwing=event['action']=='throw'
    # Let the ball clear the palm; a catching palm yields farther after
    # contact than it reaches out before it. Fade into the arm animation.
    gain=(1.13 if t<0 else .61) if throwing else (.27 if t<0 else .82)
    advance=gain*t/(1+(t/3.25)**2)
    if not throwing and t>0:
        # Absorb momentum below the contact with a soft stop. Reversing the
        # wrist here made the ball bounce vertically before it could settle.
        advance=1.95*(1-math.exp(-.49*t))
    point=[p+advance*v for p,v in zip(event['target'],event['hand_velocity'])]
    return point,1-(1-weight)**1.65

def ready_catch(q,shot,name,f):
    """Let an idle receiver raise the catching hand before the ball arrives."""
    for flight in shot.get('flights',()):
        hand=flight.get('catch_hand')
        if not hand or name!=flight['catcher'] or q.get('action') not in ('hold','catch'):continue
        if q.get('carrying') and f<flight['end']:continue
        delta=f-flight['end']
        elbow='elbowL' if hand=='left' else 'elbowR'
        if delta<0:
            ready=ease((f-flight['start']+6)/11)*(1-ease((delta+8)/8))
            # Begin with a bent elbow and extend toward the incoming ball.
            lift=ease((f-flight['start'])/max(1,flight['end']-flight['start']-7))
            for key,goal in ((hand,33+22*lift),(elbow,25+9*lift)):
                q[key]+=(goal-q[key])*ready
        elif q['action']=='catch':
            settle=ease(delta/6)
            q[hand]+=(46-q[hand])*settle
            q[elbow]+=(36-q[elbow])*settle
        break

def follow_flight(q,shot,row,name,size,centres=None):
    f=row['frame']
    if not shot.get('follow_flight',True):return
    for event in shot.get('flights',()):
        if name not in (event['thrower'],event['catcher']):continue
        start,end=event['start'],event['end']
        strength=ease((f-start+6)/6)*ease((end+9-f)/8)
        if strength<=0:continue
        x,y,z=row['points'][name]
        path=(centres or {}).get((shot.get('place'),event['key'],start))
        if path:
            # The fitted ball is a different distance from each wrist. Use the
            # two measured centres even during anticipation and follow-through.
            a,b=path
            z+=q.get('lift',0)-q.get('bend',0)*size
        else:
            # Planning, uncalibrated rigs and legacy studies use the stock mount.
            a,b=([p+d for p,d in zip(event[k],BALL_MOUNT)] for k in ('a','b'))
        def target(frame):
            return arc(a,b,(frame-start)/(end-start))
        def look(frame):
            px,py,pz=target(frame)
            dx,dy=px-x,py-y
            heading=q['yaw']+(q.get('twist',0) if path else 0)
            yaw=(math.degrees(math.atan2(dx,-dy))-heading+180)%360-180
            pitch=math.degrees(math.atan2(z+1.90*size-pz,max(.32,math.hypot(dx,dy))))
            return yaw,pitch
        # Look slightly ahead of the catch; head and shoulders lag the eyes.
        eye,_=look(f+2)
        yaw,pitch=look(f-1)
        turn=max(-46,min(46,yaw*.65))
        for channel,goal in (('turn',turn),('pitch',max(-22,min(25,pitch*.73))-q['lean']*.67),
                             ('gaze',max(-1,min(1,(eye-turn)/31)))):
            q[channel]+=strength*(goal-q[channel])
        q['tracking']=event['key']
        if path:q['tracking_target']=target(f+2)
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
        if not owner or owner[0]!=name:continue
        using=s.get('held')==key and s['action'] not in ('carry','lift_box')
        if using and plan.get('cut_mode')!='word':continue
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
        if using:
            # Preserve the wrist's lift across a pickup → sip/bite transition.
            # Releasing the clearance target in a single frame drops the item
            # back through its support before the articulated arm catches up.
            influence*=1-ease((f-s['f'])/8)
        if influence<=0:continue
        rest[2]=max(rest[2],close[2]+.085*size)
        if current:
            weight=current['weight']
            rest=[a+weight*(b-a) for a,b in zip(rest,current['target'])]
            influence+=weight*(1-influence)
        q['targets'][hand]=dict(target=rest,weight=influence,clearance=True)
