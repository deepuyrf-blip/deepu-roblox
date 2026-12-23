"""Final collar and sleeve clearances, applied before export or to the earlier comparison scene."""
from mathutils import Vector
from math import sin,cos,pi
def fit(rig):
    if rig.get('finish_fit'):return
    look=rig['avatar'].split('-')[-1]
    for ob in rig.children_recursive:
        if ob.type!='MESH':continue
        if look in ('street','royal','racer') and ob.name.startswith('Torso | neck'):
            for v in ob.data.vertices:
                z=1520-v.co.z/.00154
                t=min(1,max(0,(z-394)/24),max(0,(524-z)/58))
                v.co.y*=1-.22*t
        if ob.name.startswith('Sleeve | '):
            s=1 if ob.name.startswith('Sleeve | L') else -1
            axis=Vector((s*.379,.145,.914)).normalized()
            origin=Vector((s*268,0,485))
            for v in ob.data.vertices:
                if v.index<5696:continue
                p=Vector((v.co.x/.00154,-v.co.y/.00154,1520-v.co.z/.00154))
                t=axis.dot(p-origin)
                if t<270:continue
                c=origin+axis*t
                if v.index<6976:
                    factor=1-.135*min(1,max(0,(302-t)/12))
                elif look in ('royal','varsity','racer') and t>280:
                    factor=.94 if t<308 else 1.052
                else:continue
                p=c+(p-c)*factor
                v.co=(p.x*.00154,-p.y*.00154,(1520-p.z)*.00154)
        ob.data.update()
    rig['finish_fit']=1
