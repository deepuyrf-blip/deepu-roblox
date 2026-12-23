"""Blender NPC mesh tools. Each interchangeable part uses its own assembly origin.
Model space (2 mm units): X right, Y towards viewer, Z down.
"""
from math import pi, sin, cos, sqrt, exp, radians, atan2, degrees, copysign
import bpy
from mathutils import Vector as V, Matrix

S=.002
TAU=2*pi
def xyz(p): return V((p[0]*S,-p[1]*S,-p[2]*S))
def paper(p): return V((p[0]/S,-p[1]/S,-p[2]/S))
def clamp(x): return min(1,max(0,x))
def smooth(x):
    t=clamp(x)
    return t*t*(3-2*t)
def bell(t,w):return exp(-(t/w)**2)
def spow(x,p):return copysign(abs(x)**p,x)
def lin(color):
    c=[int(color[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4 for v in c)+(1,)

def fabric(name,color,finish='cotton'):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=lin(color)
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    pin=bs.inputs
    pin['Base Color'].default_value=mat.diffuse_color
    rough,metal,sheen,noise={
        'gold':(.245,1,0,0),'satin gold':(.355,.91,0,0),'steel':(.31,.83,0,0),
        'skin':(.515,0,0,410),'eye':(.235,0,0,0),'catch':(.25,0,0,0),'mouth':(.54,0,0,0),
        'hair':(.39,0,.055,640),'nylon':(.45,0,.13,730),'cotton':(.71,0,.18,880),
        'leather':(.5,0,.035,380),'suede':(.72,0,.21,640),'denim':(.76,0,.19,570),
        'knit':(.8,0,.20,440),'silk':(.44,0,.19,860),'rubber':(.62,0,0,500)
    }[finish]
    mat.roughness=pin['Roughness'].default_value=rough
    mat.metallic=pin['Metallic'].default_value=metal
    pin['Sheen Weight'].default_value=sheen
    pin['Specular IOR Level'].default_value=.45 if metal or finish in ('eye','hair') else .29
    if finish=='skin':
        pin['Subsurface Weight'].default_value=.055
        pin['Subsurface Scale'].default_value=.005
    if finish=='catch':
        pin['Emission Color'].default_value=mat.diffuse_color
        pin['Emission Strength'].default_value=.44
    if noise:
        tex=nt.nodes.new('ShaderNodeTexCoord');tex.location=(-900,-130)
        n=nt.nodes.new('ShaderNodeTexNoise');n.location=(-670,-130)
        n.inputs['Scale'].default_value=noise
        n.inputs['Detail'].default_value=2
        b=nt.nodes.new('ShaderNodeBump');b.location=(-330,-120)
        b.inputs['Strength'].default_value=.19 if finish in ('denim','knit','cotton') else .095
        b.inputs['Distance'].default_value=.00015 if finish in ('skin','hair') else .00044
        nt.links.new(tex.outputs['Object'],n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'],b.inputs['Height'])
        nt.links.new(b.outputs['Normal'],pin['Normal'])
    return mat

def spline(points,t):
    """Interpolating cubic; one scalar parameter along a list of tuples."""
    i=max(0,min(int(t),len(points)-2))
    u=clamp(t-i)
    p=points[max(0,i-1)],points[i],points[i+1],points[min(len(points)-1,i+2)]
    return tuple(b+.5*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a))) for a,b,c,d in zip(*p))

def profile(points,z):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        if z<=b[0]:
            return spline(points,i+clamp((z-a[0])/(b[0]-a[0])))[1:]
    return points[-1][1:]

def blend(a,b,t):
    t=smooth(t)
    return {a:1-t,b:t}

class Part:
    def __init__(self,name,space=None):
        self.name=name
        self.space=space or (lambda p:p)
        self.verts=[];self.faces=[];self.slots=[];self.shapes={}
    def point(self,p,shapes=None):
        i=len(self.verts)
        self.verts.append(xyz(self.space(V(p))))
        if shapes:
            for k,pos in shapes.items():self.shapes.setdefault(k,{})[i]=xyz(self.space(V(pos)))
        return i
    def face(self,f,mat,flip=False,soft=True):
        self.faces.append(tuple(reversed(f)) if flip else tuple(f))
        self.slots.append((mat,soft))
    def bands(self,a,b,mat,closed=True,flip=False,soft=True):
        for j in range(len(a) if closed else len(a)-1):
            k=(j+1)%len(a)
            self.face([a[j],a[k],b[k],b[j]],mat(j) if callable(mat) else mat,flip,soft)
    def finish(self,remesh=None):
        me=bpy.data.meshes.new(self.name)
        me.from_pydata(self.verts,[],self.faces)
        mats=list(dict.fromkeys(m for m,_ in self.slots))
        for mat in mats:me.materials.append(mat)
        lookup={m:i for i,m in enumerate(mats)}
        me.polygons.foreach_set('material_index',[lookup[m] for m,_ in self.slots])
        me.polygons.foreach_set('use_smooth',[s for _,s in self.slots])
        me.update()
        if me.validate(verbose=False):raise ValueError('mesh repair: '+self.name)
        ob=bpy.data.objects.new(self.name,me)
        bpy.context.collection.objects.link(ob)
        if remesh:
            assert not self.shapes and len(mats)==1
            bpy.context.view_layer.objects.active=ob
            ob.select_set(True)
            me.remesh_voxel_size=remesh*S
            me.use_remesh_preserve_volume=True
            bpy.ops.object.voxel_remesh()
            mod=ob.modifiers.new('Palm smoothing','SMOOTH')
            mod.factor=.81;mod.iterations=6
            bpy.ops.object.modifier_apply(modifier=mod.name)
            me=ob.data
            for p in me.polygons:p.use_smooth=True
            ob.select_set(False)
        if self.shapes:
            ob.shape_key_add(name='Basis')
            for name,coords in self.shapes.items():
                key=ob.shape_key_add(name=name,from_mix=False)
                for i,p in coords.items():key.data[i].co=p
        me.name=ob.name=self.name
        ob.asset_mark()
        ob.asset_data.description='Deepu • modular NPC / '+self.name
        ob.asset_data.author='Deepu'
        me['npc_id']=self.name
        return ob

