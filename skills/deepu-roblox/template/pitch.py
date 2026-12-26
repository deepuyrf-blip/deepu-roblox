"""Field markings, goal and sidelines for moving ground and aerial cameras."""
from math import cos, sin, tau, sqrt
from random import Random

import bpy

from stage import obj, box, material, tree


def pitch_paint(floor):
    """Paint the grass itself. No raised white slabs crossing the players' shoes."""
    slot=floor.material_slots[0]
    mat=slot.material.copy()
    slot.link='OBJECT'
    slot.material=mat
    mat.name='Grass · pitch with worn chalk'
    mat['ast_pitch']=True
    graph=mat.node_tree
    surface=graph.nodes.get('Principled BSDF').inputs['Base Color']
    turf=surface.links[0].from_socket
    def connect(value,socket):
        if isinstance(value,(float,int)):socket.default_value=value
        else:graph.links.new(value,socket)
    def op(kind,x,y=0):
        node=graph.nodes.new('ShaderNodeMath')
        node.operation=kind
        connect(x,node.inputs[0])
        connect(y,node.inputs[1])
        return node.outputs[0]
    coords=graph.nodes.new('ShaderNodeTexCoord')
    axes=graph.nodes.new('ShaderNodeSeparateXYZ')
    graph.links.new(coords.outputs['Object'],axes.inputs[0])
    # The ground mesh is centred on (0,5). The players enter at the half-way line.
    x=op('ABSOLUTE',axes.outputs['X'])
    y=op('ABSOLUTE',op('ADD',axes.outputs['Y'],5))
    circle=op('SQRT',op('ADD',op('MULTIPLY',x,x),op('MULTIPLY',y,y)))
    centre=op('MINIMUM',y,op('ABSOLUTE',op('SUBTRACT',circle,2.65)))
    edge=op('ABSOLUTE',op('MAXIMUM',op('SUBTRACT',x,5.7),op('SUBTRACT',y,12.35)))
    penalty=op('ABSOLUTE',op('MAXIMUM',op('SUBTRACT',x,4.45),op('SUBTRACT',9.35,y)))
    lines=op('MINIMUM',edge,op('MINIMUM',centre,penalty))
    noise=graph.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=40
    noise.inputs['Detail'].default_value=3
    graph.links.new(coords.outputs['Object'],noise.inputs['Vector'])
    chalk=graph.nodes.new('ShaderNodeMapRange')
    chalk.interpolation_type='SMOOTHERSTEP'
    chalk.inputs['From Min'].default_value=.038
    chalk.inputs['From Max'].default_value=.064
    chalk.inputs['To Min'].default_value=1
    chalk.inputs['To Max'].default_value=0
    graph.links.new(lines,chalk.inputs[0])
    inside=op('MULTIPLY',op('LESS_THAN',x,5.74),op('LESS_THAN',y,12.39))
    worn=op('MULTIPLY',chalk.outputs[0],op('ADD',.45,op('MULTIPLY',noise.outputs['Fac'],.58)))
    mix=graph.nodes.new('ShaderNodeMixRGB')
    mix.label='Broken chalk on grass'
    mix.inputs[2].default_value=(.88,.865,.74,1)
    graph.links.new(op('MULTIPLY',inside,worn),mix.inputs[0])
    graph.links.new(turf,mix.inputs[1])
    graph.links.new(mix.outputs[0],surface)


def grass(root):
    """A low, sparse cut. The underlying textured surface carries the wide views."""
    rng=Random(125)
    vertices,faces,tones=[],[],[]
    for _ in range(7800):
        x,y=rng.uniform(-6.4,6.4),rng.uniform(-5,3.3)
        if min(abs(y),abs(abs(x)-5.7),abs(sqrt(x*x+y*y)-2.65))<.06:continue
        angle=rng.uniform(0,tau)
        for j in range(3):
            a=angle+2.09*j
            width=rng.uniform(.003,.009)
            dx,dy=cos(a)*width,sin(a)*width
            z=rng.uniform(.009,.029)
            n=len(vertices)
            vertices.extend(((x-dx,y-dy,-.001),(x+dx,y+dy,-.001),
                             (x-1.7*dy+.005,y+1.7*dx,z)))
            faces.append((n,n+1,n+2))
            tones.append(rng.randrange(3))
    data=bpy.data.meshes.new('Turf · short blades')
    data.from_pydata(vertices,[],faces)
    for tint in ('678b43','547e3c','779742'):
        data.materials.append(material(tint,'matte'))
    data.polygons.foreach_set('material_index',tones)
    data.update()
    obj(root,'Turf · short blades',data=data)


