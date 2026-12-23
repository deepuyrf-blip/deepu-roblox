"""Read only Blender and glTF inspection. Tests attachment, material visibility and identity."""
from pathlib import Path
import json,sys,hashlib,struct
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from forms import xyz,paper
ROOT=HERE.parent
def check(name,entry):
    blend=ROOT/'Blender'/(name+'.blend')
    assert hashlib.sha256(blend.read_bytes()).hexdigest()==entry['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Deepu.D']
    assert rig['avatar']==name and not bpy.data.libraries and not bpy.data.texts
    shared=hashlib.sha256()
    d=hashlib.sha256()
    mesh=sorted((o for o in bpy.data.objects if o.type=='MESH'),key=lambda o:o.name)
    trees=[];keys=set();nv=0;npoles=0;floor=[]
    for o in mesh:
        me=o.data
        assert o.parent==rig and o.modifiers[0].object==rig
        assert not me.validate() and all(abs(sum(g.weight for g in v.groups)-1)<.0001 for v in me.vertices)
        if me.shape_keys:keys.update(k.name for k in me.shape_keys.key_blocks)
        pos=np.empty(len(me.vertices)*3,dtype=np.float32)
        me.vertices.foreach_get('co',pos)
        assert np.isfinite(pos).all()
        if o.name.startswith(('Gold','Face','Hair','Hand')):
            shared.update(o.name.encode()+pos.tobytes())
        if o.name.startswith('Gold'):
            d.update(o.name.encode()+pos.tobytes())
        if o.name.startswith('Sneaker'):floor.append(float(min(pos[2::3])))
        nv+=len(me.vertices);npoles+=len(me.polygons)
        trees.append((BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get()),me))
    def probe(x,z,details=False):
        hits=[]
        for tree,me in trees:
            v,n,i,dist=tree.ray_cast(xyz((x,500,z)),(0,1,0))
            if v is not None:
                hits.append((round(paper(v).y,2),me.materials[me.polygons[i].material_index].name,round(-n.y,2),me.name))
        hits.sort(reverse=True)
        if details:return hits
        return hits[0][1] if hits else '-'
    points=[(-41,247),(41,247),(-38,236),(44,236),(-55,202),(55,202),(0,316),(0,332),(0,346),
            (-91,146),(-120,195),(-34,591),(36,591),(0,547),(0,633),(0,591),(0,522)]
    values=[probe(x,z) for x,z in points]
    chain=[probe(x*s,z) for x,z in [(0,513),(22,509),(43,497),(63,478),(80,453),(94,419)] for s in [-1,1]]
    assert values[:15]==['Espresso']*2+['Glint']*2+['Brow']*2+['Enamel','Smile','Tongue']+['Cyan']*2+['Stamp']*4
    assert values[15] not in {'Stamp','Bullion','Edge','Shadow','-'} and values[16]=='Bullion'
    assert all(v=='Bullion' for v in chain)
    to_check=[(0,432),(16,536),(0,718),(108,646),(-60,596),(100,481),(175,549),(285,580),(352,662),(106,925),(179,1130),(208,1390)]
    normals=[(p,probe(*p,True)[0][:3]) for p in to_check if probe(*p,True)]
    if '--verbose' in sys.argv:
        print(name,'probes',values,'chain',chain,'panels',normals,flush=True)
        for p in [(-45,203),(0,313),(0,523),(81,453),(93,419),(0,591),(155,548),(0,676),(0,785),(0,842),(0,902)]:print(p,probe(*p,True)[:3])
    glb=ROOT/'Mobile'/(name+'.glb')
    raw=glb.read_bytes()
    assert raw[:4]==b'glTF' and struct.unpack_from('<I',raw,8)[0]==len(raw)
    gltf=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
    assert len(gltf['skins'])==1 and len(gltf['skins'][0]['joints'])>=len(rig.data.bones)-1
    assert len(gltf['meshes'])==len(mesh)
    assert all('uri' not in b for b in gltf['buffers'])
    assert min(floor)>-.0001 and max(floor)<.0001
    assert set(index['rig']['morphs'].values())<=keys
    return dict(id=name,vertices=nv,faces=npoles,bones=len(rig.data.bones),shapes=len(keys)-1,feet=floor,
                identity=shared.hexdigest(),necklace=d.hexdigest(),probes=values,chain=chain,
                glb_sha256=hashlib.sha256(raw).hexdigest())

index=json.loads((ROOT/'index.json').read_text())
selected=[k for k in index['avatars'] if k in sys.argv] or list(index['avatars'])
report=[check(k,index['avatars'][k]) for k in selected]
print([(r['id'],r['vertices'],r['bones'],r['shapes'],r['identity'][:9],r['necklace'][:9]) for r in report])
if len(report)==5:
    (ROOT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
    assert len({r['necklace'] for r in report})==len({r['identity'] for r in report})==1
