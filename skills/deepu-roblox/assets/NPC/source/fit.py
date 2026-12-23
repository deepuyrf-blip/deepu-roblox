"""Geometric visibility and joint probes. No pictures are rendered."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import radians,tan
sys.path.insert(0,str(Path(__file__).resolve().parent))
from npc import LIBRARY

def tree(me,matrix=None):
    return BVHTree.FromPolygons([matrix@v.co if matrix else v.co for v in me.vertices],
                                [p.vertices[:] for p in me.polygons])
def library_test():
    bpy.ops.wm.open_mainfile(filepath=str(LIBRARY))
    skull=bpy.data.meshes['Head']
    for i in range(1,11):
        h=tree(bpy.data.meshes['Hair.%02d'%i])
        eyes=[(x*.002,-.286,-z*.002) for x in (-65,-55,-45,45,55,65) for z in (-16,-8,0)]
        blocked=[sum(h.ray_cast(p,(tan(radians(a)),-1,0))[0] is not None for p in eyes) for a in (-27,0,27)]
        top=[v for v in skull.vertices if v.co.z>.239]
        scalp=[v for v in top if h.ray_cast(v.co,v.normal)[0] is None]
        print('Hair',i,'eye samples blocked',blocked,'of',len(eyes),'crown exposure',len(scalp),'of',len(top))
        assert not any(blocked) and not scalp
    for i in range(1,11):
        me=bpy.data.meshes['Eyes.%02d'%i]
        for c in ('Iris','Glint','Pupil','Sclera'):
            faces=[p for p in me.polygons if me.materials[p.material_index]['npc_channel']==c]
            assert not faces or sum(p.normal.y<0 for p in faces)>.96*len(faces)

def character_test(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    dg=bpy.context.evaluated_depsgraph_get()
    parts=[o.evaluated_get(dg) for o in rig.children if not o.hide_render]
    geo={o.name:tree(o.data,o.matrix_world) for o in parts}
    def collision(a,b):
        return any(geo[o.name].overlap(geo[p.name]) for o in parts if o.name.startswith(a)
                   for p in parts if p.name.startswith(b))
    missing=[]
    for pair in [('Torso','Neck'),('Head','Neck'),('Torso','Shoulder'),('Shoulder','UpperArm'),
                 ('UpperArm','Elbow'),('Elbow','Forearm'),('Forearm','Wrist'),('Wrist','Hand.'),
                 ('Torso','Shorts'),('Shorts','ShortLeg'),('ShortLeg','Thigh'),('Knee','Shin'),('Shin','Foot')]:
        if not collision(*pair):missing.append(pair)
    print('No surface crossing:',missing,flush=True)
    assert not missing
    shirt=next(o for o in parts if o.data['npc_id']=='Torso')
    belt=next(o for o in parts if o.data['npc_id']=='Shorts')
    waistband=[belt.matrix_world@v.co for v in belt.data.vertices if (belt.matrix_world@v.co).z>.864]
    assert len(waistband)>1000
    for a in (-20,0,20):
        ray=(tan(radians(a)),-1,.10)
        count=sum(geo[shirt.name].ray_cast(p,ray)[0] is None for p in waistband)
        print('Waistband through shirt:',a,'degrees',count,'of',len(waistband))
        assert not count
    for sign in (-1,1):
        sampled=[]
        for z in range(53,103,2):
            for x in range(-35,36,2):
                distances=[]
                for ob in parts:
                    if not ob.name.startswith(('ShortLeg','Thigh','Torso','Shorts','Waist')):continue
                    pos=geo[ob.name].ray_cast((x*.01,-sign,z*.01),(0,sign,0),2)[0]
                    if pos is not None:distances.append((pos.y*sign,ob.data['npc_id']))
                if distances and min(distances)[1] in ('Thigh','Waist'):sampled.append((x,z))
        print('Skin through fabric',sign,len(sampled),'at',sampled[:8],flush=True)
        assert not sampled

if __name__=='__main__':
    library_test()
    character_test(LIBRARY.parent/'Characters/NPC-01.blend')
