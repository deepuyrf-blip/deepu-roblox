"""Check the edit, then check actual fitted cameras. Neither pass judges rendered pixels."""
from collections import Counter
import json
import math
import re

from direct import FPS, load, require, write, first as onset_frame, POSE


def validate(plan):
    words, shots, takes = plan['words'], plan['shots'], plan['takes']
    from glide import confirm
    confirm(plan)
    require(plan['fps']==FPS and plan['frames']==math.ceil(plan['duration']*FPS-1e-7),
            'Do not change the recording clock or frame rate')
    require(len(words) == len(shots) > 0, 'One camera shot per word is required')
    require(takes and takes[0]['f']==takes[0]['first']==1 and takes[-1]['last']==len(words)
            and takes[-1]['stop']==plan['frames']+1 and
            all(a['stop']==b['f'] and a['last']+1==b['first'] for a,b in zip(takes,takes[1:])),
            'Gaps or overlaps in the action timeline')
    adjusted={entry['word']:entry for entry in plan.get('frame_adjustments',[])}
    require(len(adjusted)==len(plan.get('frame_adjustments',[])) and
            all(type(i) is int and 1<=i<=len(words) for i in adjusted),'Invalid fast-word adjustment')
    end=0.
    for i, (w, shot) in enumerate(zip(words, shots), 1):
        tag = f'Word {i}: '
        require(end<=w['start']<w['end']<=plan['duration'],tag+'changed or overlapping time')
        end=w['end']
        onset=w['start']*FPS+1
        nominal=min(onset_frame(w['start']),plan['frames'])
        correction=adjusted.get(i)
        require((not correction and w['f']==nominal) or (correction and
                correction['nominal']==nominal!=w['f'] and correction['frame']==w['f'] and
                w['f'] in (math.floor(onset),math.ceil(onset))),tag+'unexplained onset change')
        require(all(type(v) is int for v in [w['id'],w['shot'],w['f'],w['stop'],w['take'],shot['id'],
                shot['first'],shot['last'],shot['f'],shot['hit'],shot['stop'],shot['take']]),tag+'integer frames and IDs only')
        require(i == w['id'] == w['shot'] == shot['id'] == shot['first'] == shot['last'],
                tag + 'missing, repeated or merged word shot')
        require(shot['f'] == (1 if i == 1 else w['f']) and
                shot['stop'] == (words[i]['f'] if i < len(words) else plan['frames']+1) and
                shot['f'] <= shot['hit'] == w['f'] < w['stop'] <= shot['stop'] and
                w['stop']==min(shot['stop'],max(w['f']+1,onset_frame(w['end']))),
                tag + 'check frame coverage and the word onset')
        require(w['take'] == shot['take'] and 1 <= w['take'] <= len(takes), tag + 'invalid take')
        take = takes[w['take']-1]
        require(take['id']==w['take'] and take['f'] <= shot['f'] < shot['stop'] <= take['stop'] and
                take['first'] <= i <= take['last'] and w['line'] == shot['line'] == take['line'] and
                all(shot[k]==take[k] for k in ('place','speaker','who','listener','action')) and
                w['local']==shot['on'] and all(shot[k]==w['evidence'][k] for k in
                ('camera','move','purpose','subject')), tag + 'take or camera mismatch')
    for i,take in enumerate(takes,1):
        require(take['id']==i and 1<=take['first']<=take['last']<=len(words)
                and take['hit'] in {w['f'] for w in words[take['first']-1:take['last']]},
                f'Take {i}: missing action or accent falls outside the words')
    for event in [*plan['events'], *plan.get('transitions', ()), *plan['motion_fx']]:
        require(1<=event['shot']<=len(shots),'Missing event camera')
        shot = shots[event['shot']-1]
        require(shot['f'] <= event.get('frame', event.get('f')) < shot['stop'] and
                event['take'] == shot['take'], 'Cue belongs to a different camera or take')
    from motion_fx import CAMERA
    for i,event in enumerate(plan['motion_fx'],1):
        first,last=event['shot'],event['last_shot']
        require(event['id']==i and first<=last<=len(shots) and
                event['f']<event['stop']<=shots[last-1]['stop'] and shots[last-1]['f']<event['stop'] and
                all(s['place']==shots[first-1]['place'] for s in shots[first-1:last]),
                f'Motion event {i}: missing frames or wrong location')
        require(event['kind'] not in CAMERA or first==last, f'Motion event {i}: lens effect crossed a cut')


def cut_list(plan):
    """A compact phone-review list, one row per occurrence, with exclusive stops."""
    keys = ('id','line','on','take','f','hit','stop','first','last','purpose','place','who',
            'subject','speaker','action','camera','move','speed','focus_prop','show_props','matched',
            'az','el','span','lens','fstop','target','protect_hands','detail_hand','keep','lead_room','rail','rail_start')
    return [dict({k:s[k] for k in keys if k in s}, word=w['word'], job=w['cue']['job'],
                 scene_prompt=plan['takes'][s['take']-1].get('prompt'),
                 take_hit=plan['takes'][s['take']-1]['hit'], start_seconds=w['start'], end_seconds=w['end'],
                 acting_keys=w.get('acting_keys',[]),
                 effects=[event['kind'] for event in plan['motion_fx'] if event['shot']<=s['id']<=event['last_shot']])
            for w,s in zip(plan['words'],plan['shots'])]


