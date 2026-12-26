"""Articulated players and modular background performers."""
from math import radians, sin, cos, atan2, hypot
from random import Random
import re
from mathutils import Vector

from direct import ease
from stage import box, obj, import_asset
from wardrobe import articulate
import npc
import npc_blender
from space import lanes, terrain
from roles import ROLES,locals_for

def imported(actor, spec):
    """Map an artist's separate rigid meshes, keeping each supplied rest transform."""
    import bpy
    root, items = import_asset(actor.base, dict(file=spec["model"],scale=spec.get("model_scale",1)))
    bpy.context.view_layer.update()
    mapping = spec["parts"]
    for key in ("body","head","left","right","legL","legR"):
        if key not in mapping:
            raise ValueError(f"{spec['model']}: missing part {key}")
    for key, value in mapping.items():
        for name in value if isinstance(value,list) else [value]:
            matches = [o for o in items if re.sub(r"\.\d{3}$","",o.name)==name or o.name==name]
            if len(matches)!=1:
                raise ValueError(f"{spec['model']}: identify one {name}, found {len(matches)}")
            part = matches[0]
            matrix = part.matrix_world.copy()
            part.parent = getattr(actor,key)
            part.matrix_world = matrix
    if "mouth" not in mapping and spec.get("speaking",True):
        raise ValueError("Map a separate mouth mesh/pivot or set speaking:false for a silent character")
    return root


class Player:
    def __init__(self,root,name,spec):
        self.base = obj(root,"ACTOR · "+name)
        self.base.scale = (spec.get("size",1),)*3
        self.body = obj(self.base,name+" · pelvis",(0,0,.80))
        self.head = obj(self.body,name+" · head",(0,0,1.16))
        self.right = obj(self.body,name+" · R shoulder",(-.525,0,.66))
        self.left = obj(self.body,name+" · L shoulder",(.525,0,.66))
        self.legR = obj(self.base,name+" · R hip",(-.197,0,.81))
        self.legL = obj(self.base,name+" · L hip",(.197,0,.81))
        self.mouth = obj(self.head,name+" · mouth",(0,-.362,-.125))
        if 'avatar' in spec:
            from deepu import resolve
            from deepu_motion import DeepuRig
            self.rig=DeepuRig(self,resolve(spec))
        elif spec.get("model"):
            if spec.get('bones'):
                from skeleton import Rig
                self.rig=Rig(self,spec)
            else:imported(self,spec)
        else:
            npc_blender.attach(self,name,spec)
        for prop in spec.get("props",[]):
            hand = {"left":self.left,"right":self.right,"head":self.head,"body":self.body}[prop["parent"]]
            if hasattr(self,"elbows") and prop["parent"] in ("left","right"):
                hand=self.wrists[int(prop["parent"]=="left")]
                prop=dict(prop,at=prop.get("grip_at",tuple(Vector(prop.get("at",(0,0,-.59)))+Vector((0,0,.59)))))
            import_asset(hand,prop)

    def key_gaze(self,q,f):
        """Retarget the face after grip fitting, leaving solved arms and legs untouched."""
        self.head.rotation_euler=tuple(map(radians,(q['pitch'],q['tilt'],q['turn'])))
        self.head.keyframe_insert('rotation_euler',frame=f)
        if hasattr(self,'rig'):
            self.rig.key_gaze(q,f)
        else:
            self.ink.expression(q,f)

    def key(self,at,q,f,held=None):
        self.base.location = (*at[:2],at[2]+q["lift"])
        self.base.rotation_euler.z = radians(q["yaw"])
        self.body.location = (q["sway"],q["hips"],.8-q["bend"])
        self.body.rotation_euler.x = radians(q["lean"])
        self.body.rotation_euler.y = radians(q["roll"])
        self.body.rotation_euler.z = radians(q["twist"])
        self.head.rotation_euler = tuple(map(radians,(q["pitch"],q["tilt"],q["turn"])))
        for item in (self.base,self.body):
            item.keyframe_insert("location",frame=f)
            item.keyframe_insert("rotation_euler",frame=f)
        self.head.keyframe_insert("rotation_euler",frame=f)
        if hasattr(self,'rig'):
            if held:
                from objects import held_grip
                held_grip(self,q,held,f)
            self.rig.key(q,f)
            return
        if hasattr(self,"ink"):
            if held:
                from objects import held_grip
                held_grip(self,q,held,f)
            articulate(self,q,f)
            return
        for i,(name,leg) in enumerate((("right",self.legR),("left",self.legL))):
            s = 2*i-1
            arm = getattr(self,name)
            arm.rotation_euler = (radians(-q[name]),radians(-s*q["spread"]),0)
            arm.keyframe_insert("rotation_euler",frame=f)
            y,lift = q["feet"][i]
            h = .66-q["bend"]-lift
            leg.location.z = .81-q["bend"]
            leg.rotation_euler.x = atan2(y,h)
            leg.scale.z = hypot(y,h)/.66
            for field in ("location","rotation_euler","scale"):
                leg.keyframe_insert(field,frame=f)
        face=q['face']
        shock=face in ('surprise','shock','scared','fear')
        sad=face in ('worried','sad','fear')
        m = max(q["mouth"],.64 if shock or face=="laugh" else .19)
        self.mouth.scale = (q["width"]*(.62 if shock else 1.23 if face in ("happy","laugh") else .88),1,m*1.39)
        self.mouth.rotation_euler.y = radians(-9 if face=="proud" else 8 if sad else 0)
        self.mouth.keyframe_insert("scale",frame=f)
        self.mouth.keyframe_insert("rotation_euler",frame=f)


