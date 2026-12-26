"""Evaluate blocking, weight, eye lead and word accents at any frame, including seeks."""
import math
import npc
from direct import FPS, POSE, clamp, ease, takes
from space import heading,sample
from gestures import apply
from business import arm_targets,carry_pose,relative
from speech import cue_speech
from interaction import follow_flight,mirror,clap_pose,lift_clear


def stride(distance, travel, run=False):
    """Legacy study and sneak gait, with at least one foot always planted."""
    if travel < .001:
        return [(0,0),(0,0)]
    steps = max(2,math.ceil(travel/(.42 if run else .31))+1)
    step = travel/(steps-1)
    phase = distance/travel*steps
    feet = []
    for side in range(2):
        k = min(steps-1, math.floor(phase))
        if k%2 != side:
            k -= 1
        u = clamp(phase-k)
        depart = max(0,k-1)*step
        arrive = min(travel,(k+1)*step)
        planted = depart+(arrive-depart)*ease(u)
        feet.append((distance-planted,math.sin(math.pi*u)*(.18 if run else .115)))
    return feet


def locomotion(distance, travel, peak, run):
    """Distance-driven walk or run. Return shoe targets and an unbroken step phase.

    The pelvis crosses each footfall at an integer phase. Alternate feet stay
    at that world mark for the entire support interval. A walk has overlapping
    supports; a run has a short flight between them. At each end of the route
    both shoes share the start or finish line. All lengths are in rig metres.
    """
    if travel<.001:return [(0,0),(0,0)],0.
    maximum=1.08 if run else .57
    preferred=max(.54 if run else .30,min(maximum,peak*(.22 if run else .355)))
    steps=max(1,round(travel/preferred),math.ceil(travel/maximum))
    length=travel/steps
    phase=clamp(distance/travel)*steps
    support=min(.38,.24/length) if run else .535
    height=(.228 if run else .111)*min(1.,length/.48)
    feet=[]
    for side in range(2):
        # Right shoe lands on odd steps, left on even steps. Interpolate
        # only while the corresponding shoe is above the ground.
        previous=math.floor((phase+side+1)*.5)*2-side-1
        a=max(previous,0)
        b=min(previous+2,steps)
        start=0. if previous<0 else previous+support
        end=float(steps) if previous+2>steps else previous+2-support
        t=clamp((phase-start)/(end-start)) if b>a else 0.
        planted=length*(a+(b-a)*ease(t))
        rise=height*math.sin(math.pi*t)**1.4 if 0<t<1 else 0.
        feet.append((distance-planted,rise))
    return feet,phase


def track(keys,f):
    if not keys:
        return 0
    if f <= keys[0][0]:
        return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if f <= b:
            return x+(y-x)*ease((f-a)/max(1,b-a))
    return keys[-1][1]


class Tracks(dict):
    def __init__(self):
        super().__init__()
        self.endposes={}
        self.words={}
        self.people={}
        self.blink_windows={}
        self.flight_centres={}

def cue_keys(plan):
    """Additional absolute pose channels at word onsets; no implicit zeroing between accents."""
    out = Tracks()
    for s in takes(plan):
        group = plan["words"][s["first"]-1:s["last"]]
        people = {}
        for w in group:
            who=w['cue'].get('actor',s['who'])
            channels=people.setdefault(who,{})
            if w['cue'].get('blink'):
                # Suppress incidental blinks either side of an authored reaction,
                # including an adjacent cut that shows the same performer.
                out.blink_windows.setdefault(who,set()).update(range(w['f']-14,w['f']+19))
            for key,value in w["cue"].get("pose",{}).items():
                channels.setdefault(key,[]).append((w["f"],value))
            for mark in w.get('acting_keys',()):
                actor=people.setdefault(mark['actor'],{})
                for key,value in mark['pose'].items():
                    actor.setdefault(key,[]).append((mark['frame'],value))
        for controls in people.values():
            for keys in controls.values():keys.sort()
        out[s["id"]] = people.get(s['who'],{})
        out.people[s['id']]=people
        out.words[s["id"]]=group
    return out