def direction(row):
    d=math.dist(row['at'],row['aim'])
    return [(y-x)/d for x,y in zip(row['at'],row['aim'])]


def changed(a, b):
    # A second data block, a focus change or a target farther along the same
    # viewing ray cannot prove a new composition.
    return (math.dist(a['at'], b['at']) > .0001 or math.dist(direction(a),direction(b)) > .0001 or
            any(abs(a[k]-b[k]) > .0001 for k in ('lens', 'roll')))


def new_angle(a,b):
    """A zoom, roll or rack from a fixed viewpoint cannot stand in for coverage."""
    return math.dist(a['at'],b['at'])>=.03 or math.dist(direction(a),direction(b))>=.02


def match_error(previous, current, subject):
    """Centre drift and size ratio of the same face at a rapid match cut."""
    label='head:'+subject
    if any(label not in r.get('regions',{}) for r in (previous,current)):return None
    def box(row):
        x,y,X,Y=row['regions'][label]
        return ((x+X)*.5,(y+Y)*.5),max(.00001,(X-x)*(Y-y))**.5
    a,x=box(previous);b,y=box(current)
    return round(math.dist(a,b),4),round(max(x,y)/min(x,y),4)


def cut_change(prev,first,before,after):
    """Measure the last outgoing frame against the first incoming one after fitting."""
    dot=sum(a*b for a,b in zip(direction(prev),direction(first)))
    result=dict(word=after['id'],frame=first['frame'],
                camera_m=round(math.dist(prev['at'],first['at']),4),
                angle_deg=round(math.degrees(math.acos(min(1.,max(-1.,dot)))),3),
                matched=bool(after.get('matched')))
    if before['subject']==after['subject']:
        diff=match_error(prev,first,after['subject'])
        if diff:
            result.update(head_shift_uv=diff[0],head_scale_ratio=diff[1])
    return result


