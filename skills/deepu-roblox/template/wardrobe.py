"""Printed cloth for articulated NPC meshes and their arm and leg solvers."""
import math
from functools import lru_cache
from pathlib import Path
import bpy
from mathutils import Vector, Euler
from stage import material, rgb
from appearance import garments
PANELS={
    # Front, back, -X, +X, top, bottom origins in the supplied atlas
    "chest":((231,74),(427,74),(165,74),(361,74),(231,8),(231,204)),
    "R":((217,355),(85,355),(19,355),(151,355),(217,289),(217,485)),
    "L":((308,355),(440,355),(374,355),(506,355),(308,289),(308,485))
}


def texture(tree,path):
    tex=tree.nodes.new("ShaderNodeTexImage")
    tex.image=bpy.data.images.load(str(Path(path).resolve(strict=True)),check_existing=True)
    tex.extension="CLIP"
    return tex


@lru_cache(None)
def printed(ref,part,base,skin,shirt_id=None,pants_id=None):
    files=garments(ref,shirt_id,pants_id)
    layers={"torso":["pants","shirt"],"arm":["shirt"],"leg":["pants"]}[part]
    mat=material(base,"cloth").copy()
    mat['ast_finish']='cloth'
    mat.name=f"{ref} · {part}"
    tree=mat.node_tree
    shader=tree.nodes.get("Principled BSDF")
    target=shader.inputs["Base Color"]
    valid=[files[v] for v in layers if v in files]
    if not valid:
        return mat
    source=None
    for f in valid:
        tex=texture(tree,f)
        mix=tree.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value=(*rgb(skin),1)
        if source is not None:
            tree.links.new(source,mix.inputs[1])
        tree.links.new(tex.outputs["Alpha"],mix.inputs[0])
        tree.links.new(tex.outputs["Color"],mix.inputs[2])
        source=mix.outputs[0]
    tree.links.new(source,target)
    return mat


def dress_npc(meshes,spec,colors):
    """Reuse a chosen outfit atlas on the rounded shirt and shorts surfaces."""
    for (part,bone),ob in meshes.items():
        if part=='Torso':
            layout,kind,lo,hi='chest','torso',0.,1.
        elif part.startswith('ShortLeg.'):
            layout,kind,lo,hi=part[-1],'leg',.045,.42
        elif part=='Shorts':
            layout,kind,lo,hi='chest','leg',.86,1.
        else:continue
        me=ob.data
        if not me.uv_layers:
            uv=me.uv_layers.new(name='NPC clothing')
            lo3=[min(v.co[i] for v in me.vertices) for i in range(3)]
            span=[max(v.co[i] for v in me.vertices)-lo3[i] for i in range(3)]
            for poly in me.polygons:
                x,y,z=poly.normal
                axis=max(range(3),key=lambda i:abs(poly.normal[i]))
                face=(2+(x>0),int(y>0),4+(z<0))[axis]
                px,py=PANELS[layout][face]
                w=128 if layout=='chest' and axis!=0 else 64
                h=64 if axis==2 else 128
                for j in poly.loop_indices:
                    co=me.vertices[me.loops[j].vertex_index].co
                    u,v,t=((co[i]-lo3[i])/span[i] for i in range(3))
                    u,v=((u,1-t),(1-u,1-t),(1-v,1-t),(v,1-t),(u,1-v),(u,v))[face]
                    if axis!=2:v=lo+(hi-lo)*v
                    uv.data[j].uv=((px+1+u*(w-2))/585,1-(py+1+v*(h-2))/559)
        for slot,base in zip(ob.material_slots,me.materials):
            if base['npc_channel'] not in ('Shirt','Shorts'):continue
            slot.material=printed(spec['wardrobe'],kind,colors[base['npc_channel']],colors['Skin'],
                                  spec.get('shirt_id'),spec.get('pants_id'))


