"""Visible, persistent story objects and contact markers for Blender."""
import math
from mathutils import Matrix,Vector
from direct import ease,require
from business import relative,contact_events,support_centre
from continuity import state
from interaction import arc
from stage import obj,box,oval,import_asset
from worlds import text
from graphics import add as effect
import prop_detail

def local(item,root):
    """Read the just-authored transforms; no global dependency update per limb."""
    stack=[]
    while item is not None and item!=root:
        stack.append(item.matrix_basis.copy())
        item=item.parent
    result=Matrix.Identity(4)
    for m in reversed(stack):result=result@m
    return result

def grip(actor,which,root):
    if hasattr(actor,'rig'):return actor.rig.socket(which,root)
    if not hasattr(actor,'wrists'):
        raise ValueError('Grip events require a Deepu or NPC rig, or a calibrated wrist adapter')
    return local(actor.wrists[int(which=='left')],root)

def held_grip(actor,q,shot,f):
    """Put the wrist on the correct side of a book, cup, phone or bite."""
    if not (hasattr(actor,'wrists') or hasattr(actor,'rig')) or 'held' not in shot:return
    act=shot['action']
    hand=shot['hand']
    side=-1 if hand=='right' else 1
    if act not in ('read','phone','drink','eat','eat_at_face','selfie','snap_photo','tap_screen'):return
    reach={
        'read':(.267,-.324,.397),'phone':(.438,.033,.951),
        'drink':(.253,-.421,.809),'eat':(.251,-.397,.906),'eat_at_face':(.25,-.388,.928),
        'selfie':(.421,-.55,.903),'snap_photo':(.29,-.403,.873),'tap_screen':(.284,-.395,.591),
    }
    x,y,z=reach[act]
    trigger=ease(1-abs(f-shot['hit'])/13)
    if act in ('read','phone','tap_screen'):trigger=ease(min(f-shot['f']+1,shot['stop']-f)/8)
    if not trigger:return
    body=actor.base.matrix_basis@actor.body.matrix_basis
    for h,sgn in [(hand,side)]+([('right' if hand=='left' else 'left',-side)] if act in ('read','snap_photo','tap_screen') else []):
        pos=body@Vector((x*sgn,y,z))
        previous=q['targets'].get(h,{})
        remaining=previous.get('weight',0)*(1-trigger) if previous.get('clearance') else 0
        if remaining:pos=pos.lerp(Vector(previous['target']),remaining/(trigger+remaining))
        q['targets'][h]={'target':list(pos),'weight':trigger+remaining}
    q['grip_focus']=trigger