def shoe_targets(feet,m,d,yaw,size,stance=.205):
    """Place planted shoes in the set's coordinates, including bends in the route."""
    angle=math.radians(yaw)
    base=sample(m['path'],d)
    result=[]
    for i,(lag,z) in enumerate(feet):
        u=max(0,min(m['distance'],d-lag*size))
        plant=sample(m['path'],u)
        orient=m.get('yaw',0) if u<1e-6 else heading(m['path'],u)
        a=math.radians(orient)
        side=(2*i-1)*stance
        dx=(plant[0]-base[0])/size+side*math.cos(a)
        dy=(plant[1]-base[1])/size+side*math.sin(a)
        result.append((dx*math.cos(angle)+dy*math.sin(angle)-side,
                       dy*math.cos(angle)-dx*math.sin(angle),orient-yaw))
    return result


def eyelids(frame,seed):
    """Uneven intervals and a slower reopening. Phase survives cuts and seeks."""
    span=96+seed%33
    slot,offset=divmod(frame+seed,span)
    middle=span//2+((slot*13+slot*slot*3+seed*17)%35-17)
    d=offset-middle
    return ease(abs(d)/(2.35 if d<0 else 4.35))


def word_accents(q, name, take, words, f, action):
    """Lead with the eyes, follow with the head, then settle the shoulders.

    Evaluate absolute frame offsets, including the approach on the previous
    camera. Never synthesize another reach, step, blink or hand transfer.
    """
    if action in ('sleep','fall','drive','climb','swim') or q.get('tracking'):
        return
    for w in words:
        age=f-w['f']
        if not -5<=age<=9:continue
        proof=w['evidence']
        if proof['actor']!=name and proof['action_subject']!=name:continue
        role=proof['action_role']
        if action=='custom' and w['cue'].get('pose'):continue
        size=min(1.,max(.3,(w['stop']-w['f'])/7))
        if role in ('link','travel','geography'):size*=.38
        if action in ('run','jump','walk','clap'):size*=.45
        def pulse(peak):
            t=age-peak
            return size*ease((t+4)/4)*ease((6-t)/6)
        if role in ('object','count','contact','approach'):
            q['pitch']+=5.7*pulse(0)
            q['brow']+=.21*pulse(-1)
        elif role in ('turn','reaction','negation','result'):
            q['pitch']-=3.3*pulse(1)
            q['brow']+=.32*pulse(0)
            q['tilt']+=2.7*pulse(2)
        else:
            q['pitch']+=2.35*pulse(1)-1.12*pulse(-2)
        if not q['targets'] and action in ('hold','talk','listen','think','no','question','nod','smile','shock'):
            sign=-1 if take['headings'][name]<0 else 1
            q['turn']+=sign*(2.75*pulse(1)-1.05*pulse(-2))
            q['gaze']=max(-1,min(1,q['gaze']+sign*.14*pulse(-1)))
            q['lean']+=1.55*pulse(3)-.64*pulse(-1)
            q['roll']-=sign*1.3*pulse(3)
            if action in ('hold','talk') and not q.get('grip_focus'):
                q['elbowR']+=5.8*pulse(3)
                q['wristR']+=3.4*pulse(4)


