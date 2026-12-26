"""Plan action accents on the original shot clock, without importing Blender."""
import math
import re
from blocking import distance_at
from direct import ease,require
from lead import framed
from space import OUTDOOR,PAVED

KINDS=('speed_lines','trail','dust','splash','shockwave','sparks','punch_zoom','shake','focus_pull')
CAMERA=('punch_zoom','shake','focus_pull')
MODES=('auto','manual','off')
LENGTH={'dust':14,'splash':13,'shockwave':12,'sparks':8,'punch_zoom':13,'shake':9,'trail':18,'focus_pull':8}
COLORS={'speed_lines':'a0ecff','trail':'48dce8','dust':'d9b58a','splash':'aed6e6','shockwave':'ffeaa9','sparks':'ffc251'}


def strength(value):
    require(type(value) in (int,float) and math.isfinite(value) and 0<=value<=1.5,
            'motion strength: use a number from 0 to 1.5')
    return value


def mode(value):
    require(value in MODES,'motion_fx: auto, manual or off')
    return value


def specs(value):
    items=value if isinstance(value,list) else [value]
    require(1<=len(items)<=len(KINDS),'motion_fx: choose one or more effects, or use off')
    seen=set()
    for item in items:
        cfg={'kind':item} if isinstance(item,str) else item
        require(isinstance(cfg,dict) and cfg.get('kind') in KINDS,'motion_fx: '+', '.join(KINDS))
        k=cfg['kind']
        require(k not in seen,'motion_fx: duplicate '+k)
        seen.add(k)
        fields={'kind','frames','strength'}
        if k not in CAMERA:fields.add('color')
        if k in ('sparks','dust','splash','shockwave'):fields.add('at')
        if k=='trail':fields.update(('hand','prop'))
        require(not set(cfg)-fields,f'motion_fx: invalid {k} fields: {sorted(set(cfg)-fields)}')
        strength(cfg.get('strength',1))
        if 'frames' in cfg:
            require(type(cfg['frames'])==int and 4<=cfg['frames']<=90,'motion_fx: frames must be 4–90')
        if 'color' in cfg:
            require(isinstance(cfg['color'],str) and re.fullmatch('[A-Fa-f0-9]{6}',cfg['color']),
                    'motion_fx: use six hex digits for color')
        if 'at' in cfg:
            xyz=cfg['at']
            require(isinstance(xyz,list) and len(xyz)==3 and all(type(v) in (int,float) and math.isfinite(v)
                    for v in xyz),'motion_fx: at requires set-local x,y,z')
        require(cfg.get('hand','right') in ('left','right') and not ('hand' in cfg and 'prop' in cfg),
                'motion_fx: choose one hand or prop for a trail')
        yield cfg


def moving_interval(track):
    """Only the moving part of an eased path. An actor can finish well before a cut."""
    start,stop=track['f'],track['stop']
    while start<stop-1 and distance_at(track,start+1)-distance_at(track,start)<1e-6:start+=1
    while stop>start+1 and distance_at(track,stop-1)-distance_at(track,stop-2)<1e-6:stop-=1
    return start,stop