def loft(ob,rows,mat,n=64,steps=3,power=2.,warp=None,cap=True):
    """Rings of z, radius X, radius Y, centre X, centre Y. Sections run top down."""
    pts=[tuple(r)+(0,)*(5-len(r)) for r in rows]
    last=None
    for i in range((len(pts)-1)*steps+1):
        z,w,d,x,y=spline(pts,i/steps)
        ring=[]
        for j in range(n):
            a=TAU*j/n
            e=2/(power(z) if callable(power) else power)
            u,v=spow(cos(a),e),spow(sin(a),e)
            p=V((x+w*u,y+d*v,z))
            if warp:p=warp(p,a,u,v)
            ring.append(ob.point(p))
        block=mat(z) if callable(mat) else mat
        if last is not None:ob.bands(last,ring,block)
        elif cap:ob.face(ring,block,True,False)
        last=ring
    if cap:ob.face(last,block,False,False)

def ball(ob,c,r,mat,n=24,steps=14,power=2):
    rows=[]
    for i in range(steps+1):
        a=pi*(.006+.988*i/steps)
        rows.append((c[2]-spow(cos(a),2/power)*r[2],sin(a)**(2/power)*r[0],
                     sin(a)**(2/power)*r[1],c[0],c[1]))
    loft(ob,rows,mat,n,1,power)

def tube(ob,points,mat,r=1,n=10,steps=3,normal=(0,1,0),loop=False,flute=0,flat=False):
    """Sweep elliptical sections. Optional 4th,5th coordinates set independent half-width/depth."""
    pts=[(*p[:3],p[3] if len(p)>3 else r,p[4] if len(p)>4 else p[3] if len(p)>3 else r) for p in points]
    if loop:
        samples=[spline([pts[-1]]+pts+pts[:2],1+i/steps) for i in range(len(pts)*steps)]
    else:samples=[spline(pts,i/steps) for i in range((len(pts)-1)*steps+1)]
    prev=None
    for i,p in enumerate(samples):
        before=samples[i-1] if loop or i else p
        after=samples[(i+1)%len(samples)] if loop or i+1<len(samples) else p
        t=(V(after[:3])-V(before[:3])).normalized()
        axis=V(normal)
        if abs(t.dot(axis))>.99:axis=V((0,0,1)) if abs(t.z)<.9 else V((1,0,0))
        w=axis.cross(t).normalized()
        h=t.cross(w)
        ring=[]
        for j in range(n):
            a=TAU*j/n
            length=1+flute*(cos(13*a+.8*i/len(samples))+.44*sin(21*a-1.4*i/len(samples)))
            ring.append(ob.point(V(p[:3])+length*(w*cos(a)*max(.08,p[3])+h*sin(a)*max(.08,p[4]))))
        if prev:ob.bands(prev,ring,mat)
        elif not loop:ob.face(ring,mat,True,False)
        else:first=ring
        prev=ring
    if loop:ob.bands(prev,first,mat)
    else:ob.face(prev,mat,False,False)

def panel(ob,mat,c,size,bevel=4,rot=0,n=10,tilt=0):
    """Soft rectangular flap in the XZ plane, with rolled edges."""
    w,d,h=[s/2 for s in size]
    r=min(bevel,.99*w,.99*h)
    b=min(r,.9*d)
    A=Matrix.Rotation(radians(rot),3,'Y')@Matrix.Rotation(radians(tilt),3,'Z')
    last=None
    for y,off in [(-d,b),(-d+.29*b,.29*b),(-d+b,0),(d-b,0),(d-.29*b,.29*b),(d,b)]:
        row=[]
        for j in range(4):
            a=pi*.5*j
            x,z=(w-r)*(1 if j in (0,3) else -1),(h-r)*(1 if j<2 else -1)
            for k in range(n):
                v=a+k/(n-1)*pi*.5
                row.append(ob.point(V(c)+A@V((x+(r-off*.92)*cos(v),y,z+(r-off*.92)*sin(v)))))
        if last:ob.bands(last,row,mat,flip=True)
        else:ob.face(row,mat,soft=False)
        last=row
    ob.face(last,mat,True,False)

def ring(ob,center,ax,ay,r,m,segments=24,n=10):
    tube(ob,[V(center)+V(ax)*cos(j*TAU/segments)+V(ay)*sin(j*TAU/segments) for j in range(segments)],
         m,r,n,1,V(ax).cross(V(ay)).normalized(),True)
