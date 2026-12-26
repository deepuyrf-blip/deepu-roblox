"""Blender assembly shared by the neutral character files, actors and crowds."""
from math import radians,pi
import bpy
from mathutils import Vector
import npc

HANDS=('Open','Fist','Point')
SIDES=((-1,'R','right'),(1,'L','left'))
SHOULDER=.499

def joints():
    """Name, parent, pivot in parent's coordinates, local bone tail."""
    yield 'body','Root',(0,0,.80),(0,0,.805)
    yield 'head','body',(0,0,1.103),(0,0,.29)
    for s,l,hand in SIDES:
        yield hand,'body',(s*SHOULDER,0,.666),(0,0,-.330)
        yield 'elbow'+l,hand,(0,0,-.33),(0,0,-.316)
        yield 'wrist'+l,'elbow'+l,(0,0,-.316),(0,0,-.15)
        yield 'leg'+l,'Root',(s*.205,0,.81),(0,0,-.334)
        yield 'knee'+l,'leg'+l,(0,0,-.334),(0,0,-.276)
        yield 'ankle'+l,'knee'+l,(0,0,-.276),(0,-.26,-.104)

def pieces(parts,variants=True):
    """Each part is in metres around a common local pivot, regardless of its display scale."""
    for key in ('Head','Ear.R','Ear.L'):
        yield key,'head',0
    for key in npc.FEATURES:
        if parts[key]:yield f'{key.title()}.{parts[key]:02d}','head',0
    yield 'Neck','body',.796
    yield 'Torso','body',.404
    yield 'Waist','body',.099
    yield 'Shorts','body',.012
    for s,l,hand in SIDES:
        yield 'Shoulder',hand,0
        yield 'UpperArm',hand,-.165
        yield 'Elbow','elbow'+l,0
        yield 'Forearm','elbow'+l,-.148
        yield 'Wrist','wrist'+l,.036
        for mode in HANDS if variants else HANDS[:1]:
            yield f'Hand.{mode}.{l}','wrist'+l,0
        yield 'Thigh','leg'+l,-.167
        yield 'ShortLeg.'+l,'leg'+l,-.092
        yield 'Knee','knee'+l,0
        yield 'Shin','knee'+l,-.138
        yield 'Foot.'+l,'ankle'+l,0

def library(keys=None):
    """Append mesh data only. A new file or factory reset invalidates the old RNA pointers."""
    npc.verify()
    keys=set(keys or npc.catalog())
    found={m['npc_id']:m for m in bpy.data.meshes if m.get('npc_stock') and m.get('npc_id') in keys}
    missing=keys-set(found)
    if missing:
        with bpy.data.libraries.load(str(npc.LIBRARY),link=False) as (src,out):
            if missing-set(src.meshes):raise ValueError('Missing NPC parts: '+str(missing-set(src.meshes)))
            out.meshes=sorted(missing)
        for me in out.meshes:
            me['npc_stock']=True
            found[me['npc_id']]=me
    return found

def finish(mat,channel):
    """Shade only the scene copy. A single material is shared by matching swatches."""
    tree=mat.node_tree
    inputs=tree.nodes.get('Principled BSDF').inputs
    inputs['Coat Weight'].default_value=0
    if channel=='Glint':
        inputs['Emission Color'].default_value=mat.diffuse_color
        inputs['Emission Strength'].default_value=.26
    if channel in ('Pupil','Iris','Sclera'):
        inputs['Roughness'].default_value=.30 if channel!='Sclera' else .46
        inputs['Specular IOR Level'].default_value=.36
    cloth=channel in ('Shirt','Shorts','Pocket','Tie','Seam','Thread')
    hair=channel in ('Hair','Locks','Streak','Brows')
    if not (hair or cloth or channel in ('Skin','Shoe','Sole')):return
    mat['ast_finish']='hair' if hair else 'cloth' if cloth else channel.lower()
    inputs['Specular IOR Level'].default_value=.26 if hair else .21
    mat.roughness=inputs['Roughness'].default_value=.79 if cloth else .54 if hair else .62 if channel=='Skin' else .72
    inputs['Sheen Weight'].default_value=.14 if cloth else .055 if hair else 0
    if channel=='Skin':
        inputs['Subsurface Weight'].default_value=.073
        inputs['Subsurface Scale'].default_value=.008
        inputs['Subsurface Radius'].default_value=(1,.46,.26)
    if channel not in ('Skin','Hair','Locks','Shirt','Shorts','Shoe'):return
    uv=tree.nodes.new('ShaderNodeTexCoord')
    uv.location=(-1030,-140)
    grain=tree.nodes.new('ShaderNodeVectorMath')
    grain.location=(-810,-140)
    grain.operation='MULTIPLY'
    grain.inputs[1].default_value=(2.5,2,.55) if hair else (1.15,1,.85) if cloth else (1,1,1)
    tree.links.new(uv.outputs['Generated'],grain.inputs[0])
    noise=tree.nodes.new('ShaderNodeTexNoise')
    noise.location=(-570,-140)
    noise.inputs['Scale'].default_value=130 if cloth else 78 if hair else 98
    noise.inputs['Detail'].default_value=2
    tree.links.new(grain.outputs[0],noise.inputs['Vector'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.location=(-310,-140)
    bump.inputs['Strength'].default_value=.15 if cloth else .07
    bump.inputs['Distance'].default_value=.00082 if cloth else .00022
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],inputs['Normal'])

