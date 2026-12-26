"""Original miniature sets, linked geometry and textured Blender materials."""
from functools import lru_cache
from math import radians
from pathlib import Path
from random import Random

import bmesh
import bpy
from space import INDOOR, PAVED
from design import PALETTES
from natural_stage import lights,tree,lamplight,haze


def rgb(s):
    from npc import linear
    return linear(s)[:3]


SURFACES={p.stem for p in Path("textures").glob("*.jpg") if not p.stem.endswith("_n")}
# These six finishes are procedural. Their original terrain files are excluded.
ARCHIVED={'rock','slate','ground','mud','leafygrass','glacier'}
# Finish: texture cycles per metre, base roughness, relief depth, colour variation.
# Use object coordinates so the grain follows a tossed prop through camera cuts.
DETAIL={'leather':(136,.72,.0021,.17),'paper':(155,.86,.00042,.07),
        'ceramic':(44,.42,.00038,.045),'fruit':(83,.48,.0012,.21),
        'rubber':(97,.74,.00093,.09),'linen':(118,.79,.0011,.14)}


def character_grain(actors):
    """Break up uniform highlights on the Blender scene copies of the stock rigs.

    Reuse the deformation-stable grain that drives each material's normal.
    Preserve the supplied prints, eye shaders, jewellery and exact swatch at
    the midpoint. Do not touch an imported custom rig or the kit on disk.
    """
    amounts={'skin':(.036,.045),'cloth':(.11,.067),'cotton':(.09,.056),
             'knit':(.12,.055),'leather':(.095,.075),'rubber':(.07,.048),
             'shoe':(.08,.04),'hair':(.085,.061)}
    materials={slot.material for cast in actors.values() for actor in cast.values()
               if hasattr(actor,'npc') or getattr(getattr(actor,'rig',None),'named_meshes',False)
               for mesh in actor.base.children_recursive if mesh.type=='MESH'
               for slot in mesh.material_slots if slot.material}
    for mat in sorted(materials,key=lambda m:m.name):
        finish=mat.get('ast_finish')
        if finish not in amounts or mat.get('ast_grain') or not mat.use_nodes:continue
        tree=mat.node_tree
        shader=tree.nodes.get('Principled BSDF')
        if not shader:continue
        inputs=shader.inputs
        rough=inputs['Roughness']
        if rough.is_linked:continue
        if finish in ('cotton','knit','cloth'):
            # Broad fibre highlights at grazing angles without a plastic clear coat.
            inputs['Sheen Weight'].default_value={'knit':.16,'cotton':.09,'cloth':.07}[finish]
            inputs['Sheen Roughness'].default_value=.68
            inputs['Coat Weight'].default_value=0.
        grain=next((n for n in tree.nodes if n.type=='TEX_NOISE'),None)
        if grain is None:continue
        shade,variation=amounts[finish]
        mean=rough.default_value
        mat.roughness=mean
        remap=tree.nodes.new('ShaderNodeMapRange')
        remap.label='Natural · fibre roughness'
        remap.location=(shader.location.x-330,shader.location.y-580)
        remap.inputs['To Min'].default_value=max(.32,mean-variation)
        remap.inputs['To Max'].default_value=min(.97,mean+variation)
        tree.links.new(grain.outputs['Fac'],remap.inputs[0])
        tree.links.new(remap.outputs[0],rough)
        base=inputs['Base Color']
        if not base.is_linked:
            tint=tree.nodes.new('ShaderNodeMixRGB')
            tint.label='Natural · surface variation'
            tint.location=(shader.location.x-340,shader.location.y+240)
            for amount,socket in ((1-shade,1),(1+shade,2)):
                tint.inputs[socket].default_value=(*(v*amount for v in base.default_value[:3]),1)
            tree.links.new(grain.outputs['Fac'],tint.inputs[0])
            tree.links.new(tint.outputs[0],base)
        mat['ast_grain']=finish


