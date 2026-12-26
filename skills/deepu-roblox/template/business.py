"""Scene-local ownership, contact timing, constraints and props. No Blender dependency."""
from math import sin,cos,radians,dist
from direct import require,ease
from space import terrain
from intent import is_pair

KINDS={'phone','cup','key','apple','book','box','bag','ball','door','chair','camera','pencil','controller','baton','parcel'}
GRASP=('pickup','grab','give','place','drop','throw','catch','receive','open','close','handshake','high_five')
HELD={'phone':'phone','tap_screen':'phone','selfie':'phone','drink':'cup','eat':'apple','eat_at_face':'apple','read':'book',
      'dribble':'ball','snap_photo':'camera','brush':'baton','carry':'box','lift_box':'box','write_lap':'pencil'}

def relative(xy,yaw,side,forward,z):
    a=radians(yaw)
    return [xy[0]+side*cos(a)+forward*sin(a),xy[1]+side*sin(a)-forward*cos(a),z]

def point(s,cast,name,hand,forward=.46,z=1.25):
    k=cast[name].get('size',1)
    return relative(s['positions'][name],s['headings'][name],(-.617 if hand=='right' else .617)*k,forward*k,z*k+s['altitude'][name]+s.get('floor',{}).get(name,0))

def free_hand(own,name,preferred='right'):
    for side in (preferred,'right' if preferred=='left' else 'left'):
        if [name,side] not in own.values():return side
    raise ValueError(f'{name}: both hands are occupied; release an object before the next action')

def assign_hand(s,who,key,own):
    held=own.get(key)
    if 'hand' in s:return s['hand']
    if held and held[0]==who:return held[1]
    return free_hand(own,who)

def add_support(obj,at):
    """Define a static support when no authored surface is available."""
    obj.setdefault('supports',[])
    if not any(dist(at,p)<.22 for p in obj['supports']):obj['supports'].append(at)

