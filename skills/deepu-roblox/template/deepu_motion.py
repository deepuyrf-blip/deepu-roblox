"""Drive the Deepu D family from the Studio performance clock, including planted shoes."""
from math import radians, sqrt
import bpy
from mathutils import Euler, Matrix, Vector
from skeleton import Rig
from deepu import face_weights

def rot(x,y,z):
    return Euler(tuple(map(radians,(x,y,z))),'YXZ').to_quaternion()

def world_delta(bone,q):
    rest=bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion=rest.inverted()@q@rest

class DeepuRig(Rig):
    named_meshes=True

    def __init__(self,actor,spec):
        super().__init__(actor,spec)
        if self.armature.get('avatar')!=spec['avatar']:
            raise ValueError('Mismatched Deepu asset: '+spec['avatar'])
        self.b=self.armature.pose.bones
        self.shoe_rest=[self.b['ankle'+k].bone.head_local.copy() for k in ('R','L')]
        self.speaking=spec.get('speaking',True)
        self.palms=[next(ob for ob in self.meshes if ob.name.startswith('Hand | palm and digits.'+side))
                    for side in ('R','L')]
        self.clap_span=None

    def clap_fingers(self,amount):
        # Open the curled fingers and move each thumb away from the opposing hand.
        for k,s in (('R',-1),('L',1)):
            for i in range(4):
                for suffix,angle in (('',15),('.tip',43)):
                    bone=self.b[f'Digit{i}.{k}{suffix}']
                    delta=rot(angle*amount,0,0) if i else rot(0,0,s*22*amount)
                    world_delta(bone,delta)

    @staticmethod
    def clap_rotation(side):
        # Thumbs up, fingertips forward. Each palm normal faces the other hand.
        orientation=Matrix(((0,side,0),(0,0,1),(side,0,0))).to_quaternion()
        return rot(-21,0,0)@orientation@rot(0,0,side*18)

    def palm_edges(self,*,calibrate=False):
        """Measure the evaluated hand surfaces, independent of the prop grip sockets."""
        import numpy as np
        deps=bpy.context.evaluated_depsgraph_get()
        rig=self.armature.evaluated_get(deps)
        coords=[]
        for ob,k,s in zip(self.palms,('R','L'),(-1,1)):
            mesh=ob.evaluated_get(deps)
            verts=np.empty((len(mesh.data.vertices),3),dtype='float32')
            mesh.data.vertices.foreach_get('co',verts.ravel())
            if calibrate:
                wrist=rig.pose.bones['wrist'+k]
                mat=(self.clap_rotation(s)@wrist.bone.matrix_local.to_quaternion()).to_matrix().to_4x4()
                mat=mat@wrist.matrix.inverted()@rig.matrix_world.inverted()@mesh.matrix_world
            else:
                mat=self.actor.body.matrix_world.inverted()@mesh.matrix_world
            points=verts@np.asarray(mat)[:3,:3].T+np.asarray(mat)[:3,3]
            coords.append(Vector(points[(points[:,0]*s).argmin()]))
        return coords

    def clap_gap(self):
        a,b=self.palm_edges()
        return (self.actor.body.matrix_world.to_3x3()@(a-b)).length

    def legs(self,q,f,body,delta):
        # The ankle target is measured against this rig's rest lengths.
        pivot=self.pelvis.bone.head_local
        for i,k in enumerate(('R','L')):
            up,shin,foot=[self.b[key+k] for key in ('leg','knee','ankle')]
            lag,rise=q['feet'][i]
            x,y,turn=q['shoes'][i] if 'shoes' in q else (0,lag,0)
            hip=pivot+delta+body@(up.bone.head_local-pivot)
            goal=self.shoe_rest[i]+Vector((x,y,rise))
            axis=goal-hip
            d=max(.001,axis.length)
            axis.normalize()
            # The knee points along the foot's forward axis on a turn.
            pole=rot(0,0,turn)@Vector((0,-1,0))
            plane=pole-axis*pole.dot(axis)
            if plane.length<.001:plane=Vector((0,0,1))
            plane.normalize()
            a,b=up.bone.length,shin.bone.length
            extend=max(1,d/(a+b))
            a*=extend;b*=extend
            step=(d*d+a*a-b*b)/(2*d)
            knee=hip+axis*step+plane*sqrt(max(0,a*a-step*step))
            upper=(up.bone.tail_local-up.bone.head_local).rotation_difference(knee-hip)
            lower=(shin.bone.tail_local-shin.bone.head_local).rotation_difference(goal-knee)
            world_delta(up,body.inverted()@upper)
            world_delta(shin,upper.inverted()@lower)
            world_delta(foot,lower.inverted()@rot(0,0,turn))
            for bone in (up,shin):
                bone.scale=(1,extend,1)
                bone.keyframe_insert('scale',frame=f)

    def key(self,q,f):
        previous={b.name:b.rotation_quaternion.copy() for b in self.b}
        body=rot(q['lean'],q['roll'],q['twist'])
        shift=Vector((q['sway'],q['hips'],-q['bend']-.18*q.get('seated',0)))
        self.pelvis.location=self.pelvis_rest+self.channels['body'][2]@shift
        self.pelvis.keyframe_insert('location',frame=f)
        world_delta(self.pelvis,body)
        world_delta(self.b['head'],rot(q['pitch'],q['tilt'],q['turn']))
        self.legs(q,f,body,shift)
        swing=max(-5,min(5,q.get('cloth_swing',0)*1.35-q['roll']*.35))
        world_delta(self.b['Pendant'],rot(-max(0,min(9,q['lean']*.45)),swing,0))
        targets=dict(q['targets'])
        clap=q.get('clapping')
        if clap and self.clap_span is None:
            self.clap_fingers(1.)
            bpy.context.view_layer.update()
            self.clap_span={h:abs(v.x) for h,v in zip(('right','left'),self.palm_edges(calibrate=True))}
        if self.clap_span is not None:self.clap_fingers(clap['reach'] if clap else 0.)
        for hand,k,s in (('right','R',-1),('left','L',1)):
            # Shoulders already have a relaxed outward angle in the asset's rest pose.
            spread=q['spread']+q['spread'+k]-3
            world_delta(self.b[hand],rot(-q[hand],-s*spread,0))
            world_delta(self.b['elbow'+k],rot(-q['elbow'+k],0,0))
            world_delta(self.b['wrist'+k],rot(0,q['wrist'+k],0))
            if clap:
                tr=self.actor.base.matrix_basis@self.actor.body.matrix_basis
                targets[hand]={'target':tr@Vector((s*(self.clap_span[hand]+clap['width']-.196),-.333,.715)),
                               'weight':clap['reach']}
        bpy.context.view_layer.update()
        for hand,target in targets.items():self.solve(hand,target,f,wrist=bool(clap))
        if clap:
            for k,s in (('R',-1),('L',1)):
                wrist=self.b['wrist'+k]
                start=wrist.rotation_quaternion.copy()
                fore=self.b['elbow'+k]
                fore_rot=fore.matrix.to_quaternion()@fore.bone.matrix_local.to_quaternion().inverted()
                world_delta(wrist,fore_rot.inverted()@body@self.clap_rotation(s))
                wrist.rotation_quaternion=start.slerp(wrist.rotation_quaternion,clap['reach'])
            bpy.context.view_layer.update()
        for name,old in previous.items():
            if name=='Root':continue
            bone=self.b[name]
            if name.startswith('Digit'):
                if self.clap_span is None:continue
                if clap and f>1 and not getattr(self,'keyed_digits',False):
                    current=bone.rotation_quaternion.copy()
                    bone.rotation_quaternion.identity()
                    bone.keyframe_insert('rotation_quaternion',frame=f-1)
                    bone.rotation_quaternion=current
            if old.dot(bone.rotation_quaternion)<0:bone.rotation_quaternion.negate()
            bone.keyframe_insert('rotation_quaternion',frame=f)
        if clap:self.keyed_digits=True
        self.expression(q,f)

    def key_gaze(self,q,f):
        head=self.b['head']
        old=head.rotation_quaternion.copy()
        world_delta(head,rot(q['pitch'],q['tilt'],q['turn']))
        if old.dot(head.rotation_quaternion)<0:head.rotation_quaternion.negate()
        head.keyframe_insert('rotation_quaternion',frame=f)
        self.expression(q,f)

    def expression(self,q,f):
        weights=face_weights(q if self.speaking else dict(q,viseme='rest',voiced=False,phonetic=False,between_words=False))
        for role,shapes in self.shapes.items():
            for key in shapes:
                key.value=weights.get(role,0)
                key.keyframe_insert('value',frame=f)
        if q['face']=='wink':
            for ob in self.meshes:
                if ob.name.startswith('Face | eye.R'):
                    blink=ob.data.shape_keys.key_blocks['Blink']
                    blink.value=1
                    blink.keyframe_insert('value',frame=f)
