"""Fit each editorial shot once and measure projected evidence on every frame."""
from math import radians
from mathutils import Vector, Quaternion
import bpy
import numpy as np
from direct import require,rack_progress
from objects import local
from business import support_centre
from space import bounds, terrain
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
        self.place=place
        self.spec=props.data
        self.cast=cast
        self.actors={k:meshes(a.base) for k,a in cast.items()}
        self.props={k:meshes(g) for k,g in props.props.items()}
        self.geom={}
        self.skinned={k for k,v in cast.items() if hasattr(v,'rig')}
        self.morphs={o for group in self.actors.values() for o in group if o.data.shape_keys}
        self.eye_side={o:np.array([v.co.x<0 for v in o.data.vertices])
                       for o in self.morphs if o.name.startswith('Eyes.')}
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
        main=s.get('subject',s['who'])
        other=s['listener'] if main!=s['listener'] else s['who']
        if s['camera']=='reverse-ots':main,other=other,main
        angle=s['camera']
        watch=list(self.cast) if angle in WIDE else [main,other] if angle=='two' else [main]
        if 'keep' in s:watch=s['keep']
        required=[]
        labels=[]
        marks={}
        if 'take' in s:obj_report['marks']=marks
        def mark(key,points):
            # Stable world-space samples separate movement of the subject from
            # parallax. A pupil, palm or shoe can move on a stationary root.
            centre=(points[:3].min(axis=1)+points[:3].max(axis=1))*.5
            marks[key]=[round(float(x),6) for x in centre]
        def include(points,label=None):
            required.append(points)
            labels.append(label)
        rays=[]
        target_mesh=[]
        eyes={}
        track=defocus(s) and ((angle in PORTRAITS and 'target' not in s) or s['move']=='rack')
        if self.skinned or self.morphs:bpy.context.view_layer.update()
        for name,items in self.actors.items():
            head=local(self.cast[name].head,self.root).translation
            if name in watch and angle not in DETAIL:rays.append(head)
            for o in items:
                if o.hide_render:continue
                face=o.name.startswith(HEAD)
                hand=o.name.startswith(('Hand','Palm'))
                side='right' if '.R' in o.name else 'left' if '.L' in o.name else None
                reach=hand and side and s.get('detail_hand')==[name,side]
                sole=o.name.startswith(('Foot','Sneaker','Rubber','Shin','Thigh','Trouser'))
                needed=name in watch and (angle in FULL or (face or name in self.unnamed) and angle not in DETAIL or
                        angle=='ground' and sole or hand and angle not in TIGHT|DETAIL or
                        hand and s.get('protect_hands') or o.name.startswith(('Balloon','Tail')))
                eye=track and name in (main,other) and o.name.startswith(('Face | eye.','Eyes.'))
                if not (needed or reach or self.solids or eye):continue
                pts=self.deformed(o) if name in self.skinned or o in self.morphs else self.xyz(o)
                if not pts.shape[1]:continue
                if needed or reach:
                    label='head:'+name if face else 'hands:'+name if hand else 'feet:'+name if sole else None
                    include(pts,label)
                    if 'take' in s and label:
                        if hand:mark('hand:'+name+':'+str(side),pts)
                        elif o.name.startswith(('Face | eye.','Eyes.','Head','Foot','Sneaker')):
                            mark(label+':'+o.name,pts)
                if eye:
                    # The two printed eyes share a surface; split at the face midline.
                    groups=[pts[:3]]
                    if o.name.startswith('Eyes.') and name not in self.skinned:
                        left=self.eye_side[o] if o in self.eye_side else self.geom[o.data.name][0]<0
                        groups=[pts[:3,left],pts[:3,~left]]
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
            protect=(key==hero or key in s.get('also_pickup',[]) or key in s.get('also_release',[]) or
                     key in s.get('show_props',[]) or report['owner'] and report['owner'][0] in watch and
                     (angle not in TIGHT|DETAIL or s.get('protect_hands')))
            spec=self.spec[key]
            check_floor='take' in s and spec['kind'] not in ('door','chair')
            if not protect and not check_floor:continue
            bottom=float('inf')
            sites=[support_centre(spec,site) for site in
                   ([spec['at']] if spec.get('support') and 'at' in spec else [])+spec.get('supports',[])]
            support_gap=float('inf')
            for o in self.props[key]:
                if o.name.startswith('Door leaf') and angle not in FULL:continue
                # Visibility of portable prop replicas follows the current word
                # via obj_report; hide_render may still contain a future set key.
                points=self.xyz(o)
                if not points.shape[1]:continue
                if protect:include(points,'prop:'+key)
                bottom=min(bottom,float(points[2].min()))
                if check_floor:
                    for x,y,z in sites:
                        # Test against the actual rim footprint. A corner over the
                        # edge must not sink into the plinth on a diagonal lift.
                        above=(np.abs(points[0]-x)<.352)&(np.abs(points[1]-y)<.322)
                        if above.any():
                            support_gap=min(support_gap,float(points[2,above].min())-z)
                if key==s.get('focus_prop') and not o.name.startswith(('Support','Pedestal')):
                    target_mesh.append(points)
            if check_floor:
                require(bottom!=float('inf'),f'F{f}: missing mesh for {key}')
                gap=bottom-terrain(self.place,report['at'])
                report['ground_mm']=round(gap*1000,3)
                require(gap>=-.005,f'F{f}: {key} extends {-1000*gap:.1f} mm below the floor; check grip or base_offset')
                if support_gap!=float('inf'):
                    report['support_mm']=round(support_gap*1000,3)
                    require(support_gap>=-.005,f'F{f}: {key} penetrates its support by {-1000*support_gap:.1f} mm')
        if s.get('focus_prop'):
            require(target_mesh,f"Frame {f}: {s['focus_prop']} has no visible focus geometry")
            # Follow the actual deformed hand/prop path, including a release in flight.
            mesh=np.concatenate(target_mesh,axis=1)[:3]
            centre=Vector((mesh.max(axis=1)+mesh.min(axis=1))*.5)
            delta=centre-Vector(pose['aim'])
            pose=dict(pose,aim=list(centre),at=list(Vector(pose['at'])+delta))
            rays.append(centre)
        if 'target' in s or not required:
            include(np.array([[*pose['aim'],1.]]).T)
        pts=np.concatenate(required,axis=1)[:3]
        pieces={}
        start=0
        for label,section in zip(labels,required):
            end=start+section.shape[1]
            if label and 'take' in s:pieces.setdefault(label,[]).append(slice(start,end))
            start=end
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
                    first=depth(main) if 'target' not in s else (aim-pos).length
                    actual['focus']=first+(depth(other)-first)*rack_progress(s,f)
                elif s['move']!='rack':
                    actual['focus']=max(.08,depth(main)+pose.get('focus_shift',0))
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
            # Save compact projections, not vertex arrays. Only the selected
            # axis survives, and a single lens adjustment applies to every frame.
            proof={}
            for label,slices in pieces.items():
                region=np.concatenate([uv[:,k] for k in slices],axis=1)
                proof[label]=[*region.min(axis=1),*region.max(axis=1)]
            c['views'].append((f,actual,[float(v) for v in (a,b,x,y)],proof))
            if not offset and not obstacles:break

    def select(self,s):
        candidates=self.candidates[s['id']]
        viable=[k for k,c in candidates.items() if c['obstruction'] is None and len(c['views'])==s['stop']-s['f']]
        require(viable,f"Shot {s['id']}: camera obstructed ({candidates[0]['obstruction']}); change staging")
        return viable[0],candidates[viable[0]]

    def match(self,shots):
        """Fit a linked series once so a rising palm cannot abruptly shrink a face."""
        if len(shots)<2:return
        if 'rail' in shots[0]:
            # A continuous path must not switch to an alternate axis midway through.
            for start in {s['rail_start'] for s in shots}:
                run=[s for s in shots if s['rail_start']==start]
                if len(run)<2:continue
                candidates=[self.candidates[s['id']] for s in run]
                common=[axis for axis in candidates[0] if all(axis in c and not c[axis]['obstruction']
                        and len(c[axis]['views'])==s['stop']-s['f'] for c,s in zip(candidates,run))]
                require(common,f'Path from word {start}: obstructed; reframe or add an insert')
                for c in candidates:
                    for axis in c:
                        if axis!=common[0] and not c[axis]['obstruction']:
                            c[axis]['obstruction']='blocked elsewhere on the same path'
        choices=[self.select(s)[1] for s in shots]
        factor=max(c['factor'] for c in choices)
        for s,c in zip(shots,choices):
            if s.get('auto_fit',True):
                c['matched_fit']=factor

    def apply(self,s,cam,offset,key_camera):
        candidates=self.candidates[s['id']]
        axis,choice=self.select(s)
        factor=choice.get('matched_fit',choice['factor'])
        require(s.get('auto_fit',True) or (factor<=1.0001 and not axis),f"Shot {s['id']}: custom framing fails margin; widen or enable auto_fit")
        result=dict(shot=s['id'],axis_adjust_deg=axis,original_blocker=candidates[0]['obstruction'],
                    lens_divisor=round(factor,6),frames=[])
        if 'matched_fit' in choice:result['individual_divisor']=round(choice['factor'],6)
        for f,actual,ext,proof in choice['views']:
            actual['lens']/=factor
            require(actual['lens']>=8,f"Shot {s['id']}: required lens below 8 mm; move back or split this shot")
            key_camera(cam,actual,offset,f)
            result['frames'].append(dict(frame=f,at=actual['at'],aim=actual['aim'],lens=actual['lens'],roll=actual['roll'],
                                          focus=actual['focus'],fstop=actual['fstop'],
                                          bounds_uv=[round(.5+.5*v/factor,6) for v in ext]))
            if 'take' in s:
                result['frames'][-1]['regions']={label:[round(.5+.5*float(v)/factor,6) for v in region]
                                                  for label,region in proof.items()}
        return result
