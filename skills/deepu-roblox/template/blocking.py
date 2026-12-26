"""Blocking and speed profiles shared by primary action and simultaneous tracks."""
from math import dist, isfinite
from space import route, length, heading, bounds, sample

LIMITS={'walk':2.4,'run':7.5,'sneak':1.4,'drive':15.,'swim':2.8}
NOMINAL={'walk':1.50,'run':4.05,'sneak':.87,'drive':6.5,'swim':1.55}
TRACK_ACTIONS={'jump','walk','run','sneak','turn_around','hold','wave','stop','point','laugh',
               'nod','no','talk','dance','cheer','think','shrug','bow','shock','stomp','question','reach'}

def plan_tracks(cut,actor,positions,cast,place,headings,stance,on,end,words,base,label):
    from direct import require,FACES,POSE
    from gestures import POSES
    out={}
    for name,spec in cut.get('tracks',{}).items():
        require(name in positions and name!=actor and name not in cut.get('chorus',[]),
                label+': independent tracks require distinct actors in the same set')
        action=spec['action']
        allowed=TRACK_ACTIONS | (set(POSES)-{'sit','drive','stand','get_up','fall','pickup','place','give','open','close','climb','swim','drop','throw','catch','receive','grab'})
        require(action in allowed,label+': use a lead shot for stateful interactions')
        start=spec.get('on',on)
        stop=spec.get('until',end)
        hit=spec.get('hit',start)
        require(on<=start<=hit<stop<=end,label+': invalid track word interval')
        require(spec.get('face','neutral') in FACES and set(spec.get('pose',{}))<=set(POSE),
                label+': invalid track pose or face')
        travel=action in LIMITS
        require(not travel or stance[name]=='stand',label+': stand before travelling')
        a=positions[name]
        b=spec.get('to',a)
        require((a!=b)==travel,label+': set a destination only for travelling tracks')
        path=route(a,b,bounds(place),.61*cast[name].get('size',1))
        d=length(path)
        out[name]=dict(spec,path=path,distance=d,to=b,
                       f=words[base+start-1]['f'] if start!=on else None,
                       stop=words[base+stop-1]['f'] if stop!=end else None,
                       hit=words[base+hit-1]['f'],yaw=headings[name])
    return out

def update_tracks(s,positions,headings):
    for name,a in s['tracks'].items():
        positions[name]=a['to']
        if a['distance']:headings[name]=heading(a['path'],a['distance'])
        if a['action']=='turn_around':headings[name]+=180

def configure_move(m,tag,notes,unresolved,word_cuts=False):
    """A fixed path and a fixed clock determine minimum speed. Never retime the voice."""
    from direct import require,EASE
    duration=m['stop']-m['f']
    require(duration>0,tag+': no frames')
    action=m['action']
    require(.25<=m.get('energy',1)<=2.5,tag+': energy outside .25–2.5')
    if m['distance']:
        require(duration>=3,tag+': allow at least three frames for movement')
        seconds=(duration-1)/30
        cap=LIMITS[action]
        requested=m.get('metres_per_second')
        require(requested is None or isfinite(requested) and requested>0,tag+': invalid metres_per_second')
        mean=m['distance']/seconds
        m['mean_speed']=round(mean,4)
        m['pace']=m.get('pace','natural')
        require(m['pace'] in (*EASE,'natural'),tag+': invalid travel pace')
        # Accelerate for ~4–7 frames, cruise, then decelerate through the last plant.
        ramp=min(.20,.17/seconds)
        if m['pace']=='natural':
            preferred=requested or (NOMINAL[action]*(1.18 if word_cuts and action in ('walk','run','drive') else 1))
            minimum_time=m['distance']/preferred+.16
            active=min(seconds,max(minimum_time,.25))
            ramp=min(.23,.16/active,max(.035,1-m['distance']/active/cap))
            if requested:
                active=min(seconds,m['distance']/requested/(1-ramp))
            m.update(move_time=active,ramp=ramp)
            if word_cuts and not requested:
                # Place the active stride around the verb. Preserve the full route
                # and leave room to anticipate the start and absorb the stop.
                delay=max(0,min(seconds-active,(m['hit']-m['f'])/30-.62*active))
                # A short route in a long take needs visible build-up and
                # braking. Share surplus time across both ends, then lengthen
                # the route's active phase if either end would be empty.
                if seconds-active>.6:
                    lead=min(.4,max(0.,(m['hit']-m['f'])/30-.19))
                    tail=min(.34,max(0.,(m['stop']-1-m['hit'])/30-.19))
                    active=max(active,seconds-lead-tail)
                    delay=min(lead,seconds-active)
                    ramp=min(.23,.16/active,max(.035,1-m['distance']/active/cap))
                    m.update(move_time=active,ramp=ramp)
                m['move_delay']=max(0.,delay)
        elif requested is not None:
            raise ValueError(tag+': metres_per_second requires natural pace')
        trajectory=[distance_at(m,f) for f in range(m['f'],m['stop'])]
        peak=max((v-u)*30 for u,v in zip(trajectory,trajectory[1:]))
        m['peak_speed']=round(peak,4)
        if peak>cap+.001 or requested and peak>requested+.03:
            msg=f'{tag}: {action} peaks at {peak:.2f} m/s. Shorten the route or allow more time.'
            notes.append(msg)
            if not m.get('allow_fast'):unresolved.append(msg)
    if action=='jump':
        require(duration>=9,tag+': jump requires at least 9 frames')
        pad=min(13,(duration-1)//2)
        m['apex']=max(m['f']+pad,min(m['stop']-1-pad,m['hit']))
        m['air_half']=min(12,m['apex']-m['f']-min(3,pad//4),m['stop']-1-m['apex']-min(3,pad//4))
        if m['apex']!=m['hit']:
            notes.append(f"{tag}: boundary jump; apex moved to {m['apex']} for takeoff and landing")

def distance_at(m,f):
    from direct import clamp,ease
    if not m['distance']:return 0.
    if m['pace']!='natural':
        u=ease((f-m['f'])/max(1,m['stop']-m['f']-1),m['pace'])
    else:
        t=clamp(((f-m['f'])/30-m.get('move_delay',0))/m['move_time'])
        r=m['ramp']
        if t<r:u=.5*t*t/r
        elif t>1-r:u=1-r-.5*(1-t)**2/r
        else:u=t-.5*r
        u/=1-r
    return m['distance']*min(1.,u)

def lift_at(s,f):
    return .52*max(0,1-((f-s['apex'])/s['air_half'])**2)

def parallel_points(s,f,pts,sizes):
    ds={}
    for name,track in s['tracks'].items():
        d=distance_at(track,f)
        ds[name]=d
        if track['distance']:pts[name][:2]=sample(track['path'],d)
        if track['action']=='jump':pts[name][2]+=sizes[name]*lift_at(track,f)
    return ds