def schedule(story,plan):
    # Word-cut productions get physical accents by default. Legacy studies remain manual.
    kinetic=plan.get('cut_mode')=='word'
    default=mode(story.get('motion_fx','auto' if kinetic else 'manual'))
    master=strength(story.get('motion_strength',1))
    plan['motion_mode']=default
    events=plan['motion_fx']=[]
    flights=[]
    for ev in plan['events']:
        if ev['action']=='throw' and plan['props'][ev['place']][ev['key']]['kind']=='ball':
            flights.append((ev,ev['frame']+ev.get('flight',14)))
    for shot in plan['shots']:
        setting=shot.get('motion_fx',default)
        scale=master*strength(shot.get('motion_strength',1))
        if default=='off' or setting=='off' or scale==0:continue
        start,stop=shot['f'],shot['stop']
        who,act,place=shot['who'],shot['action'],shot['place']
        words=plan['words'][shot['first']-1:shot['last']]
        by_frame={w['f']:w for w in words}
        chosen={}

        def add(cfg,source,actor=who,frame=None,until=stop):
            kind=cfg['kind']
            k=min(1.5,scale*cfg.get('strength',1))
            if frame is None:
                frame=shot['hit']
                if act=='jump' and kind in ('dust','splash','shockwave','shake'):
                    frame=shot['apex']+shot['air_half']
            if kind=='speed_lines':
                track=shot if actor==who else shot['tracks'].get(actor,{})
                require(track.get('distance'),
                        f"Shot {shot['id']}: speed_lines needs a travelling actor")
                first,last=moving_interval(track)
                frame=max(first,frame) if source=='cue' else first
                until=min(until,last)
            length=cfg.get('frames',LENGTH.get(kind,until-frame))
            if kinetic and kind in ('splash','dust'):
                # The water and dust belong to the ground. A cut to the
                # reaction must not truncate the decay or restart the impact.
                for later in plan['shots'][shot['id']:]:
                    if until>=frame+length or later['place']!=place or later.get('motion_fx')=='off' or \
                            later.get('motion_strength',1)==0:break
                    until=later['stop']
            end=min(until,frame+length)
            if end-frame<(4 if kind=='splash' else 2):
                if source!='auto':
                    plan['review'].append(f"Shot {shot['id']}: allow more frames for {kind} at F{frame}; skipped")
                return
            word=by_frame.get(frame)
            event=dict(kind=kind,source=source,shot=shot['id'],actor=actor,f=frame,stop=end,
                       word=word['id'] if word else None,strength=round(k,6))
            if kind not in CAMERA:event['color']=cfg.get('color',COLORS[kind]).lower()
            if kind=='trail':
                key=cfg.get('prop',None if 'hand' in cfg or actor!=who else shot.get('prop') or shot.get('held'))
                if key is not None or 'prop' in cfg:
                    require(isinstance(key,str) and key in plan['props'][place],
                            f"Shot {shot['id']}: unknown trail prop {key}")
                    event['prop']=key
                else:event['hand']=cfg.get('hand',shot.get('hand','right'))
            if 'at' in cfg:event['at']=cfg['at']
            elif kind=='sparks':
                contact=shot.get('contact_event')
                if frame in shot.get('clap_frames',{}).get(actor,[]):event['palms']=True
                elif contact and contact['frame']==frame and actor==who:event['at']=contact['target']
                else:event['hand']=shot.get('hand','right')
            # A word can replace the matching automatic accent without doubling it.
            key=(kind,frame,None if kind in CAMERA or 'prop' in event else actor,event.get('prop'))
            if not event['strength']:chosen.pop(key,None)
            else:chosen[key]=event

        if setting=='auto' and stop-start>=4:
            site=story['places'][place]
            camera_ok=kinetic or (shot['move'] not in ('locked','rack','whip','impact','handheld','dolly-zoom') and
                      shot['camera'] not in ('macro','insert','pov','extreme-close'))
            if act in ('run','drive') and (not kinetic or shot.get('peak_speed',0)>=2.1):
                add(dict(kind='speed_lines',strength=.46 if kinetic else .82),'auto')
            for name,track in shot['tracks'].items():
                if track['action']=='run' and framed(name,shot) and (not kinetic or track.get('peak_speed',0)>=2.1):
                    add(dict(kind='speed_lines',strength=.68),'auto',actor=name)
            if act in ('jump','stomp'):
                if site['set'] in PAVED and site.get('weather')=='rain':
                    add(dict(kind='splash',strength=.86),'auto')
                elif site['set'] in OUTDOOR and site['set'] not in (*PAVED,'space') and site.get('weather') not in ('rain','snow'):
                    add(dict(kind='dust',strength=.88),'auto')
                if act=='stomp' and not kinetic:add(dict(kind='shockwave',strength=.78),'auto')
                if camera_ok:add(dict(kind='shake',strength=.52 if act=='jump' else .8),'auto')
            if act=='high_five' and shot.get('contact_event'):
                add(dict(kind='shake' if kinetic else 'sparks',strength=.38 if kinetic else .85),'auto')
            for actor,hits in shot.get('clap_frames',{}).items():
                if actor!=who and (actor not in shot['tracks'] or not framed(actor,shot)):continue
                for f,next_hit in zip(hits,hits[1:]+[stop]):
                    add(dict(kind='punch_zoom' if kinetic else 'sparks',strength=.32 if kinetic else .65),
                        'auto',actor=actor,frame=f,until=next_hit)
            if camera_ok and act in (('shock','catch') if kinetic else ('shock','reveal','catch')):
                add(dict(kind='punch_zoom',strength=.68 if act=='catch' else .95),'auto')
            if camera_ok and act in ('punch','kick'):
                add(dict(kind='shake',strength=.72),'auto')
            if kinetic and act=='cheer':
                add(dict(kind='punch_zoom',strength=.58),'auto')
            if kinetic and act in ('give','pickup','open','place','close','receive','throw','read',
                                   'reveal','tap_screen','phone','snap_photo','handshake'):
                add(dict(kind='focus_pull',strength=.82),'auto')
            if kinetic and act in ('fall','knock','drop','grab'):
                impact=shot['hit']+8 if act=='drop' else shot['hit']
                add(dict(kind='shake',strength=.29 if act=='grab' else .46),'auto',frame=impact)
            for toss,arrival in flights:
                if toss['place']!=place or arrival<=start or toss['frame']>=stop:continue
                # The word editor reunites continuous flight segments after resolving overrides.
                add(dict(kind='trail',prop=toss['key'],strength=.46 if kinetic else .9,frames=arrival-toss['frame']),
                    'auto',actor=toss['who'],frame=max(start,toss['frame']),until=min(stop,arrival))
        elif setting not in MODES:
            for cfg in specs(setting):add(cfg,'shot')
        for w in words:
            cue=w['cue']
            if 'motion_fx' not in cue:continue
            if cue['motion_fx']=='off':
                for key in list(chosen):
                    if key[1]==w['f']:del chosen[key]
                continue
            for cfg in specs(cue['motion_fx']):
                add(cfg,'cue',actor=cue.get('actor',who),frame=w['f'])
        for event in sorted(chosen.values(),key=lambda x:(x['f'],x['kind'])):
            event['id']=len(events)+1
            events.append(event)


