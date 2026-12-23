"""Prepare offline reference crops from the included GPU photographs (no Blender render)."""
import json
from pathlib import Path
from PIL import Image,ImageOps

ROOT=Path(__file__).resolve().parents[1]/'assets'/'NPC'
# Landmarks in 300px square copies of each photo. Do not assume identical camera framing.
# Left/right eye center, nose center and mouth center vary with the pose and silhouette.
FACE=[
    (142,145,144,174,143,199), (163,145,163,180,162,204), (143,144,142,176,141,201),
    (161,146,163,177,164,208), (142,147,142,178,141,204), (207,146,208,174,206,196),
    (143,134,141,167,139,194), (162,144,162,178,164,204), (143,143,144,173,147,203),
    (152,145,153,178,153,207)]
# Hidden connectors use the actual attachment region, with context from the garment.
BODY={
    'Head':(240,184,240),'Ear.R':(160,193,63),'Ear.L':(337,182,63),
    'Neck':(247,259,106),'Waist':(247,456,139),'Shoulder':(117,286,105),
    'UpperArm':(111,328,119),'Elbow':(104,379,91),'Forearm':(97,413,97),
    'Wrist':(91,449,87),'Torso':(248,359,238),'Shorts':(250,482,222),
    'Thigh':(196,535,131),'Knee':(196,562,114),'Shin':(197,597,112),
    'ShortLeg.R':(190,510,127),'ShortLeg.L':(301,510,127),
    'Foot.R':(186,652,137),'Foot.L':(304,652,137)}

def crop(name):
    group,*args=name.split('.')
    if group in ('Hair','Eyes','Nose','Mouth'):
        ex,ey,nx,ny,mx,my=FACE[int(args[0])-1]
        box={'Hair':(150,150,300,300),'Eyes':(ex,ey,153,66),
             'Nose':(nx,ny,53,38),'Mouth':(mx,my,92,46)}[group]
        return 'F'+args[0],300,box,False
    if group=='Hand':
        x={'Open':106,'Fist':308,'Point':504}[args[0]]
        return 'palms',600,(x,100,189,189),args[1]=='L'
    x,y,w=BODY[name]
    return 'N01',500,(x,y,w,w),False

def main():
    info=json.loads((ROOT/'index.json').read_text())['parts']
    out=ROOT/'Parts'
    out.mkdir(exist_ok=True)
    refs={}
    for name in info:
        src,width,(x,y,w,h),mirror=crop(name)
        with Image.open(ROOT/'PNG'/(src+'.png')) as photo:
            k=photo.width/width
            bounds=[round(n*k) for n in (x-w/2,y-h/2,x+w/2,y+h/2)]
            assert 0<=bounds[0]<bounds[2]<=photo.width and 0<=bounds[1]<bounds[3]<=photo.height
            picture=photo.crop(bounds)
            if mirror:picture=ImageOps.mirror(picture)
            picture.thumbnail((720,720),Image.Resampling.LANCZOS)
            picture.save(out/(name+'.png'),optimize=True)
            refs[name]=dict(source='PNG/'+src+'.png',crop_pixels=bounds,mirrored=mirror,
                            preview='Parts/'+name+'.png',mesh='Parts/'+name+'.blend')
    (ROOT/'references.json').write_text(json.dumps(refs,indent=2)+'\n')
    print('Prepared',len(refs),'part references from the original PNGs')

if __name__=='__main__':main()