def surface(tree,shader,code,kind):
    """UVs in metres. Use the bundled surface and tangent normals with gentle roughness contrast."""
    inputs=shader.inputs
    tex=tree.nodes.new("ShaderNodeTexImage")
    tex.image=bpy.data.images.load(str(Path(f"textures/{kind}.jpg").resolve()),check_existing=True)
    mix=tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type="MULTIPLY"
    mix.inputs[0].default_value=.58 if kind in ('wood','grass','brick','stone') else .49
    mix.inputs[1].default_value=(*rgb(code),1)
    tree.links.new(tex.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],inputs["Base Color"])
    rough=tree.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value=.93
    rough.inputs["To Max"].default_value=.62
    tree.links.new(tex.outputs[0],rough.inputs[0])
    tree.links.new(rough.outputs[0],inputs["Roughness"])
    normal=tree.nodes.new("ShaderNodeTexImage")
    normal.image=bpy.data.images.load(str(Path(f"textures/{kind}_n.jpg").resolve(strict=True)),check_existing=True)
    normal.image.colorspace_settings.name="Non-Color"
    mapper=tree.nodes.new("ShaderNodeNormalMap")
    relief=.28 if kind in ("fabric","wood","tiles") else .46
    mapper.inputs["Strength"].default_value=relief*.76
    if kind in ('concrete','tiles','stone','asphalt','grass','sand'):
        # Offset colour and normal maps together on each paver.
        coords=tree.nodes.new('ShaderNodeTexCoord')
        info=tree.nodes.new('ShaderNodeObjectInfo')
        offset=tree.nodes.new('ShaderNodeVectorMath')
        offset.operation='ADD'
        tree.links.new(coords.outputs['UV'],offset.inputs[0])
        tree.links.new(info.outputs['Random'],offset.inputs[1])
        for image in (tex,normal):tree.links.new(offset.outputs[0],image.inputs[0])
    tree.links.new(normal.outputs[0],mapper.inputs["Color"])
    tree.links.new(mapper.outputs[0],inputs["Normal"])