def shape(root,key,ob):
    kind=ob['kind']
    g=obj(root,'PROP · '+key,ob.get('at',(0,0,0)),rot=ob.get('rot',(0,0,0)))
    g.scale=(ob.get('scale',1),)*3
    g['kind']=kind
    red,blue,ink='e13a36','226093','19293e'
    color=ob.get('color','ffba3c')
    def part(name,at,dims,c,r=.015,finish='matte',form='box'):
        return box(g,name,at,dims,c,r,finish,shape=form)
    if ob.get('file'):
        import_asset(g,dict(file=ob['file'],at=ob.get('grip_offset',[0,0,0]),rot=ob.get('model_rot',[0,0,0])))
    elif kind=='phone':
        part('Phone shell',(0,-.135,.19),(.294,.07,.497),ink,.033)
        part('Screen',(0,-.174,.20),(.255,.012,.413),'249ede',.005,'light')
        for i in range(3):part('Message',(0,-.184,.13+i*.072),(.19,.008,.024),'f8f3da',.003)
        part('Camera',(0,-.179,.416),(.06,.01,.015),'8095a7',.005)
    elif kind=='key':
        part('Key stem',(0,-.17,.17),(.061,.074,.42),color,.013,'metal')
        for x,z in ((.036,.307),(.05,.379)):part('Tooth',(x,-.17,z),(.115,.064,.043),color,.009,'metal')
        for x in (-.086,.086):part('Loop',(x,-.17,-.068),(.03,.063,.192),color,.01,'metal')
        for z in (-.154,.012):part('Loop',(0,-.17,z),(.2,.063,.034),color,.01,'metal')
    elif kind=='ball':prop_detail.ball(g,color)
    elif kind in ('apple','cup'):
        mount=obj(g,'Grip offset',ob['mount']) if 'mount' in ob else g
        if kind=='apple':prop_detail.apple(mount,ob.get('color','cb3830'))
        else:prop_detail.cup(mount,color,ob.get('handle_side'),ob.get('handle_yaw',0))
    elif kind=='book':prop_detail.book(g,ob.get('color','963b36'))
    elif kind=='bag':
        part('Rucksack',(0,-.07,-.239),(.52,.32,.589),color,.081,'cloth')
        part('Pocket',(0,-.252,-.32),(.405,.119,.27),blue,.044,'cloth')
        for x in (-.126,.126):part('Handle',(x,-.054,.092),(.057,.058,.205),ink,.02,'cloth')
        part('Handle',(0,-.054,.17),(.3,.061,.061),ink,.02,'cloth')
    elif kind=='door':
        # The prop origin is the contact point. Rotate around a separate hinge.
        side=ob.get('hinge_side',-1)
        part('Door leaf',(side*.566,.12,0),(1.5,.155,2.44),ob.get('color','aa6236'),.021,'wood')
        part('Door window',(side*.57,.032,.52),(.98,.043,.76),blue,.02,'glass')
        oval(g,'Doorknob',(0,0,0),(.15,.16,.15),'ecc14c','metal')
        frame=obj(root,'Door jamb · '+key,ob['at'],rot=ob.get('rot',(0,0,0)))
        frame.scale=g.scale
        for x in (-.252,1.384):
            box(frame,'Door frame',(x*side,.12,.05),(.119,.246,2.54),'72412e',.013,'wood')
        box(frame,'Lintel',(.566*side,.12,1.294),(1.76,.246,.128),'72412e',.013,'wood')
        for z in (-.83,.83):box(frame,'Hinge',(1.30*side,.057,z),(.092,.082,.24),'e8ac43',.014,'metal')
        if ob.get('closer'):
            switch=obj(root,'Door release',ob['closer'],rot=ob.get('rot',(0,0,0)))
            box(switch,'Button plate',(0,.053,0),(.195,.086,.251),'374d63',.012)
            box(switch,'Button',(0,0,0),(.118,.04,.11),'61fc74',.014,'light')
    elif kind=='chair':
        depth=ob.get('depth',.8)
        part('Seat',(0,0,0),(.95,depth,.12),color,.032,'wood')
        part('Seat back',(0,depth/2-.06,.43),(.95,.12,.92),color,.04,'wood')
        for side in (-.38,.38):
            for y in (-depth/2+.09,depth/2-.09):part('Chair leg',(side,y,-.21),(.10,.10,.42),ink)
    elif kind in ('baton','pencil'):
        part('Shaft',(0,-.12,.165),(.065,.065,.51),color,.012,'wood',form='cyl')
        part('End',(0,-.12,.439),(.068,.068,.046),red,.015)
    elif kind in ('camera','controller'):
        part('Housing',(0,-.119,.099),(.49,.205,.27),ink,.041)
        if kind=='camera':
            box(g,'Lens',(0,-.234,.102),(.206,.206,.119),'5090ad',.014,'glass',(90,0,0),shape='cyl')
        else:
            for x in (-.142,.142):oval(g,'Stick',(x,-.246,.10),(.105,.093,.105),red)
    elif ob.get('lid'):
        part('Box floor',(0,-.105,-.13125),(.404,.39,.0505),color,.008,'paper')
        for side in (-1,1):
            part('Box side',(side*.184,-.105,.017),(.036,.39,.31),color,.006,'paper')
            part('Box side',(0,-.105+side*.178,.017),(.33,.034,.31),color,.006,'paper')
        lid=obj(g,'Lid joint',(0,.08,.194))
        box(lid,'Lid',(0,-.183,0),(.421,.402,.047),color,.01,'paper')
        box(lid,'Wrapping',(0,-.183,.024),(.078,.4,.012),red,.004,'linen')
    else:
        if ob.get('sling'):
            prop_detail.sling(g,red)
            g=obj(g,'Wrapped package',(0,.08,-.468))
        part('Parcel',(0,-.105,.034),(.404,.39,.376),color,.02,'paper')
        part('Wrapping',(0,-.105,.034),(.081,.396,.381),red,.01,'linen')
        part('Cross ribbon',(0,-.105,.034),(.408,.063,.379),red,.009,'linen')
        part('Knot',(0,-.105,.23),(.072,.061,.027),'b83130',.012,'linen')
        for side in (-1,1):
            oval(g,'Fold',(side*.057,-.105,.245),(.112,.05,.039),red,'linen',(0,-side*17,0))
        if ob.get('sling'):g=g.parent
    for site in ([ob['at']] if ob.get('support') and 'at' in ob else [])+ob.get('supports',[]):
        x,y,z=support_centre(ob,site)
        require(z>0,'Raise the grip, or remove support for a ground prop')
        box(root,'Display plinth',(x,y,z/2),(.62,.57,z),'397381',.036,'wood')
        box(root,'Display rim',(x,y,z-.045),(.71,.65,.09),'f9cd68',.026,'wood')
    return g

