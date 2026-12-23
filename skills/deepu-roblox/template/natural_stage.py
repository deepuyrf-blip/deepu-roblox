"""Local lighting, a continuous horizon and layered foliage for the Natural scenes."""
from math import cos,sin
from pathlib import Path
from random import Random
import bpy
from mathutils import Vector
from natural import palette
from space import INDOOR

def sky(scene):
    world=bpy.data.worlds.new('Natural · sky and indirect light')
    scene.world=world
    world.use_nodes=True
    graph=world.node_tree
    graph.nodes.clear()
    def node(kind,x,y,label):
        n=graph.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        n.label=label
        return n
    link=graph.links.new
    path=node('LightPath',40,620,'Camera rays')
    coords=node('TexCoord',-1520,450,'Sky direction')
    split=node('SeparateXYZ',-1300,580,'Elevation')
    link(coords.outputs['Generated'],split.inputs[0])
    height=node('Math',-1080,580,'Horizon')
    height.operation='ABSOLUTE'
    link(split.outputs['Z'],height.inputs[0])
    density=node('MapRange',-855,580,'Atmosphere')
    density.interpolation_type='SMOOTHERSTEP'
    density.inputs['From Min'].default_value=-.1
    density.inputs['From Max'].default_value=.72
    link(height.outputs[0],density.inputs['Value'])
    sky=node('MixRGB',-620,610,'Horizon to zenith')
    link(density.outputs[0],sky.inputs[0])
    scale=node('VectorMath',-1310,230,'Wind direction')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(1.35,1.8,5.3)
    link(coords.outputs['Generated'],scale.inputs[0])
    noise=node('TexNoise',-1090,220,'Cloud banks')
    noise.inputs['Scale'].default_value=3.4
    noise.inputs['Detail'].default_value=4
    noise.inputs['Roughness'].default_value=.58
    link(scale.outputs[0],noise.inputs['Vector'])
    feather=node('MapRange',-850,220,'Cloud edges')
    feather.interpolation_type='SMOOTHERSTEP'
    feather.inputs['From Min'].default_value=.44
    feather.inputs['From Max'].default_value=.69
    link(noise.outputs['Fac'],feather.inputs[0])
    weight=node('Math',-620,240,'Cloud opacity')
    weight.operation='MULTIPLY'
    link(feather.outputs[0],weight.inputs[0])
    clouds=node('MixRGB',-400,440,'Sunlit cloud')
    link(weight.outputs[0],clouds.inputs[0])
    link(sky.outputs[0],clouds.inputs[1])
    camera=node('Background',-170,440,'Visible sky')
    link(clouds.outputs[0],camera.inputs[0])
    env=node('TexEnvironment',-1090,-170,'Outdoor reflection')
    env.image=bpy.data.images.load(str(Path(__file__).parent/'textures/sky/day.hdr'),check_existing=True)
    tint=node('MixRGB',-650,-155,'Light colour')
    tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=.64
    link(env.outputs[0],tint.inputs[2])
    fill=node('Background',-185,-125,'Ambient light')
    fill.inputs[1].default_value=.55
    link(tint.outputs[0],fill.inputs[0])
    mix=node('MixShader',285,220,'Sky and reflections')
    link(path.outputs['Is Camera Ray'],mix.inputs[0])
    link(fill.outputs[0],mix.inputs[1])
    link(camera.outputs[0],mix.inputs[2])
    output=node('OutputWorld',520,220,'World')
    link(mix.outputs[0],output.inputs[0])
    return tint.inputs[1],sky.inputs[1],sky.inputs[2],weight.inputs[1],clouds.inputs[2]

def set_sky(sockets,place,f):
    fill,low,high,cloud=palette(place)
    for slot,value in zip(sockets,(fill,low,high,cloud,tuple(v*1.24 for v in low))):
        slot.default_value=(*value,1) if isinstance(value,tuple) else value
        slot.keyframe_insert('default_value',frame=f)

