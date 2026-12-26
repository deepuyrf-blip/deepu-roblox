"""Build a static, phone-friendly gallery. All links work directly after extraction."""
import json
from html import escape
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
sys.path.insert(0,str(ROOT/'template'))
import npc
from lead import LOOKS

HEAD="""<!doctype html>
<html lang="hi-Latn"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Deepu D · AST Studio 6.4</title>
<style>
*{box-sizing:border-box}html{color-scheme:dark;scroll-padding-top:66px}
body{margin:0;background:#0c121d;color:#f7fbff;font:16px/1.5 system-ui,sans-serif}
main,header,nav,footer{max-width:1100px;margin:auto;padding:0 4vw}header{padding-top:26px}
header b,small{color:#65e7da;letter-spacing:1.7px;font-size:12px;font-weight:750}
h1,h2{line-height:1.15;letter-spacing:-.04em;margin:.3em 0}h1{font-size:clamp(38px,6vw,72px)}
h2{font-size:clamp(24px,3vw,36px);margin-top:32px}em{color:#ffc658;font-style:normal}
p{margin:8px 0 18px;color:#c3cede;max-width:69ch}a{color:#87eee2;text-underline-offset:3px}
nav{display:flex;gap:22px;overflow:auto;white-space:nowrap;background:#0c121dfa;position:sticky;top:0;z-index:2;
border-block:1px solid #2b3b4e;scrollbar-width:thin}nav a{padding:12px 0;font-weight:650;text-decoration:none}
article{min-width:0;background:#192231;border-radius:13px;overflow:hidden;padding-bottom:8px}
.grid{display:grid;gap:14px;grid-template-columns:repeat(5,minmax(0,1fr));margin:18px 0}
img{width:100%;display:block;aspect-ratio:1;object-fit:contain;background:#e1e1e1}
.hero img{aspect-ratio:9/16}.actor img{aspect-ratio:27/40}
article b{display:block;padding:8px 10px 0;font-size:15px;overflow-wrap:anywhere}
article small{display:block;padding:2px 10px 0;font-size:11px;letter-spacing:.4px;font-weight:500;color:#b5c5d8}
article div{display:flex;flex-wrap:wrap}article div a{padding:7px 8px 4px 10px;font-size:14px}
footer{padding-block:25px}a:focus-visible{outline:2px solid #ffc658;outline-offset:-2px}
@media(max-width:840px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:530px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}}
</style><body id="top"><header>
<b>AST BLENDER STUDIO &nbsp; / &nbsp; 6.4 NATURAL</b><h1>Deepu <em>D</em></h1>
<p><a href="Word-Shots-6.4.blend">Har word ka alag shot · 5 sec · BLEND</a><br>
13 cameras, ek moving drone shot aur 8 effects. <a href="../word-shots.md">Frame guide</a></p>
<p>5 looks · 10 NPCs · 65 parts<br>Photo pe tap karke zoom karo. Blender ke liye BLEND, phone ke 3D viewer ke liye GLB kholo.</p>
<p><a href="Motion-6.3.blend">Motion FX · 5 sec · BLEND</a> &nbsp; <a href="Studio-6.3.blend">Group photo · BLEND</a><br>
<a href="Deepu-6.4-Phone.html">Phone photos</a> &nbsp; <a href="README.md">Asset guide</a></p></header>
<nav><a href="#hero">Deepu</a><a href="#cast">NPCs</a><a href="#hair">Hair</a><a href="#eyes">Eyes</a>
<a href="#nose">Nose</a><a href="#mouth">Mouth</a><a href="#body">Body</a><a href="#hand">Hands</a></nav>
<main><h2 id="hero">Deepu ke 5 looks</h2>
<p>Har nayi story mein agla outfit. Hair ki cyan streak aur gold D locket paanchon mein same hain.</p>
<a href="Deepu/Deepu-D-Lineup.blend">5 looks · BLEND</a> &nbsp; <a href="Deepu/PNG/detail.png">Locket · PNG</a> &nbsp; <a href="Deepu/Deepu-5-Looks.jpg">Saath dekho</a>
<section class="grid hero">"""

def card(title,img,info,links):
    actions=''.join(f'<a href="{url}">{label}</a>' for label,url in links)
    return (f'<article><a href="{img}"><img loading="lazy" alt="{escape(title)}" src="{img}"></a>'
            f'<b>{escape(title)}</b><small>{escape(info)}</small><div>{actions}</div></article>')

def main():
    pieces=json.loads((ASSETS/'NPC/references.json').read_text())
    page=[HEAD]
    for i,(key,title) in enumerate(zip(LOOKS,('Teal bomber','Cherry varsity','Mango hoodie','Cobalt racer','Royal sherwani')),1):
        page.append(card(f'{i:02} · {title}',f'Deepu/PNG/{key[6:]}.png',key,
                         [('BLEND',f'Deepu/Blender/{key}.blend'),('GLB',f'Deepu/Mobile/{key}.glb')]))
    page.append('''</section><h2 id="cast">NPCs</h2>
    <p>Master models grey hain. Scene banate waqt skin, hair aur clothes ko colour milta hai.</p>
    <a href="NPC/NPC-Lineup.blend">10 rigs · BLEND</a> &nbsp; <a href="NPC/NPC-10-Mobile.glb">Phone lineup · GLB</a>
    <p><a href="NPC/NPC-Full-Body.jpg">Saare NPCs</a> &nbsp; <a href="NPC/NPC-Faces.jpg">Faces</a></p>
    <section class="grid actor">''')
    for i,title in enumerate(npc.STYLES,1):
        key=f'NPC-{i:02}'
        page.append(card(f'{i:02} · {title}',f'NPC/PNG/N{i:02}.png',f'npc: {i}',
                         [('Face',f'NPC/PNG/F{i:02}.png'),('BLEND',f'NPC/Characters/{key}.blend'),
                          ('GLB',f'NPC/Mobile/{key}.glb')]))
    page.append('''</section><h2>65 interchangeable parts</h2>
    <p>PNG mein original photo ka close-up hai. Kapdon ke andar wale joint ki jagah dikhayi hai.
    Left hand ki photo mirror ki gayi hai. Har BLEND mein ek alag editable mesh hai.</p>
    <a href="NPC/NPC-Parts.blend">Saare parts · BLEND</a> &nbsp; <a href="NPC/PNG/palms.png">Hand poses · PNG</a>''')
    groups={'Hair':'Hair','Eyes':'Eyes + brows','Nose':'Nose','Mouth':'Mouth','Body':'Body','Hand':'Hands'}
    for group,label in groups.items():
        keys=[k for k in pieces if (k.split('.')[0] if k.split('.')[0] in groups else 'Body')==group]
        page.append(f'<h2 id="{group.lower()}">{label} <em>· {len(keys):02}</em></h2><section class="grid">')
        for key in keys:
            row=pieces[key]
            count=npc.catalog()[key]['vertices']
            page.append(card(key,'NPC/'+row['preview'],f'{count:,} vertices',
                             [('PNG','NPC/'+row['preview']),('BLEND','NPC/'+row['mesh'])]))
        page.append('</section>')
    page.append('</main><footer><a href="#top">↑ Deepu D</a> &nbsp; <a href="../SKILL.md">SKILL.md</a></footer></body></html>')
    (ASSETS/'index.html').write_text('\n'.join(page)+'\n',encoding='utf8')

if __name__=='__main__':main()
