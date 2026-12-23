"""Asset choices shared by the planner, offline inventory and Blender shaders."""
from functools import lru_cache
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def read(path):return json.loads((ROOT/path).read_text(encoding='utf8'))

# Intent names for the rig's expression controls. Similar words share a pose.
EXPRESSIONS=(
    'neutral','smile','smirk','frown','sad','angry','determined','oh','talk','scream','shout',
    'scared','freezing','cry','glasses','happy','sleep','grin','cute','wink','love','cool',
    'worried','teeth','dizzy','epic','laugh','squint','bored','cat','tongue','stare','star',
    'spiral','fang','lash','buck','shy','sharp','fangs','xd','shock','sweat','tear',
    'shine','mad','blank','confused')
ALIASES={'surprise':'shock','fear':'scared','proud':'smirk'}

# Complement the eight incomplete historical entries with the studio's own atlases.
# The original atlases are unmodified. Clothing descriptors carry no rig choices.
COMPLEMENTS={'gc5z4d2xtr':'cobalt','66m6nfkkk5':'tide','fb9h38ngfr':'pine','j3r7hxc7x7':'sea',
             '5f3276g7xc':'orchid','ppd4d43bs7':'ember','gx5644md55':'mint','jg84cdb259':'cherry'}

@lru_cache(None)
def garments(ref,shirt=None,pants=None):
    def layers(k):
        directory=Path('outfits')/k
        return {part:directory/path for part,path in read(directory/'outfit.json')['files'].items()}
    source=layers(ref)
    if ref in COMPLEMENTS:source={**layers(COMPLEMENTS[ref]),**source}
    for part,key in [('shirt',shirt),('pants',pants)]:
        if key:
            alt=layers(key)
            if part not in alt:raise ValueError(f'{key}: no {part} image in this wardrobe')
            source[part]=alt[part]
    if not {'shirt','pants'}<=source.keys():raise ValueError(f'{ref}: incomplete wardrobe')
    return source
