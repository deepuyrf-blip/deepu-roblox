"""Make the all-in-one mobile photo viewer from the original PNGs, using Pillow."""
from base64 import b64encode
from html import escape
from io import BytesIO
from pathlib import Path
import json
import sys
from PIL import Image

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'template'))
import npc
from lead import LOOKS

ASSETS=BASE/'assets'
HEADER="""<!doctype html>
<html lang="hi-Latn"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Deepu D · 6.3 | Phone gallery</title><style>
*{box-sizing:border-box}html{background:#0a101b;color:#f4f7ff;font:16px/1.5 system-ui,sans-serif;scroll-padding-top:60px}
body{max-width:1060px;margin:auto;padding:28px clamp(14px,4vw,40px) 52px}
header small{font-weight:700;color:#77e7d8;letter-spacing:2px}
h1,h2{line-height:1.12;letter-spacing:-.04em;margin:8px 0}h1{font-size:clamp(44px,7vw,76px)}h2{font-size:26px;margin-top:32px}
em{color:#ffd376;font-style:normal}p{margin:8px 0 18px;color:#c6d0e0;max-width:64ch}a{color:#8af1df;text-underline-offset:3px}
nav{position:sticky;top:0;z-index:1;display:flex;gap:20px;overflow:auto;white-space:nowrap;background:#0a101bf7;
border-block:1px solid #34445b;scrollbar-width:thin}nav a{padding-block:12px;text-decoration:none;font-weight:650}
section{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin:14px 0 20px}
article{position:relative;min-width:0}label{display:block;cursor:zoom-in;background:#182438;border-radius:14px;overflow:hidden}
input{position:absolute;width:1px;height:1px;opacity:0}input:focus-visible+label{outline:3px solid #ffc75c}
img{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:contain;background:#dee1e5}
.hero img{aspect-ratio:9/16}.actors img{aspect-ratio:27/40}
b{display:block;padding:9px 10px 10px;font-size:14px;line-height:1.35;overflow-wrap:anywhere}
input:checked+label{cursor:zoom-out;position:fixed;inset:0;z-index:3;background:#050912f7;display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:0}
input:checked+label img{width:100%;height:80vh;background:none}
input:checked+label b{font-size:16px}input:checked+label b::after{content:"  ·  Band karo ×";color:#8af1df}
body:has(input:checked){overflow:hidden}
@media(max-width:780px){section{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:520px){section{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}p{font-size:15px}}
</style></head><body id="top"><header><small>AST BLENDER STUDIO &nbsp; / &nbsp; 6.3</small>
<h1>Deepu <em>D</em></h1><p>5 outfits · 10 NPCs · 65 parts<br>Ye model ki reference photos hain. Natural scene ki lighting Blender mein lagti hai. Photo badi karne ke liye tap karo.</p></header>
<nav><a href="#hero">Deepu</a><a href="#actors">NPCs</a><a href="#faces">Faces</a><a href="#hair">Hair</a><a href="#eyes">Eyes</a><a href="#nose">Nose</a><a href="#mouth">Mouth</a><a href="#body">Body</a><a href="#hand">Hands</a></nav>"""

def main():
    page=[HEADER]
    seen=set()
    def card(file,title):
        assert file not in seen,file
        seen.add(file)
        with Image.open(ASSETS/file) as image:
            image.thumbnail((820,1280),Image.Resampling.LANCZOS)
            if image.mode=='RGBA':
                bg=Image.new('RGB',image.size,'#dee1e5')
                bg.paste(image,(0,0),image.getchannel('A'))
                image=bg
            buf=BytesIO()
            image.convert('RGB').save(buf,format='JPEG',quality=87,optimize=True)
        data=b64encode(buf.getvalue()).decode('ascii')
        i=len(seen)
        page.append(f'<article><input type="checkbox" id="p{i}"><label for="p{i}">'
                    f'<img loading="lazy" alt="" src="data:image/jpeg;base64,{data}"><b>{escape(title)}</b></label></article>')
    def group(key,title,note=''):
        page.append(f'<h2 id="{key}">{title}</h2>'+ (f'<p>{note}</p>' if note else '') +f'<section class="{key}">')
    group('hero','Deepu ke 5 looks','Har nayi video mein agla outfit. Chehra, cyan streak aur gold D locket same rehte hain.')
    for i,(key,title) in enumerate(zip(LOOKS,('Teal bomber','Cherry varsity','Mango hoodie','Cobalt racer','Royal sherwani')),1):
        card('Deepu/PNG/'+key[6:]+'.png',f'{i:02} · {title}')
    card('Deepu/PNG/detail.png','Gold D locket')
    page.append('</section>')
    group('actors','10 NPCs','Master files grey hain. Video ke scene mein har actor ko apne colours milte hain.')
    for i,title in enumerate(npc.STYLES,1):card(f'NPC/PNG/N{i:02}.png',f'{i:02} · {title}')
    page.append('</section>')
    group('faces','Face details')
    for i in range(1,11):card(f'NPC/PNG/F{i:02}.png',f'NPC-{i:02}')
    page.append('</section><h2>65 editable parts</h2><p>Ye pehle ki GPU photos ke close-ups hain. Chhupe joints ke liye unki jagah aur left hand ke liye mirrored photo dikhayi hai. Har ID ki apni Blender file complete ZIP mein hai.</p>')
    refs=json.loads((ASSETS/'NPC/references.json').read_text(encoding='utf8'))
    keys=('Hair','Eyes','Nose','Mouth','Body','Hand')
    for key,label in zip(keys,('Hair','Eyes + brows','Nose','Mouth','Body','Hands')):
        group(key.lower(),label)
        for name,ref in refs.items():
            prefix=name.split('.')[0]
            if (prefix if prefix in keys else 'Body')==key:card('NPC/'+ref['preview'],name)
        if key=='Hand':card('NPC/PNG/palms.png','Open · Fist · Point')
        page.append('</section>')
    assert len(seen)==92
    page.append('<p>Yeh phone gallery hai. Original PNGs, rigs, 3D files aur example scene poori skill ZIP ke <b style="display:inline;padding:0">assets/</b> folder mein hain.</p><a href="#top">↑ Deepu D</a></body></html>')
    dest=ASSETS/'Deepu-6.3-Phone.html'
    dest.write_text('\n'.join(page)+'\n',encoding='utf8')
    print(len(seen),'previews in',dest.name,dest.stat().st_size,'bytes')

if __name__=='__main__':main()