@lru_cache(None)
def material(code, finish="matte"):
    col = rgb(code)
    mat = bpy.data.materials.new(f"{finish} · {code}")
    mat.diffuse_color = (*col,1)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    inputs = shader.inputs
    inputs["Base Color"].default_value = (*col,1)
    if finish not in ("glass","metal","eye","light","water"):
        inputs["Specular IOR Level"].default_value=.16 if finish=="skin" else .22
        inputs["Coat Weight"].default_value=0
    inputs["Roughness"].default_value = {"eye":.22,"metal":.27,"glass":.21,"cloth":.83,"skin":.59}.get(finish,.69)
    if finish in ("metal","glass"):
        inputs["Metallic"].default_value = .79 if finish=="metal" else 0
        inputs["Roughness"].default_value=.34 if finish=='metal' else .285
    if finish=="water":
        inputs["IOR"].default_value=1.333
        inputs["Roughness"].default_value=.13
        inputs["Transmission Weight"].default_value=.38
        inputs["Coat Weight"].default_value=.25
        inputs["Coat Roughness"].default_value=.1
        mat.roughness=.13
    if finish == "skin":
        inputs["Subsurface Weight"].default_value = .024
        inputs["Subsurface Scale"].default_value = .017
        inputs["Roughness"].default_value=.76
    if finish in ("light","eye"):
        inputs["Emission Color"].default_value = (*col,1)
        inputs["Emission Strength"].default_value = 1.65 if finish=="light" else .06
    if finish in ARCHIVED:
        uv=tree.nodes.new("ShaderNodeTexCoord")
        noise=tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value={"leafygrass":34,"mud":7,"rock":12}.get(finish,16)
        noise.inputs["Detail"].default_value=4
        tree.links.new(uv.outputs["Object"],noise.inputs["Vector"])
        tone=tree.nodes.new("ShaderNodeValToRGB")
        for el,fac in zip(tone.color_ramp.elements,(.51,1.32)):
            el.color=(*[min(1,x*fac) for x in col],1)
        tree.links.new(noise.outputs["Fac"],tone.inputs["Fac"])
        tree.links.new(tone.outputs[0],inputs["Base Color"])
        bump=tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value=.22
        bump.inputs["Distance"].default_value=.029
        tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"],inputs["Normal"])
    elif finish in DETAIL:
        scale,roughness,depth,variation=DETAIL[finish]
        mat['ast_finish']=finish
        mat['ast_prop_finish']=finish
        coords=tree.nodes.new('ShaderNodeTexCoord')
        grain=tree.nodes.new('ShaderNodeTexNoise' if finish!='leather' else 'ShaderNodeTexVoronoi')
        grain.inputs['Scale'].default_value=scale
        tree.links.new(coords.outputs['Object'],grain.inputs['Vector'])
        value=grain.outputs['Distance' if finish=='leather' else 'Fac']
        ramp=tree.nodes.new('ShaderNodeValToRGB')
        for el,fac in zip(ramp.color_ramp.elements,(1-variation,1+variation)):
            el.color=(*[min(1,x*fac) for x in col],1)
        tree.links.new(value,ramp.inputs['Fac'])
        tree.links.new(ramp.outputs[0],inputs['Base Color'])
        rough=tree.nodes.new('ShaderNodeMapRange')
        rough.inputs['To Min'].default_value=roughness-.064
        rough.inputs['To Max'].default_value=roughness+.064
        tree.links.new(value,rough.inputs[0])
        tree.links.new(rough.outputs[0],inputs['Roughness'])
        mat.roughness=inputs['Roughness'].default_value=roughness
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.26
        bump.inputs['Distance'].default_value=depth
        bump.invert=finish=='leather'
        tree.links.new(value,bump.inputs['Height'])
        tree.links.new(bump.outputs[0],inputs['Normal'])
        if finish=='linen':inputs['Sheen Weight'].default_value=.15
        if finish=='fruit':
            inputs['Subsurface Weight'].default_value=.045
            inputs['Subsurface Scale'].default_value=.008
    elif finish in SURFACES:
        surface(tree,shader,code,finish)
    elif finish in ("cloth","felt","foliage","bark"):
        uv = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = {"cloth":115,"felt":24,"foliage":4.7,"bark":18}[finish]
        noise.inputs["Detail"].default_value = 3
        source = uv.outputs["Object"]
        tree.links.new(source,noise.inputs["Vector"])
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        for el,fac in zip(ramp.color_ramp.elements,(.54,1.2)):
            el.color = (*[x*fac for x in col],1)
        tree.links.new(noise.outputs["Fac"],ramp.inputs["Fac"])
        tree.links.new(ramp.outputs[0],inputs["Base Color"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .23
        bump.inputs["Distance"].default_value = .0014 if finish=="cloth" else .013
        tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"],inputs["Normal"])
        if finish=="cloth":
            inputs["Sheen Weight"].default_value = .12
        elif finish=='foliage':
            inputs['Roughness'].default_value=.86
            inputs['Subsurface Weight'].default_value=.035
            inputs['Subsurface Scale'].default_value=.004
    return mat


@lru_cache(None)
def geometry(shape, dims, radius, mat):
    bm = bmesh.new()
    if shape=="box":
        bmesh.ops.create_cube(bm,size=1)
    elif shape=="round":
        bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=.5)
    elif shape=="leaf":
        bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.5)
    else:
        bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=.5,radius2=.5,depth=1)
    bmesh.ops.scale(bm,vec=dims,verts=bm.verts[:])
    if radius:
        bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(radius,min(dims)*.48),profile=.5,
                         segments=4,affect="EDGES",clamp_overlap=True)
    bm.normal_update()
    if shape in ("round","leaf"):
        for face in bm.faces:
            face.smooth = True
    geo = bpy.data.meshes.new(shape+" · "+mat.name)
    bm.to_mesh(geo)
    bm.free()
    finish=mat.name.split(" · ")[0]
    if finish in SURFACES:
        uv=geo.uv_layers.new(name="Local metres")
        tile={"brick":2.4,"wood":1.45,"tiles":2.8,"stone":2,"fabric":.45}.get(finish,3.)
        for face in geo.polygons:
            axis=max(range(3),key=lambda i:abs(face.normal[i]))
            for j in face.loop_indices:
                x,y,z=geo.vertices[geo.loops[j].vertex_index].co
                u,v=((y,z),(x,z),(x,y))[axis]
                uv.data[j].uv=(u/tile+.5,v/tile+.5)
    geo.materials.append(mat)
    return geo


def obj(parent, name, at=(0,0,0), data=None, rot=(0,0,0)):
    o = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = at
    o.rotation_euler = tuple(map(radians,rot))
    if data is None:
        o.empty_display_size = .11
    return o


def box(parent, name, at, dims, color, r=.02, finish="matte", rot=(0,0,0), shape="box"):
    data = geometry(shape,tuple(dims),r,material(color,finish))
    return obj(parent,name,at,data,rot)