def plan_contacts(story,plan):
    from continuity import Continuity
    from interaction import plan_claps
    cast=story['cast']; objects={};owners={}; events=[]; seats={}
    for place,v in story['places'].items():
        objects[place]={};owners[place]={}
        seats[place]={}
        for k,ob in v.get('props',{}).items():
            require(isinstance(ob,dict) and ('file' in ob or ob.get('kind',k) in KINDS),f'{place}: supply geometry for {k}')
            ob.setdefault('kind',k)
            require(ob.get('scale',1)>0 and (not ob.get('at') or len(ob['at'])==3),f'{k}: check scale and grip point')
            require(len(ob.get('at',[]))==3 or ob.get('owner'),f'{k}: specify grip point at [x,y,z] or initial owner')
            require(ob.get('hand','right') in ('left','right'),f'{k}: bad hand')
            if ob.get('owner'):
                require(ob['owner'] in v.get('actors',cast),f'{k}: initial owner is not in this place')
                grip=[ob['owner'],ob.get('hand','right')]
                require(grip not in owners[place].values(),f'{k}: {grip} already occupied')
                owners[place][k]=grip
            objects[place][k]=dict(ob)
    continuity=Continuity(story,objects,owners)
    for s in plan['shots']:
        continuity.enter(s)
        place=s['place']; who=s['who']; other=s['listener']; action=s['action']
        s['floor']={name:terrain(story['places'][place],pt) for name,pt in s['positions'].items()}
        props=objects[place]; own=owners[place]; hand=s.get('hand','right')
        require(hand in ('left','right'),'Use hand: right or left')
        plan_claps(story,plan,s,own)
        if action=='sit':
            spec=s.get('seat',{})
            require(isinstance(spec,dict),'seat: {height, depth, built_in}')
            h=spec.get('height',.38*cast[who].get('size',1))
            require(.20<=h/cast[who].get('size',1)<=.58,'Seat height outside supported range')
            seats[place][who]=dict(height=h,at=s['positions'][who],yaw=s['headings'][who],builtin=spec.get('built_in',True),start=s['f'])
        s['seats']={n:dict(v) for n,v in seats[place].items()}
        group=plan['words'][s['first']-1:s['last']]
        qty=next((w['cue']['quantity'] for w in group if 'quantity' in w['cue']),None)
        if action in ('pickup','grab') and not s.get('prop'):
            if qty and qty['count']==2 and qty['kind'] in KINDS-{'chair','door'} and not any(o['kind']==qty['kind'] for o in props.values()):
                # The same object cannot occupy both hands. Name and bind both pieces.
                kind=qty['kind']
                first,second=kind,kind+'-2'
                require(first not in props and second not in props,'Name the two props and set also_pickup explicitly')
                s.update(object=kind,prop=first,also_pickup=[second])
                for name,side in ((first,hand),(second,'left' if hand=='right' else 'right')):
                    props[name]=dict(kind=kind,at=point(s,cast,who,side,.43,1.22),support=True,generated=True)
        if action not in GRASP and action not in HELD:continue
        if action in ('give','handshake','high_five') and not other:
            plan['needs_direction'].append(f"Shot {s['id']}: {action} needs a listener")
            continue
        kind=s.get('object',HELD.get(action,'door' if action in ('open','close') else 'box'))
        if action in ('open','close') and 'prop' not in s and kind not in ('box','parcel','door'):
            plan['needs_direction'].append(f"Shot {s['id']}: map a hinge or custom interaction for {kind}")
            continue
        if action in HELD and action not in ('carry','lift_box','read','drink','eat','eat_at_face','selfie','snap_photo'):
            kind=HELD[action]
        key=s.get('prop',kind)
        pair=action in ('handshake','high_five')
        if not pair and 'prop' not in s and key not in props:
            existing=[k for k,ob in props.items() if ob['kind']==kind and
                      (own.get(k,[None])[0]==who if action in HELD or action in ('place','give','drop','throw') else k not in own)]
            if len(existing)==1:key=existing[0]
            elif existing:plan['needs_direction'].append(f"Shot {s['id']}: select prop explicitly: {', '.join(existing)}")
        if action in ('place','drop','give','throw') and 'prop' not in s:
            held=[k for k,x in own.items() if x[0]==who and ('object' not in s or props[k]['kind']==kind)]
            if len(held)==1:
                key=held[0];kind=props[key]['kind']
            if len(held)==2 and (is_pair(w['word'] for w in group) or qty and qty['count']==2):
                if action in ('place','drop'):
                    key=held[0];kind=props[key]['kind']
                    s['also_release']=held[1:]
                else:plan['needs_direction'].append(f"Shot {s['id']}: direct both releases in separate shots")
        if not pair:continuity.check(key,props.get(key,{}).get('kind',kind),place)
        if action=='grab' and key not in own:
            preceding=next((e for e in reversed(events) if e['place']==place and e['key']==key),None)
            if preceding and preceding['action']=='throw' and preceding['who']!=who:
                action=s['action']='catch'
                for w in group:w['evidence']['action']='catch'
        hand=assign_hand(s,who,key,own)
        s.update(hand=hand)
        if action in ('open','close','handshake','high_five'):
            require([who,hand] not in own.values(),f'{who}: free the {hand} hand before {action}')
        if not pair and key not in props:
            require(kind in KINDS,f'{key}: add a matching place.props entry')
            ob={'kind':kind,'at':point(s,cast,who,hand,.43,1.22),'generated':True}
            if kind=='door':
                ob.update(rot=[0,0,s['headings'][who]],hinge_side=-1 if hand=='right' else 1,
                          scale=cast[who].get('size',1))
            if action in HELD or action in ('give','place','throw','drop'):
                if any(ev['place']==place and ev['key']==key for ev in events):
                    raise ValueError(f'{key}: inconsistent initial owner')
                ob.update(owner=who,hand=hand)
                own[key]=[who,hand]
            elif action in ('pickup','grab','catch','receive','open','close') and kind!='door':
                ob['support']=action not in ('catch','receive')
            props[key]=ob
        if not pair:s['prop']=key
        rec=s.get('receive_hand','left' if hand=='right' else 'right')
        if action in ('give','handshake','high_five'):
            if 'receive_hand' not in s:rec=free_hand(own,other,rec)
            require([other,rec] not in own.values(),f'{other}: {rec} hand already occupied')
            require(other not in s.get('clap_frames',{}),f'{other}: cannot clap while receiving')
        require(rec in ('right','left'),'Bad receive_hand')
        if action in HELD:
            require(own.get(key)==[who,hand],f'{key} must already be in {who} {hand} hand')
            if action in ('read','snap_photo','tap_screen'):
                require([who,'left' if hand=='right' else 'right'] not in own.values(),f'{who}: {action} needs both hands')
            s['held']=key
            continue
        if action in ('pickup','grab','receive','catch'):
            require(key not in own,f'{key} already held')
            owner=[who,hand]
        elif action in ('give','place','throw','drop'):
            require(own.get(key)==[who,hand],f'{key} not in {who} {hand} hand')
            owner=[other,rec] if action=='give' else None
        else:owner=None
        if owner:
            require(owner not in [x for k,x in own.items() if k!=key],f'{owner} occupied')
        ob={} if pair else props[key]
        if action in ('give','handshake','high_five'):
            a=point(s,cast,who,hand,.53,1.55 if action=='high_five' else 1.32)
            b=point(s,cast,other,rec,.53,1.55 if action=='high_five' else 1.32)
            target=[(x+y)/2 for x,y in zip(a,b)]
        elif action=='place':
            target=s.get('to_at',point(s,cast,who,hand,.42,1.20))
            if 'to_at' not in s and 'contact' not in s and s.get('support',True):
                start=ob.get('at')
                if ob.get('support') and start and dist(start,target)<.18:target=start
                else:add_support(ob,target)
        elif action in ('drop','throw'):target=point(s,cast,who,hand,.46,1.26)
        elif action in ('catch','receive'):target=point(s,cast,who,hand,.345,1.42)
        else:target=ob.get('at',point(s,cast,who,hand))
        target=s.get('contact',target)
        require(len(target)==3,'contact is set-local xyz')
        ground=prop_bottom(ob)
        end=s.get('to_at',target[:2]+[ground+terrain(story['places'][place],target)]) if action in ('drop','throw') else target
        if action=='throw' and 'to_at' not in s:
            end=point(s,cast,who,hand,2.6,0)
            end[2]=ground+terrain(story['places'][place],end)
        event=dict(place=place,shot=s['id'],action=action,key=None if pair else key,frame=s['hit'],target=target,
                   end=end,who=who,hand=hand,other=other,receive=rec,owner=owner,before=own.get(key),
                   lead=min(9,s['hit']-s['f']),tail=min(9,s['stop']-1-s['hit']))
        if pair or action=='give':
            # Contact points on opposite sides; solid block hands do not share a centre.
            u,v=s['positions'][who],s['positions'][other]
            sep=dist(u,v)
            require(sep>.1,'Separate the interacting actors')
            wide=ob.get('kind') in ('box','parcel')
            radius=.17 if pair else ob.get('grip_width',.60 if wide else .38)/2
            require(radius>0,'grip_width must be positive')
            if action=='give':event['grip_ramp']=max(1,min(8 if wide else 4,event['lead'],event['tail']))
            event['offset']=[radius*(u[0]-v[0])/sep,radius*(u[1]-v[1])/sep,0]
        if owner:own[key]=owner
        elif action in ('drop','throw','place'):own.pop(key,None)
        if action in ('place','throw','drop'):ob['last_at']=end
        if action=='catch':
            last=next((e for e in reversed(events) if e['place']==place and e['key']==key),None)
            if last and last['action']=='throw':
                last.update(end=target,flight=s['hit']-last['frame'],caught=True)
                require(last['flight']>0,'Throw must precede the catch')
                if plan.get('cut_mode')=='word' and ob['kind']=='ball' and not ob.get('file'):
                    from interaction import pass_tangents
                    pass_tangents(last,event,plan['shots'],cast)
                for flight_shot in plan['shots'][last['shot']-1:s['id']]:
                    if flight_shot['place']!=place:continue
                    flight=dict(key=key,start=last['frame'],end=s['hit'],a=last['target'],
                                b=target,thrower=last['who'],catcher=who)
                    if 'hand_velocity' in event:
                        flight['catch_hand']=hand
                    flight_shot.setdefault('flights',[]).append(flight)
                    if key not in flight_shot.get('show_props',[]):flight_shot.setdefault('show_props',[]).append(key)
                if last['flight']<4:plan['needs_direction'].append(f"Shot {s['id']}: give the throw at least four frames of flight")
            elif ob.get('generated'):
                plan['needs_direction'].append(f"Shot {s['id']}: author the incoming trajectory for {key}")
        if action in ('pickup','grab') and 'last_at' in ob and 'contact' not in s:event['target']=ob['last_at']
        if action in ('open','close'):
            require(ob.get('kind') in ('door','box','parcel'),f'{key}: use a door, hinged box or custom motion')
            require(key not in own,f'{key}: place the object before using its hinge')
            if ob['kind']!='door':
                ob['lid']=True
                event['target']=[*target[:2],target[2]+.194*ob.get('scale',1)]
            previous=next((e for e in reversed(events) if e['place']==place and e['key']==key and e['action'] in ('open','close')),None)
            if not previous:ob['initial_open']=action=='close'
            elif previous['action']==action:
                plan['needs_direction'].append(f"Shot {s['id']}: {key} already {action}; show how it resets")
            if ob['kind']=='door' and action=='close':
                # A fixed wall switch releases the closer. A hand cannot reach a swung-away knob.
                ob['closer']=event['target']=s.get('contact',point(s,cast,who,hand,.36,1.34))
                event['trigger']='wall switch'
        events.append(event);s['contact_event']=event
        for extra in s.get('also_pickup',[]):
            continuity.check(extra,props.get(extra,{}).get('kind',extra),place)
            require(action in ('pickup','grab') and extra in props and extra!=key and extra not in own,
                    'also_pickup needs one other free named prop')
            side=free_hand(own,who)
            origin=props[extra].get('last_at') or props[extra]['at']
            alt=dict(event,key=extra,target=origin,end=origin,hand=side,owner=[who,side],before=None)
            own[extra]=alt['owner']
            events.append(alt)
            s.setdefault('additional_contacts',[]).append(alt)
        for extra in s.get('also_release',[]):
            require(action in ('place','drop') and own.get(extra,[None])[0]==who and extra!=key,
                    'also_release requires another prop in the same actor’s other hand')
            piece=props[extra]
            side=own[extra][1]
            target=point(s,cast,who,side,.42,1.20)
            if action=='place':
                if piece.get('support') and dist(target,piece['at'])<.18:target=piece['at']
                elif s.get('support',True):add_support(piece,target)
                end=target
            else:
                z=prop_bottom(piece)
                end=[*target[:2],z+terrain(story['places'][place],target)]
            alt=dict(event,key=extra,target=target,end=end,hand=side,owner=None,before=own.pop(extra))
            piece['last_at']=end
            events.append(alt)
            s.setdefault('additional_contacts',[]).append(alt)
    for place,items in objects.items():
        held=[(x['owner'],x.get('hand','right')) for x in items.values() if 'owner' in x]
        require(len(set(held))==len(held),place+': two initial props use the same hand')
    continuity.finish(plan)
    plan.update(props=objects,events=events,seats=seats)
    if plan.get('cut_mode')=='word':fit_stock_grips(plan)

