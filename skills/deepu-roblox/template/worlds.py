"""Scene architecture, furnishing, street traffic, animated atmosphere and signs."""
import math
from pathlib import Path
import bpy
from stage import box,oval,obj,import_asset,tree,material
from design import PALETTES

def text(parent,label,at,size,col='fff6dd',rot=(90,0,0)):
    curve=bpy.data.curves.new('Sign lettering','FONT')
    curve.body=label
    curve.align_x=curve.align_y='CENTER'
    curve.size=size;curve.extrude=.006;curve.bevel_depth=.002
    font='NotoSansDevanagari.ttf' if any('\u0900'<=c<='\u097f' for c in label) else 'Montserrat-Bold.ttf'
    curve.font=bpy.data.fonts.load(str(Path('fonts',font).resolve()),check_existing=True)
    curve.materials.append(material(col,'matte'))
    return obj(parent,'Text · '+label[:30],at,curve,rot)

def room(root,kind,rng,colors,p):
    a,b,c,d,e=colors
    def prop(item,x,y,z=0,scale=1,turn=0):
        return import_asset(root,dict(file=f'kits/kaykit-furniture/{item}.gltf',at=[x,y,z],scale=scale,rot=(0,0,turn)))[0]
    def panel(x,y,z,w,h,col,label=None):
        box(root,'Wall panel',(x,y,z),(w,.12,h),col,.035)
        if label:text(root,label,(x,y-.075,z),min(.65,1.35*w/max(len(label),1)))
    theme=p.get('theme','bright')
    def caption(choices):
        return p.get('sign',choices[('bright','heritage','garden','modern').index(theme)])
    for side in (-1,1):
        box(root,'Side wall',(side*10,1.8,3.6),(.22,8.55,7.2),d,.012,'stone')
        box(root,'Side skirting',(side*9.86,1.8,.18),(.10,8.55,.36),'80422f',.015,'wood')
        for j in range(3):
            box(root,'Side window',(side*9.84,j*2.4-.7,3.54),(.12,1.85,2.8),'9ddbeb',.02,'light')
    if kind not in ('kitchen','living','school'):
        box(root,'Room wall',(0,6.04,3.65),(20,.25,7.3),e,.02,'stone')
        box(root,'Skirting',(0,5.85,.24),(20,.1,.48),'744126',.025,'wood')
    if kind in ('school','hallway'):
        if kind=='hallway':
            for i in (-6,-2,2,6):
                panel(i,5.78,1.96,2.15,3.92,b)
                panel(i,5.64,2.85,1.32,1.1,'73abc2')
                oval(root,'Door knob',(i+.78,5.62,1.35),(.16,.12,.16),'cda648','metal')
            panel(0,5.73,4.66,8,.82,a,caption(('WEST HALL','ASSEMBLY','ART ROOM','SCIENCE LAB')))
        for i,x in enumerate((-6.5,6.5)):prop('cactus_medium_A',x,4,0,1.7)
    elif kind=='classroom':
        panel(0,5.75,2.96,9,3.4,'f0ce84')
        panel(0,5.6,2.96,8.74,3.13,'1c5548' if theme!='modern' else '395979',
              caption(('7  +  5  =  ?','A   B   C','LIFE SCIENCE','GEOMETRY')))
        box(root,'Chalk ledge',(0,5.50,1.35),(8.9,.23,.057),'a0774a',.018,'wood')
        for i,color in enumerate(('fff4d7','efb4a7','b6dff0')):
            box(root,'Chalk',(-2+.215*i,5.465+.021*i,1.397),(.036,.036,.148),color,.006,
                'matte',rot=(0,90,5-7*i),shape='cyl')
        box(root,'Board eraser',(.81,5.49,1.44),(.38,.14,.12),'354957',.025,'felt',rot=(0,0,-6))
        box(root,'Eraser grip',(.81,5.49,1.506),(.376,.136,.038),'ba8858',.012,'wood',rot=(0,0,-6))
        for i in range(-2,3):
            prop('table_small',i*2.9,4.68,0,1.12)
            prop('chair_A_wood',i*2.9,3.64,0,1.1,180)
        for x in (-6.6,6.6):
            box(root,'Notice frame',(x,5.77,3.25),(2.65,.13,3.45),'91663f',.04,'wood')
            box(root,'Notice board',(x,5.68,3.25),(2.53,.061,3.33),'44767b',.018,'felt')
            for i in range(6):
                px=x+(-.535 if i%2 else .52)
                z=2.30+.96*(i//2)+.07*math.sin(i+x)
                slip=obj(root,'Classwork',(px,5.633,z),rot=(0,5*math.sin(x+i),0))
                box(slip,'Drawing paper',(0,0,0),(.69,.013,.81),'fff5dc',.005,'paper')
                oval(slip,'Drawing pin',(0,-.015,.355),(.063,.047,.062),c,'rubber')
                oval(slip,'Paper sun',(.16,-.009,.14),(.163,.006,.163),'edb248','paper')
                for j in range(3):
                    oval(slip,'Paper hills',((j-1)*.15,-.011-j*.004,-.19+.04*j),
                         (.32,.005,.21+.05*j),('608fa4','598366','84ad6a')[(i+j)%3],'paper')
    elif kind in ('library','office'):
        for i in range(-4,5):
            x=i*2.0
            if kind=='office' and abs(i)<3:
                panel(x,5.78,3.46,1.87,4.5,'86b2ce')
                for j in range(4):
                    h=rng.uniform(.65,2.98)
                    box(root,'Office view',(x-.67+j*.44,5.69,1.22+h/2),(.38,.03,h),rng.choice(colors),0)
            else:
                for z in (.38,1.1,1.82,2.54,3.26,3.98):
                    box(root,'Shelf',(x,5.32,z),(1.97,.67,.08),'8d5135',.01,'wood')
                    for j in range(10):
                        h=rng.uniform(.38,.65)
                        box(root,'Book spine',(x-.83+j*.18,5.28,z+.04+h/2),(.154,.45,h),rng.choice(colors),.01)
        for j in (-1,1):
            prop('table_medium_long',j*3.7,3.99,0,1.2)
            if kind=='office':
                box(root,'Monitor',(j*3.7,4.08,1.5),(1.43,.17,.91),'19263c',.032)
                box(root,'Screen',(j*3.7,3.984,1.5),(1.29,.01,.75),a,0,'light')
                box(root,'Stand',(j*3.7,4.08,1.02),(.16,.21,.55),'162437',.03)
    elif kind=='bedroom':
        prop('bed_double_B',0,4.55,0,1.25)
        prop('cabinet_medium_decorated',-4.48,4.93,0,1.7)
        prop('shelf_B_small_decorated',4.65,5,0,1.9)
        panel(0,5.78,3.2,4,2.85,'7fafd8')
        for side in (-1,1):
            for j in range(5):
                box(root,'Curtain',(side*(1.68+.18*j),5.57+(.09 if j%2 else 0),3.09),(.25,.18,3.63),c,.058,'cloth')
    elif kind in ('diner','cafeteria'):
        sign=caption(('TODAY • NOODLES','LUNCH BREAK','FRESH JUICE','CANTEEN')) if kind=='cafeteria' else caption(('SUNSET DINER','CORNER CAFE','MANGO GRILL','THE STATION'))
        panel(0,5.71,3.74,7,1.23,'25384b',sign)
        box(root,'Service counter',(0,4.81,.73),(11,1.13,1.46),a,.06)
        box(root,'Countertop',(0,4.81,1.5),(11.24,1.22,.15),'e7d7ae',.025,'wood')
        for i in range(-4,5):
            box(root,'Tray',(i*1.1,4.51,1.62),(.93,.55,.085),b,.035)
            for j in range(3):
                oval(root,'Fruit',(i*1.1-.22+.22*j,4.48,1.75),(.22,.22,.23),rng.choice((a,c,'e44823','f2ab2d')))
        for i in (-1,1):
            prop('table_small',i*6.77,4.24,0,1.24)
            prop('chair_B',i*6.77,3.55,0,1.2,180)
    elif kind=='bathroom':
        for i in range(-6,7):
            for j in range(6):
                box(root,'Glazed tile',(i*1.42,5.77,.52+j*1.03),(1.39,.09,1),'c2e8de' if (i+j)%2 else 'c3d9df',.02,'tiles')
        panel(0,5.65,3.08,3.6,2.2,'eae6db')
        panel(0,5.55,3.08,3.35,1.99,'82aec0')
        box(root,'Vanity',(0,4.98,.67),(3.9,1.09,1.34),b,.05)
        oval(root,'Basin',(0,4.92,1.45),(1.83,1.21,.44),'efece8')
        box(root,'Tap',(0,5.23,1.66),(.17,.21,.59),'92b5be',.06,'metal')
        for k in range(3):box(root,'Towel',(3.4+k*.77,5.61,2.1),(.72,.16,1.22),colors[k],.04,'cloth')
    elif kind=='living':
        prop('cactus_medium_B',-3.9,4.33,0,2.6)
        prop('lamp_standing',3.85,4.7,0,1.7)
        prop('shelf_A_small',5.89,4.7,0,1.8)
    elif kind=='kitchen':
        box(root,'Fridge',(-7.4,4.96,1.85),(2,1.48,3.7),'e2ecee',.09,'metal')
        box(root,'Fridge handle',(-6.8,4.12,2.5),(.10,.21,.91),'26374c',.03)
    # Individual pendants give different profiles, even in reverse angles.
    for x in ((-6,-2,2,6) if theme in ('garden','modern') else (-5.5,0,5.5)):
        box(root,'Pendant cord',(x,3.9,6.12),(.03,.03,2.56),'24364a',0)
        box(root,'Shade',(x,3.9,4.96),(.95,.95,.4),a,.05,shape='cyl')
        box(root,'Diffuser',(x,3.9,4.73),(.75,.75,.075),'ffeba5',.03,'light',shape='cyl')

def nature(root,kind,rng,colors):
    a,b,c,d,e=colors
    if kind in ('meadow','hills','forest','sports'):
        for i in range(-7,8):
            box(root,'Ridge',(i*3.25,20+rng.uniform(0,6),-3),(10,11,rng.uniform(13,29) if kind=='hills' else rng.uniform(8,16)),
                rng.choice(('428769','6b9f68','4a776e','83a370')),0,'grass',shape='leaf')
        if kind=='forest':
            for row in range(3):
                for i in range(-8,9):
                    tree(root,i*2.85+rng.uniform(-.8,.8),13.1+row*3+rng.random(),1.36+rng.random(),rng)
            for j in (-1,1):tree(root,j*7.8,.72,1.3,rng)
        if kind in ('meadow','hills'):
            for i in range(96):
                x,y=rng.uniform(-13,13),rng.uniform(12.3,16)
                h=rng.uniform(.28,.84)
                box(root,'Stem',(x,y,h/2),(.026,.026,h),'388234',0)
                box(root,'Bloom',(x,y,h),(.2,.23,.27),rng.choice(colors),0,shape='leaf')
            for x in (-8,6):tree(root,x,12.5,1.55,rng)
        if kind=='sports':
            import pitch
            pitch.build(root,rng,colors)
    if kind=='beach':
        box(root,'Lagoon',(0,29,.012),(68,31,.022),'209fb7',0,'glass')
        for i in range(25):
            box(root,'Surf',(rng.uniform(-20,20),13.6+rng.random()*9,.043),(rng.uniform(1.3,6),.18,.04),'c6f6ec',.016)
        for x in (-12,-4.6,4.6,12):
            box(root,'Shade pole',(x,12.8,1.52),(.1,.1,3.04),'9c6337',.03,'wood')
            for i in range(8):
                angle=i*math.pi/4
                oval(root,'Beach umbrella',(x+.75*math.sin(angle),12.8+.75*math.cos(angle),3.06),(1.6,2.24,.5),a if i%2 else 'fff3c7','cloth',(0,0,-45*i))
        for x in (-8.5,7.2):
            for j in range(7):
                box(root,'Coastal ridge',(x+.88*j,25+rng.random()*3,-.76),(5,6,rng.uniform(3,6)),rng.choice(('5b9d83','498a82','3f9d85')),0,'felt',shape='leaf')
        for x in (-3.1,3.8):
            mast=obj(root,'Sailboat',(x,18+rng.random()*4,.15))
            box(mast,'Hull',(0,0,0),(2.3,.67,.37),c,.16,'wood')
            box(mast,'Mast',(0,0,1.36),(.052,.052,2.67),'734639',.009,'wood')
            for j in range(6):
                w=1.37-.205*j
                box(mast,'Sail',(.046+.5*w,0,.44+.37*j),(w,.054,.368),'fff6ce' if j!=2 else a,.014,'cloth')
    if kind=='space':
        for i in range(80):
            r=rng.uniform(.05,.18)
            box(root,'Star',(rng.uniform(-26,26),26,rng.uniform(.4,27)),(r,r,r),'bedbf9',0,'light',shape='leaf')
        for x,y,z,size in ((-8,26,9,10),(12,22,5,4)):
            oval(root,'Planet',(x,y,z),(size,)*3,a if size>5 else b)
        for x in (-7,7):
            box(root,'Rocket',(x,15,4.6),(2.8,2.8,9.2),'dfe7ef',.2,'metal',shape='cyl')
            oval(root,'Flight window',(x,13.67,6.1),(1.3,.24,1.3),'2968a2','glass')
            oval(root,'Rocket nose',(x,15,9.4),(2.77,2.77,4.4),c)
            for k in (-1,1):box(root,'Fin',(x+1.6*k,15,1.3),(.52,1.9,3.33),c,.12,rot=(0,-27*k,0))

def entrance(root,p):
    """Open wrought-iron leaves. Keep the foreground lane and crowd rows unobstructed."""
    y=12.28 if p.get('npcs') else 4.35
    night=p.get('time')=='night'
    for side in (-1,1):
        pier=obj(root,'Entrance · school pier',(side*2.75,y,0))
        box(pier,'Entrance · brickwork',(0,0,1.51),(.71,.71,3.02),'bb795b',.042,'brick')
        for z,w,h in ((.19,.86,.38),(2.91,.83,.13),(3.05,.91,.16),(3.17,.75,.09)):
            box(pier,'Entrance · limestone',(0,0,z),(w,w,h),'dcbf94',.025,'stone')
        box(pier,'Entrance · lamp collar',(0,0,3.26),(.28,.28,.10),'25434b',.02,'metal',shape='cyl')
        oval(pier,'Entrance · lamp',(0,0,3.49),(.38,.38,.45),'ffd89c' if night else 'e2eee7',
             'light' if night else 'glass')
        gate=obj(root,'Entrance · open gate',(side*2.355,y-.19,0),rot=(0,0,-side*51))
        iron='25444a'
        for z in (.28,.62,2.04):
            box(gate,'Entrance · rail',(-side*1.135,0,z),(2.27,.089,.069),iron,.018,'metal')
        for j in range(13):
            x=-side*(.025+.185*j)
            top=2.25+.415*math.sin(.5*math.pi*j/12)**2
            box(gate,'Entrance · spindle',(x,0,(top+.17)*.5),(.05,.05,top-.17),iron,.006,'metal',shape='cyl')
            oval(gate,'Entrance · finial',(x,0,top+.02),(.082,.082,.133),'c2995a','metal')
        for z in (.43,1.91):
            box(pier,'Entrance · hinge',(-side*.398,-.19,z),(.144,.144,.235),iron,.016,'metal',shape='cyl')


def district(root,kind,rng,colors,p):
    a,b,c,d,e=colors
    if kind in ('city','downtown'):
        for x in range(-24,25,4):
            h=rng.randint(12,26)
            box(root,'Tower',(x,22,h/2),(3.95,6,h),rng.choice(colors),.045)
            for j in range(h//2):
                box(root,'Ribbon window',(x,18.92,1+j*2),(3.66,.2,1.1),'335f87',.028,'glass')
        if kind=='downtown':
            for x in (-9,9):
                box(root,'Viaduct',(x,12,3),(1,1,6),'abbcc2',.08,'concrete')
            box(root,'Sky train',(0,12.6,6.18),(45,2,.64),'789098',.08,'concrete')
            for i in range(-6,7):box(root,'Transit glass',(i*2.96,12.6,7.62),(2.75,1.75,1.88),'336b81',.08,'glass')
    if kind in ('suburb','oldtown'):
        for x in range(-18,19,6):
            for side in (-1,1):
                box(root,'Eaves',(x+side*1.55,14.3,4.8),(3.84,2.5,.34),rng.choice((a,c)),.06,'shingle',(0,side*31,0))
        if kind=='oldtown':
            for i in range(-6,7):
                box(root,'Arcade',(i*3,13.65,2.21),(.49,.55,4.42),'ffdb96',.12,'stone',shape='cyl')
                box(root,'Capital',(i*3,13.65,4.23),(.84,.84,.42),'ffedd3',.037)
    if kind=='market':
        for x in (-8,-4,0,4,8):
            box(root,'Produce stand',(x,12.98,.62),(3.5,1.1,1.24),rng.choice(colors),.04,'wood')
            for i in (-1,1):box(root,'Post',(x+i*1.56,13,2.04),(.12,.13,2.1),'a45224',.02,'wood')
            for j in range(10):
                box(root,'Striped roof',(x-1.62+.36*j,12.8,3.07),(.36,2.2,.11),a if j%2 else 'fff4df',.015,rot=(12,0,0))
                for i in (-1,1):
                    oval(root,'Produce',(x-1.56+.35*j,12.91+.23*i,1.42),(.32,.32,.35),rng.choice(('d2372c','f8ab24','8cc637')))
    if kind=='campus':
        entrance(root,p)
        for x in (-5,-3,3,5):
            box(root,'Pillar',(x,13.7,3.52),(.65,.65,7),'f8dfbb',.07,'stone',shape='cyl')
        box(root,'Academy sign',(0,13.7,7.32),(12,1.5,1.75),b,.05)
        campus=p.get('sign',rng.choice(('NORTH CAMPUS','ART COLLEGE','CITY CAMPUS','POLYTECHNIC')))
        if campus:text(root,campus,(0,12.87,7.32),min(1.22,15/len(campus)))
    if kind in ('plaza','park'):
        if kind=='plaza':
            for r,z in ((3.25,.31),(1.75,1.11),(.85,1.93)):
                box(root,'Fountain bowl',(0,12.58,z),(r,r,.42),'b4bfb8',.073,'stone',shape='cyl')
                box(root,'Fountain stem',(0,12.58,z+.34),(.51,.51,.92),'fcdb93',.084,'stone',shape='cyl')
                box(root,'Water',(0,12.58,z+.22),(r-.13,r-.13,.04),'36c5ed',.013,'glass',shape='cyl')
        else:
            for i in range(-8,9):
                box(root,'Garden fence',(i*1.35,12,1.1),(.17,.24,2.2),d,.049,'wood')
            for z in (.53,1.48):box(root,'Rail',(0,12,z),(23,.14,.19),b,.039,'wood')

def decorate(root,p,rng):
    kind=p['set']
    colors=PALETTES[p.get('palette','ocean')]
    from space import INDOOR,PAVED
    if kind in INDOOR:room(root,kind,rng,colors,p)
    elif kind in PAVED:district(root,kind,rng,colors,p)
    else:nature(root,kind,rng,colors)
    if kind in ('meadow','forest','hills','beach','sports','park'):
        # Keep background detail outside the playable area and the actor navigation mesh.
        dusk=p.get('time')=='night'
        for row in range(2):
            for i in range(-4,5):
                size=6.4+2.7*math.sin(2.7*i+row)
                tone=(('1a3048','283d56') if dusk else ('6fa2ae','99c7ce'))[row]
                oval(root,'Distant ridge',(i*8+row*3,22+row*9,-1.9),
                     (14,9,size+row*5),tone,'matte')
    if p.get('sign') and kind not in ('campus','diner','cafeteria','classroom','hallway'):
        y,z=(5.41,4.86) if kind in INDOOR else (13.7,4)
        box(root,'Shop sign',(0,y,z),(8,.24,1.48),colors[0],.09)
        text(root,p['sign'],(0,y-.15,z),min(.86,10/len(p['sign'])))
    for r in p.get('platforms',[]):
        x,y,X,Y,h=r
        h-=p.get('ground_z',0)
        box(root,'Platform',((x+X)/2,(y+Y)/2,h/2),(X-x,Y-y,h),colors[1],.01,'wood')

def effects(root,p,rng,total):
    kind=p.get('weather','clear')
    specs={'rain':('89bacc',(.014,.014,.34),24),'snow':('f5fcff',(.06,.06,.06),108),
           'leaves':('f4a244',(.13,.036,.068),81),'sparks':('ff982e',(.035,.035,.12),19),
           'smoke':('858ba2',(.18,.18,.18),65),'confetti':('dc3448',(.095,.027,.095),45)}
    if kind in specs:
        col,dims,cycle=specs[kind]
        for j in range(max(1,min(320,p.get('particles',120)))):
            x,y=rng.uniform(-7,7),rng.uniform(1.9,11.5)
            if kind in ('sparks','smoke'):x,y=p.get('source',[2.8,3.4])[:2]
            mat='water' if kind=='rain' else 'light' if kind in ('snow','sparks') else 'matte'
            color=rng.choice(PALETTES['candy']) if kind=='confetti' else col
            ob=box(root,'Air · '+kind,(0,0,0),dims,color,0,mat,
                   shape='round' if kind=='rain' else 'box' if kind=='confetti' else 'leaf')
            if kind=='rain':
                # A steady slant and staggered lifetimes stop the whole shower pulsing together.
                # The return to cloud height happens only while the droplet is invisible.
                cycle=22+j%7
                width=.62+.095*(j%5)
                ob.visible_shadow=False
                ob.rotation_euler.y=-math.atan(.66/8)
                for start in range(1-rng.randrange(cycle),total+1,cycle):
                    for age in (0,2,cycle-3,cycle-1):
                        u=age/(cycle-1)
                        ob.location=(x+u*.66,y,8*(1-u))
                        k=0 if age in (0,cycle-1) else width
                        ob.scale=(k,k,k*23/cycle)
                        for field in ('location','scale'):ob.keyframe_insert(field,frame=start+age)
                for curve in ob.animation_data.action.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
                continue
            for start in range(1-rng.randrange(cycle),total+1,cycle):
                for age in (0,cycle//2,cycle-1):
                    u=age/(cycle-1)
                    up=kind in ('smoke','sparks')
                    ob.location=(x+u*.66+math.sin(j)*.2,y,(u if up else 1-u)*(3 if up else 8))
                    ob.rotation_euler.y=u*5+j
                    k=(.001 if age in (0,cycle-1) else 1.5 if up else 1)
                    ob.scale=(k,k,k)
                    for field in ('location','rotation_euler','scale'):ob.keyframe_insert(field,frame=start+age)
    if p.get('traffic'):
        if p['set']!='street':raise ValueError('Moving traffic needs the street set')
        for j,car in enumerate(('suv','van','delivery','truck')):
            side=(-1 if j%2 else 1)
            vehicle,_=import_asset(root,dict(file='vehicles/kenney/'+car+'.glb',scale=1.02,rot=(0,0,side*90)))
            for start in range(1-j*39,total+1,156):
                for d,x in ((0,-25),(155,25)):
                    vehicle.location=(side*x,13.05+side*.91,.046)
                    vehicle.keyframe_insert('location',frame=start+d)