def measure(plan, groups):
    """Inspect the whole path, including interiors of shots and cuts across quiet pauses."""
    validate(plan)
    shots = plan['shots']
    require(len(groups) == len(shots), 'Missing camera from the path report')
    report = dict(revision=plan.get('revision'), errors=[], rapid=[], static=[], weak_cuts=[],matched=[],
                  long_pauses=[], aerials=[], travel=[], duplicate_views=[], longest_still=0,
                  axis_crossings=[],match_drift={},cut_changes=[])
    previous = None
    total = moving = 0
    for s, w, group in zip(shots, plan['words'], groups):
        rows = group['frames']
        i = s['id']
        require(group['shot'] == i and [r['frame'] for r in rows] == list(range(s['f'], s['stop'])),
                f'Word {i}: missing or duplicate camera frame')
        total += len(rows)
        if s['stop'] - w['stop'] > 12 or w['f'] - s['f'] > 12:
            report['long_pauses'].append(i)
    from glide import join
    paths=join(shots,groups)
    for index,(s,rows) in enumerate(paths):
        i=s['id']
        if len(rows)<5:report['rapid'].append(i)
        if s.get('matched'):report['matched'].append(i)
        travel = 0.
        still = 1
        moves = False
        for r in rows:
            require(all(math.isfinite(v) for v in [*r['at'], *r['aim'], r['lens'], r['focus'], r['roll'], r['fstop']])
                    and r['lens'] >= 8 and r['focus'] > 0 and math.dist(r['at'], r['aim']) > .01,
                    f"F{r['frame']}: invalid camera")
            if 'bounds_uv' in r:
                require(all(-1e-5 <= v <= 1.00001 for v in r['bounds_uv']), f"F{r['frame']}: clipped subject")
        for a,b in zip(rows, rows[1:]):
            travel += math.dist(a['at'], b['at'])
            if changed(a,b) or abs(a['focus']-b['focus'])>.0001:
                still = 1
                moves = True
            else:
                still += 1
            report['longest_still'] = max(still, report['longest_still'])
        if prev := previous:
            first = rows[0]
            before=paths[index-1][0]
            if s['place'] == before['place']:
                delta=cut_change(prev,first,before,s)
                report['cut_changes'].append(delta)
                if not changed(prev, first):
                    report['duplicate_views'].append(i)
                elif not new_angle(prev,first) or (math.dist(prev['at'], first['at']) < .08 and
                      abs(prev['lens']-first['lens']) < 1.5 and math.dist(direction(prev),direction(first))<.035
                      and abs(prev['roll']-first['roll'])<1.5):
                    report['weak_cuts'].append(i)
                elif (not s.get('matched') and delta['angle_deg']<9 and
                      delta.get('head_shift_uv',1)<.075 and delta.get('head_scale_ratio',2)<1.18):
                    # Stepping the camera back while extending the lens can
                    # recapture essentially the same shot after a hand fit.
                    report['weak_cuts'].append(i)
                if s.get('matched'):
                    difference=match_error(prev,first,s['subject'])
                    if difference and (difference[0]>.13 or difference[1]>1.42):
                        report['match_drift'][str(i)]=difference
        previous = rows[-1]
        if 'screen_side' in s:
            t=plan['takes'][s['take']-1]
            start=t['positions'][t['who']]
            dx,dy=[b-a for a,b in zip(start,t['to'])]
            for r in rows:
                x,y,_=[b-a for a,b in zip(r['aim'],r['at'])]
                cross=(x*dy-y*dx)/max(.001,math.hypot(dx,dy)*math.hypot(x,y))
                if cross*s['screen_side']>.17:
                    report['axis_crossings'].append(i)
                    break
        if s['camera'] == 'drone':
            above = min(r['at'][2]-r['aim'][2] for r in rows)
            vertical = max(r['at'][2] for r in rows)-min(r['at'][2] for r in rows)
            lateral = sum(math.dist(a['at'][:2], b['at'][:2]) for a,b in zip(rows,rows[1:]))
            report['aerials'].append(dict(shot=i, path_m=round(travel,3), height_m=round(above,3),
                                          mean_mps=round(travel*FPS/max(1,len(rows)-1),3),
                                          entry_mps=round(math.dist(rows[0]['at'],rows[1]['at'])*FPS,3) if len(rows)>1 else 0,
                                          vertical_m=round(vertical,3), horizontal_m=round(lateral,3)))
            if above < 2.4 or lateral < .08 or vertical < .04:
                report['errors'].append(f'Word {i}: drone needs height, vertical and lateral travel')
        if moves:
            moving += 1
        elif len(rows) >= 2:
            report['static'].append(i)
        report['travel'].append(round(travel,4))
    require(total == plan['frames'], 'Camera coverage does not match the recording')
    if report['duplicate_views']:
        report['errors'].append('Identical camera on both sides of cuts: '+str(report['duplicate_views'][:10]))
    if len(paths)>=5 and len(report['static'])>len(paths)*.35:
        report['errors'].append('Too many motionless cameras; stage tracking or a motivated move')
    if report['weak_cuts']:
        report['errors'].append('Near-identical cuts; reframe words '+str(report['weak_cuts'][:10]))
    if report['axis_crossings']:
        report['errors'].append('Travel crosses the camera axis at words '+str(report['axis_crossings'][:10]))
    if report['match_drift']:
        report['errors'].append('Rapid match jumps in position or size. Reframe words '+str(list(report['match_drift'])[:10]))
    report['summary'] = dict(words=len(shots), shots=len(shots), paths=len(paths), takes=len(plan['takes']), frames=total,
                              moving_shots=moving, aerials=len(report['aerials']), rapid=len(report['rapid']),
                              matched=len(report['matched']),
                             angles=dict(Counter(s['camera'] for s,_ in paths)),
                             moves=dict(Counter(s['move'] for s,_ in paths)),
                             effects=dict(Counter(e['kind'] for e in plan['motion_fx'])))
    return report


