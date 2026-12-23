"""Search locally: python3 library.py [text]. Use --check for all linked data."""
from pathlib import Path
import json
import sys
from direct import load, require
from appearance import EXPRESSIONS,ALIASES,COMPLEMENTS,garments

ROOT=Path(__file__).resolve().parent


def catalog():
    outfits=load(ROOT/"outfits/catalog.json")
    faces=EXPRESSIONS
    sets=load(ROOT/"kits/index.json")
    rows=[]
    import deepu
    for key,entry in deepu.catalog().items():
        rows.append(('avatar',key,entry['title']+' · Deepu D · rigged',[ROOT/entry['file']]))
    import npc
    rows.extend(('npc_part',k,'Deepu NPC · neutral Blender mesh',[npc.LIBRARY]) for k in npc.catalog())
    for x in outfits:
        folder=ROOT/"outfits"/x["id"]
        layers=load(folder/"outfit.json")["files"]
        coverage=" + ".join(sorted(layers))
        if x['id'] in COMPLEMENTS:coverage+="; paired with "+COMPLEMENTS[x['id']]
        rows.append(("wardrobe",x["id"],x["name"]+" · "+coverage+" · "+x.get("tags",""),[folder/y for y in layers.values()]))
    rows.extend(('npc_hair',str(i),name,[npc.LIBRARY]) for i,name in enumerate(npc.STYLES,1))
    rows.extend(('face',k,'rig expression',[ROOT/'appearance.py']) for k in faces)
    rows.extend(('face_alias',k,'same as '+v,[ROOT/'appearance.py']) for k,v in ALIASES.items())
    rows.extend(("asset",item["file"],item["title"],[ROOT/item["file"]]) for item in sets.values())
    rows.extend(("vehicle",f.relative_to(ROOT).as_posix(),f.stem,[f]) for f in sorted((ROOT/"vehicles").rglob("*.glb")))
    rows.extend(("surface",f.stem,"base + normal",[f,f.with_name(f.stem+"_n.jpg")])
                for f in sorted((ROOT/"textures").glob("*.jpg")) if not f.stem.endswith("_n"))
    return rows


def check():
    from collections import Counter
    from PIL import Image
    rows=catalog()
    import npc
    npc.verify()
    for typ,k,name,paths in rows:
        require(paths and all(p.is_file() for p in paths),f"Missing {typ} {k}: {paths}")
        if typ=='wardrobe':require(all((ROOT/p).is_file() for p in garments(k).values()),k)
        if typ=='avatar':
            from deepu import resolve
            resolve({'avatar':k})
        for p in paths:
            if p.suffix==".glb":
                raw=p.read_bytes()
                require(raw[:4]==b"glTF" and int.from_bytes(raw[8:12],"little")==len(raw),f"Bad container: {p}")
                require(json.loads(raw[20:20+int.from_bytes(raw[12:16],"little")])["meshes"],str(p))
            if p.suffix==".gltf":
                obj=load(p)
                for item in obj.get("buffers",[])+obj.get("images",[]):
                    uri=item.get("uri","")
                    if uri and not uri.startswith("data:"):
                        require((p.parent/uri).is_file(),str(p)+" missing "+uri)
    for folder in ["outfits","textures"]:
        for p in (ROOT/folder).rglob("*"):
            if p.suffix in (".webp",".png",".jpg"):
                with Image.open(p) as image:
                    image.load()
                    if p.suffix==".webp":
                        require(image.size==(585,559),str(p))
    print(dict(Counter(r[0] for r in rows)))


if __name__=="__main__":
    query=" ".join(sys.argv[1:]).lower()
    if query=="--check":
        check()
    else:
        for typ,k,name,files in catalog():
            if query in f"{typ} {k} {name}".lower():
                print(typ,k,name)
