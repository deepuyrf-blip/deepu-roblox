"""Optional named armature adapter. Local rest axes can be calibrated per bone."""
from math import radians,atan2,isfinite,sqrt
from mathutils import Euler,Vector,Matrix
import bpy
from direct import require
from stage import import_asset

REQUIRED=('body','head','left','right','legL','legR')
OPTIONAL=('kneeL','kneeR','ankleL','ankleR','elbowL','elbowR','wristL','wristR','jaw')

class Rig:
    def __init__(self,actor,spec):
        root,items=import_asset(actor.base,dict(file=spec['model'],scale=spec.get('model_scale',1),
                                               rot=spec.get('model_rot',[0,0,0]),at=spec.get('model_at',[0,0,0])))
        skeletons=[o for o in items if o.type=='ARMATURE' and (not spec.get('armature') or
                   o.name==spec['armature'] or o.name.rsplit('.',1)[0]==spec['armature'])]
        require(len(skeletons)==1,'Map exactly one armature with armature: <name>')
        self.armature=skeletons[0]
        self.armature.animation_data_clear()
        self.channels={}
        self.meshes=[]
        for role in REQUIRED:require(role in spec['bones'],f'{spec["model"]}: expected bone {role}')
        for role,info in spec['bones'].items():
            require(role in REQUIRED+OPTIONAL,'Unsupported bone channel '+role)
            if isinstance(info,str):info=dict(name=info)
            bone=self.armature.pose.bones.get(info['name'])
            require(bone is not None,f"No bone: {info['name']}")
            require(bone.name not in [b[0].name for b in self.channels.values()],'Duplicate bone target')
            orient=Euler(tuple(map(radians,info.get('axis',[0,0,0])))).to_quaternion()
            rest=bone.matrix_basis.to_quaternion()
            bone.rotation_mode='QUATERNION'
            self.channels[role]=(bone,rest,orient,info.get('weight',1))
        morphs=spec.get('morphs',{})
        for o in items:
            if o.type!='MESH':continue
            self.meshes.append(o)
        self.shapes={}
        for k,name in morphs.items():
            found=[o.data.shape_keys.key_blocks[name] for o in self.meshes if o.data.shape_keys and name in o.data.shape_keys.key_blocks]
            require(found,f'Missing facial shape {name}')
            self.shapes[k]=found
        require(not spec.get('speaking',True) or 'jaw' in self.channels or 'mouth' in self.shapes,
                'For speech map a jaw bone or mouth morph. Mark a silent actor speaking:false.')
        self.pelvis=self.channels['body'][0]
        self.pelvis_rest=self.pelvis.location.copy()
        self.pelvis_scale=spec.get('model_scale',1)
        require(self.pelvis_scale>0,'model_scale must be positive')
        self.actor=actor
        self.grips={}
        for hand,settings in spec.get('grips',{}).items():
            require(hand in ('right','left') and isinstance(settings,dict),'grips: map left or right')
            role='elbow'+('L' if hand=='left' else 'R')
            require(role in self.channels,hand+': map '+role+' before calibrating this grip')
            upper=self.channels[hand][0]
            fore=self.channels[role][0]
            require(fore.parent==upper and fore.bone.use_connect and not upper.constraints and not fore.constraints,
                    hand+': use two connected, unconstrained arm bones for calibrated reaches')
            tip=settings.get('at',[0,fore.bone.length,0])
            pole=settings.get('pole',[.24 if hand=='left' else -.24,.22,-1])
            for vec in (tip,pole):
                require(isinstance(vec,(list,tuple)) and len(vec)==3 and
                        all(type(x) in (float,int) and isfinite(x) for x in vec) and Vector(vec).length>.00001,
                        hand+': use a finite, nonzero grip point and pole vector')
            self.grips[hand]=(upper,fore,Vector(tip),Vector(pole))
        if self.grips:
            bpy.context.view_layer.update()
            for up,fore,_,_ in self.grips.values():
                for bone in (up,fore):
                    scale=bone.matrix.to_scale()
                    require(min(scale)>0 and max(scale)-min(scale)<1e-4 and bone.matrix.to_3x3().determinant()>0,
                            'Calibrated arms require a positive, uniform bone scale')

    def socket(self,hand,root):
        require(hand in self.grips,'Calibrate cast.grips.'+hand+' on this armature before handling props')
        _,fore,tip,_=self.grips[hand]
        return root.matrix_world.inverted()@self.armature.matrix_world@fore.matrix@Matrix.Translation(tip)

    @staticmethod
    def aim(bone,initial,goal):
        orientation=bone.matrix.to_quaternion()
        delta=initial.normalized().rotation_difference(goal.normalized())
        bone.rotation_quaternion=bone.rotation_quaternion@orientation.inverted()@delta@orientation
        bpy.context.view_layer.update()

    def solve(self,hand,spec,f,*,wrist=False):
        require(hand in self.grips,'Calibrate cast.grips.'+hand+' before using a contact target')
        up,fore,tip,pole=self.grips[hand]
        if wrist:tip=Vector((0,fore.bone.length,0))
        root=self.actor.base.parent
        inv=self.armature.matrix_world.inverted()
        goal=inv@root.matrix_world@Vector(spec['target'])
        shoulder=up.head.copy()
        upper=fore.head-shoulder
        lower=fore.matrix@tip-fore.head
        a,b=upper.length,lower.length
        direction=goal-shoulder
        length=direction.length
        weight=spec['weight']
        require(min(a,b,length)>1e-6,hand+': invalid arm length or zero reach')
        if weight>=.9999:
            require(abs(a-b)-1e-6<=length<=a+b+1e-6,f'{hand} F{f}: target outside calibrated reach')
        axis=direction.normalized()
        d=min(a+b,max(abs(a-b)+1e-6,length))
        goal=shoulder+axis*d
        pole=(inv@self.actor.base.matrix_world).to_3x3()@pole
        bend=pole-axis*pole.dot(axis)
        require(bend.length>1e-6,hand+': elbow pole parallel to reach')
        step=(a*a-b*b+d*d)/(2*d)
        elbow=axis*step+bend.normalized()*sqrt(max(0,a*a-step*step))
        initial=[bone.rotation_quaternion.copy() for bone in (up,fore)]
        self.aim(up,upper,elbow)
        self.aim(fore,fore.matrix@tip-fore.head,goal-fore.head)
        for bone,start in zip((up,fore),initial):
            bone.rotation_quaternion=start.slerp(bone.rotation_quaternion,weight)
        bpy.context.view_layer.update()
        if weight>=.9999:
            actual=(root.matrix_world.inverted()@self.armature.matrix_world@fore.tail
                    if wrist else self.socket(hand,root).translation)
            error=(actual-Vector(spec['target'])).length
            require(error<.002,f'{hand} F{f}: check rest axes and grip point ({error:.4f}m residual)')

    def key(self,q,f):
        previous={role:entry[0].rotation_quaternion.copy() for role,entry in self.channels.items()}
        ang={'body':(q['lean'],q['roll'],q['twist']),'head':(q['pitch'],q['tilt'],q['turn']),
             'jaw':(15*q['mouth'],0,0)}
        for i,(hand,key,sign) in enumerate((('right','R',-1),('left','L',1))):
            y,z=q['feet'][i]
            swing=atan2(y-q['hips'],.81-q['bend']-z)*57.29578
            knee=80*q['seated']+min(55,max(0,z*180))
            ang[hand]=(-q[hand],-sign*(q['spread']+q['spread'+key]),0)
            ang['elbow'+key]=(-q['elbow'+key],0,0)
            ang['wrist'+key]=(0,q['wrist'+key],0)
            ang['leg'+key]=(swing-knee*.5,0,0)
            ang['knee'+key]=(knee,0,0)
            ang['ankle'+key]=(-swing-knee*.5,0,0)
        for role,(bone,rest,axes,weight) in self.channels.items():
            local=Euler(tuple(radians(k*weight) for k in ang[role]),'YXZ').to_quaternion()
            dest=rest@axes@local@axes.inverted()
            bone.rotation_quaternion=dest
        self.pelvis.location=self.pelvis_rest+self.channels['body'][2]@Vector((q['sway'],q['hips'],-q['bend']))/self.pelvis_scale
        self.pelvis.keyframe_insert('location',frame=f)
        if self.grips or q['targets']:
            bpy.context.view_layer.update()
            for hand,target in q['targets'].items():self.solve(hand,target,f)
        for role,(bone,*_) in self.channels.items():
            if previous[role].dot(bone.rotation_quaternion)<0:bone.rotation_quaternion.negate()
            bone.keyframe_insert('rotation_quaternion',frame=f)
        weights={'mouth':q['mouth'],'blink':1-q['blink'],'brow':q.get('brow',0),
                 'viseme_'+q['viseme']:1,'face_'+q['face']:1}
        for role,shapes in self.shapes.items():
            for key in shapes:
                key.value=weights.get(role,0)
                key.keyframe_insert('value',frame=f)