def planned(plan, rows, story):
    from space import OUTDOOR
    groups = [dict(shot=s['id'], frames=[]) for s in plan['shots']]
    for expected,row in enumerate(rows,1):
        shot=plan['shots'][row['shot']-1]
        w=plan['words'][shot['id']-1]
        require(row['frame']==expected and row['take']==shot['take'] and row['visual']==row['shot'] and
                row['word']==(w['id'] if w['f']<=expected<w['stop'] else None) and
                row['accent']==(expected==w['f']),
                f"F{row['frame']}: shot does not belong to word")
        groups[row['shot']-1]['frames'].append(dict(row['camera'], frame=row['frame']))
    report = measure(plan, groups)
    report['stage'] = 'planned; moving props and lens fit are measured in Blender'
    shots = plan['shots']
    # Catch placeholders from generated drafts even if the draft flag is removed.
    drafts, repeated = [], []
    last_job = None
    for w in plan['words']:
        job = w['cue']['job'].strip()
        normalized=' '.join(job.casefold().split()).strip(' .!?,:;।…')
        if (not story['beats'][w['line']-1].get('cues') or normalized in ('', 'todo', 'tbd', w['word'].casefold().strip(' .!?,:;।…')) or
                re.search(r': [\w_-]+(?:, (?:contact|lead in|settle))? · '+re.escape(w['word'])+'$', job) or
                re.fullmatch(r'[\w_-]+ \d+: '+re.escape(w['word']),job) or
                re.fullmatch(r'(?:shot|word|cut|camera|angle|beat|frame|scene|cue|zoom)(?:\s*#?\s*\d+)?', normalized)):
            drafts.append(w['id'])
        comparable=re.sub(r'^(?:shot|word|cut|beat|cue|accent)\s*#?\s*\d+\s*[:.–-]?\s*','',normalized)
        if comparable==last_job:repeated.append(w['id'])
        last_job=comparable
    report['repeated_jobs']=repeated
    report['undirected_words'] = drafts
    if drafts:
        report['errors'].append('Replace generic jobs with visible actions, starting at words '+str(drafts[:10]))
    if repeated:
        report['errors'].append('Give adjacent words distinct visual jobs: '+str(repeated[:10]))
    # An idle rig with a camera orbit still reads as filler. Require directed
    # physical evidence for longer holds, including listener-led reactions.
    report['idle_takes']=[t['id'] for t in plan['takes'] if t['action']=='hold'
        and t['stop']-t['f']>=12 and not any(
          (w['cue'].get('actor',t['who'])==t['who'] and any(w['cue'].get(k) for k in ('pose','face','brow','do'))) or
          any(mark['actor']==t['who'] for mark in w.get('acting_keys',())) or
          shots[w['id']-1]['subject']!=t['who'] or shots[w['id']-1].get('focus_prop')
          for w in plan['words'][t['first']-1:t['last']])]
    if report['idle_takes'] and not story.get('demo'):
        report['errors'].append('Stage a gesture, moving detail or listener reaction in takes '+str(report['idle_takes'][:10]))
    report['short_routes']=[]
    for t in plan['takes']:
        for name,move in [(t['who'],t),*t.get('tracks',{}).items()]:
            minimum={'run':.28,'drive':.38,'walk':.14,'swim':.14,'sneak':.07}.get(move['action'])
            if minimum and move['distance']<minimum*story['cast'][name].get('size',1):
                report['short_routes'].append({'take':t['id'],'actor':name,'metres':round(move['distance'],4)})
    if report['short_routes'] and not story.get('demo'):
        report['errors'].append('Give travelling actors a visible route or use a planted gesture: '+str(report['short_routes'][:5]))
    # Long pauses belong to the recording. Direct the picture over them
    # without shortening the silence or inserting a dummy word.
    report['undirected_pauses']=[]
    for i in report['long_pauses']:
        shot,w=shots[i-1],plan['words'][i-1]
        for start,stop in ((shot['f'],w['f']),(w['stop'],shot['stop'])):
            if stop-start<18:continue
            marks=[k['frame'] for k in w.get('acting_keys',[]) if start<=k['frame']<stop]
            boundaries=[start,*marks,stop]
            if not marks or max(b-a for a,b in zip(boundaries,boundaries[1:]))>24:
                report['undirected_pauses'].append(dict(word=i,first=start,last=stop-1))
    if report['undirected_pauses'] and not story.get('demo'):
        report['errors'].append('Direct silent action with cue.keys at '+str(report['undirected_pauses'][:5]))
    if not story.get('demo') and report['longest_still']>9:
        report['errors'].append('Redirect locked views over nine frames: '+str(report['static'][:10]))
    npaths=report['summary']['paths']
    if npaths >= 8 and len(report['summary']['angles']) < 3:
        report['errors'].append('Use at least three shot sizes or angles across this sequence')
    if npaths>=8 and max(report['summary']['moves'].values())>npaths*.6:
        report['errors'].append('One camera move dominates; vary coverage with the action')
    outside = [s for s in shots if story['places'][s['place']]['set'] in OUTDOOR
               and s.get('rail_start',s['id'])==s['id'] and s.get('rail',[0,s['stop']])[1]-s['f']>=6]
    if len(outside) >= 4 and not report['aerials']:
        # A wholly user-directed sequence must preserve its requested lenses.
        fixed=plan.get('camera_rhythm')=='action' and all(
            (plan['words'][s['id']-1]['cue'].get('view') or
             plan['takes'][s['take']-1].get('opening_view',{})).get('camera')==s['camera']
            for s in outside)
        if fixed:report['directed_exteriors']=[s['id'] for s in outside]
        else:report['errors'].append('Stage a moving exterior drone shot on a readable word')
    # The script decides whether an effect is needed. Quiet stories can be clean.
    report['opening']={k:shots[0][k] for k in ('f','camera','move','ease','speed','subject')}
    if not story.get('demo') and any(p.get('key_power',1)<=0 for p in story['places'].values()):
        report['errors'].append('Restore motivated key light and contact shadows before production')
    if not story.get('demo') and story.get('samples',24)<24:
        report['errors'].append('Use at least 24 samples for production')
    report['preview_range']=preview_range(plan)
    return report


def preview_range(plan,limit=150):
    """Prioritise five continuous seconds that test clarity, fast cuts, flight and contact."""
    length=min(plan['frames'],limit)
    if length==plan['frames']:return [1,length]
    def score(start):
        stop=start+length
        inside=[s for s in plan['shots'] if start<=s['hit']<stop]
        fx={e['kind'] for e in plan['motion_fx'] if start<=e['f']<stop}
        points=3*len(fx)+len({s['camera'] for s in inside})
        points+=6*any(s['camera']=='drone' for s in inside)
        points+=4*any(s['stop']-s['f']<=4 for s in inside)
        points+=4*any(s['purpose'] in ('contact','movement','flight') for s in inside)
        points+=4*any(s['purpose'] in ('object','count','negation','reaction') for s in inside)
        return points,-start
    starts={s['f'] for s in plan['shots'] if s['f']+length-1<=plan['frames']}
    starts.add(plan['frames']-length+1)
    start=max(starts,key=score)
    return [start,start+length-1]