def _pose(name,row,plan,story,curves):
    f, n = row["frame"],row.get("take",row["shot"])
    actions=takes(plan)
    s, actor = actions[n-1], story["cast"][name]
    master=s
    motion=s["tracks"].get(name)
    d=row['distance']
    if motion:
        d=row['parallel'][name]
        s=dict(s,who=name,listener=s['who'],face=motion.get('face','neutral'),
               action=motion['action'],f=motion['f'],stop=motion['stop'],hit=motion['hit'],
               distance=motion['distance'],path=motion['path'],energy=motion.get('energy',actor.get('energy',1)),
               chorus=[])
        s.pop('apex',None)
        if 'apex' in motion:s.update(apex=motion['apex'],air_half=motion['air_half'])
        if not motion['f']<=f<motion['stop']:
            s.update(action='hold',face='neutral')
    lead = s["who"]==name
    chorus = name in s.get("chorus",[])
    listen = s["listener"]==name and not chorus
    speaking = s["speaker"]==name
    hit = s.get("apex",s["hit"])+(0 if lead or chorus else (4 if listen else 7))
    t = clamp((f-s["f"])/max(1,s["stop"]-s["f"]-1))
    delta = f-hit
    beat=s.get("energy",actor.get("energy",1))
    before=max(5,min(14,round((10 if s['action'] in ('jump','cheer') else 7)/beat)))
    p = ease((delta+before)/before)*(1-ease((delta-5)/(before+4)))
    bounce = math.sin(math.pi*clamp((delta+4)/6))
    pre = math.exp(-((delta+5)/2.2)**2)
    seed = sum((i+1)*ord(c) for i,c in enumerate(name))+story.get("seed",24)
    local = f/FPS+(seed%1013)*.53
    a = s["action"] if lead or (chorus and not s["distance"]) else "hold"
    if listen and s["action"] in ("hug","give","handshake","high_five"):
        a="receive" if s["action"]=="give" else s["action"]
    face = s["face"] if lead else (s.get("reaction","surprise") if chorus or listen and delta >= 0 else "neutral")
    q = {channel:0. for channel in POSE}
    breath=local*(1.44+.042*(seed%9))+.22*math.sin(local*.68)
    weight=.73*math.sin(local*.91)+.27*math.sin(local*1.97+.54)
    q.update(left=2.1*math.sin(breath-.42)+weight,right=-1.85*math.sin(breath+.16)+.45*weight,spread=3,
             turn=1.4*math.sin(local*1.13)+.47*math.cos(local*2.35),
             pitch=1.08*math.cos(breath-.29),sway=.017*weight,bend=.005*(1+math.sin(breath)))
    if a in ('talk','hold','listen','think','read','question','wave'):
        q['roll']=-1.05*weight
        q['tilt']=.7*weight+.33*math.sin(breath-.36)
    target = s.get("listener") if lead else s["who"]
    if target:
        x,y=row['points'][name][:2]
        tx,ty=row['points'][target][:2]
        heading_to_actor=math.degrees(math.atan2(tx-x,y-ty))
        body_angle=s['headings'][name]
        signed=(heading_to_actor-body_angle+180)%360-180
        glance=max(-1.,min(1.,signed/42))
        # A profile two-shot needs the near eye. Open the face toward the camera
        # without rotating the shoulders, and let the pupils track the partner.
        staged=s.get('camera') in ('two','group','wide','full','medium','cowboy','close','reaction','medium-close','eye')
        if staged and abs(body_angle)>47 and abs(signed)<34 and s.get('open_profile',True):
            # Follow the staged axis, never whip an actor's neck to a new lens.
            camera_pose=row.get('staging_camera',row.get('camera',{}))
            cam=camera_pose.get('steady_at',camera_pose.get('at',(x,y-4)))
            to_cam=(math.degrees(math.atan2(cam[0]-x,y-cam[1]))-body_angle+180)%360-180
            partial=max(-39,min(39,to_cam*.39))
            q['turn']+=partial+.25*signed
            q['gaze']=max(-1,min(1,(signed-partial)/36))*.8
        else:
            q["gaze"] = glance*ease((delta+11)/5)
            q["turn"] += max(-30,min(30,signed*.38))*ease((delta+7)/6)
    if lead:
        q["lean"] += 4*p-3*pre
        q["pitch"] += 6*bounce-4*pre
        q["bend"] += .031*pre
    elif listen:
        q["lean"] -= 7*p
        q["tilt"] += 8*p
        q["pitch"] -= 6*bounce
    if a=="wave":
        q.update(right=151*p,spread=3+(27+13*math.sin((f-hit)*.56))*p,tilt=6*p)
    elif a in ("point","reach","stop"):
        q["right"] = (112 if a=="stop" else 89)*p
        q["spread"] = 3+(11 if a=="point" else 3)*p
        q["lean"] = (9 if a=="reach" else -6)*p
    elif a=="shock":
        q.update(left=84*p,right=94*p,spread=5+4*p,lean=-4*p,tilt=4*p)
    elif a in ("cheer","jump"):
        q.update(left=158*p,right=161*p,spread=3+6*p,lean=-5*p,tilt=5*p)
        if a=="jump":
            edge=s['air_half']
            q["bend"] = .104*math.exp(-((delta+edge+1)/2.7)**2)+.086*math.exp(-((delta-edge-1)/2.6)**2)
            q["lean"]+=8*q["bend"]/.104
    elif a=="laugh":
        q.update(lean=-7*p+6*math.sin(delta*.76)*p,left=54*p,right=39*p,tilt=8*p)
    elif a=="no":
        q["turn"] += 23*math.sin(delta*.45)*p
    elif a=="think":
        q.update(tilt=9*p,right=105*p,spread=-12*p,pitch=-8*p)
    elif a=='notice':
        # Find the subject with the eyes first. If the listener is already
        # staged, keep their true bearing instead of imposing a screen side.
        if not target:
            side=1 if seed%2 else -1
            q['gaze']=side*.78*ease((delta+8)/4)*(1-.53*ease((delta+2)/6))
            q['turn']+=side*22*ease((delta+4)/6)
        q['brow']=.52*p
    elif a=="shrug":
        q.update(left=64*p,right=64*p,spread=47*p,tilt=-12*p)
    elif a=="bow":
        q.update(lean=27*p,pitch=12*p)
    elif a=="dance":
        cycle = math.sin(t*math.pi*4)
        q.update(left=72+60*cycle,right=72-60*cycle,spread=25,tilt=10*cycle,sway=.11*cycle,bend=.1*abs(cycle))
    elif a=="nod":
        q["pitch"] += 11*math.sin(delta*.47)*p
    elif a=="stomp":
        q.update(bend=.095*bounce,right=42*pre)
    elif a=="talk":
        q.update(right=39*p,left=18*bounce,spread=6+10*p)
        delivery=s.get('delivery')
        if delivery=='quiet':q.update(right=13*p,left=5*bounce,lean=5*p,spread=3)
        elif delivery=='aside':q.update(right=72*p,elbowR=66*p,lean=11*p,tilt=-9*p)
        elif delivery=='measured':q.update(right=21*p,left=9*bounce,tilt=3*p,spread=5)
        elif delivery=='open':q.update(right=34*p,left=35*p,spread=9+23*p)
        elif delivery=='emphatic':q.update(right=60*p,left=45*bounce,spread=7+15*p,lean=8*p)
    elif a=="question":
        q.update(right=47*p,left=26*p,spread=4+26*p,tilt=-9*p,brow=p)
    q["twist"]=.21*q["turn"]+1.15*math.sin(local*1.7)
    q["elbowR"]=4.3+1.25*math.sin(breath-.31)
    q["elbowL"]=3.8+.97*math.sin(breath-.56)
    if a in ("talk","think","stop","wave","laugh","shrug"):
        q["elbowR"]+=p*(28 if a in ("talk","think","laugh") else 9)
        q["elbowL"]+=p*(15 if a=="shrug" else 3)
    if a=='talk' and s.get('delivery')=='aside':q['elbowR']+=50*p
    if a in ('talk','wave','question','point','stop'):
        # Shoulder initiates; the wrist trails it and comes to rest a little later.
        side='L' if lead and s.get('hand')=='left' and a=='point' else 'R'
        overlap=ease((delta+before-2)/before)*(1-ease((delta-7)/(before+4)))
        q['wrist'+side]+=(5.8 if a=='wave' else 3.5)*overlap-1.6*pre
        q['tilt']+=1.1*math.exp(-((delta-7)/4.5)**2)
    apply(q,a,delta,p,t)
    if lead and s.get('hand')=='left' and a in ('throw','catch','pickup','grab','place','give','drop','open','close','drink','eat','eat_at_face','phone'):
        mirror(q)
    yaw = s["headings"][name]
    feet = [(0,0),(0,0)]
    if lead and s["distance"]:
        dest=heading(s["path"],d)
        yaw+=((dest-yaw+180)%360-180)*ease((f-s["f"])/min(7,max(1,s["stop"]-s["f"]-1)))
    if a=="turn_around" or motion and motion['action']=='turn_around':yaw+=180*ease(t)
    if a in ("walk","run","sneak"):
        size=actor.get('size',1)
        travel=s["distance"]/size
        natural_step='takes' in plan and a in ('walk','run')
        if natural_step:
            track_spec=motion or master
            feet,phase=locomotion(d/size,travel,track_spec['peak_speed']/size,a=='run')
            q['step_phase']=phase
        else:
            feet=stride(d/size,travel,a=='run')
        if actor.get('wardrobe') or actor.get('avatar') or npc.enabled(actor):
            q['shoes']=shoe_targets(feet,dict(path=s['path'],yaw=s['headings'][name],distance=s['distance']),d,yaw,size,
                                    .283 if actor.get('avatar') else .205)
        moving=ease(min(d,s["distance"]-d)/(.28*size))
        # A forward right foot is balanced by the left arm. Separate shoulder
        # rhythm from knee extension so a planted shoe cannot snap the wrist.
        swing=((34 if a=='run' else 21)*math.sin(math.pi*phase)*moving if natural_step
               else (feet[0][0]-feet[1][0])*70)
        q["twist"] = -swing*.16
        q["elbowR"]=q["elbowL"]=4+(29 if a=="run" else 5)*moving
        q.update(left=swing,right=-swing,lean=(10 if a=="run" else 4)*moving,
                   bend=.06*abs(swing/40),sway=.03*math.sin(d/size*9.5)*moving,turn=0)
        if natural_step:
            # Compress just after contact and recover in flight. Move the
            # torso over the loaded foot instead of oscillating in world time.
            load=math.cos(math.pi*(phase-.065))
            q['bend']=moving*((.013+.062*load**2) if a=='run' else (.023+.04*(1-load**2)))
            q['sway']=moving*(.024 if a=='run' else .037)*load
            q['roll']=moving*(2.1 if a=='run' else 1.25)*load
            q['pitch']-=moving*(4 if a=='run' else 1.7)
            q['elbowL']+=max(0,swing)*.31
            q['elbowR']+=max(0,-swing)*.31
            # Transfer weight before the first plant, then absorb the stop.
            # The shoe solver below retains the identical grounded route.
            start=track_spec['f']+30*track_spec.get('move_delay',0)
            end=start+30*track_spec.get('move_time',(track_spec['stop']-start-1)/30)
            ready=ease((f-start+7)/6)*(1-ease((f-start)/4))
            brake=ease((f-end+5)/5)*(1-ease((f-end)/8))
            scale=1 if a=='run' else .55
            q['lean']+=scale*(6.5*ready-4.4*brake)
            q['bend']+=scale*(.041*ready+.049*brake)
            q['roll']+=scale*(1.5*ready-1.25*brake)
            q['pitch']+=scale*(-3.25*ready+2.7*brake)
            q['elbowR']+=scale*(9*ready+6*brake)
            q['elbowL']+=scale*(6*ready+9*brake)
        if a=="sneak":q.update(bend=.12,lean=14)
        # Lower the hips before the knee reaches its extension limit.
        for (x,y,_),(_,rise) in zip(q.get('shoes',[]),feet):
            need=.61-rise-math.sqrt(max(0,.61**2-x*x-y*y))
            q['bend']=max(q['bend'],min(.145,need))
    if a=="stomp":
        feet[0] = (0,.18*math.sin(math.pi*clamp((delta+8)/8)))
    if a=="kick":feet[0]=(-.53*p,.39*p)
    if a in ("climb","swim"):
        u=q['stride']
        feet=[(-.12+sign*.10*u,.14+sign*.12*u) for sign in (-1,1)]
    q.update(yaw=yaw,feet=feet,targets=arm_targets(name,master,f),action=a)
    if q['targets']:
        # A partner can turn to the lens with the head while the shoulders stay
        # square to the grip. Start the receiving reach before the face reacts.
        reach=max(target['weight'] for target in q['targets'].values())
        q['twist']*=1-reach
        if a in ('give','receive','high_five','handshake','throw','catch'):
            q['lean']+=max(0,6-q['lean'])*reach
    # A seated pose persists until an explicit stand. The pivot stays behind the feet.
    old=s["stance"][name]
    sit=float(old in ("sit","drive"))
    fallen=float(old=="fall")
    transition=ease((f-s["f"])/max(1,min(16,max(9,s["hit"]-s["f"]),s["stop"]-s["f"]-1)))
    if lead and a=="sit":sit=transition if old!="sit" else 1.
    if lead and a=="drive":sit=1.
    if lead and a in ("stand","get_up"):
        sit*=1-transition;fallen*=1-transition
    if lead and a=="fall":fallen=transition
    if sit:
        height=s["seats"].get(name,{}).get("height",.38*actor.get('size',1))/actor.get('size',1)
        q['hips']=.36*sit
        q['bend']=q['bend']*(1-sit)+(.81-height-.2045)*sit
        if actor.get('avatar') and name in s['seats'] and a!='drive' and old!='drive':
            # Match the bottom of the fitted garment to the seat, including the longer hems.
            drop={'deepu-street':.039,'deepu-royal':.034}.get(actor['avatar'],.102)
            q['bend']+=drop*sit
        q['sway']*=1-sit
    q.update(seated=sit,fallen=fallen)
    if fallen:
        q.update(lean=q['lean']*(1-fallen)-87*fallen,bend=.48*fallen,hips=.11*fallen)
    if a=="drive" or old=="drive" and a not in ('stand','get_up'):
        size=actor.get('size',1)
        q['lift']=.47*size
        q.update(lean=2.,twist=0.,roll=0.)
        xy=row['points'][name]
        for side,hand in [(-1,'right'),(1,'left')]:
            q['targets'][hand]=dict(weight=1.,target=relative(xy,yaw,.586*size*side,.215*size,(xy[2] if len(xy)>2 else 0)+1.69*size))
    recovery=0
    if a=='jump' and delta>=s['air_half']:
        elapsed=delta-s['air_half']
        recovery=math.sin(.58*elapsed)*math.exp(-.21*elapsed)
    q['hair_swing']=.38*math.sin(breath-.59)+math.sin(t*math.pi)*(.032*q["twist"]+q["lean"]*.055)+2.1*recovery
    q['cloth_swing']=.038*q['twist']+.44*math.sin(breath-.38)+1.4*recovery
    if motion and motion['f']<=f<motion['stop']:q.update(motion.get('pose',{}))
    carry_pose(q,plan,master,name,f)
    size=actor.get('size',1)
    follow_flight(q,master,row,name,size,curves.flight_centres)
    if plan.get('cut_mode')=='word':
        if master.get('flights') and master.get('follow_flight',True) and not motion:
            from interaction import ready_catch
            ready_catch(q,master,name,f)
        word_accents(q,name,master,curves.words[n],f,a)
    if a=='clap':clap_pose(q,master,name,f)
    if actor.get('wardrobe') or actor.get('avatar') or npc.enabled(actor):lift_clear(q,plan,master,row,name,size)
    for hand,target in q['targets'].items():
        if not target.get('clearance'):continue
        # A deliberate hand pose takes over smoothly after a handoff.
        keys=curves.people[n].get(name,{}).get(hand,[])
        if keys and not master.get('contact_event'):
            target['weight']*=1-ease((f-keys[0][0]+1)/8)
    # Last priority belongs to the author, even during a gait.
    for key,keys in curves.people[n].get(name,{}).items():
        if keys[0][0]>f:
            q[key]+=(keys[0][1]-q[key])*ease(1-(keys[0][0]-f)/8)
        else:q[key] = track(keys,f)
    # If a new shot starts exactly on an arm key, lead into it from the previous
    # take. Preserve any explicit key in the old shot, including a held accent.
    if n<len(actions) and master['stop']-f<=9:
        nxt=actions[n]
        if nxt['place']==master['place'] and not nxt.get('cut_pose') and not master.get('hold_cut'):
            for channel,keys in curves.people[n+1].get(name,{}).items():
                if keys[0][0]!=nxt['f'] or channel in ('bend','lift','hips'):continue
                start=max(nxt['f']-9,master['f'])
                old_keys=curves.people[n].get(name,{}).get(channel,[])
                if old_keys:start=max(start,old_keys[-1][0])
                if f>start:
                    u=ease((f-start)/(nxt['f']-start))
                    q[channel]+=(keys[0][1]-q[channel])*u
    word = plan["words"][row["word"]-1] if row["word"] and speaking else None
    blink=eyelids(f,seed)
    if (f in curves.blink_windows.get(name,()) or q.get('attentive') or abs(delta)<=3 or
            q.get('clapping') and abs(q['clapping']['hit']-f)<3):blink=1.
    for w in curves.words[n]:
        cue=w['cue']
        if cue.get('actor',master['who'])!=name:continue
        shift=f-w['f']
        if cue.get("blink"):
            blink=min(blink,ease(abs(shift-2)/2.8))
        if 'brow' in cue:q['brow']=max(q['brow'],cue['brow']*ease((shift+2)/5)*(1-ease((shift-9)/5)))
        if w['f']<=f<w['stop']:
            face=cue.get('face',face)
            if 'blink' in cue and not cue['blink']:blink=1
    q.update(face=face,blink=blink,between_words=bool(speaking and plan.get('envelope') and not word))
    cue_speech(name,f,word,plan,q,story.get('demo'))
    return q


