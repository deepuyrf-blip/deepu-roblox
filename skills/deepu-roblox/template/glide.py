"""One physical camera path through successive word markers in an action."""
from math import dist, pi, sin, isfinite


def cuts(plan):
    """Start frames of visible changes of shot, excluding tracking continuations."""
    return [s['f'] for s in plan['shots'] if 'rail_start' not in s or s['rail_start']==s['id']]


def arrival(t):
    """A flying start, with zero speed and acceleration at the landing mark."""
    t = min(1., max(0., t))
    return 1 - (1-t)**3 * (1+.72*t)


def fly_in(t, start, finish, bank=1.6):
    """Interpolate (framing span, bearing, elevation), in metres and degrees."""
    if len(start)!=3 or len(finish)!=3 or not all(isfinite(x) for x in (*start,*finish,bank,t)):
        raise ValueError('Use two finite span/azimuth/elevation marks')
    if min(start[0],finish[0])<=0 or max(abs(start[2]),abs(finish[2]))>=90 or abs(bank)>4:
        raise ValueError('Check shot span, elevation and camera bank')
    u=arrival(t)
    turn=(finish[1]-start[1]+180)%360-180
    return (start[0]+u*(finish[0]-start[0]),start[1]+turn*u,
            start[2]+u*(finish[2]-start[2]),bank*sin(pi*u)**2)


def flight(points, fps=30):
    if len(points)<3 or any(len(p)!=3 or not all(map(isfinite,p)) for p in points):
        raise ValueError('Measure at least three camera positions')
    spans=list(zip(points,points[1:]))
    speeds=[dist(a,b)*fps for a,b in spans]
    return dict(height_change=points[-1][2]-points[0][2],
                horizontal=sum(dist(a[:2],b[:2]) for a,b in spans),
                entry_mps=speeds[0], peak_mps=max(speeds), exit_mps=speeds[-1],
                path_m=sum(speeds)/fps)


def runs(marks):
    """An explicit lens direction or a new physical take starts a new path."""
    result=[]
    for m in marks:
        if (not result or m['take']['id']!=result[-1][0]['take']['id'] or m['view']
                or m['subject']!=result[-1][0]['subject'] and m['word']['cue'].get('actor')):
            result.append([])
        result[-1].append(m)
    return result


def direct(marks, story, plan):
    """Choose a moving view per action, retaining each cue and visible prop."""
    from word_cuts import aerials, compose, validate_view, TRAVEL
    groups=runs(marks)
    anchors=[]
    for run in groups:
        m=run[0]
        proof=list(dict.fromkeys(k for part in run for k in part['proof']))
        role=m['role']
        if len(run)>1:
            if any(r['role']=='contact' for r in run):role='contact'
            elif m['take']['action'] in TRAVEL:role='travel'
            elif role=='object' and not m['view']:role='gesture'
        anchors.append(dict(m,length=sum(r['length'] for r in run),role=role,proof=proof,
                            view=dict(m['view'])))
    selected=aerials(story,anchors)
    result=[];paths=[]
    for i,(anchor,run) in enumerate(zip(anchors,groups,strict=True)):
        if i in selected:anchor['role']='aerial'
        camera=compose(anchor,paths,story,plan)
        take=anchor['take']
        if any(p['role'] in ('gesture','contact','approach','count','door') for p in run):
            camera['protect_hands']=True
        if take.get('held') and any(p['word']['f']==take['hit'] for p in run):
            camera['show_props']=list(dict.fromkeys([*camera.get('show_props',[]),take['held']]))
            camera['protect_hands']=True
        validate_view(camera,story['places'][take['place']],plan['props'][take['place']])
        paths.append(camera)
        for p in run:
            w=p['word']
            role=anchor['role'] if p is run[0] else p['role']
            s=dict(camera,id=w['id'],first=w['id'],last=w['id'],on=w['local'],
                   purpose=role,f=p['f'],hit=w['f'],stop=p['f']+p['length'],
                   rail=[camera['f'],camera['stop'],camera['hit']],
                   rail_start=camera['id'],matched=p is not run[0] or camera['matched'])
            result.append(s)
    return result


def confirm(plan):
    """Forbid truncated, forged and cross-location intervals in saved plans."""
    shots=plan['shots']
    if plan.get('camera_rhythm')!='action':
        if any('rail' in s or 'rail_start' in s for s in shots):
            raise ValueError('Unexpected continuous camera path')
        return
    index=0
    while index<len(shots):
        s=shots[index];start=s['id']
        first,last,hit=s['rail']
        if first!=s['f'] or hit!=s['hit'] or last<=first:
            raise ValueError('Incorrect start of camera path')
        while index<len(shots) and shots[index]['f']<last:
            q=shots[index]
            same=('rail','place','take','subject','camera','move','target','focus_prop','az','el',
                  'lens','speed','ease','span','roll','keep','lead_room','protect_hands','show_props')
            if (q['rail_start']!=start or any(s.get(k)!=q.get(k) for k in same)
                    or (q is not s and not q['matched'])):
                raise ValueError('Camera path interrupted at word '+str(q['id']))
            index+=1
        if shots[index-1]['stop']!=last:
            raise ValueError('Camera path ends between words')


def join(shots, groups):
    """Reassemble each physical path for speed, drone, stillness and cut checks."""
    combined=[]
    for s,g in zip(shots,groups,strict=True):
        if s.get('rail_start',s['id'])==s['id']:
            combined.append((s,[]))
        rows=combined[-1][1]
        if rows:
            a,b=rows[-1],g['frames'][0]
            if b['frame']!=a['frame']+1:
                raise ValueError('Missing camera sample inside a path at word '+str(s['id']))
            # Test the seam against the incoming and outgoing speed. A hard cut
            # in a continuous pan can escape the head test in an object insert.
            neighbors=[]
            if len(rows)>1:neighbors.append(dist(rows[-2]['at'],a['at']))
            if len(g['frames'])>1:neighbors.append(dist(b['at'],g['frames'][1]['at']))
            if neighbors and dist(a['at'],b['at'])>max(.09,2.4*min(neighbors)+.025):
                raise ValueError('Position jump inside a path at word '+str(s['id']))
            if abs(a['lens']-b['lens'])>max(1.5,.045*a['lens']) or abs(a['roll']-b['roll'])>2:
                raise ValueError('Lens or roll jump inside a path at word '+str(s['id']))
            if 'regions' in b:
                key='head:'+s['subject']
                if key in a['regions'] and key in b['regions']:
                    def mid(box):return ((box[0]+box[2])/2,(box[1]+box[3])/2)
                    if dist(mid(a['regions'][key]),mid(b['regions'][key]))>.10:
                        raise ValueError('Head jump inside a path at word '+str(s['id']))
        rows.extend(g['frames'])
    return combined
