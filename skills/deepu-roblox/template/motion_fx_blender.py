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


def ribbons(group,event,track,size,vehicle):
    """Write the current and recent set-space samples, without crossing a cut."""
    speed=event['kind']=='speed_lines'
    # Height, lateral offset and trailing distance differ between the streaks.
    strands=[(.45,-.55,5),(.97,.65,8),(1.31,-.74,7),(.69,.45,6),(1.09,-.4,4)] if speed else [(0,0,8)]
    count=len(track)
    for n,(height,side,lag) in enumerate(strands):
        ob,points=stroke(group,'Air streak' if speed else 'Flight path',event['color'],lag+1,
                         (.013 if speed else .033)*size)
        visibility(ob,event)
        for i,now in enumerate(track):
            # Ease out as feet brake. Hold a hand still and its trail disappears.
            velocity=(now-track[max(0,i-1)]).length
            width=event['strength']*ease(min(i,count-i)/min(3,max(1,count//3)))
            width*=ease(velocity/((.076 if speed else .027)*size))
            if speed:width*=.84+.16*sin(.41*i+n*2.19)
            f=event['f']+i
            for j,pt in enumerate(points):
                idx=max(0,i-j)
                xyz=track[idx].copy()
                if speed:
                    delta=track[min(idx+1,count-1)]-track[max(idx-1,0)]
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
            return g.matrix_basis@Vector((0,-.118,.113))
        return g.matrix_basis.translation.copy()
    if event.get('palms'):
        if hasattr(getattr(actor,'rig',None),'palm_edges'):
            a,b=actor.rig.palm_edges()
            return local(actor.body,root)@a.lerp(b,.5)
        a,b=[grip(actor,key,root).translation for key in ('right','left')]
        return a.lerp(b,.5)
    if 'hand' in event:return grip(actor,event['hand'],root).translation.copy()
    return Vector(row['points'][event['actor']])


class MotionEffects:
    def __init__(self,story,plan):
        self.story=story
        self.plan=plan
        self.events=plan.get('motion_fx',[])
        self.paths={e['id']:[] for e in self.events if e['kind'] not in CAMERA}

    def sample(self,row,props,report):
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
                ribbons(group,event,path,size,shot['action']=='drive' and event['actor']==shot['who'])
            else:
                group.location=path[0]
                if kind=='dust':dust(group,event,size,rng)
                elif kind=='shockwave':wave(group,event,size)
                elif kind=='sparks':
                    pose=framing[event['shot']-1]['frames'][event['f']-shot['f']]
                    sparks(group,event,size,rng,rotation(pose))
                else:raise ValueError('Unknown motion effect: '+kind)
            entry.update(group=group.name,parts=len(group.children),samples=[list(v) for v in path])
        write(dest/'motion-bake.json',log)