def keyed(obj, paths, start, stop=None):
    """Read legacy and layered Blender actions, checking each active component."""
    require(obj.animation_data and obj.animation_data.action, f'{obj.name}: no animation data')
    action = obj.animation_data.action
    # On 4.5, camera and data may share an action. The legacy fcurves
    # accessor exposes only the first slot (usually the object transforms).
    if getattr(action, 'is_action_layered', False):
        curves = [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags
                  if bag.slot_handle == obj.animation_data.action_slot_handle for fc in bag.fcurves]
    else:
        curves = action.fcurves
    expected = {(k,i) for k,n in paths.items() for i in range(n)}
    wanted = set(range(start,stop)) if stop is not None else start
    for curve in curves:
        k = (curve.data_path,curve.array_index)
        if k in expected and wanted <= {p.co.x for p in curve.keyframe_points}:
            expected.remove(k)
    require(not expected, f'{obj.name}: missing per-frame keys {sorted(expected)}')


def acting_keys(plan, actors):
    """Check the actual roots, head, limbs and rig channels in each active set."""
    count=0
    for place,cast in actors.items():
        wanted={f for t in plan['takes'] if t['place']==place for f in range(t['f'],t['stop'])}
        if not wanted:continue
        for actor in cast.values():
            count+=len(wanted)
            for obj in (actor.base,actor.body):
                keyed(obj,{'location':3,'rotation_euler':3},wanted)
            keyed(actor.head,{'rotation_euler':3},wanted)
            if hasattr(actor,'rig'):
                from skeleton import REQUIRED
                rig=actor.rig
                paths={rig.channels[k][0].path_from_id('rotation_quaternion'):4 for k in REQUIRED}
                paths[rig.pelvis.path_from_id('location')]=3
                keyed(rig.armature,paths,wanted)
            else:
                for ob in (actor.left,actor.right,actor.legL,actor.legR):
                    key='rotation_quaternion' if ob.rotation_mode=='QUATERNION' else 'rotation_euler'
                    keyed(ob,{key:4 if key=='rotation_quaternion' else 3},wanted)
    return count


def prop_keys(plan, props):
    """Every active prop gets a keyed root; portable replicas only count while present."""
    from continuity import state
    count=0
    for place,stock in props.items():
        live=[f for t in plan['takes'] if t['place']==place for f in range(t['f'],t['stop'])]
        for key,root in stock.props.items():
            wanted={f for f in live if state(plan,place,key,f)[0]}
            if not wanted:continue
            keyed(root,{'location':3,'rotation_euler':3},wanted)
            if key in stock.lids:keyed(stock.lids[key],{'rotation_euler':3},wanted)
            if key in stock.spin:
                channels={'rotation_euler':3}
                if key in stock.balls.events:channels['location']=3
                keyed(stock.spin[key],channels,wanted)
            count+=len(wanted)
    return count


def subject_motion(plan,rows,holds):
    """Find a sustained still subject in set space, even over several fast cuts.

    Evaluate the featured actor's own meshes, root and gaze. Lips, blinks,
    moving cameras, passers-by, flying props and VFX cannot clear a freeze.
    """
    anchor=None
    for row in rows:
        s=plan['shots'][row['shot']-1]
        name=s['subject']
        if s['camera']=='reverse-ots':
            name=s['listener'] if name==s['who'] else s['who']
        if s['camera'] in ('insert','macro') or name not in s.get('keep',s['positions']):
            anchor=None
            yield row
            continue
        key=(s['place'],name)
        f=row['frame']
        focus={k:p for k,p in row['marks'].items() if k.startswith(
            (f'head:{name}:',f'hand:{name}:',f'feet:{name}:'))}
        focus['root']=row['points'][name]
        q=row['actors'][name]
        gaze=q.get('gaze',0)
        if anchor is not None and anchor[0]==key:
            _,first,base,eye,old=anchor
            movement=max(math.dist(base[k],focus[k]) for k in base.keys()&focus.keys())
            # A custom actor may expose only the root and joint rotations.
            animated=len(focus)==1 and any(abs(q.get(k,0)-old.get(k,0))>.65 for k in (*POSE,'yaw'))
            if movement<.002 and abs(gaze-eye)<.06 and not animated:
                if f-first==11:
                    holds.append(dict(actor=name,place=s['place'],first=first,last=f))
                elif f-first>11:
                    holds[-1]['last']=f
                yield row
                continue
        anchor=(key,f,focus,gaze,q)
        yield row