def oval(parent, name, at, dims, color, finish="matte", rot=(0,0,0)):
    return box(parent,name,at,dims,color,0,finish,rot,"round")


def import_asset(parent, asset):
    """Load artist-supplied assets as data. Never execute an embedded text block."""
    path = Path(asset["file"]).resolve(strict=True)
    root = obj(parent,path.stem,asset.get("at",(0,0,0)),rot=asset.get("rot",(0,0,0)))
    root.scale = (asset.get("scale",1),)*3
    before = set(bpy.data.objects)
    if path.suffix.lower()==".blend":
        with bpy.data.libraries.load(str(path),link=False) as (src,dst):
            dst.objects = src.objects
        incoming = [o for o in dst.objects if o]
        for o in incoming:
            bpy.context.scene.collection.objects.link(o)
    elif path.suffix.lower() in (".glb",".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
        incoming = list(set(bpy.data.objects)-before)
    else:
        raise ValueError("Expected GLB, glTF or Blender data: "+str(path))
    if not any(o.type=="MESH" for o in incoming):
        raise ValueError(f"{path}: mesh not found")
    for o in incoming:
        if o.type in ("LIGHT","CAMERA"):
            o.hide_render = True
        if not o.parent:
            o.parent = root
    return root, incoming


def block(root,x,y,rng,night,palette=None,theme=None):
    g = obj(root,"Corner shop",(x,y,0))
    color = rng.choice(palette or ("f79a55","31a9af","e46464","ffcd52","7590d3","f29a9a"))
    h = rng.randint(3,5) if theme=='modern' else rng.randint(1,3) if theme=='garden' else rng.randint(2,4)
    box(g,"Stucco",(0,2,1.75*h),(5.95,4,3.5*h),color,.055,rng.choice(("concrete","brick")))
    for tier in range(h):
        z = 1.6+3.5*tier
        for i in range(-1,2):
            box(g,"Window frame",(1.78*i,-.085,z),(1.57,.2,2.43),"fff3d8",.035)
            on=night and (i+2*tier+int(x/6))%5 in (0,2)
            box(g,"Window",(1.78*i,-.202,z),(1.32,.06,2.17),"ffc687" if on else "25334d" if night else "507d91",.01,
                "light" if on else "glass")
            box(g,"Mullion",(1.78*i,-.244,z+.4),(1.39,.09,.085),"fdf3dd",.008)
            if theme=='heritage':
                box(g,'Shutter bar',(1.78*i,-.249,z),(.085,.09,2.22),'fdf3dd',.008)
            if tier and theme=='garden':
                box(g,'Window box',(1.78*i,-.398,z-.94),(1.46,.46,.264),'b55e41',.02,'wood')
                for k in (-1,0,1):
                    oval(g,'Foliage',(1.78*i+.46*k,-.413,z-.76),(.55,.494,.425),rng.choice(('72a639','5d902e','33985d')),'felt')
        box(g,"Cornice",(0,-.13,3.35+3.5*tier),(6.02,.48,.21),"ffefd6")
    canvas=rng.choice(('cf344b','028a8d','e18530','353c76'))
    if theme=='bright' or (theme!='modern' and rng.random()<.70):
        for i in range(12):
            fabric="fff5d5" if i%2 else canvas
            box(g,"Awning",(i*.48-2.64,-.61,2.67),(.48,1.25,.065),fabric,.018,'cloth',rot=(15,0,0))
            oval(g,"Awning scallop",(i*.48-2.64,-1.211,2.49),(.485,.082,.235),fabric,'cloth')
    else:
        box(g,'Canopy',(0,-.43,2.87),(5.64,.91,.22),canvas,.04)
        for x in (-1.8,1.8):box(g,'Window planter',(x,-.36,3.86),(1.7,.55,.31),'ad5428',.03,'wood')
    box(g,'Entrance',(0,-.295,1.28),(1.42,.15,2.55),canvas,.018)
    box(g,'Door glass',(0,-.39,1.6),(1.14,.04,1.48),'497f95',.01,'glass')
    box(g,'Door handle',(.51,-.45,1.14),(.055,.09,.49),'edb94e',.023,'metal')


def interior(root,kind,palette=None,theme=None):
    a,b,c,d,e=palette or ('227da6','3486b4','ffb52a','5fc1e9','438c77')
    wall={'modern':'d5e7e9','garden':'ffdb98','heritage':'e3ad76','bright':'ffeab6'}.get(theme)
    box(root,"Plaster",(0,6,3),(24,.25,6),wall or ("77adae" if kind=="school" else "f6bb8a"),.01,"stone")
    for i in range(-4,5):
        box(root,"Skirting",(i*2.6,5.78,.24),(2.6,.19,.45),"794430",.01,"wood")
    if kind=="school":
        for i in range(-11,12):
            x = i*.77
            color = (a,a,b,c)[i%4] if theme else ("1d86ad","257da8","ef9632","ed6450")[i%4]
            box(root,"Locker",(x,5.42,1.46),(.734,.68,2.92),color,.04)
            for j in range(4):
                box(root,"Vent",(x,5.065,2.18+.11*j),(.42,.044,.048),"173352",.015)
            box(root,"Latch",(x+.2,5.04,1.34),(.08,.12,.3),"f4e8dc",.03,"metal")
        for i in range(-4,5):
            box(root,"Clerestory",(i*2,5.82,4.25),(1.85,.13,1.9),"9fdcff",.02,"light")
    elif kind=="living":
        for i in (-1,1):
            box(root,"Picture frame",(i*1.8,5.77,3.35),(2.5,.18,2.1),"fff6e8",.04)
            box(root,"Art",(i*1.8,5.63,3.35),(2.32,.16,1.92),b,.02)
            oval(root,"Sun",(i*1.8+.44*i,5.53,3.64),(.63,.08,.63),c)
            if theme=='modern':
                box(root,'Graphic',(i*1.8-.44*i,5.52,3.41),(.71,.08,.71),d,.02,rot=(0,45,0))
            else:
                for k in (-1,1):oval(root,'Hill print',(i*1.8+k*.44,5.51,2.8),(1.34,.08,.74 if i==k else .59),d if i==k else e)
            box(root,"Couch arm",(i*2.55,4.56,.76),(.48,1.5,1.24),a,.18,"cloth")
        box(root,"Couch base",(0,4.56,.5),(4.98,1.52,.72),a,.18,"cloth")
        for i in (-1,0,1):
            box(root,"Back cushion",(i*1.54,5.04,1.29),(1.52,.5,1.13),a,.15,"cloth",(-8,0,0))
            box(root,"Seat",(i*1.54,4.37,.88),(1.52,1.18,.32),d,.12,"cloth")
            if i:box(root,'Throw pillow',(i*1.94,4.57,1.37),(.755,.35,.734),c if i==1 else b,.12,'cloth',rot=(-14,i*15,0))
    else:
        for i in range(-4,5):
            x=i*1.4
            for z in (.7,3.55):
                box(root,"Cabinet",(x,5.1,z),(1.37,1.24,1.38),a if z<1 else e,.035)
                box(root,"Brass",(x+.47,4.44,z),(.08,.11,.39),"ffca62",.028,"metal")
                if theme in ('heritage','garden'):
                    for k in (-1,1):
                        box(root,'Trim',(x+.57*k,4.469,z),(.035,.04,1.16),'f7dfb2',.008)
                        box(root,'Trim',(x,4.469,z+.57*k),(1.16,.04,.035),'f7dfb2',.008)
            box(root,"Butcher block",(x,5.1,1.46),(1.4,1.42,.14),"d18d4e",.03,"wood")
        for i in range(5):
            box(root,"Canister",(i*.52-1.04,4.74,1.84),(.37,.37,.61),("ffe6aa","dc473c")[i%2],.04,shape="cyl")


def build_set(name,p,index,seed,total=144):
    from worlds import decorate,effects
    rng = Random(p.get('set_seed',seed+index*917)+p.get('dressing',0))
    offset = 180*index
    site = obj(None,"SET · "+name,(offset,0,0))
    root=obj(site,'Raised scenery',(0,0,p['ground_z'])) if p.get('ground_z') else site
    kind,when = p["set"],p.get("time","day")
    indoor = kind in INDOOR
    palette=PALETTES[p.get('palette','ocean')]
    theme=p.get('theme')
    lights(root,when,p)
    if p.get("floor",True):
        color,finish=('ca8653','wood') if indoor else ('d4c1a3','stone')
        if kind in ('meadow','hills','forest','sports'):color,finish='79a64d','grass'
        if kind=='beach':color,finish='f6cd84','sand'
        if kind=='space':color,finish='807fa6','rock'
        if indoor:color={'modern':'b38766','garden':'d29158','heritage':'a66c48','bright':'dfac76'}.get(theme,color)
        box(root,"Floor",(0,5,-(.13 if kind in PAVED else .12)),(68,56,.24),color,.01,finish)
    if kind in ("kitchen","school","living"):
        interior(root,kind,palette if theme else None,theme)
    elif kind in PAVED:
        for i in range(-9,10):
            for j in range(-4,7):
                box(root,"Paver",(i*1.75,j*1.75,-.046),(1.74,1.74,.092),
                    rng.choice(("c3c0b6","aaaead","c6c9c6","babcb9")),.017,"concrete")
        if kind=="street":
            box(root,"Road",(0,13.05,.006),(55,3.64,.03),"3e4d61",.01,"asphalt")
            for i in range(-9,10):
                box(root,"Road stripe",(i*2.35,13.05,.025),(1.34,.12,.013),"fff2c7",0)
            if p.get('driving_lane'):
                box(root,'Near road',(0,-3.3,-.004),(40,9,.014),'455767',.004,'asphalt')
                for i in range(-8,9):
                    box(root,'Lane marking',(2.42*i,.51,.007),(1.72,.081,.008),'ffe49a',0)
                for i in (-1,1):
                    box(root,'Kerb line',(0,-3.3+i*4.31,.007),(40,.17,.008),'fff3cd',0)
        for i in range(-4,5):
            if kind!="park":
                block(root,i*6,16.15 if kind=='street' else 15.1,rng,when=="night",palette,theme)
            else:
                tree(root,i*3,12+rng.random()*2,1.2+rng.random(),rng)
        for side in (-1,1):
            for j in (-1,0,1):
                building=obj(root,"Side street",(side*12.6,j*6,-.01),rot=(0,0,-side*90))
                block(building,0,0,rng,when=="night",palette,theme)
            for j in range(6):
                box(root,"Bench slat",(side*3.9,.99+j*.088,.47),(1.68,.079,.08),"ad6034",.012,"wood")
            for dx in (-.64,.64):
                box(root,"Bench leg",(side*3.9+dx,1.21,.221),(.09,.486,.44),"293947",.015,"metal")
        for i in (-1,1):
            for j in range(4):
                if j>0 and kind=='street':continue
                x,y=i*(5.4+j*.8),1.18 if j==0 else 10.15+j*.95
                tree(root,x,y,.8+rng.random()*.53,rng)
                box(root,"Planter",(x,y,.32),(1.57,1.49,.64),"be5d36",.08,"stone")
            for j in (1.1,9.52):
                x=i*4.55
                box(root,"Post",(x,j,1.7),(.105,.105,3.4),"214654",.011,"metal",shape='cyl')
                oval(root,"Globe",(x,j,3.55),(.43,.43,.5),"ffdf99" if when=='night' else 'f8f2df',
                     "light" if when=='night' else 'glass')
                if when=='night':
                    lamplight(root,(x,j,3.46))
        for i in range(22):
            h = rng.uniform(8,29)
            x = i*3.6-36
            y=27+rng.randrange(5)
            col=rng.choice(("64abc7","97cef0","718ab5"))
            if when=='night':col=('283453','243a60','27335a')[i%3]
            box(root,"Skyline",(x,y,h*.5),(3.4,5,h),col,.14)
            # Stepped rooflines and bands of glass remain legible behind street-level sets.
            for z in range(4,int(h)-1,3):
                lit=when=='night' and (z+i)%4==0
                glass='ffce82' if lit else '31466a' if when=='night' else '638dad'
                box(root,'Skyline glazing',(x,y-2.49,z),(2.78,.1,.79),glass,.04,'light' if lit else 'glass')
            if i%3!=2:
                box(root,'Rooftop',(x,y,h+.52),(2.55,3.6,1.18),col,.17)
    decorate(root,p,rng)
    haze(root,p)
    effects(root,p,rng,total)
    for asset in p.get("assets",[]):
        thing,_ = import_asset(site,asset)
        thing['studio_asset']=asset["file"]
        thing['studio_solid']=asset.get("solid",True)
        for key in asset.get("path",[]):
            thing.location = key[1:]
            thing.keyframe_insert("location",frame=key[0])
    return site
