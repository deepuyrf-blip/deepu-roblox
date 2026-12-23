"""Blender-space framing: fit an entire take once, using the moving meshes."""
from math import radians
from mathutils import Vector, Quaternion
import bpy
import numpy as np
from direct import require
from objects import local
from space import bounds
from natural import PORTRAITS,defocus

WIDE={'wide','group','extreme-wide','top','bird','drone'}
FULL=WIDE | {'two','full','back','high'}
TIGHT={'eye','reaction','close','extreme-close','pov','ots','reverse-ots','medium-close'}
DETAIL={'macro','insert','ground'}
HEAD=('Head','Eyes.','Mouth.','Nose.','Face','hair','Hair','Brim','Fringe','Ear','Cap','Curl','Locks','Knot','Top knot','Visor')

def rotation(pose):
    direction=Vector(pose['aim'])-Vector(pose['at'])
    return direction.to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(pose['roll']))

def meshes(root):
    return [o for o in root.children_recursive if o.type=='MESH']

def slab(a,b,low,high):
    lo,hi=0.,1.
    for k,v in enumerate(b-a):
        if abs(v)<1e-8:
            if not low[k]<=a[k]<=high[k]:return False
        else:
            x,y=sorted(((low[k]-a[k])/v,(high[k]-a[k])/v))
            lo=max(x,lo);hi=min(y,hi)
            if lo>hi:return False
    return True

def trajectory(keys,f):
    if f<=keys[0][0]:return Vector(keys[0][1:])
    for a,b in zip(keys,keys[1:]):
        if f<=b[0]:return Vector(a[1:]).lerp(Vector(b[1:]),(f-a[0])/(b[0]-a[0]))
    return Vector(keys[-1][1:])