def performance_check(plan, rows, framing, evidence=None):
    """Compare performance independently from the camera and retain word evidence."""
    stalls,prev,prev_camera=[],None,None
    count=0
    if evidence is None:evidence=[]
    for count,row in enumerate(rows,1):
        s=plan['shots'][row['shot']-1]
        require(count==row['frame'] and s['f']<=count<s['stop'] and row['take']==s['take']
                and set(s['positions'])==set(row['actors'])==set(row['points']), f'F{count}: missing performance or wrong shot')
        require(all(k in row['objects'] for k in s.get('show_props',[])),f'F{count}: required prop is absent')
        camera=framing[s['id']-1]['frames'][count-s['f']]
        regions=camera['regions']
        props={k[5:] for k in regions if k.startswith('prop:')}
        require(set(s.get('show_props',[]))<=props,f'F{count}: required prop lacks a projected mesh')
        if count==s['f']:
            w=plan['words'][s['id']-1]
            record=dict(id=s['id'],word=w['word'],take=s['take'],hit=s['hit'],job=w['cue']['job'],
                        purpose=s['purpose'],subject=s['subject'],camera=s['camera'],move=s['move'],
                        first=s['f'],last=s['stop']-1,actor_changes=0,prop_changes=0,camera_changes=0,
                        contacts=[],contact_hands={},min_short_side_px={},review=[],mesh_motion_mm=0.,prop_motion_mm=0.,
                        min_floor_mm={},min_support_mm={},palm_gap_mm={})
            evidence.append(record)
        if count==s['hit']:
            record['at_hit']=regions
            record['ownership']={k:row['objects'][k]['owner'] for k in sorted(props)}
            if s['purpose']=='count':
                boxes=[regions['prop:'+k] for k in s.get('show_props',[])]
                for index,(x,y,X,Y) in enumerate(boxes):
                    for a,b,A,B in boxes[index+1:]:
                        overlap=max(0,min(X,A)-max(x,a))*max(0,min(Y,B)-max(y,b))
                        if overlap>.42*min((X-x)*(Y-y),(A-a)*(B-b)):
                            record['review'].append('check overlapping counted objects')
            if 'detail_hand' in s:
                name,hand=s['detail_hand']
                require(f'hand:{name}:{hand}' in row['marks'],f'F{count}: missing reaching hand for the insert')
        if row['contacts']:
            record['contacts'].append(count)
            record['contact_hands'][str(count)]=[hand+':'+c['actor'] for c in row['contacts']
                for hand in (('left','right') if c['hand']=='both' else (c['hand'],))]
        for key,obj in row['objects'].items():
            if 'palm_gap_mm' in obj:
                gap=obj['palm_gap_mm']
                require(-1.5<=gap<=1.,f'F{count}: {key} leaves its palm')
                lo,hi=record['palm_gap_mm'].get(key,[gap,gap])
                record['palm_gap_mm'][key]=[min(lo,gap),max(hi,gap)]
            for src,dst in [('ground_mm','min_floor_mm'),('support_mm','min_support_mm')]:
                if src in obj:
                    record[dst][key]=min(record[dst].get(key,obj[src]),obj[src])
        for key,(x,y,X,Y) in regions.items():
            require(0<=x<=X<=1 and 0<=y<=Y<=1,f'F{count}: {key} leaves the picture')
            short=round(min(1080*(X-x),1920*(Y-y)),2)
            widths=record['min_short_side_px']
            widths[key]=min(widths.get(key,short),short)
        if prev and prev['shot']==s['id']:
            from lead import framed
            visible=[name for name in row['actors'] if framed(name,s)]
            movement=max((math.dist(p,prev['marks'][k]) for k,p in row['marks'].items() if k in prev['marks']),default=0.)
            record['mesh_motion_mm']+=movement*1000
            acting=movement>.0001 or any(math.dist(row['points'][name],prev['points'][name])>.0001 or
                       any(abs(row['actors'][name][k]-prev['actors'][name][k])>1e-4
                           for k in (*POSE,'yaw','blink','mouth')) or
                       any(row['actors'][name][k]!=prev['actors'][name][k] for k in ('feet','targets','face'))
                       for name in visible)
            prop_motion=False
            for key in props:
                obj,old=row['objects'][key],prev['objects'].get(key)
                if old:
                    record['prop_motion_mm']+=math.dist(obj.get('centre',obj['at']),old.get('centre',old['at']))*1000
                prop_motion|=not old or any(obj.get(k)!=old.get(k) for k in ('at','centre','rotation','spin','open','owner'))
            tracking=changed(prev_camera,camera) or abs(camera['focus']-prev_camera['focus'])>.0001
            record['actor_changes']+=int(acting)
            record['prop_changes']+=int(prop_motion)
            record['camera_changes']+=int(tracking)
            if not acting and not prop_motion and not tracking:
                stalls.append(count)
        if count==s['stop']-1:
            for k in ('mesh_motion_mm','prop_motion_mm'):record[k]=round(record[k],3)
            if count>s['f'] and not (record['actor_changes'] or record['prop_changes']):
                record['review'].append('camera-only movement')
            elif count-s['f']>=7 and record['mesh_motion_mm']+record['prop_motion_mm']<6:
                record['review'].append('very little subject movement')
            if s['stop']-s['f']<5:record['review'].append('rapid cut')
            if s['stop']-w['stop']>12 or w['f']-s['f']>12:record['review'].append('long pause')
            for key in s.get('show_props',[]):
                if record['min_short_side_px']['prop:'+key]<48:
                    record['review'].append('small prop: '+key)
            if s['purpose'] in ('reaction','negation','identity') and record['min_short_side_px'].get('head:'+s['subject'],0)<165:
                record['review'].append('check facial readability')
        prev,prev_camera=row,camera
    require(count==plan['frames'],'Incomplete performance track')
    return count,stalls