def paint(ob,colors):
    """Object overrides keep shared clay meshes and all other characters untouched."""
    for slot,base in zip(ob.material_slots,ob.data.materials):
        channel=base['npc_channel']
        code=colors[channel]
        name=f'NPC / {channel} / {code}'
        mat=bpy.data.materials.get(name)
        if mat is None:
            mat=base.copy()
            mat.name=name
            mat.diffuse_color=npc.linear(code)
            inputs=mat.node_tree.nodes.get('Principled BSDF').inputs
            inputs['Base Color'].default_value=mat.diffuse_color
            finish(mat,channel)
        slot.link='OBJECT'
        slot.material=mat

def live(base,spec,parts,colors,controls=None,stock=None):
    """Portrait parts animate independently. Background people share even the facial meshes."""
    from stage import obj
    extra=controls is None
    nodes={'Root':base,**(controls or {})}
    for key,parent,at,_ in joints():
        if key not in nodes:nodes[key]=obj(nodes[parent],key+' · pivot',at)
        nodes[key].location=at
    meshes={}
    stock=stock or library()
    for key,bone,z in pieces(parts,not extra):
        data=stock[key]
        if not extra and data.shape_keys:
            data=data.copy()
            del data['npc_stock']
        ob=obj(nodes[bone],key,(0,0,z),data)
        paint(ob,colors)
        if key.startswith('Hand.'):
            ob.rotation_euler.z=pi*.5 if key.endswith('.R') else -pi*.5
            ob.hide_render=ob.hide_viewport=not key.startswith('Hand.Open')
        meshes[key,bone]=ob
    for k,v in parts.items():base['npc_'+k]=str(v) if k=='seed' else v
    for k in ('Hair','Iris','Shirt','Skin','Shorts','Shoe'):base['color_'+k]=colors[k]
    if spec.get('wardrobe'):
        from wardrobe import dress_npc
        dress_npc(meshes,spec,colors)
    return nodes,meshes

class Expression:
    def __init__(self,nodes,meshes,parts,speaking):
        self.nodes=nodes
        self.meshes=meshes
        self.speaking=speaking
        self.shapes={k:meshes[f'{k.title()}.{parts[k]:02d}','head'].data.shape_keys.key_blocks
                     for k in ('eyes','mouth')}
        self.hands=[None,None]

    def expression(self,q,f):
        for group,values in npc.weights(q,self.speaking).items():
            for shape in self.shapes[group][1:]:
                shape.value=values.get(shape.name,0)
                shape.keyframe_insert('value',frame=f)

    def key(self,q,f):
        self.expression(q,f)
        for i,(s,l,hand) in enumerate(SIDES):
            gesture=q.get('action')
            used=hand in q.get('npc_grips',())
            point=(gesture=='point' and hand=='right' and q[hand]>24)
            fist=used or gesture in ('punch','run','drive','fight','stomp')
            mode='Fist' if fist else 'Point' if point else 'Open'
            if q.get('clapping') or hand in q.get('open_palms',()):mode='Open'
            if mode!=self.hands[i]:
                for variant in HANDS:
                    ob=self.meshes[f'Hand.{variant}.{l}','wrist'+l]
                    ob.hide_render=ob.hide_viewport=mode!=variant
                    ob.keyframe_insert('hide_viewport',frame=f)
                    ob.keyframe_insert('hide_render',frame=f)
                self.hands[i]=mode
            # Rotate from a relaxed inward palm to a palm facing the viewer.
            palm=self.meshes['Hand.Open.'+l,'wrist'+l]
            openness=min(1,max(0,(q[hand]-45)/75)) if gesture in ('wave','stop','cheer') else 0
            palm.rotation_euler.z=-s*pi*.5*(1+openness)
            palm.keyframe_insert('rotation_euler',frame=f)

