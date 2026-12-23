"""Neutral anatomical kit: rounded articulated body, scalloped ears, cargo shorts, posed hands."""
from forms import *

def clay():
    # All values are achromatic. IDs carry semantic meaning but no production palette.
    opts={'Skin':('cd','skin'),'Shadow':('82','skin'),'Freckles':('79','skin'),
          'Hair':('63','hair'),'Locks':('70','hair'),'Streak':('ac','hair'),'Tie':('42','knit'),
          'Sclera':('ed','eye'),'Iris':('85','eye'),'Pupil':('19','eye'),'Rim':('3c','eye'),
          'Glint':('ff','catch'),'Brows':('41','hair'),'Lip':('77','mouth'),'Cavity':('36','mouth'),
          'Tongue':('99','mouth'),'Tooth':('f5','mouth'),'Metal':('be','steel'),
          'Shirt':('9e','cotton'),'Seam':('73','knit'),'Shorts':('62','denim'),
          'Pocket':('71','denim'),'Thread':('99','cotton'),'Shoe':('af','leather'),
          'Sole':('e1','rubber'),'Accent':('c7','cotton')}
    palette={}
    for name,(tone,finish) in opts.items():
        m=fabric('Clay / '+name,tone*3,finish)
        m['npc_channel']=name
        if finish=='skin':m.node_tree.nodes.get('Principled BSDF').inputs['Subsurface Weight'].default_value=0
        palette[name]=m
    return palette

def cheek(x,z):
    return 132*max(.0001,1-abs(x/152)**4.1-abs(z/146)**4.1)**(1/4.1)
def wrap(p):return (p[0],cheek(p[0],p[2])+p[1],p[2])

def skull(m):
    ob=Part('Head')
    rows=[]
    for i in range(51):
        a=pi*(.0004+.9992*i/50)
        f=sin(a)**(2/4.1)
        rows.append((-146*spow(cos(a),2/4.1),152*f,132*f))
    loft(ob,rows,m['Skin'],80,1,4.1)
    yield ob.finish()
    for s,l in [(-1,'R'),(1,'L')]:
        ob=Part('Ear.'+l)
        # A shallow helix, concha and tragus. Both pinnae share the head pivot.
        ball(ob,(148*s,8,20),(28,22,45),m['Skin'],34,22)
        ball(ob,(156*s,26,17),(13.5,4.5,28),m['Shadow'],26,14)
        helix=[(s*(153+17*cos(a)+3*sin(a)),29+2*cos(a),17+34*sin(a),7.2,6.2)
               for a in [TAU*i/34 for i in range(34)]]
        tube(ob,helix,m['Skin'],n=12,steps=1,loop=True)
        tube(ob,[(146*s,31,30,4),(159*s,33,11,5),(153*s,31,2,2)],m['Skin'])
        ball(ob,(143*s,32,22),(8,6,10),m['Skin'])
        yield ob.finish()

def segment(name,m,w,d,h):
    ob=Part(name)
    loft(ob,[(-h, w*.77,d*.78),(-h+3,w*.93,d*.94),(-h+12,w,d),(0,w*.97,d*.98),
             (h-13,w*.95,d*.94),(h-3,w*.89,d*.89),(h,w*.76,d*.76)],m,40,3,3.1)
    return ob.finish()