def goal(root):
    """Rounded steel frame with a sloping, slack woven net behind it."""
    for side in (-1,1):
        box(root,'Goal post',(side*3.3,12.35,1.72),(.125,.125,3.44),'efefea',.012,shape='cyl')
        box(root,'Ground bar',(side*3.3,13.15,.05),(.083,.083,1.65),'c6c8c3',.01,'metal',(90,0,0),'cyl')
    box(root,'Crossbar',(0,12.35,3.44),(.125,.125,6.71),'efefea',.012,rot=(0,90,0),shape='cyl')
    net=bpy.data.curves.new('Tensioned net','CURVE')
    net.dimensions='3D'
    net.bevel_depth=.008
    net.bevel_resolution=1
    net.materials.append(material('e0ded4','linen'))
    def cord(points):
        strand=net.splines.new('POLY')
        strand.points.add(len(points)-1)
        for v,p in zip(strand.points,points):v.co=(*p,1)
    def point(u,v):
        slack=sin(u*tau*.5)*sin(v*tau*.5)
        return (-3.3+6.6*u,12.35+1.6*(1-v)+.26*slack,.055+3.385*v-.08*slack)
    for col in range(35):
        cord([point(col/34,j/18) for j in range(19)])
    for row in range(19):
        cord([point(j/34,row/18) for j in range(35)])
    for x in (-3.30,3.30):
        for j in range(1,19):
            v=j/18
            cord([(x,12.35,.055+3.385*v),(x,12.35+1.6*(1-v),.055+3.385*v)])
        for j in range(1,9):
            u=j/9
            cord([(x,12.35+1.6*u,.055),(x,12.35+1.6*u,.055+3.385*(1-u))])
    obj(root,'Net · woven cords',data=net)


def build(root,rng,colors):
    floor=next((o for o in root.children if o.name.split('.')[0]=='Floor'),None)
    if floor:
        pitch_paint(floor)
        grass(root)
    goal(root)
    # Leave the playable corridor clear. Offset foreground trees and bleachers
    # so a lateral tracking camera sees depth beyond the playing surface.
    for sign in (-1,1):
        for j in range(4):
            tree(root,sign*(11.8+rng.uniform(-.6,.9)),2.7+j*3.8,rng.uniform(1.05,1.55),rng)
        for x in (4.4,11.6):
            block=obj(root,'Sideline stands',(sign*x,14.95,0))
            for row in range(5):
                y,z=.84*row,.36+.43*row
                box(block,'Terrace',(0,y,(z-.18)/2),(6.34,.83,z-.18),'858784',.019,'concrete')
                for lane in (-.12,.12):
                    box(block,'Bench slat',(0,y+lane,z),(6.2,.216,.06),'b07c55',.019,'wood')
                for dx in (-2.65,0,2.65):
                    box(block,'Bracket',(dx,y,z-.106),(.061,.35,.16),'384650',.014,'metal')
                for dx in (-3.09,3.09):
                    box(block,'Stand rail',(dx,y,z+.29),(.05,.05,1),'606e74',.007,'metal',shape='cyl')
            for dx in (-3.09,3.09):
                box(block,'Handrail',(dx,1.68,2.01),(.056,.056,3.95),'757f86',.007,'metal',(-62.9,0,0),'cyl')
            box(block,'Team banner',(0,3.66,2.55),(6.19,.074,.73),colors[0 if sign<0 else 2],.024,'cloth')