def driver(actor):
    # Open buggy: the seat and wheel remain in view from overhead or either side.
    root=actor.base
    g=obj(root,'Drive · buggy',(0,0,-.47))
    box(g,'Chassis',(0,0,.54),(1.94,2.84,.44),'e94738',.106)
    box(g,'Bonnet',(0,-.98,.98),(1.93,.86,.55),'e94738',.084)
    box(g,'Bumper',(0,-1.475,.54),(2,.11,.17),'34495c',.034,'metal')
    box(g,'Seat',(0,.36,.813),(1.24,.72,.074),'172539',.026,'cloth')
    box(g,'Seat back',(0,.78,1.29),(1.24,.20,1.02),'172539',.059,'cloth')
    box(g,'Steering bar',(0,-.215,1.69),(1.39,.109,.12),'282838',.04)
    box(g,'Steering column',(0,-.295,1.23),(.095,.11,.92),'43576b',.032,'metal',rot=(-10,0,0))
    wheels=[]
    for x in (-.94,.94):
        for y in (-.95,.95):
            pivot=obj(g,'Axle',(x,y,.382))
            wheels.append(pivot)
            box(pivot,'Tyre',(0,0,0),(.76,.76,.239),'1a2537',.055,rot=(0,90,0),shape='cyl')
            box(pivot,'Hub',(0,0,0),(.41,.41,.274),'9da7b8',.027,'metal',(0,90,0),shape='cyl')
        box(g,'Headlight',(x*.65,-1.43,.99),(.44,.08,.203),'ffe8a8',.03,'light')
    return g,wheels

