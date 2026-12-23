"""Rebuild the original V5 atlas designs. Python + Pillow, offline. No film rendering."""
from pathlib import Path
import json
import random
from PIL import Image, ImageDraw, ImageColor

ROOT=Path(__file__).resolve().parents[1]/"template/outfits"
DESIGNS=[
    ("tide","Lagoon zip hoodie","049ace","023758","fff8dd"),
    ("cherry","Cherry campus jacket","df224d","800e2c","fff1ce"),
    ("saffron","Sunrise track jacket","ff9d0b","512949","fffde1"),
    ("pine","Pine trail hoodie","168664","103d41","fbd155"),
    ("orchid","Lilac varsity","9961cb","452765","ffe1c3"),
    ("cobalt","Night practice","255cd5","101e44","ecf86d"),
    ("mint","Mint trail hoodie","38bfaa","0d525a","fff8ee"),
    ("ember","Ember campus jacket","e64924","6b2430","fff7dd"),
    ("sea","Summer track jacket","1f78a5","103d68","ffce48")
]


def dye(base,k):
    return tuple(min(255,round(v*k)) for v in ImageColor.getrgb("#"+base))


def weave(im,key):
    rng=random.Random(key)
    pix=im.load()
    for y in range(im.height):
        for x in range(im.width):
            a,b,c,alpha=pix[x,y]
            if alpha:
                variation=rng.uniform(.935,1.06)+(.023 if (x+2*y)%4==0 else -.01)
                pix[x,y]=tuple(min(255,round(v*variation)) for v in (a,b,c))+(alpha,)


def design(index,key,title,col,trim,edge):
    folder=ROOT/key
    folder.mkdir(exist_ok=True)
    kind=index%3
    for pants in (False,True):
        im=Image.new("RGBA",(585,559))
        base=("233854","304060","181e32")[kind] if pants else col
        dark,bright=dye(base,.68),dye(base,1.28)
        accent,cream=dye(trim,1),dye(edge,1)
        for x in [19,85,151,217,308,374,440,506]:
            panel=Image.new("RGBA",(64,128))
            pen=ImageDraw.Draw(panel)
            stop=127 if pants else 100
            for y in range(stop+1):
                tone=.94-.17*y/128+.075*(1-abs(y-49)/80)
                fill=dye("fff0cd" if kind==1 and not pants else base,tone)
                pen.line((0,y,63,y),fill)
            if pants:
                for y in range(2,104,5):
                    pen.line((4,y,4,y+2),bright)
                pen.line((0,90,63,90),dark,2)
                pen.rectangle((0,102,63,127),accent)
                pen.rectangle((0,120,63,127),(251,243,222))
                if x in (217,308):
                    for y in (106,111,116):
                        pen.line((18,y,46,y),cream,2)
                elif x in (19,506):
                    pen.polygon([(8,113),(32,108),(48,109),(32,113)],cream)
            else:
                for y in (82,93):
                    pen.rectangle((0,y,63,y+7),accent)
                    pen.line((0,y+2,63,y+2),cream,2)
                if kind==2:
                    pen.rectangle((18,0,28,81),cream)
                if kind==1:
                    pen.rectangle((0,27,63,35),dye(col,1))
                    pen.rectangle((0,39,63,42),dye(col,1))
            im.paste(panel,(x,355))
            if x in (217,308):
                im.paste(panel.getpixel((10,0)),(x,289,x+64,353))
                if pants:
                    im.paste(dark,(x,485,x+64,549))
        if not pants:
            for x,y,w,h in ((231,74,128,128),(165,74,64,128),(361,74,64,128),(427,74,128,128),
                            (231,8,128,64),(231,204,128,64)):
                panel=Image.new("RGBA",(w,h))
                pen=ImageDraw.Draw(panel)
                for j in range(h):
                    pen.line((0,j,w,j),dye(col,1.05-.19*j/h))
                if h==128:
                    pen.rectangle((0,115,w,127),dark)
                    for j in range(1,w,3):
                        pen.line((j,116,j,127),dye(col,.8))
                    if kind!=0:
                        pen.line((0,120,w,120),cream,2)
                if x==231 and h==128:
                    pen.polygon([(40,0),(88,0),(64,34)],cream)
                    pen.polygon([(47,0),(81,0),(64,15)],(0,0,0,0))
                    pen.line((64,34,64,115),accent,4)
                    if kind==0:
                        pen.line((64,35,64,115),cream,1)
                        pen.rectangle((61,30,67,39),cream)
                    for sign in (-1,1):
                        xx=64+sign*41
                        pen.line((xx,75,xx-sign*17,102),dark,6)
                        pen.line((xx,75,xx-sign*17,102),bright,1)
                        pen.line((64+sign*23,0,64,34),accent,3)
                        if kind==0:
                            xx=64+sign*24
                            pen.ellipse((xx-3,17,xx+3,23),accent)
                            pen.line((xx,20,xx-sign*3,65),cream,3)
                            pen.line((xx-sign*3,61,xx-sign*3,67),accent,3)
                        elif kind==1:
                            for j in range(38,115,18):
                                pen.ellipse((62,j,66,j+4),cream)
                        else:
                            pen.line((0,63,127,63),accent,11)
                            pen.line((0,62,127,62),cream,2)
                    pen.polygon([(100,32),(114,40),(100,48),(86,40)],accent)
                    pen.polygon([(93,40),(99,42),(108,36),(101,45)],cream)
                im.paste(panel,(x,y))
        weave(im,key)
        im.save(folder/("pants.webp" if pants else "shirt.webp"),lossless=True)
    entry=dict(id=key,name=title,tags="studio5 original casual sports")
    (folder/"outfit.json").write_text(json.dumps(dict(entry,files=dict(shirt="shirt.webp",pants="pants.webp")),indent=2))
    return entry


if __name__=="__main__":
    path=ROOT/"catalog.json"
    rows=[i for i in json.loads(path.read_text()) if i["id"] not in {d[0] for d in DESIGNS}]
    rows.extend(design(i,*d) for i,d in enumerate(DESIGNS))
    path.write_text(json.dumps(rows,indent=1,ensure_ascii=False)+"\n")
