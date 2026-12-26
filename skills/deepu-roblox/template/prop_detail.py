"""Close-up geometry. All measurements are local to the existing hand sockets."""
from math import cos, sin, pi, tau, sqrt

import bpy
from mathutils import Vector
from stage import obj, box, oval, material
from interaction import BALL_MOUNT

BALL_RADIUS=.2115


def mesh(parent,name,at,vertices,faces,color,finish):
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    for poly in data.polygons:poly.use_smooth=True
    data.materials.append(material(color,finish))
    return obj(parent,name,at,data)


def lathe(parent,name,at,profile,color,finish,lobes=0):
    """Turn the outside from base to rim, then the inside back to its floor."""
    vertices,faces,previous=[],[],[]
    steps=64
    for radius,z in profile:
        ring=[]
        for j in range(steps if radius else 1):
            phi=tau*j/steps
            r=radius*(1+lobes*cos(5*phi))
            ring.append(len(vertices))
            vertices.append((r*cos(phi),r*sin(phi),z))
        if previous:
            for j in range(steps):
                i=(j+1)%steps
                a=[previous[0]] if len(previous)==1 else [previous[j],previous[i]]
                b=[ring[0]] if len(ring)==1 else [ring[i],ring[j]]
                faces.append(a+b)
        previous=ring
    return mesh(parent,name,at,vertices,faces,color,finish)


def loop(parent,name,path,width,color,finish,closed=True):
    """Sweep a round section along a seam, handle or ribbon."""
    points=list(map(Vector,path))
    vertices,faces=[],[]
    n=len(points)
    for i,point in enumerate(points):
        a=points[i-1] if i or closed else point
        b=points[(i+1)%n] if i+1<n or closed else point
        tangent=(b-a).normalized()
        normal=(point-tangent*point.dot(tangent)).normalized()
        cross=tangent.cross(normal)
        for j in range(10):
            phi=tau*j/10
            vertices.append(tuple(point+width*(cos(phi)*normal+sin(phi)*cross)))
            if i+1<n or closed:
                k=(i+1)%n
                h=(j+1)%10
                faces.append((10*i+j,10*i+h,10*k+h,10*k+j))
    return mesh(parent,name,(0,0,0),vertices,faces,color,finish)


def ball(parent,color):
    # Spin around the centre of the ball. The grip and the flight path retain
    # their original origin, so the seam cannot drag the ball off its trajectory.
    pivot=obj(parent,'Ball spin',BALL_MOUNT)
    r=BALL_RADIUS
    profile=[(0,-r)]+[(r*sin(i*pi/40),-r*cos(i*pi/40)) for i in range(1,40)]+[(0,r)]
    lathe(pivot,'Ball',(0,0,0),profile,color,'leather')
    for j in range(4):
        path=[]
        for i in range(112):
            a=tau*i/112
            if j==0:v=(cos(a),sin(a),0)
            elif j==1:v=(0,cos(a),sin(a))
            else:
                x=(.45+.19*cos(2*a))*(1 if j==2 else -1)
                d=sqrt(1-x*x)
                v=(x,d*cos(a),d*sin(a))
            path.append(tuple((r-.0029)*k for k in v))
        loop(pivot,'Ball channel',path,.0037,'352a28','rubber')


def sling(parent,color):
    """Keep a wrapped parcel below both hands during a handoff."""
    box(parent,'Carrying handle',(0,0,.013),(.066,.066,.71),'835132',.012,'wood',(0,90,0),'cyl')
    for sign in (-1,1):
        box(parent,'Handle ferrule',(sign*.336,0,.013),(.073,.073,.028),'bc9145',.006,'metal',(0,90,0),'cyl')
        for side in (-1,1):
            cord=[(sign*(.332-.171*u),side*.145*u-.025*u,.015-.263*u-.021*sin(pi*u))
                  for u in (j/12 for j in range(13))]
            loop(parent,'Woven cord',cord,.0095,color,'linen',closed=False)


def cup(parent,color,side=None,yaw=0):
    # A recessed drink, turned lip, hollow well, foot ring and a curved handle.
    at=(0,-.151,0)
    lathe(parent,'Cup',at,[(0,-.062),(.083,-.062),(.091,-.0785),(.116,-.0785),
          (.119,-.066),(.128,-.062),(.14,-.043),(.147,.029),(.16,.265),(.164,.301),
          (.162,.31),(.156,.314),(.15,.31),(.148,.302),(.13,.015),(.123,-.023),
          (.104,-.039),(0,-.039)],color,'ceramic')
    lathe(parent,'Tea',at,[(0,.268),(.144,.268),(.146,.277),(.144,.274),
          (.141,.273),(0,.273)],'844224','glass')
    lip=obj(parent,'Glazed edge',(0,-.151,.309))
    loop(lip,'Rim',[(.156*cos(tau*j/80),.156*sin(tau*j/80),0) for j in range(80)],
         .006,'fff4df','ceramic')
    if side:
        grip=obj(parent,'Handle base',at,rot=(0,0,yaw))
        path=[(side*(.128+.15*sin(pi*j/32)),.069*sin(pi*j/32),.128+.108*cos(pi*j/32)) for j in range(33)]
    else:
        grip=obj(parent,'Handle base',(0,-.016,.12))
        path=[(0,.089*sin(pi*j/32),.094*cos(pi*j/32)) for j in range(33)]
    loop(grip,'Handle',path,.018,color,'ceramic',closed=False)


def apple(parent,color):
    at=(0,-.118,.113)
    lathe(parent,'Apple',at,[(0,-.146),(.042,-.1615),(.067,-.157),(.097,-.139),
          (.125,-.104),(.153,-.049),(.166,.016),(.165,.069),(.15,.113),
          (.122,.145),(.093,.158),(.069,.16),(.047,.15),(.026,.132),
          (.013,.12),(0,.117)],color,'fruit',lobes=.027)
    box(parent,'Stalk',(.007,-.12,.28),(.022,.024,.107),'6c4329',.006,'wood',(4,12,0),'cyl')
    oval(parent,'Leaf',(.065,-.12,.319),(.137,.066,.023),'479e42','foliage',(18,-17,9))


def book(parent,color):
    for y in (-.106,-.234):
        box(parent,'Book cover',(0,y,.12),(.46,.024,.55),color,.009,'linen')
    box(parent,'Cloth spine',(-.21,-.17,.12),(.043,.149,.55),color,.019,'linen')
    box(parent,'Pages',(.012,-.17,.12),(.414,.11,.513),'f8eacb',.004,'paper')
    for i in range(1,8):
        box(parent,'Page section',(.013,-.225+i*.01375,.12),(.414,.0012,.514),
            'c3a983',.0004,'paper')
    for z in (-.081,-.052,.292,.321):
        box(parent,'Gold tooling',(-.21,-.17,z),(.045,.151,.006),'bd8d46',.002,'metal')
    box(parent,'Label',(.015,-.249,.212),(.26,.007,.101),'fff1cf',.003,'paper')
    box(parent,'Bookmark',(.121,-.174,.38),(.034,.002,.072),'1c7374',.0008,'linen')