def audit_bake(plan, framing, scene, cams, dest, actors, props):
    report = measure(plan, framing)
    markers = sorted((m.frame,m.camera.name) for m in scene.timeline_markers if m.camera)
    require(len(set(cam.name for cam in cams.values())) == len(plan['words']) and
            markers == [(s['f'],cams[s['id']].name) for s in plan['shots']], 'Camera markers differ from word cuts')
    for s in plan['shots']:
        cam = cams[s['id']]
        keyed(cam, {'location':3,'rotation_quaternion':4}, s['f'], s['stop'])
        keyed(cam.data, {'lens':1,'dof.focus_distance':1}, s['f'], s['stop'])
        require(cam.get('word_id')==s['id'] and cam.get('take_id')==s['take'],
                f"Word {s['id']}: lost camera identity")
    actor_frames=acting_keys(plan,actors)
    prop_frames=prop_keys(plan,props)
    evidence=[]
    report['still_subjects']=[]
    with (dest/'performance.jsonl').open(encoding='utf8') as fp:
        checked=subject_motion(plan,map(json.loads,fp),report['still_subjects'])
        count,stalls=performance_check(plan,checked,framing,evidence)
    if report['still_subjects']:
        report['errors'].append('Stage the featured actor through the cuts: '+str(report['still_subjects'][:5]))
    require(len(evidence)==len(plan['words']),'Missing word evidence')
    from sightlines import inspect
    report['sightline_frames']=inspect(scene,plan,cams,actors,props,evidence)
    report['locket_words']=[e['id'] for e in evidence if any(
        key.startswith('locket:') and v['visible']>=2
        for key,v in e['sightlines'][str(e['hit'])].items())]
    if plan.get('lead') and not report['locket_words']:
        for e in evidence:
            if e['id'] in plan['hero_shots']:
                e['review'].append('check Deepu locket visibility')
                break
    write(dest/'word-proof.json',dict(revision=plan.get('revision'),words=evidence,
          scope='Projected rectangles; motion sums the largest sampled mesh-centre displacement per frame '
                'and translation of protected props. Sparse first-hit rays at the word, contacts and exit '
                'identify possible obstructions. Inspect visibility, meaning and pacing in footage.'))
    from motion import digest
    report['word_proof_sha256']=digest(dest/'word-proof.json')
    report['inspect_words']=[entry['id'] for entry in evidence if entry['review']]
    if stalls:report['errors'].append('Frozen performance and camera at frames '+str(stalls[:10]))
    frozen=[e['id'] for e in evidence if 'camera-only movement' in e['review'] and
            e['last']-e['first']>=4 and (e['camera'] not in ('macro','insert','ground') or
                                        'detail_hand' in plan['shots'][e['id']-1])]
    if frozen:report['errors'].append('Only camera motion; stage an actual performance at words '+str(frozen[:10]))
    baked = load(dest/'motion-bake.json')
    require(len(baked) == len(plan['motion_fx']) and all(b['id'] == e['id'] and b['kind'] == e['kind'] and
            b['camera'] == cams[e['shot']].name and b['f'] == e['f'] and b['stop'] == e['stop'] and
            b['cameras']==[cams[i].name for i in range(e['shot'],e['last_shot']+1)]
            for b,e in zip(baked, plan['motion_fx'])), 'Motion effects do not match the cut')
    from natural import transform
    require(scene.view_settings.view_transform==transform(plan) and scene['ast_look']=='natural' and
            (scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage)==(1080,1920,100)
            and scene.render.fps==30 and scene.render.fps_base==1, 'Check Natural look and native 1080×1920 / 30 fps')
    for name,cast in actors.items():
        if not cast:continue
        root=next(iter(cast.values())).base.parent
        sources={o.get('ast_light') for o in root.children_recursive if o.type=='LIGHT' and o.data.energy>0
                 and o.data.use_shadow}
        require({'key','fill','edge'}<=sources,f'{name}: missing key, fill or edge light with shadows')
    report.update(stage='Blender keys and fitted cameras; inspect a moving GPU preview for readability',
                  camera_keys_checked=count, performance_rows=count, actor_frames=actor_frames,
                  prop_frames=prop_frames, frozen_frames=stalls)
    return report


def worksheet(plan, dest, preview, saved):
    """Start a new review with measurements only. Never supply approval or findings."""
    report=load(dest/'pace-bake.json')
    require(report['revision']==plan['revision'],'Bake changed before review')
    form=dict(revision=plan['revision'],look_approved=False,pass1='',pass2='',
              word_review=dict(shots=len(plan['words']),rapid=report['rapid'],
                               inspected=report['inspect_words'],preview=preview,
                               watch_sha256=saved['sound']['sha256'],meaning='',motion='',look='',
                               findings='',screening=''))
    write(dest/preview/'review-template.json',form)
    return form