def attach(actor,name,spec):
    from roles import ROLES
    parts=npc.resolve(spec,name)
    detail=ROLES.get(spec.get('role'),(None,'',None))[1]
    colors=npc.palette(spec,parts,detail)
    nodes,me=live(actor.base,spec,parts,colors,{k:getattr(actor,k) for k in
                  ('body','head','right','left','legR','legL')})
    actor.npc=parts
    # The inside of both open hands is local -Y after the quarter turn.
    # Use the actual contact surface, including the rounded thumb.
    palm=me['Hand.Open.R','wristR'].data
    actor.palm_width=-min(v.co.y for v in palm.vertices)
    for side in ('R','L'):
        wrist=me['Wrist','wrist'+side]
        wrist.scale.x=min(1,actor.palm_width/max(abs(v.co.x) for v in wrist.data.vertices))
    actor.ink=Expression(nodes,me,parts,spec.get('speaking',True))
    actor.jacket=me['Torso','body']
    if parts['hair']:
        actor.hair=me['Hair.%02d'%parts['hair'],'head']
        actor.hair_rest=actor.hair.rotation_euler.copy()
    actor.elbows=[];actor.wrists=[];actor.knees=[];actor.ankles=[];actor.pieces=[]
    for s,l,hand in SIDES:
        nodes[hand].rotation_mode='QUATERNION'
        nodes['elbow'+l].rotation_mode='QUATERNION'
        nodes['leg'+l].rotation_mode='YXZ'
        nodes['ankle'+l].rotation_mode='QUATERNION'
        for key,items in [('elbow',actor.elbows),('wrist',actor.wrists),('knee',actor.knees),('ankle',actor.ankles)]:
            items.append(nodes[key+l])
        actor.pieces.append((me['Thigh','leg'+l],me['Shin','knee'+l]))
    accessories(nodes,detail,colors,parts)

def accessories(nodes,detail,colors,parts):
    """Small role details follow the kit's head or torso."""
    from stage import oval,box
    head,body=nodes['head'],nodes['body']
    if detail=='glasses':
        for side in (-1,1):
            for z in (-.053,.078):
                box(head,'Face · spectacles',(side*.111,-.301,z),(.202,.017,.013),'342b30',.006)
            for x in (.015,.209):
                box(head,'Face · spectacles',(side*x,-.299,.013),(.014,.015,.139),'342b30',.006)
        box(head,'Face · bridge',(0,-.303,.033),(.042,.012,.013),'342b30',.005)
    elif detail=='satchel':
        box(body,'Backpack',(0,.28,.392),(.574,.233,.558),colors['Seam'],.085,'cloth')
        for sign in (-1,1):
            box(body,'Bag strap',(sign*.227,-.193,.417),(.047,.051,.605),colors['Seam'],.019,'cloth')
    elif detail=='badge':
        oval(body,'Pin',(.184,-.216,.543),(.097,.034,.118),'ebba5d','metal')
    elif detail=='medical':
        for w,h in ((.114,.037),(.037,.114)):box(body,'First aid',(.165,-.218,.545),(w,.023,h),'c54441',.009)
    elif detail=='apron':
        box(body,'Apron',(0,-.22,.314),(.45,.032,.49),'f1e2c5',.016,'cloth')
    elif detail=='tie':
        box(body,'Tie',(0,-.222,.499),(.074,.028,.388),'9f3046',.013,'cloth')
        oval(body,'Tie knot',(0,-.224,.678),(.094,.053,.094),'84263a','cloth')
    elif detail in ('chef','helmet'):
        color='f0ead9' if detail=='chef' else 'efb440'
        oval(head,'Cap',(0,0,.32),(.823,.801,.468),color,'cloth')
        oval(head,'Brim',(0,-.13,.24),(.835,.862,.052),color,'cloth')
        if detail=='chef':
            for dx in (-.182,0,.182):oval(head,'Toque',(dx,0,.51),(.445,.576,.376),color,'cloth')
    elif detail in ('ears','antenna'):
        for s in (-1,1):
            oval(head,'Ear' if detail=='ears' else 'Antenna',(s*.171,0,.493),
                 (.149,.134,.57) if detail=='ears' else (.072,.074,.424),
                 colors['Shirt'] if detail=='ears' else '91bf78')