def fit_stock_grips(plan):
    """Place stock geometry beside the grip, leaving an unobstructed route for the wrist.

    Keep supplied contact points, models and calibrated offsets intact. A replica
    travelling with its owner must have the same handle and silhouette on return.
    """
    travelling={e['key'] for e in plan.get('transitions',())}
    for place,props in plan['props'].items():
        for key,ob in props.items():
            kind=ob['kind']
            if kind not in ('parcel','apple','cup') or not ob.get('generated') or ob.get('file'):continue
            events=[e for e in plan['events'] if e['key']==key and (e['place']==place or key in travelling)]
            if not events or any(e['action'] not in ('give','pickup','grab','place') for e in events):continue
            if kind=='parcel':
                ob.update(sling=True,base_offset=.6245)
                continue
            if key in travelling or any(e['action']=='give' for e in events):continue
            hands={e['hand'] for e in events}
            if len(hands)!=1 or events[0]['action'] not in ('pickup','grab'):continue
            who=events[0]['who']
            yaw=plan['shots'][events[0]['shot']-1]['headings'][who]
            # The centre of the item is inboard of the reaching hand. Leave
            # space for the fingers under the stem or through the ceramic loop.
            sign=1 if events[0]['hand']=='right' else -1
            dx,dy,dz=(.277,.074,-.102) if kind=='cup' else (.261,.079,-.022)
            centre=relative([0,0],yaw,sign*dx,dy,dz)
            old=[0,-.151,0] if kind=='cup' else [0,-.118,.113]
            ob.update(mount=[a-b for a,b in zip(centre,old)],handle_side=-sign,handle_yaw=yaw,
                      base_offset=(.0785 if kind=='cup' else .1615)-dz)