def acting(name,row,plan,story,curves):
    """Blend consecutive takes of the same place in local space, preserving cue hits."""
    q=_pose(name,row,plan,story,curves)
    f,n=row["frame"],row.get('take',row["shot"])
    actions=takes(plan)
    s=actions[n-1]
    offset=f-s["f"]
    if n==1 or offset>=9 or s.get('cut_pose'):return q
    prev=actions[n-2]
    if prev['place']!=s['place'] or name not in prev['positions']:return q
    key=(name,n)
    if key not in curves.endposes:
        from direct import camera
        pts={k:[*xy,s['altitude'][k]+s.get('floor',{}).get(k,0)] for k,xy in s['positions'].items()}
        sizes={k:story['cast'][k].get('size',1) for k in pts}
        last=dict(frame=prev['stop']-1,shot=n-1,points=pts,camera=camera(prev,pts,sizes,prev['stop']-1),word=None,distance=prev['distance'],
                  parallel={k:m['distance'] for k,m in prev['tracks'].items()})
        curves.endposes[key]=acting(name,last,plan,story,curves)
    last=curves.endposes[key]
    for channel in POSE:
        # A keyed accent is exact on its authored frame. Otherwise ease into this cut.
        keys=curves.people[n].get(name,{}).get(channel,[])
        span=min(8,s["stop"]-s["f"])
        if keys:span=min(span,max(1,1+keys[0][0]-s["f"]))
        if any(not v.get('clearance') for v in q['targets'].values()):span=min(span,max(1,1+s['hit']-s['f']))
        a=ease((offset+1)/span)
        q[channel]=last[channel]+a*(q[channel]-last[channel])
    return q