class Objects:
    def __init__(self,root,cast,story,plan,place):
        self.root=root;self.cast=cast
        self.plan=plan;self.place=place
        self.data=plan['props'][place]
        self.props={k:shape(root,k,p) for k,p in self.data.items()}
        from ball_contact import BallContact
        self.balls=BallContact(plan,place,cast)
        # Key both the departing and arriving replicas at the cut. The frame
        # builder visits only the active set, including on an A → B → A return.
        for key,g in self.props.items():
            cuts=[r['frame'] for r in plan.get('transitions',())
                  if r['key']==key and place in (r['place'],r['previous'])]
            if not cuts:continue
            for f in [1,*cuts]:
                visible=state(plan,place,key,f)[0]
                for part in g.children_recursive:
                    if part.type not in ('MESH','CURVE','FONT','SURFACE'):continue
                    for prop in ('hide_render','hide_viewport'):
                        setattr(part,prop,not visible)
                        part.keyframe_insert(prop,frame=f)
        self.events=[e for e in plan['events'] if e['place']==place]
        self.lids={k:next(v for v in g.children if v.name.startswith('Lid joint')) for k,g in self.props.items() if self.data[k].get('lid')}
        self.spin={k:v for k,g in self.props.items() for v in g.children if v.name.startswith('Ball spin')}
        self.cars={}
        self.text=[]
        from worlds import text
        for name,seating in plan['seats'][place].items():
            if not seating['builtin']:continue
            size=story['cast'][name].get('size',1)
            from space import terrain
            surface=terrain(story['places'][place],seating['at'])
            # Put the seat's front edge behind the planted shins, keeping the backrest clear.
            where=relative(seating['at'],seating['yaw'],0,-.515*size,surface+seating['height']-.06*size)
            chair=shape(root,'Seat · '+name,{'kind':'chair','at':where,'depth':.58,'rot':(0,0,seating['yaw']),'scale':size,'color':'a66137'})
            for leg in chair.children:
                if leg.name.startswith('Chair leg'):
                    h=(where[2]-surface)/size;leg.location.z=-h/2;leg.scale.z=h/.42
        from direct import takes
        for shot in takes(plan):
            if shot['place']!=place:continue
            name=shot['who']
            if shot['action']=='drive' and name not in self.cars:self.cars[name]=driver(cast[name])
            if shot['action']=='climb':
                xy=shot['positions'][name];yaw=shot['headings'][name]
                pivot=obj(root,'Ladder',relative(xy,yaw,0,.56,0),rot=(0,0,yaw))
                h=shot.get('rise',1.4)+2.45
                for x in (-.67,.67):box(pivot,'Rail',(x,0,h/2),(.115,.13,h),'425d71',.022,'metal')
                for i in range(1,int(h/.33)):box(pivot,'Rung',(0,0,i*.33),(1.34,.12,.099),'f3b739',.02)
            for w in plan['words'][shot['first']-1:shot['last']]:
                cue=w['cue']
                beneficiary=cast[cue.get('actor',name)]
                if cue.get('effect'):effect(beneficiary.base,root,cue['effect'],w['f'])
                if 'bubble' not in cue:continue
                msg=cue['bubble'];msg={'text':msg} if isinstance(msg,str) else msg
                label=msg['text']
                require(0<len(label)<=42,'Supply a short bubble label')
                g=obj(beneficiary.base,'Bubble · '+label[:18],(0,-.08,2.86))
                width=max(.8,.119*len(label)+.35)
                box(g,'Balloon',(0,0,0),(width,.081,.456),'fff6db',.04)
                text(g,label,(0,-.047,0),.175,'1b2f44')
                for j in range(2 if msg.get('kind')=='thought' else 1):
                    oval(g,'Tail',(-.15+j*.07,0,-.25-j*.108),(.129,.09,.132),'fff6db')
                duration=max(5,msg.get('frames',w['stop']-w['f']+6))
                for f,k in ((w['f']-1,.0001),(w['f']+2,1.04),(w['f']+4,1.),(w['f']+duration,1.),(w['f']+duration+2,.0001)):
                    g.scale=(k,)*3;g.keyframe_insert('scale',frame=f)
                self.text.append(g)

    def key(self,row,s,poses=None):
        f=row['frame'];report={};targets=[]
        for name,(g,wheels) in self.cars.items():
            active=(s['action']=='drive' and s['who']==name) or s['stance'][name]=='drive'
            g.scale=((1 if active and not (s['who']==name and s['action'] in ('stand','get_up')) else .0001),)*3
            g.keyframe_insert('scale',frame=f)
            for w in wheels:
                if active and s['action']=='drive' and s['who']==name:
                    w.rotation_euler.x=-(s.get('odometer',0)+row['distance'])/.38
                w.keyframe_insert('rotation_euler',frame=f)
        for key,g in self.props.items():
            spec=self.data[key]
            visible,owner,arrival=state(self.plan,self.place,key,f)
            if not visible:continue
            pos=Vector(spec.get('at',(0,0,0)))
            opened=float(spec.get('initial_open',False))
            spin=0.
            g.rotation_euler=tuple(map(math.radians,spec.get('rot',(0,0,0))))
            for event in self.events:
                if event['key']!=key or event['frame']<arrival:continue
                age=f-event['frame']
                if age<0:continue
                action=event['action']
                if action in ('open','close'):
                    step=ease(age/13)
                    opened=step if action=='open' else 1-step
                elif action in ('drop','throw','place'):
                    u=min(1,age/event.get('flight',14 if action=='throw' else 8))
                    if action=='throw' and key in self.spin:
                        spin+=min(age,event.get('flight',14))*.273
                    pos=(Vector(arc(event['target'],event['end'],u)) if action=='throw' else
                         Vector(event['target']).lerp(Vector(event['end']),u*u))
                owner=event['owner']
            if spec['kind']=='door':
                side=spec.get('hinge_side',-1)
                swing=math.radians(79*side*opened)
                hinge=Vector((side*1.30*spec.get('scale',1),0,0))
                pos+=g.rotation_euler.to_matrix()@(hinge-Matrix.Rotation(swing,3,'Z')@hinge)
                g.rotation_euler.z+=swing
            elif key in self.lids:
                joint=self.lids[key]
                joint.rotation_euler.x=math.radians(-107*opened)
                joint.keyframe_insert('rotation_euler',frame=f)
            if owner:
                name,hand=owner
                pos=grip(self.cast[name],hand,self.root).translation
                q=(poses or {}).get(name,{})
                k=q.get('grip_focus',0) if key==s.get('held') and s['who']==name else 0
                if k:
                    body=local(self.cast[name].body,self.root)
                    side=1 if hand=='left' else -1
                    delta={'read':(-.267*side,0,.032),'phone':(-.026*side,.12,-.041),
                           'drink':(-.172*side,-.032,-.024),'eat':(-.213*side,.053,-.02),
                           'eat_at_face':(-.236*side,.054,-.02),'tap_screen':(-.234*side,.04,0),
                           'selfie':(0,.05,.0),'snap_photo':(-.29*side,.01,.03)}
                    pos+=body.to_3x3()@Vector(delta[s['action']])*k
                    angle=math.radians(q.get('yaw',0)+q.get('twist',0))
                    if s['action']=='phone':angle+=math.radians(-90*side)
                    elif s['action'] in ('selfie','tap_screen'):angle+=math.pi
                    g.rotation_euler.z+=k*((angle-g.rotation_euler.z+math.pi)%(2*math.pi)-math.pi)
                    if s['action']=='drink':g.rotation_euler.x=math.radians(-34*k)
                    if s['action']=='read':g.rotation_euler.x=math.radians(-12*k)
                    if 'mount' in spec:
                        # Preserve the calibrated lip contact at full reach.
                        pos-=(g.rotation_euler.to_matrix()@Vector(spec['mount']))*k
                # Interpolate the small contact offsets during the change of hands.
                for ev in self.events:
                    if ev['key']==key and ev['action']=='give' and ev['frame']>=arrival and abs(f-ev['frame'])<ev['grip_ramp']:
                        side=1 if f<ev['frame'] else -1
                        pos-=Vector(ev['offset'])*side*ease(1-abs(f-ev['frame'])/ev['grip_ramp'])
                if s.get('held')==key and s['action']=='dribble':
                    pos.z=.2+abs(math.cos((f-s['hit'])*math.pi/15))*(pos.z-.2)
            if key in self.spin:
                pivot=self.spin[key]
                pivot.rotation_euler=(.21*spin,spin,.139*spin)
                pivot.keyframe_insert('rotation_euler',frame=f)
            g.location=pos
            g.keyframe_insert('location',frame=f);g.keyframe_insert('rotation_euler',frame=f)
            report[key]=dict(owner=owner,at=list(pos),rotation=list(g.rotation_euler))
            if key in self.spin:
                report[key]['spin']=round(spin,6)
                self.balls.apply(g,self.spin[key],key,f,report[key])
            if key in self.lids:report[key]['open']=opened
        for ev in contact_events(s):
            if ev['frame']!=f:continue
            for person,hand,side in ((ev['who'],ev['hand'],1),(ev['other'],ev['receive'],-1)):
                if side<0 and 'offset' not in ev:continue
                dst=Vector(ev['target'])+Vector(ev.get('offset',(0,0,0)))*side
                pos=grip(self.cast[person],hand,self.root).translation
                error=(pos-dst).length
                require(error<.002,f'F{f}: {person} misses {ev["action"]} target by {error:.3f}m')
                targets.append(dict(actor=person,hand=hand,error_m=error))
        for person,times in s.get('clap_frames',{}).items():
            if f not in times:continue
            actor=self.cast[person]
            if hasattr(getattr(actor,'rig',None),'clap_gap'):
                gap=actor.rig.clap_gap()
            else:
                require(hasattr(actor,'wrists'),f'{person}: clap contact needs a mapped palm surface')
                a,b=[grip(actor,h,self.root) for h in ('right','left')]
                width=actor.palm_width
                gap=((a@Vector((width,0,0)))-(b@Vector((-width,0,0)))).length
            require(gap<.002,f'F{f}: {person} clap misses by {gap:.4f}m')
            targets.append(dict(actor=person,hand='both',action='clap',error_m=gap))
        return dict(objects=report,contacts=targets)