class Framing:
    def __init__(self,root,cast,props,place):
        self.root=root
        self.cast=cast
        self.actors={k:meshes(a.base) for k,a in cast.items()}
        self.props={k:meshes(g) for k,g in props.props.items()}
        self.geom={}
        self.skinned={k for k,v in cast.items() if hasattr(v,'rig')}
        self.unnamed={k for k in self.skinned if not getattr(cast[k].rig,'named_meshes',False)}
        self.blocks=[(Vector((x,y,0)),Vector((X,Y,z)),name,[]) for x,y,X,Y,z,name in bounds(place)]
        self.solids=[]
        # Include imported solids without authored route proxies. Reject collisions at
        # build time. With an explicit footprint the planner can also route around them.
        files=list(place.get('assets',[]))
        groups=[g for g in root.children if 'studio_asset' in g]
        require(len(groups)==len(files),'Set asset count changed')
        for spec,g in zip(files,groups):
            if not spec.get('solid',True):continue
            m=local(g,root)
            at=m.translation.copy()
            shift=spec.get('path',[])
            if shift:require(all(k[0]<v[0] for k,v in zip(shift,shift[1:])),g.name+': order asset path by frame')
            for o in meshes(g):
                pts=self.xyz(o)
                lo=Vector(pts[:3].min(axis=1));hi=Vector(pts[:3].max(axis=1))
                if shift:lo-=at;hi-=at
                obstacle=(lo,hi,g.name,shift)
                self.blocks.append(obstacle)
                self.solids.append(obstacle)
        self.candidates={}

    def xyz(self,o):
        key=o.data.name
        if key not in self.geom:
            vertices=np.empty((len(o.data.vertices),3),dtype=np.float32)
            o.data.vertices.foreach_get('co',vertices.ravel())
            self.geom[key]=np.vstack((vertices.T,np.ones((1,len(vertices)),dtype=np.float32)))
        return np.asarray(local(o,self.root),dtype=np.float32)@self.geom[key]

    def deformed(self,o):
        evaluated=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        vertices=np.empty((len(evaluated.data.vertices),3),dtype=np.float32)
        evaluated.data.vertices.foreach_get('co',vertices.ravel())
        matrix=self.root.matrix_world.inverted()@evaluated.matrix_world
        return np.asarray(matrix)@np.vstack((vertices.T,np.ones((1,len(vertices)),dtype=np.float32)))

    def take(self,s,row,obj_report):
        """Collect per-frame extents; a single lens factor and offset prevent pumping."""
        pose=row['camera']
        f=row['frame']
        main=s['listener'] if s['camera']=='reverse-ots' else s['who']
        other=s['who'] if s['camera']=='reverse-ots' else s['listener']
        angle=s['camera']
        watch=list(self.cast) if angle in WIDE else [main,other] if angle=='two' else [main]
        if 'keep' in s:watch=s['keep']
        required=[]
        rays=[]
        eyes={}
        track=defocus(s) and ((angle in PORTRAITS and 'target' not in s) or s['move']=='rack')
        if self.skinned:bpy.context.view_layer.update()
        for name,items in self.actors.items():
            head=local(self.cast[name].head,self.root).translation
            if name in watch and angle not in DETAIL:rays.append(head)
            for o in items:
                if o.hide_render:continue
                face=o.name.startswith(HEAD)
                hand=o.name.startswith(('Hand','Palm'))
                sole=o.name.startswith(('Foot','Sneaker','Rubber','Shin','Thigh','Trouser'))
                needed=name in watch and (angle in FULL or (face or name in self.unnamed) and angle not in DETAIL or
                        angle=='ground' and sole or hand and angle not in TIGHT|DETAIL or
                        hand and s.get('protect_hands') or o.name.startswith(('Balloon','Tail')))
                eye=track and name in (main,other) and o.name.startswith(('Face | eye.','Eyes.'))
                if not (needed or self.solids or eye):continue
                pts=self.deformed(o) if name in self.skinned else self.xyz(o)
                if not pts.shape[1]:continue
                if needed:required.append(pts)
                if eye:
                    # Each Deepu eye has a mesh; modular eye pairs share one.
                    groups=[pts[:3]]
                    if o.name.startswith('Eyes.') and name not in self.skinned:
                        midline=self.geom[o.data.name][0]
                        groups=[pts[:3,midline<0],pts[:3,midline>=0]]
                    for points in groups:
                        if points.shape[1]:
                            centre=(points.min(axis=1)+points.max(axis=1))*.5
                            eyes.setdefault(name,[]).append(Vector(centre))
                if self.solids:
                    low,high=pts[:3].min(axis=1),pts[:3].max(axis=1)
                    for a,b,tag,keys in self.solids:
                        delta=trajectory(keys,f) if keys else Vector()
                        if all(low[j]+.01<b[j]+delta[j] and high[j]-.01>a[j]+delta[j] for j in range(3)):
                            raise ValueError(f'Frame {f}: {name}/{o.name} overlaps bounds of {tag}. Check footprint, route or solid flag.')
        hero=s.get('prop') or s.get('held') or s.get('contact_event',{}).get('key')
        for key,report in obj_report['objects'].items():
            if key!=hero and key not in s.get('also_pickup',[]) and key not in s.get('also_release',[]) and key not in s.get('show_props',[]) and not (report['owner'] and report['owner'][0] in watch and angle not in TIGHT|DETAIL):continue
            for o in self.props[key]:
                if o.name.startswith('Door leaf') and angle not in FULL:continue
                required.append(self.xyz(o))
        if 'target' in s or not required:
            required.append(np.array([[*pose['aim'],1.]]).T)
        pts=np.concatenate(required,axis=1)[:3]
        eye=Vector(pose['at'])
        aim=Vector(pose['aim'])
        candidates=self.candidates.setdefault(s['id'],{})
        obstacles=[]
        for lo,hi,label,keys in self.blocks:
            shift=trajectory(keys,f) if keys else Vector()
            obstacles.append((lo+shift,hi+shift,label))
        # Only try a new axis if a foreground solid actually blocks the original one.
        # Keep the same axis across the cut; a locked camera stays locked.
        for offset in (0,-12,12,-24,24,-40,40):
            c=candidates.setdefault(offset,dict(factor=1.,obstruction=None,views=[]))
            if c['obstruction']:continue
            pos=aim+Quaternion((0,0,1),radians(offset))@(eye-aim) if offset else eye
            obstacle=next((name for lo,hi,name in obstacles if any(
                slab(pos,p,lo,hi) for p in rays or [aim])),None)
            if obstacle:
                c['obstruction']=f'{obstacle} at frame {f}'
                continue
            actual=dict(pose,at=list(pos))
            if track and main in eyes:
                # Focus along the optical axis of the fitted camera. Use the near
                # eye in profile, and preserve explicit insert/prop targets.
                forward=(aim-pos).normalized()
                def depth(name):
                    return max(.08,min((point-pos).dot(forward) for point in eyes[name]))
                if s['move']=='rack' and other in eyes:
                    from direct import ease
                    first=depth(main) if 'target' not in s else (aim-pos).length
                    actual['focus']=first+(depth(other)-first)*ease((f-s['hit']+5)/10)
                elif s['move']!='rack':
                    actual['focus']=depth(main)
            mat=np.asarray(rotation(actual).inverted().to_matrix())
            view=mat@(pts-np.asarray(pos).reshape(3,1))
            z=-view[2]
            if z.min()<=.04:
                c['obstruction']='required geometry behind camera at frame '+str(f)
                continue
            uv=view[:2]/z
            uv[0]*=16/9
            uv*=pose['lens']/18
            a,b=uv.min(axis=1);x,y=uv.max(axis=1)
            ratio=max(-a,-b,x,y)/(1-2*s.get('safe_margin',.035))
            c['factor']=max(c['factor'],float(ratio))
            c['views'].append((f,actual,[float(v) for v in (a,b,x,y)]))
            if not offset and not obstacles:break

    def apply(self,s,cam,offset,key_camera):
        candidates=self.candidates[s['id']]
        viable=[k for k,c in candidates.items() if c['obstruction'] is None and len(c['views'])==s['stop']-s['f']]
        require(viable,f"Shot {s['id']}: camera obstructed ({candidates[0]['obstruction']}); change staging")
        axis=viable[0]
        choice=candidates[axis]
        factor=choice['factor']
        require(s.get('auto_fit',True) or (factor<=1.0001 and not axis),f"Shot {s['id']}: custom framing fails margin; widen or enable auto_fit")
        result=dict(shot=s['id'],axis_adjust_deg=axis,original_blocker=candidates[0]['obstruction'],
                    lens_divisor=round(factor,6),frames=[])
        for f,actual,ext in choice['views']:
            actual['lens']/=factor
            require(actual['lens']>=8,f"Shot {s['id']}: required lens below 8 mm; move back or split this shot")
            key_camera(cam,actual,offset,f)
            result['frames'].append(dict(frame=f,at=actual['at'],aim=actual['aim'],lens=actual['lens'],roll=actual['roll'],
                                          focus=actual['focus'],fstop=actual['fstop'],
                                          bounds_uv=[round(.5+.5*v/factor,6) for v in ext]))
        return result