def support_centre(ob,point):
    x,y,z=point
    if 'mount' in ob:
        dx,dy,_=ob['mount']
        return x+dx,y+dy-(.151 if ob['kind']=='cup' else .118),z-prop_bottom(ob)
    return x,y-(.025 if ob.get('sling') else .12),z-prop_bottom(ob)

def prop_bottom(ob):
    """Distance from the grip origin to the bottom of the authored geometry."""
    defaults=dict(bag=.534,key=.171,cup=.0785,book=.155,apple=.0485,phone=.0585,
                  ball=.0985,pencil=.09,baton=.09,camera=.036,controller=.036,box=.1565,parcel=.1565)
    return ob.get('base_offset',defaults.get(ob.get('kind'),.154))*ob.get('scale',1)

def owner_at(plan,place,key,frame):
    from continuity import state
    visible,owner,arrival=state(plan,place,key,frame)
    if not visible:return None,0
    changed=0
    for e in plan['events']:
        if e['place']==place and e['key']==key and arrival<=e['frame']<=frame:
            owner=e['owner'];changed=e['frame']
    return owner,changed

def carry_pose(q,plan,s,name,f):
    for key in plan['props'][s['place']]:
        owner,since=owner_at(plan,s['place'],key,f)
        if not owner or owner[0]!=name:continue
        hand=owner[1]
        if s.get('held')==key and s['who']==name:continue
        influence=ease((f-since)/9) if since else 1
        if any(x['key']==key for x in contact_events(s)):
            influence*=ease(abs(f-s['hit'])/12)
        elbow='elbowL' if hand=='left' else 'elbowR'
        q[hand]+=(46-q[hand])*influence
        q[elbow]+=(36-q[elbow])*influence
        q['carrying']=key

def arm_targets(name,s,f):
    result={}
    for event in contact_events(s):
        result.update(single_target(event,name,f))
    return result

def contact_events(s):
    if not s.get('contact_event'):return []
    return [s['contact_event'],*s.get('additional_contacts',[])]

def single_target(event,name,f):
    side=1 if name==event['who'] else -1 if name==event['other'] and 'offset' in event else 0
    if not side:return {}
    t=f-event['frame']
    w=ease(1-abs(t)/max(1,event['lead'] if t<0 else event['tail']))
    if w<=0:return {}
    target=[x+side*d for x,d in zip(event['target'],event.get('offset',[0,0,0]))]
    if 'hand_velocity' in event:
        from interaction import pass_reach
        target,w=pass_reach(event,t,w)
    return {event['hand'] if side==1 else event['receive']:dict(target=target,weight=w)}