def signoff(plan, dest, review):
    """A real preview and a review record are required for a word-cut master."""
    require(plan.get('cut_mode')=='word' and plan.get('master_ready') is True and not plan.get('needs_direction'),
            'Resolve word coverage, direction and recording checks before master')
    validate(plan)
    require(review.get('revision')==plan['revision'] and review.get('look_approved') is True and
            all(isinstance(review.get(k),str) and review[k].strip() for k in ('pass1','pass2')) and
            review['pass1'].strip()!=review['pass2'].strip(),'Review this revision twice and record actual look approval')
    import motion,screening
    require(load(dest/'shot-list.json')==cut_list(plan),'Shot list changed; review the current edit')
    for filename in ('pace.json','pace-bake.json'):
        report = load(dest/filename)
        require(report['revision'] == plan['revision'] and not report['errors'] and
                report['summary']['words']==report['summary']['shots'] == len(plan['words']) and
                report['summary']['takes']==len(plan['takes']) and report['summary']['frames'] == plan['frames'],
                f'Inspect {filename} for this revision before the master')
    require(report['camera_keys_checked'] == report['performance_rows'] == plan['frames'] and
            report['actor_frames']==sum((t['stop']-t['f'])*len(t['positions']) for t in plan['takes']),
            'Check every camera and performance frame')
    from continuity import state
    expected_props=sum(state(plan,t['place'],key,f)[0] for t in plan['takes']
                       for key in plan['props'][t['place']] for f in range(t['f'],t['stop']))
    require(report.get('prop_frames')==expected_props,'Check every visible prop frame')
    baked=load(dest/'bake.json')
    require(baked['revision']==plan['revision'] and
            baked['word_proof_sha256']==report['word_proof_sha256']==motion.digest(dest/'word-proof.json'),
            'Word evidence changed after fitting the cameras')
    marks=load(dest/'word-proof.json')
    require(marks['revision']==plan['revision'] and len(marks['words'])==len(plan['words'])
            and all((m['id'],m['word'],m['hit'],m['first'],m['last'],m['job'],m['camera'],m['move'])==
                    (w['id'],w['word'],w['f'],s['f'],s['stop']-1,w['cue']['job'],s['camera'],s['move'])
                    for m,w,s in zip(marks['words'],plan['words'],plan['shots'])),
            'Check word evidence against the current timeline')
    inspect=[m['id'] for m in marks['words'] if m['review']]
    require(all(set(m['sightlines'])=={str(f) for f in (m['hit'],m['last'],*m['contacts'])}
                for m in marks['words']) and
            report['sightline_frames']==sum(len(m['sightlines']) for m in marks['words']),
            'Check camera sightlines through word endings and physical contacts')
    require(inspect==report['inspect_words'],'Word flags changed; inspect the current bake')
    proof = review.get('word_review', {})
    require(isinstance(proof,dict) and type(proof.get('shots')) is int and
            proof['shots'] == len(plan['words']) and proof.get('rapid') == report['rapid'] and
            all(isinstance(proof.get(k),str) and proof[k].strip() for k in ('preview','meaning','motion','look')),
            'Record word_review: shots, rapid word IDs, inspected preview, meaning, motion and look')
    if inspect:
        require(proof.get('inspected')==inspect and isinstance(proof.get('findings'),str) and proof['findings'].strip(),
                'Check word-proof.json and record word_review.inspected and findings')
    folder=proof['preview']
    require(re.fullmatch(r'review-[a-f0-9]{16}',folder),'Use the matching review-motion folder name for preview')
    saved=load(dest/folder/'screening.json')
    req=screening.provenance(saved,dest,plan)
    require(baked['blender']==req['blender'] and baked['sha256']==req['blend_sha256']
            and folder=='review-'+saved['job'][:16] and
            motion.digest(dest/folder/'preview.mp4')==saved['video_sha256'],'Moving preview changed')
    require(req['end']-req['start']+1>=min(150,plan['frames']),'Inspect five continuous seconds before master')
    require(req['width']>=864 and req['samples']>=24,'Approve a preview at 864×1536 or better, with at least 24 samples')
    require(set(saved.get('review',{}))=={'dark','white','holds','abrupt_changes','weak_word_cuts',
            'brightness_jumps','identical_frames'},'Decode and inspect the word cuts first')
    sound=saved.get('sound',{})
    require(sound.get('rate')==48000 and sound.get('voice_sha256')==plan['voice_sha256'] and
            sound.get('first_sample')==(req['start']-1)*1600 and
            sound.get('stop_sample')==min(req['end']*1600,round(plan['duration']*48000)) and
            motion.digest(dest/folder/'watch.mp4')==sound.get('sha256')==proof.get('watch_sha256'),
            'Review the matching watch.mp4 with original timing and mix')
    require(not saved['review']['identical_frames'],'Repeated decoded preview images; correct and preview again')
    if any(saved['review'].values()):
        require(isinstance(proof.get('screening'),str) and proof['screening'].strip(),
                'Review flagged frames and record findings in word_review.screening')
    return req