def crowd(root,p,plan,place,seed):
    """Independent motion on parallel lanes. No wrap teleport in the action zone."""
    rng = Random(seed)
    total = p.get("npcs",0)
    slots=lanes(p)
    rows=max(1,len({slot[2] for slot in slots}))
    from direct import takes
    triggers = [s["hit"] for s in takes(plan) if s["place"]==place and
                s.get("crowd",s["action"] in ("shock","cheer","jump","stomp"))]
    jumps = [s.get("apex",s["hit"]) for s in takes(plan) if s["place"]==place and s.get("crowd_jump")]
    if not total:return
    from design import PALETTES
    stock=npc_blender.library()
    used=[]
    for i in range(total):
        x,y,row,drift=slots[i]
        side = -1 if row%4==1 else 1
        walking=bool(drift)
        g = obj(root,f"EXTRA · {i+1:03}",(x,y,terrain(p,(x,y))))
        scale = rng.uniform(.65,.79)
        g.scale = (scale,)*3
        g.rotation_euler.z = radians(90*side if walking else -x*3+rng.uniform(-12,12))
        roles=p.get('roles') or locals_for(p['set'])
        role=roles[(i+row+seed)%len(roles)]
        outfits,detail,job=ROLES[role]
        g['role']=role;g['activity']=job
        options=p.get("extras",outfits if detail not in ('casual','cap','bun','glasses') else ())
        suit=options[(3*i+row+i//rows)%len(options)] if options else None
        spec={'role':role,'wardrobe':suit}
        token=npc.seed_for('background',p.get('set_seed',seed),i,role)
        parts=npc.choose(role,token,used=used[-5:])
        used.append(parts['hair'])
        colors=npc.palette(spec,parts,detail,PALETTES.get(p.get('palette')))
        nodes,meshes=npc_blender.live(g,spec,parts,colors,stock=stock)
        head=nodes['head']
        npc_blender.accessories(nodes,detail,colors,parts)
        if role.startswith('baby '):g.scale=(.49,)*3
        limbs=[]
        for sign,l,hand in npc_blender.SIDES:
            arm=nodes[hand]
            arm.rotation_euler.y=-sign*.095
            limbs.append((sign,arm,nodes['leg'+l],nodes['elbow'+l],nodes['knee'+l],nodes['ankle'+l]))
        if job in ('check','read','carry','serve') and not walking:
            size={'check':(.21,.06,.31),'read':(.44,.11,.34),'carry':(.34,.29,.26),'serve':(.39,.36,.04)}[job]
            box(nodes['wristL'],'Work · '+job,(-.085,-.068,-.044),size,'253650' if job=='check' else colors['Shirt'],.026)
        phase,delay = rng.random()*6.28,rng.randint(3,12)
        stagger=i%4
        duration = plan["frames"]
        # Everyone in a path shares the same displacement, so they cannot overtake.
        for f in sorted(set([1,duration]+list(range(1,duration+1,5 if walking else 10))+
                            [h+stagger+e for h in jumps for e in range(-9,10,3) if 1<=h+stagger+e<=duration]+
                            [h+delay+e for h in triggers for e in (0,6,15,24) if h+delay+e<=duration])):
            t = f/30
            beat=max([0.]+[ease((f-h-delay)/6)*(1-ease((f-h-delay-15)/9)) for h in triggers])
            lift=max([0.]+[max(0,1-((f-h-stagger)/9)**2) for h in jumps])
            beat=max(beat,lift)
            if walking:
                u=t*.83+row*.72
                g.location.x=x+drift*sin(u)
                g.rotation_euler.z=radians(88*max(-1,min(1,4*cos(u))))
                g.keyframe_insert("rotation_euler",frame=f)
            g.location.z=terrain(p,g.location)+.47*g.scale.x*lift
            if walking or jumps:
                g.keyframe_insert("location",frame=f)
            head.rotation_euler.z = .164*sin(t*1.93+phase)-beat*.23+(.17*sin(t*.83+phase) if job=='watch' else 0)
            head.rotation_euler.x = .055*sin(t*2.7+phase)-beat*.2
            head.keyframe_insert("rotation_euler",frame=f)
            for sign,arm,leg,elbow,knee,shoe in limbs:
                gait=sign*.27*sin(t*6.5+phase)*abs(cos(u)) if walking else 0
                idle=.78 if job in ('wave','cheer') and sign==1 else .09
                arm.rotation_euler.x = -gait-idle*(1.1+sin(t*2.38+phase))-beat*(1.65 if sign==1 else 2.32)
                if job in ('check','read','carry','serve') and sign==1 and not walking:
                    arm.rotation_euler.x=-.93-.18*sin(phase+t*1.65)-beat*.69
                arm.keyframe_insert("rotation_euler",frame=f)
                elbow.rotation_euler.x=-.12-.065*sin(phase+t*2.8)-.21*beat-(.36 if job in ('check','read','carry','serve') and sign==1 and not walking else 0)
                elbow.keyframe_insert("rotation_euler",frame=f)
                if walking:
                    bend=.36*max(0,sign*cos(t*6.5+phase))*abs(cos(u))
                    leg.rotation_euler.x = gait-.5*bend
                    leg.keyframe_insert("rotation_euler",frame=f)
                    knee.rotation_euler.x=bend
                    knee.keyframe_insert('rotation_euler',frame=f)
                    shoe.rotation_euler.x=-gait-.5*bend
                    shoe.location.z=-(.61-.334*cos(gait-.5*bend)-.09*bend)/cos(gait+.5*bend)
                    shoe.keyframe_insert("rotation_euler",frame=f)
                    shoe.keyframe_insert("location",frame=f)
