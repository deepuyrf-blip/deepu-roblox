"""Small, timed marks in the 3D set. Visual punctuation, never a substitute for action."""
from math import sin,cos,pi
from stage import box,obj,oval
from direct import require
from worlds import text

FX=('burst','impact','question','surprise','heart','arrow','check','cross','sparkle','ring','count','idea')

def validate(spec):
    spec={'kind':spec} if isinstance(spec,str) else spec
    require(isinstance(spec,dict) and spec.get('kind') in FX,'effect: '+', '.join(FX))
    require(type(spec.get('frames',14))==int and 4<=spec.get('frames',14)<=180,'effect: use 4–180 frames')
    require(len(spec.get('at',[0,0,0]))==3,'effect position xyz')
    if spec['kind']=='count':require(type(spec.get('value'))==int and 0<=spec['value']<10000,'count: provide integer value')
    return spec

def add(parent,root,spec,f):
    cfg=validate(spec)
    kind=cfg['kind']
    color=cfg.get('color','fff189')
    g=obj(root if 'at' in cfg else parent,'Cue · '+kind,cfg.get('at',[.59,-.11,2.51]),rot=cfg.get('rot',[0,0,0]))
    if kind in ('burst','sparkle','impact','ring'):
        n={'burst':11,'impact':7,'sparkle':4,'ring':18}[kind]
        for i in range(n):
            a=2*pi*i/n
            l=.24 if kind=='sparkle' else .14 if i%2 else .21
            box(g,'Ray',(.24*sin(a),0,.24*cos(a)),(.09,.024,.04) if kind=='ring' else (.036,.035,l),
                color,.011,'light',rot=(0,a*180/pi,0))
    elif kind=='heart':
        for side in (-1,1):
            oval(g,'Heart',(.077*side,0,.052),(.224,.08,.239),'f4384c')
        box(g,'Heart',(0,0,-.027),(.255,.077,.255),'f4384c',.024,rot=(0,45,0))
    elif kind=='idea':
        oval(g,'Bulb',(0,0,.05),(.35,.21,.39),color,'light')
        for j in (0,1):box(g,'Socket',(0,0,-.16-.055*j),(.147,.08,.045),'364867',.013)
    elif kind in ('question','surprise','count'):
        text(g,{'question':'?','surprise':'!','count':str(cfg.get('value',1))}[kind],(0,0,0),.63,color)
    elif kind=='arrow':
        box(g,'Shaft',(0,0,.052),(.07,.07,.53),color,.026)
        for side in (-1,1):
            box(g,'Tip',(.082*side,0,-.125),(.074,.071,.262),color,.022,rot=(0,45*side,0))
    elif kind=='cross':
        for k in (-45,45):box(g,'Cross',(0,0,0),(.083,.059,.52),'f03541',.02,rot=(0,k,0))
    else:
        box(g,'Tick',(.098,0,.027),(.085,.069,.5),'37db80',.023,rot=(0,37,0))
        box(g,'Tick',(-.108,0,-.091),(.085,.07,.242),'37db80',.02,rot=(0,-41,0))
    start=g.location.copy()
    duration=cfg.get('frames',14)
    for age,k in ((-1,.0001),(0,.81),(2,1.16),(4,1.),(duration,1.),(duration+2,.0001)):
        g.scale=(k*cfg.get('scale',1),)*3
        g.location=start.copy()
        g.location.z+=min(1,max(0,age/duration))*(0 if kind=='arrow' else .105)
        g.keyframe_insert('location',frame=f+age)
        g.keyframe_insert('scale',frame=f+age)
    return g