def camera_accent(pose,active,f):
    """Bound additive shake and lens pulses *before* the whole-shot framing check."""
    zoom=dx=dy=roll=0.
    for event in active:
        if event['kind'] not in CAMERA:continue
        age=f-event['f']
        t=age/max(1,event['stop']-event['f']-1)
        k=event['strength']
        if event['kind']=='punch_zoom':
            # Two-frame attack and an eased return with a small undershoot.
            peak=min(.5,2/max(1,event['stop']-event['f']-1))
            zoom+=k*(.089*(.35+.65*ease(t/peak))*(1-ease((t-peak)/(.72-peak)))
                     -.009*math.sin(math.pi*max(0,(t-.64)/.36))**2)
        elif event['kind']=='focus_pull':
            # Focus just in front of the subject, settling onto the real mark
            # within three frames. Framing applies the offset after mesh fitting.
            shift=min(.18,.036*pose['focus'])*k*(1-ease(max(t,age/3)))
            pose['focus_shift']=-shift
            pose['focus']=max(.08,pose['focus']-shift)
        else:
            amp=k*(1-t)**2
            dx+=amp*.0058*math.sin(2.14*age+.65)
            dy+=amp*.008*math.cos(1.68*age)
            roll+=amp*.62*math.sin(1.51*age+.53)
    if zoom:pose['lens']*=1+max(-.025,min(.135,zoom))
    if dx or dy or roll:
        eye=pose['at'];aim=pose['aim']
        # Keep actor eye lines on the original mark as the camera vibrates.
        pose['steady_at']=list(eye)
        x,y,z=[b-a for a,b in zip(eye,aim)]
        d=math.hypot(x,y,z)
        require(d>1e-6,'Camera shake needs a target separate from the camera')
        horizontal=max(1e-8,math.hypot(x,y))
        right=(y/horizontal,-x/horizontal,0)
        up=(-x*z/(d*horizontal),-y*z/(d*horizontal),horizontal/d)
        span=d*36/pose['lens']
        dx=max(-.009,min(.009,dx));dy=max(-.012,min(.012,dy))
        offset=[span*(dx*a+dy*b) for a,b in zip(right,up)]
        offset[2]=max(.05-eye[2],offset[2])
        for axis in range(3):
            eye[axis]+=offset[axis]
            aim[axis]+=offset[axis]
        pose['roll']+=max(-.94,min(.94,roll))
