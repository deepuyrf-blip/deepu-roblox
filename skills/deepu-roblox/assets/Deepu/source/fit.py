"""Clothing fitting probes. Reports any underlayer visible through a closed garment."""
from pathlib import Path
import bpy,sys,collections
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forms import xyz
errors=[]
for name,last in [('teal',861),('varsity',827),('street',889),('racer',836),('royal',985)]:
    bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).resolve().parents[1]/'Blender'/f'deepu-{name}.blend'),load_ui=False)
    objects=[(o.name,BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())) for o in bpy.data.objects if o.type=='MESH']
    for side in (1,-1):
        hits=collections.defaultdict(list)
        for z in range(462,last,8):
            for x in range(-190,192,7):
                if side==1 and name in ('teal','varsity') and abs(x)<134:continue
                start=xyz((x,500*side,z))
                first=min(((t,o) for o,tree in objects if (t:=tree.ray_cast(start,(0,side,0))[3]) is not None),default=(-1,'void'))
                if first[1].startswith(('Torso | neck','Trouser','void')):hits[first[1]].append((x,z))
        print(name,side,[(key,len(pts),min(abs(p[0]) for p in pts),max(abs(p[0]) for p in pts),
                        min(p[1] for p in pts),max(p[1] for p in pts)) for key,pts in hits.items()])
        if hits:errors.append((name,side))
assert not errors,errors