def core(m):
    yield from skull(m)
    yield segment('Neck',m['Skin'],60,61,53)
    yield segment('Waist',m['Skin'],111,83,39)
    for name,r in [('Shoulder',59),('Elbow',48),('Wrist',37),('Knee',52)]:
        ob=Part(name)
        ball(ob,(0,0,0),(r,r,r),m['Skin'],30,18)
        yield ob.finish()
    yield segment('UpperArm',m['Skin'],68,73,76)
    yield segment('Forearm',m['Skin'],61,64,59)
    yield segment('Thigh',m['Skin'],83,85,87)
    yield segment('Shin',m['Skin'],74,77,72)
    shirt=Part('Torso')
    def wrinkle(p,a,u,v):
        z=p.z
        f=(2.6*sin(7*a+z*.016)+1.3*cos(11*a-z*.013))*(.24+.76*smooth((z+98)/146))
        f+=2.8*bell(z-103-16*cos(a*4),12)-2.3*bell(z-122-13*cos(a*4),8)
        return p+V((u,v,0))*f
    loft(shirt,[(-172,100,87),(-165,167,99),(-145,195,106),(-88,201,110),(-28,188,105),
                (72,173,103),(134,177,111),(160,183,111),(170,177,108)],
         m['Shirt'],72,5,2.85,wrinkle)
    for s in [-1,1]:
        ring(shirt,(s*191,0,-91),(0,97,0),(0,0,79),9,m['Seam'],48)
        ring(shirt,(s*183,0,-91),(0,98,0),(0,0,82),2.8,m['Thread'],48)
    ring(shirt,(0,0,-164),(96,0,0),(0,95,19),9,m['Seam'],52)
    ring(shirt,(0,0,-158),(101,0,0),(0,98,22),2.2,m['Thread'],52)
    loft(shirt,[(153,180,111),(157,186,115),(171,186,115),(175,180,110)],m['Seam'],64,3,2.85)
    loft(shirt,[(155,183,112),(155.5,186.8,115.8),(157.5,187,116),(158,184,113)],
         m['Thread'],64,1,2.85,cap=False)
    # Ease the lower fabric around the metal button and belt loops.
    for v in shirt.verts:
        t=smooth((-v.z-.112)/.157)
        v.y*=1+.102*t
        v.x*=1+.022*t
    yield shirt.finish()
    belt=Part('Shorts')
    loft(belt,[(-65,145,90),(-54,164,99),(-26,178,105),(7,180,106),(39,157,93),
               (60,94,77),(64,54,45)],m['Shorts'],64,4,2.7)
    loft(belt,[(-67,149,94),(-62,160,100),(-38,172,106),(-32,169,103)],m['Pocket'],64,3,2.65)
    for i in [-112,-57,57,112]:
        panel(belt,m['Shorts'],(i,104-abs(i)*.11,-49),(14,9,42),3)
    panel(belt,m['Pocket'],(0,107,-6),(25,7,70),6)
    ball(belt,(0,110,-48),(8,4,8),m['Metal'])
    tube(belt,[(15,111,-22),(15,111,12),(6,109,31),(-4,103,34)],m['Thread'],1.45)
    yield belt.finish()
    for s,l in [(-1,'R'),(1,'L')]:
        shorts=Part('ShortLeg.'+l)
        loft(shorts,[(-61,76,79),(-53,87,90),(-31,92,96),(19,93,103),(83,96,101),(102,97,102),
                     (110,91,96)],m['Shorts'],48,4,2.48)
        loft(shorts,[(88,97,103),(92,100,105),(107,99,105),(112,93,99)],m['Pocket'],48,3,2.48)
        panel(shorts,m['Pocket'],(s*58,85,36),(78,27,94),9,rot=s*7,tilt=-s*30)
        panel(shorts,m['Shorts'],(s*57,101,4),(86,13,32),6,rot=s*7,tilt=-s*30)
        tube(shorts,[(s*22,124,16),(s*55,110,12),(s*94,88,7)],m['Thread'],1.7)
        for k in (-1,1):
            tube(shorts,[(s*58+k*31,100-18*k*s,21),(s*58+k*27,100-18*k*s,68)],m['Thread'],1.1)
        yield shorts.finish()
        shoe=Part('Foot.'+l,lambda p:Matrix.Rotation(-s*.095,3,'Z')@p)
        loft(shoe,[(-18,63,67),(-12,75,74),(10,78,84,0,7),(34,80,103,0,22),
                   (55,82,125,0,40),(74,84,128,0,41),(85,81,124,0,42)],m['Shoe'],56,4,3.1)
        loft(shoe,[(75,84,128,0,41),(80,88,131,0,41),(96,88,131,0,41),
                   (100,83,127,0,41)],m['Sole'],56,3,3.1)
        for z,y in [(14,101),(28,124),(42,148)]:
            tube(shoe,[(-43,y-12,z),(-22,y-3,z-3),(0,y,z-4),(22,y-3,z-3),(43,y-12,z)],m['Accent'],4,12)
        yield shoe.finish()

def hands(m):
    # Thumb plus four distinct fingers. Paths remain in wrist-local space.
    for s,l in [(-1,'R'),(1,'L')]:
        for style in ['Open','Fist','Point']:
            ob=Part('Hand.'+style+'.'+l,lambda p:(s*p.x,p.y,p.z))
            ball(ob,(0,0,0),(51,31,50),m['Skin'],32,20,2.45)
            ball(ob,(0,0,-39),(37,30,33),m['Skin'])
            def finger(pts):
                tube(ob,pts,m['Skin'],n=18,steps=5)
                end=pts[-1];ball(ob,end[:3],(end[3],)*3,m['Skin'],18,12)
            if style=='Open':
                finger([(34,3,-19,20),(48,15,0,18),(66,19,20,15),(80,23,24,13)])
            else:
                finger([(34,6,-26,21),(52,22,-6,18),(43,45,4,17),(13,56,1,15)])
            for i,(x,h,r) in enumerate([(35,94,13.5),(11,108,13.8),(-13,100,12.5),(-36,80,11.5)]):
                if style=='Open' or style=='Point' and i==0:
                    spread=x*.53 if style=='Open' else -4
                    h=h if style=='Open' else 121
                    finger([(x*.88,0,19,r+3),(x,1,41,r+1),(x+.44*spread,4,h*.70,r),
                            (x+spread,12 if style=='Open' else 4,h,r-1)])
                else:
                    finger([(x*.88,0,18,r+3),(x,-1,41,r+2),(x,19,56,r+2),(x,42,40,r+1),(x*.96,38,19,r)])
            yield ob.finish(2.45)
