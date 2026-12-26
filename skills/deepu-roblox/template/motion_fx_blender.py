"""Editable, deterministic Blender motion effects. No handlers, drivers or particle cache."""
from math import cos,pi,sin,sqrt
from random import Random

import bpy
from mathutils import Vector
from direct import ease,require,write
from motion_fx import CAMERA
from objects import grip,local
from stage import material,obj,oval


def stroke(parent,name,color,count,thickness):
    """One tapered stroke. Control points and radii can be edited in the saved scene."""
    data=bpy.data.curves.new(name,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=thickness
    data.bevel_resolution=2
    data.use_fill_caps=True
    data.materials.append(material(color,'light'))
    line=data.splines.new('POLY')
    line.points.add(count-1)
    return obj(parent,name,data=data),line.points


def visibility(ob,event):
    ob['ast_fx_id']=event['id']
    ob.visible_shadow=False
    for key in ('visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):
        setattr(ob,key,False)
    for f,hide in ((event['f']-1,True),(event['f'],False),(event['stop'],True)):
        for key in ('hide_render','hide_viewport'):
            setattr(ob,key,hide)
            ob.keyframe_insert(key,frame=f)


def trail_tail(history,start,radius,lag=8):
    """Taper the stroke past the ball's rear surface on the release frame.

    Three wind-up samples can lie entirely inside the ball. Keep the sampled
    points and continue only the faint end of the stroke along the measured
    release tangent. No extrapolation is used for a prop or the trail head.
    """
    if not history or not radius or len(history)>=lag:return history
    tangent=start-history[-1]
    if tangent.length<.002:return history
    tail=history[0]
    extent=2.25*radius-(start-tail).dot(tangent.normalized())
    if extent<=0:return history
    extra=lag-len(history)
    step=tangent.normalized()*(extent/extra)
    return [*(tail-step*i for i in range(extra,0,-1)),*history]


def ribbons(group,event,track,size,vehicle,history=(),radius=0.):
    """Write current and recent set-space samples. Keep the trail through camera cuts."""
    speed=event['kind']=='speed_lines'
    # Height, lateral offset and trailing distance differ between the streaks.
    strands=[(.45,-.55,5),(.97,.65,8),(1.31,-.74,7),(.69,.45,6),(1.09,-.4,4)] if speed else [(0,0,8)]
    count=len(track)
    history=trail_tail(history,track[0],radius)
    samples=[*history,*track]
    for n,(height,side,lag) in enumerate(strands):
        ob,points=stroke(group,'Air streak' if speed else 'Flight path',event['color'],lag+1,
                         (.013 if speed else .033)*size)
        visibility(ob,event)
        for i,now in enumerate(track):
            # Ease out as feet brake. Hold a hand still and its trail disappears.
            index=i+len(history)
            velocity=(now-samples[max(0,index-1)]).length
            width=event['strength']*ease(min(index,count-i)/min(3,max(1,count//3)))
            width*=ease(velocity/((.076 if speed else .027)*size))
            if speed:width*=.84+.16*sin(.41*i+n*2.19)
            f=event['f']+i
            for j,pt in enumerate(points):
                idx=max(0,index-j)
                xyz=samples[idx].copy()
                if speed:
                    delta=samples[min(idx+1,len(samples)-1)]-samples[max(idx-1,0)]
                    delta.z=0
                    delta.normalize()
                    # Offset around the actual route, including turns. Keep the face clear.
                    xyz+=Vector((-delta.y,delta.x,0))*side*size*(2.35 if vehicle else 1)
                    xyz-=delta*size*(1.22 if vehicle else .27+.042*n)
                    xyz.z+=size*(height+.026*sin(.44*idx+n))
                pt.co=(*xyz,1)
                pt.radius=width*max(0.,1-j/lag)**.82*(.48 if j==0 and speed else 1.)
                pt.keyframe_insert('co',frame=f)
                pt.keyframe_insert('radius',frame=f)


def wave(group,event,size):
    for j in range(4):
        ob,points=stroke(group,'Pressure arc',event['color'],17,.014*size)
        visibility(ob,event)
        for i,pt in enumerate(points):
            t=i/(len(points)-1)
            phi=(j+t*.87)*pi/2+.18
            pt.co=(cos(phi),sin(phi),0,1)
            pt.radius=max(0.,sin(t*pi))**.55
        ob.location.z=.026*size
        for f,t in steps(event):
            r=size*(.285+.70*ease(t,'out')*sqrt(event['strength']))
            ob.scale=(r,r,1)
            ob.keyframe_insert('scale',frame=f)
            ob.data.bevel_depth=.019*size*event['strength']*(1-t**1.65)
            ob.data.keyframe_insert('bevel_depth',frame=f)


def steps(event):
    for f in range(event['f'],event['stop']):
        yield f,(f-event['f'])/(event['stop']-event['f'])


def dust(group,event,size,rng):
    for j in range(12):
        a=2*pi*(j+rng.uniform(-.27,.27))/12
        base=.18+.095*abs(cos(a))
        direction=Vector((cos(a),sin(a),0))
        radius=rng.uniform(.037,.086)*size*sqrt(event['strength'])
        reach=rng.uniform(.29,.61)*event['strength']
        rise=rng.uniform(.055,.17)*size
        ob=oval(group,'Dust mote',(0,0,0),(2.45,1.35,1.58),event['color'])
        ob.rotation_euler.z=a
        visibility(ob,event)
        for f,t in steps(event):
            puff=radius*(.53+.47*ease(t*4))*(1-ease((t-.19)/.81))
            ob.scale=(puff,puff,puff)
            ob.location=direction*(base+reach*ease(t,'out'))*size
            ob.location.z=.84*puff+rise*sin(t*pi*.87)
            ob.keyframe_insert('location',frame=f)
            ob.keyframe_insert('scale',frame=f)


def splash(group,event,size,rng):
    """A low fan of water from shoe contact. Use the local light and real gravity."""
    duration=event['stop']-event['f']
    power=sqrt(event['strength'])
    colour=event['color']
    water=material(colour,'water')
    for j in range(18):
        a=2*pi*(j+rng.uniform(-.27,.27))/18
        direction=Vector((cos(a),sin(a),0))
        start=direction*(.16+.075*abs(cos(a)))*size
        delay=rng.randrange(min(3,duration-3))
        life=min(duration-1-delay,rng.randint(6,11))
        speed=rng.uniform(.71,1.28)*power*size
        launch=4.905*life/30.
        radius=rng.uniform(.012,.032)*size*power
        ball=oval(group,'Splash · droplet',(0,0,0),(1,1,1),colour,'water')
        visibility(ball,event)
        ball.rotation_mode='QUATERNION'
        for f,_ in steps(event):
            age=max(0,min(life,f-event['f']-delay))
            t=age/30.
            ball.location=start+direction*(speed*t)
            ball.location.z=.009*size+max(0,t*(launch-4.905*t))
            velocity=direction*speed+Vector((0,0,launch-9.81*t))
            ball.rotation_quaternion=velocity.to_track_quat('Z','Y')
            k=radius*ease(age/1.5)*(1-ease((age/life-.65)/.35))
            ball.scale=(k,k,k*(1+.38*velocity.length))
            for key in ('location','rotation_quaternion','scale'):ball.keyframe_insert(key,frame=f)
    # Broken, tapered surface ripples, visible only at the impact.
    for j in range(5):
        ob,points=stroke(group,'Splash · ripple',colour,21,.009*size)
        ob.data.materials[0]=water
        visibility(ob,event)
        for i,pt in enumerate(points):
            u=i/(len(points)-1)
            a=2*pi*(j+u*.81)/5
            pt.co=(cos(a),sin(a),0,1)
            pt.radius=max(0,sin(pi*u))**.5
        ob.location.z=.011*size
        for f,_ in steps(event):
            t=(f-event['f'])/(duration-1)
            r=size*(.195+.35*power*ease(t,'out'))
            ob.scale=(r,r,1)
            ob.data.bevel_depth=.008*size*power*(1-ease(t))
            ob.keyframe_insert('scale',frame=f)
            ob.data.keyframe_insert('bevel_depth',frame=f)


def sparks(group,event,size,rng,view):
    # A clear centre leaves the fingers or the ball visible at contact.
    for j in range(8):
        a=2*pi*(j+rng.uniform(-.16,.16))/8
        direction=view@Vector((cos(a),sin(a),rng.uniform(-.22,.22)))
        ob,points=stroke(group,'Contact spark',event['color'],4,.018*size)
        for pt,x,r in zip(points,(0,.32,.71,1.),(.01,.95,.7,.01)):
            pt.co=(x,0,0,1)
            pt.radius=r
        visibility(ob,event)
        ob.rotation_mode='QUATERNION'
        ob.rotation_quaternion=direction.to_track_quat('X','Z')
        reach=rng.uniform(.15,.32)*event['strength']
        for f,t in steps(event):
            ob.location=direction*(.17+reach*ease(t,'out'))*size
            ob.location.z-=.065*t*t*size
            width=(1-t*t)*event['strength']
            ob.scale=((.125+.045*sin(pi*t))*width*size,width,width)
            ob.keyframe_insert('location',frame=f)
            ob.keyframe_insert('scale',frame=f)


def anchor(event,row,props,report,actor):
    """Measure in the set's coordinates before applying the set's world offset."""
    root=props.root
    if 'at' in event:return Vector(event['at'])
    if 'prop' in event:
        key=event['prop']
        require(key in report['objects'],f"F{row['frame']}: trail prop {key} is not visible in this set")
        g=props.props[key]
        if g['kind']=='ball' and not props.data[key].get('file'):
            return g.matrix_basis@props.spin[key].location
        return g.matrix_basis.translation.copy()
    if event.get('palms'):
        if hasattr(getattr(actor,'rig',None),'palm_edges'):
            a,b=actor.rig.palm_edges()
            return local(actor.body,root)@a.lerp(b,.5)
        if hasattr(actor,'ink'):
            edge=[]
            for side,sign in (('R',1),('L',-1)):
                palm=actor.ink.meshes['Hand.Open.'+side,'wrist'+side]
                mat=local(palm,actor.body)
                edge.append(max((mat@v.co for v in palm.data.vertices),key=lambda p:p.x*sign))
            return local(actor.body,root)@edge[0].lerp(edge[1],.5)
        a,b=[grip(actor,key,root).translation for key in ('right','left')]
        return a.lerp(b,.5)
    if 'hand' in event:return grip(actor,event['hand'],root).translation.copy()
    ground=Vector(row['points'][event['actor']])
    if event['kind'] in ('splash','dust'):
        centres=[Vector(p) for k,p in report.get('marks',{}).items()
                 if k.startswith('feet:'+event['actor']+':')]
        if centres:
            low=min(p.z for p in centres)
            feet=[p for p in centres if p.z<=low+.025]
            centre=sum(feet,Vector((0,0,0)))/len(feet)
            ground.x,ground.y=centre.x,centre.y
    return ground


class MotionEffects:
    def __init__(self,story,plan):
        self.story=story
        self.plan=plan
        self.events=plan.get('motion_fx',[])
        self.paths={e['id']:[] for e in self.events if e['kind'] not in CAMERA}
        self.history={}
        self.pre_roll={}
        if plan.get('cut_mode')=='word':
            for event in self.events:
                if event['kind']!='trail' or 'prop' not in event:continue
                # Sample actual centres from the wind-up, without turning on
                # the effect early or reusing a path from a different set.
                for f in range(max(1,event['f']-3),event['f']):
                    self.pre_roll.setdefault(f,[]).append(event)

    def sample(self,row,props,report):
        for event in self.pre_roll.get(row['frame'],()):
            history=self.history.setdefault(event['id'],[])
            ob=report['objects'].get(event['prop'])
            if (row['place']==self.plan['shots'][event['shot']-1]['place'] and ob and
                    'centre' in ob and ob.get('owner') and ob['owner'][0]==event['actor']):
                history.append(Vector(ob['centre']))
            else:
                history.clear()
        for i in row['motion_fx']:
            event=self.events[i-1]
            if event['kind'] in CAMERA:continue
            if row['frame']!=event['f'] and event['kind'] not in ('trail','speed_lines'):continue
            actor=props.cast[event['actor']]
            self.paths[i].append(anchor(event,row,props,report,actor))

    def bake(self,scene,props,cameras,framing,dest):
        # Build after camera fitting: a streak must never zoom out the shot.
        from framing import rotation
        scene['ast_motion_mode']=self.plan.get('motion_mode','manual')
        scene['ast_motion_events']=len(self.events)
        log=[]
        for event in self.events:
            i=event['id'];kind=event['kind']
            shot=self.plan['shots'][event['shot']-1]
            title=f"FX {i:03} · {kind}"
            scene.timeline_markers.new(title,frame=event['f'])
            entry=dict(event,camera=cameras[event['shot']].name)
            if 'last_shot' in event:
                entry['cameras']=[cameras[j].name for j in range(event['shot'],event['last_shot']+1)]
            log.append(entry)
            if kind in CAMERA:continue
            size=self.story['cast'][event['actor']].get('size',1)
            path=self.paths[i]
            root=props[shot['place']].root
            group=obj(root,title)
            group['ast_motion_fx']=kind
            group['ast_event']=i
            group['ast_actor']=event['actor']
            rng=Random(f"{self.story.get('seed',24)}:{event['shot']}:{event['f']}:{kind}:{event['actor']}")
            if kind in ('trail','speed_lines'):
                require(len(path)==event['stop']-event['f'],title+': incomplete track')
                history=self.history.get(i,[])
                if history:entry['lead_in']=[list(v) for v in history]
                radius=0.
                if history and event['prop'] in props[shot['place']].balls.events:
                    from prop_detail import BALL_RADIUS
                    radius=BALL_RADIUS*self.plan['props'][shot['place']][event['prop']].get('scale',1)
                ribbons(group,event,path,size,shot['action']=='drive' and event['actor']==shot['who'],history,radius)
            else:
                group.location=path[0]
                if kind=='dust':dust(group,event,size,rng)
                elif kind=='splash':splash(group,event,size,rng)
                elif kind=='shockwave':wave(group,event,size)
                elif kind=='sparks':
                    pose=framing[event['shot']-1]['frames'][event['f']-shot['f']]
                    sparks(group,event,size,rng,rotation(pose))
                else:raise ValueError('Unknown motion effect: '+kind)
            entry.update(group=group.name,parts=len(group.children),samples=[list(v) for v in path])
        write(dest/'motion-bake.json',log)