def lights(root,when,p):
    """One main shadow direction per set. Local falloff isolates different locations."""
    from stage import obj
    side=p.get('key_side',1)
    indoor=p['set'] in INDOOR
    weather=p.get('weather','clear')
    cloudy=weather in {'rain','mist','snow'}
    night=when=='night'
    dusk=when=='golden'
    root['ast_time']=when
    root['ast_weather']=weather
    root['ast_interior']=indoor
    def area(role,name,location,watt,width,color,target=(0,0,1.18),shadow=True):
        data=bpy.data.lights.new(name,'AREA')
        data.energy=watt
        data.shape='DISK'
        data.size=width
        data.color=color
        data.use_shadow=shadow
        if hasattr(data,'use_shadow_jitter'):data.use_shadow_jitter=shadow
        data.use_custom_distance=True
        data.cutoff_distance=50
        lamp=obj(root,name,location,data)
        lamp['ast_light']=role
        lamp.rotation_euler=(Vector(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
        return data
    if indoor:
        location=(-4.6*side,-3.75,4.4)
        watt=610 if night else 910 if dusk else 1140
        width=3.3
        name='Room · lamp' if night else 'Room · window'
    elif night:
        location=(-4.2*side,-3.6,4.8)
        watt,width,name=665,3.25,'Street · warm key'
    elif dusk:
        location=(-8.6*side,-5.8,5.65)
        watt,width,name=2980,2.8,'Evening sun'
    else:
        location=(-8*side,-6.5,10.3)
        watt,width,name=5750,2.45,'Daylight'
    light=(1,.61,.33) if night else (1,.692,.405) if dusk else (1,.919,.796)
    if cloudy:
        width*=1.87 if indoor else 2.64
        watt*={'mist':.81,'rain':.68,'snow':.93}[weather]
        if not night:light=(.825,.9,1)
    key=area('key',name,location,watt*p.get('key_power',1),width,light)
    if indoor and not night:
        key.shape='RECTANGLE'
        key.size_y=width*1.18
    # The side opposite the key catches the cool sky. Bounce is broad and low.
    area('fill','Sky return',(4.85*side,-3,4.85),225 if night else 540 if cloudy else 380,
         6.8,(.48,.66,1) if night else (.66,.82,1))
    area('bounce','Floor bounce',(.6*side,-4.9,1.05),85 if night else 124,5.5,
         (1,.845,.686),shadow=False)
    area('edge','Back light',(2.3*side,3.9,5.1),465 if night else 390 if cloudy else 655,
         4.1 if cloudy else 3.5,(.415,.615,1) if night else (1,.699,.383) if dusk else (1,.92,.78))
    area('background','Set spill',(-3,1.4,5.1 if indoor else 11.4),
         (265 if night else 630) if indoor else (675 if night else 2040),8.5,
         (.39,.57,1) if night else (1,.735,.48) if dusk else (.88,.94,1),
         (0,5 if indoor else 10,2))

def lamplight(root,at):
    from stage import obj
    data=bpy.data.lights.new('Lantern pool','POINT')
    data.color=(1,.57,.25)
    data.energy=112
    data.shadow_soft_size=.36
    data.use_shadow=False
    data.use_custom_distance=True
    data.cutoff_distance=5.6
    light=obj(root,'Lantern pool',at,data)
    light['ast_light']='practical'

def after_rain(mat):
    """Connect damp patches across tile seams in set space, without changing dry sets."""
    nt=mat.node_tree
    pin=nt.nodes.get('Principled BSDF').inputs
    point=nt.nodes.new('ShaderNodeNewGeometry')
    point.location=(-1110,-600)
    grain=nt.nodes.new('ShaderNodeTexNoise')
    grain.location=(-890,-600)
    grain.inputs['Scale'].default_value=.81
    grain.inputs['Detail'].default_value=3.5
    nt.links.new(point.outputs['Position'],grain.inputs['Vector'])
    wet=nt.nodes.new('ShaderNodeMapRange')
    wet.label='Damp patches'
    wet.location=(-655,-600)
    wet.interpolation_type='SMOOTHERSTEP'
    wet.inputs['From Min'].default_value=.37
    wet.inputs['From Max'].default_value=.61
    wet.inputs['To Min'].default_value=.13
    wet.inputs['To Max'].default_value=.92
    nt.links.new(grain.outputs['Fac'],wet.inputs['Value'])
    for i,(key,factor) in enumerate((('Base Color',.59),('Roughness',.27))):
        socket=pin[key]
        src=socket.links[0].from_socket
        mix=nt.nodes.new('ShaderNodeMixRGB')
        mix.location=(-390,-470-i*200)
        mix.blend_type='MULTIPLY'
        mix.inputs[2].default_value=(factor,factor,factor,1)
        nt.links.new(wet.outputs[0],mix.inputs[0])
        nt.links.new(src,mix.inputs[1])
        nt.links.new(mix.outputs[0],socket)
    pin['Specular IOR Level'].default_value=.39
    pin['Coat Roughness'].default_value=.18
    nt.links.new(wet.outputs[0],pin['Coat Weight'])
    mat['ast_wet']=True

def haze(root,p):
    """Aerial perspective on scenery. Keep the foreground, actors and custom assets clean."""
    if root.get('ast_interior') or p['set'] in ('custom','space','studio'):return
    weather=p.get('weather')
    mist=weather=='mist'
    strength={'mist':.71,'rain':.38,'snow':.45}.get(weather,.185)
    tint=palette(p)[1]
    copies={}
    # Only geometry generated by the set builder is present at this point.
    for ob in root.children_recursive:
        if ob.type!='MESH' or not ob.name.startswith(('Skyline','Distant ridge','Rooftop','Coastal ridge',
                'Stucco','Window','Mullion','Cornice','Shutter','Canopy','Leaf spray','Awning',
                'Door glass','Entrance','Road','Paver','Floor','Near road','Foliage')):continue
        for slot in ob.material_slots:
            original=slot.material
            if not original:continue
            wet=weather=='rain' and ob.name.startswith(('Paver','Road','Near road')) and original.name.startswith(('asphalt ·','concrete ·'))
            key=(original,wet)
            if key not in copies:
                mat=original.copy()
                mat.name=original.name+' · '+p.get('time','day')+' '+p.get('weather','clear')
                if wet:after_rain(mat)
                tree=mat.node_tree
                dst=tree.nodes.get('Material Output')
                surface=dst.inputs['Surface']
                source=surface.links[0].from_socket
                dst.location=(1020,200)
                info=tree.nodes.new('ShaderNodeCameraData')
                info.location=(270,610)
                fade=tree.nodes.new('ShaderNodeMapRange')
                fade.location=(475,610)
                fade.label='Aerial perspective'
                fade.interpolation_type='SMOOTHSTEP'
                fade.inputs['From Min'].default_value=4 if mist else 9
                fade.inputs['From Max'].default_value=24 if mist else 38
                fade.inputs['To Max'].default_value=strength
                tree.links.new(info.outputs['View Distance'],fade.inputs[0])
                scatter=tree.nodes.new('ShaderNodeEmission')
                scatter.location=(480,-210)
                scatter.inputs[0].default_value=(*tint,1)
                scatter.inputs[1].default_value=.54
                mix=tree.nodes.new('ShaderNodeMixShader')
                mix.location=(774,200)
                path=tree.nodes.new('ShaderNodeLightPath')
                path.location=(450,1050)
                visible=tree.nodes.new('ShaderNodeMath')
                visible.location=(774,545)
                visible.operation='MULTIPLY'
                tree.links.new(fade.outputs[0],visible.inputs[0])
                tree.links.new(path.outputs['Is Camera Ray'],visible.inputs[1])
                tree.links.new(visible.outputs[0],mix.inputs[0])
                tree.links.new(source,mix.inputs[1])
                tree.links.new(scatter.outputs[0],mix.inputs[2])
                tree.links.new(mix.outputs[0],surface)
                if hasattr(mat,'cycles'):mat.cycles.emission_sampling='NONE'
                mat['ast_haze']=strength
                copies[key]=mat
            slot.link='OBJECT'
            slot.material=copies[key]

def leaves():
    """A reusable leafy branch, with folded individual leaves embedded in the crown."""
    from stage import material
    key='Rain tree · leaf cluster'
    mesh=bpy.data.meshes.get(key)
    if mesh:return mesh
    rng=Random(731)
    vertices=[];faces=[];indices=[]
    for i in range(140):
        angle=i*2.39996
        z=rng.uniform(-.95,1)
        radius=rng.uniform(.71,.93)*(1-z*z)**.5
        x,y=cos(angle),sin(angle)
        centre=Vector((x*radius,y*radius,z*.66))
        length=rng.uniform(.079,.18)
        tip=Vector((x,y,rng.uniform(-.85,.55)))*length
        cross=Vector((-y,x,rng.uniform(-.4,.4)))*length*.55
        n=len(vertices)
        vertices.extend([centre-tip,centre-cross,centre+tip,centre+cross,centre+Vector((0,0,.04))])
        faces.extend((n+j,n+(j+1)%4,n+4) for j in range(4))
        indices.extend([rng.choice((0,1,1,2) if z<.25 else (1,2,2,3))]*4)
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata(vertices,[],faces)
    for code in ('285a38','40814a','699e43','93b956'):
        mesh.materials.append(material(code,'foliage'))
    mesh.polygons.foreach_set('material_index',indices)
    mesh.update()
    return mesh

def tree(root,x,y,size,rng):
    from stage import box,obj,material
    g=obj(root,'Rain tree',(x,y,0))
    g.scale=(size,)*3
    def limb(name,start,end,base,tip):
        data=bpy.data.curves.new(name,'CURVE')
        data.dimensions='3D'
        data.bevel_depth=base
        data.bevel_resolution=2
        data.use_fill_caps=True
        data.materials.append(material('71482f','bark'))
        branch=data.splines.new('POLY')
        branch.points.add(2)
        mid=Vector(start).lerp(Vector(end),.54)+Vector((rng.uniform(-.058,.058),.044,.04))
        for pt,at,r in zip(branch.points,(start,mid,end),(1,.75,tip/base)):
            pt.co=(*at,1)
            pt.radius=r
        obj(g,name,data=data)
    limb('Trunk',(0,0,-.035),(.05,-.045,2.95),.204,.09)
    for j in range(7):
        a=j*2.39996+rng.uniform(-.32,.32)
        radius=rng.uniform(.79,1.22) if j<5 else rng.uniform(.1,.45)
        at=(cos(a)*radius,sin(a)*radius,rng.uniform(2.79,3.35)+(.67 if j>=5 else 0))
        limb('Bough',(.025,0,1.59+.145*j),at,.082,.024)
        clump=obj(g,'Leaf spray',at,leaves(),(rng.uniform(-15,15),rng.uniform(-15,15),j*47))
        clump.scale=(rng.uniform(.9,1.21),rng.uniform(.92,1.16),rng.uniform(.85,1.2))
        box(clump,'Canopy',(0,0,0),(1.55,1.46,1.12),rng.choice(('467e3c','397844','649643')),
            0,'foliage',shape='leaf')