def solve_arm(actor,i,q,f):
    arm=(actor.right,actor.left)[i]
    sign=2*i-1
    label=('right','left')[i]
    key=('R','L')[i]
    fore=actor.elbows[i]
    grip=actor.wrists[i]
    upper=Euler((math.radians(-q[label]),math.radians(-sign*(q["spread"]+q["spread"+key])),0),"YXZ").to_quaternion()
    lower=Euler((math.radians(-q["elbow"+key]),0,0)).to_quaternion()
    target=q.get('targets',{}).get(label)
    clap=q.get('clapping')
    if clap:
        # Meet just below the sternum, with a small upward rebound. With a
        # closed palm silhouette a higher target can hide the whole pendant.
        opening=clap['width']-.196
        local=Vector((sign*(opening+actor.palm_width),-.404,.398+.16*opening))
        target=dict(target=(actor.base.matrix_basis@actor.body.matrix_basis)@local,weight=clap['reach'])
    if target:
        body=actor.base.matrix_basis@actor.body.matrix_basis
        dst=body.inverted()@Vector(target['target'])-arm.location
        d=dst.length
        if d>=.647 and target['weight']<.999:
            dst*=.645/d;d=.645
        if not .025<d<.647:
            raise ValueError(f"{actor.base.name}, {label} F{f}: contact {d:.3f}m outside reach; move hand target or actor (max .646m)")
        axis=dst.normalized()
        pole=Vector((sign*.24,.22,-1))
        cross=(pole-axis*axis.dot(pole)).normalized()
        step=(.33**2-.316**2+d*d)/(2*d)
        joint=axis*step+cross*math.sqrt(max(0,.33**2-step**2))
        down=Vector((0,0,-1))
        goal=down.rotation_difference(joint.normalized())
        end=goal.inverted()@down.rotation_difference((dst-joint).normalized())
        upper=upper.slerp(goal,target['weight'])
        lower=lower.slerp(end,target['weight'])
    for item,angle in ((arm,upper),(fore,lower)):
        if item.rotation_quaternion.dot(angle)<0:angle.negate()
        item.rotation_quaternion=angle
        item.keyframe_insert("rotation_quaternion",frame=f)
    grip.rotation_mode='QUATERNION'
    hand=Euler((0,math.radians(q["wrist"+key]),0)).to_quaternion()
    if clap:hand=hand.slerp((upper@lower).inverted(),clap['reach'])
    if grip.rotation_quaternion.dot(hand)<0:hand.negate()
    grip.rotation_quaternion=hand
    grip.keyframe_insert("rotation_quaternion",frame=f)


def articulate(actor,q,f):
    """Solve both links to the ankle and counter-rotate the entire shoe."""
    actor.ink.key(q,f)
    if hasattr(actor,'hair'):
        actor.hair.rotation_euler.x=actor.hair_rest.x+math.radians(q["hair_swing"])
        actor.hair.keyframe_insert("rotation_euler",frame=f)
    actor.jacket.rotation_euler.y=math.radians(q["cloth_swing"])
    actor.jacket.keyframe_insert("rotation_euler",frame=f)
    for i,(leg,knee,ankle) in enumerate(zip((actor.legR,actor.legL),actor.knees,actor.ankles)):
        solve_arm(actor,i,q,f)
        y,rise=q["feet"][i]
        x,y,turn=q['shoes'][i] if 'shoes' in q else (0,y,0)
        seat=q["seated"]
        height=.61-q["bend"]-rise
        leg.rotation_euler.y=-math.atan2(x,height) if x else 0
        if x:height=math.hypot(x,height)
        y-=q["hips"]
        length=math.hypot(y,height)
        upper=.334+.026*seat
        lower=.276+(max(.20,height)-.276)*seat
        stretch=max(1,length/(upper+lower))
        upper*=stretch;lower*=stretch
        if length<abs(upper-lower)+.001:upper=lower=(upper+lower)/2
        clamp_acos=lambda x:math.acos(max(-1,min(1,x)))
        angle=clamp_acos((length**2+upper**2-lower**2)/(2*max(.00001,length)*upper))
        flex=clamp_acos((length**2-upper**2-lower**2)/(2*upper*lower))
        leg.rotation_euler.x=math.atan2(y,height)-angle
        leg.location.y=q['hips']
        leg.location.z=.81-q['bend']
        knee.location.z=-upper
        knee.rotation_euler.x=flex
        ankle.location.z=-lower
        ankle.rotation_quaternion=(leg.rotation_euler.to_quaternion()@knee.rotation_euler.to_quaternion()).inverted()@Euler((0,0,math.radians(turn))).to_quaternion()
        for segment,h,rest in zip(actor.pieces[i],(upper,lower),(.334,.276)):
            segment.scale.z=h/rest
            segment.location.z=-h/2
            segment.keyframe_insert("location",frame=f)
            segment.keyframe_insert("scale",frame=f)
        for part in (leg,knee,ankle):
            part.keyframe_insert('rotation_quaternion' if part==ankle else 'rotation_euler',frame=f)
            part.keyframe_insert("location",frame=f)
