"""Shared head, hair, face artwork and jeweller's model of the D pendant."""
from forms import *

def palette():
    return {k:fabric(k,*v) for k,v in {
        'Toffee':('e8a473','skin'),'Brow':('141119','hair'),'Iris':('1a1010','eye'),
        'Espresso':('0d0a0c','eye'),'Amber':('593120','eye'),'Glint':('fffef8','catch'),
        'Ink':('291217','mouth'),'Smile':('551e23','mouth'),'Enamel':('fff7ed','mouth'),
        'Tongue':('df6961','mouth'),'Onyx':('101017','hair'),'Midnight':('181820','hair'),
        'Graphite':('23232d','hair'),'Cyan':('00e3ed','hair'),'Lagoon':('00b7ce','hair'),
        'Ice':('52f5ff','hair'),'Bullion':('ffb51c','gold'),'Edge':('ffdb69','gold'),
        'Stamp':('ffbe25','satin gold'),'Shadow':('a85d08','gold'),
        'Pearl':('fff6e6','cotton'),'Milk':('fff6ec','leather'),'Sole':('f8eedd','rubber'),
        'Tyre':('191924','rubber'),'Coal':('191921','cotton'),'Night':('15161c','knit'),
        'Stitch':('42414a','cotton'),'Jet':('171821','leather'),'Teal':('00d1d9','nylon'),
        'Steel':('bcc5ce','steel'),'Canvas':('fff6dd','knit'),'Cord':('eee2cd','cotton')
    }.items()}

def face_y(x,z):
    return 121*max(.001,1-abs(x/139)**3.9-abs((z-251)/144)**4.15)**(1/3.9)

def wrap(p):return (p[0],face_y(p[0],p[2])+p[1],p[2])

def transform(part,name,fn):
    part.shapes[name]={i:xyz(wrap(fn(V((p.x,p.y-face_y(p.x,p.z),p.z)))))
                       for i,v in enumerate(part.verts) for p in [paper(v)]}

def head(rig,m):
    ob=Part('Face | warm rounded head','head')
    rows=[]
    for i in range(65):
        a=pi*(.0003+.9994*i/64)
        z=251-144*spow(cos(a),2/4.15)
        f=sin(a)**(2/3.9)
        rows.append((z,139*f,121*f))
    loft(ob,rows,m['Toffee'],128,1,3.9)
    ob.finish(rig)
    for s,l in [(-1,'R'),(1,'L')]:
        eye=Part('Face | eye.'+l,'head',wrap)
        x=s*41
        ball(eye,(x,1.1,247),(18,6,29.5),m['Iris'],40,22,2.12)
        ball(eye,(x,3.1,246),(16.3,5.8,26.8),m['Espresso'],36,20)
        tube(eye,[(x-10,5.45,264,.25),(x-5,5.78,269,1.1),(x+2,5.1,270.6,1.35),
                  (x+10,5.4,264,.24)],m['Amber'])
        ball(eye,(x+3.3,8.5,236),(5.8,1.85,7.5),m['Glint'])
        for sign,key in [(-1,'Look.R'),(1,'Look.L')]:
            transform(eye,key,lambda p:(p.x+sign*12,p.y,p.z))
        transform(eye,'Blink',lambda p:(p.x,p.y*.40,247+(p.z-247)*.087))
        transform(eye,'Wide',lambda p:(x+1.08*(p.x-x),p.y,247+(p.z-247)*1.18))
        eye.finish(rig)
        brow=Part('Face | eyebrow.'+l,'head',wrap)
        tube(brow,[(s*9,2,215,1.1,1),(s*15,4,220,5.8,4.6),(s*27,4.2,216,7.5,4.6),
                   (s*49,4.3,203,9.6,5.7),(s*65,3.5,199,9,5),(s*77,2.5,204,5.1,3),
                   (s*88,1.3,216,.65,.48)],m['Brow'],steps=6,n=18)
        transform(brow,'Lift',lambda p:(p.x,p.y,p.z-13))
        transform(brow,'Relax',lambda p:(p.x,p.y,p.z+(s*p.x-51)*.31))
        transform(brow,'Worry',lambda p:(p.x,p.y,p.z+(s*p.x-51)*.65))
        transform(brow,'Furrow',lambda p:(p.x,p.y,p.z+6-(s*p.x-51)*.10))
        brow.finish(rig)
    mouth(rig,m)
    hair(rig,m)

# Half width, top-centre, open height, corner lift, asymmetric cant, tooth / tongue fractions.
SMILE=(57,310,43,10,8,.316,.33)
MOUTHS={
    'Rest':(40,309,3,4,1,0,0),'Closed':(43,312,2.8,2,0,0,0),
    'Open':(45,297,58,1,0,.14,.31),'E':(47,306,24,6,0,.45,.19),
    'I':(52,306,16,5,0,.76,.07),'O':(29,293,58,-2,0,.01,.12),
    'U':(21,303,33,-1,0,0,.09),'F':(36,307,14,2,0,.68,.03),
    'R':(33,303,28,1,0,.32,.25),'Teeth':(45,306,15,4,0,.85,.05),
    'Kiss':(16,304,18,-2,0,0,0),'Frown':(42,312,4,-11,0,0,0),
    'Smirk':(49,310,6,7,8,0,0),'Laugh':(58,299,58,9,0,.28,.41),
    'Shout':(53,298,46,-11,0,.22,.28)
}

def mouth(rig,m):
    ob=Part('Face | speech and grin','head',wrap)
    def point(u,j,k):
        w,z,h,lift,tilt,teeth,tongue=k
        ease=max(.0001,1-u*u)
        upper=z-lift*u*u-tilt*u
        span=h*ease**.62
        # A continuous six-strip smile. The lip stays visible even on a bilabial.
        a=1.9*ease**.25
        t=teeth*smooth((.968-abs(u))/.13)
        g=tongue*smooth((.78-abs(u))/.34)
        v=[-a,0,.035*span,(.036+.85*t)*span,(.96-.89*g)*span,.965*span,span,span+a][j]
        depth=[1.1,2.85,2.6,3.1,2.65,2.8,2.9,1.05][j]+1.5*ease
        return (u*w,depth,upper+v)
    last=None
    colors=['Ink','Ink','Enamel','Smile','Tongue','Ink','Ink']
    for i in range(65):
        u=-.9998+1.9996*i/64
        row=[]
        for j in range(8):
            row.append(ob.point(point(u,j,SMILE),{k:point(u,j,spec) for k,spec in MOUTHS.items()}))
        if last:
            for j,col in enumerate(colors):
                ob.face([last[j],last[j+1],row[j+1],row[j]],m[col])
        last=row
    ob.finish(rig)

def hair(rig,m):
    ob=Part('Hair | layered undercut','head')
    loft(ob,[(42,46,43,0,-6),(70,114,100,0,-8),(109,143,125,0,-12),
             (155,152,131,0,-11),(184,148,124,0,-12),(202,136,103,0,-18)],
         m['Onyx'],96,4,2.6,lambda p,a,u,v:p+V((0,0,55*max(0,-v)*clamp((p.z-130)/70))))
    ball(ob,(0,-86,201),(135,62,103),m['Onyx'],56,36,2.5)
    for s in (-1,1):
        ball(ob,(130*s,-8,200),(27,99,87),m['Onyx'],44,28)
        for j in range(5):
            y=-91+37*j
            tube(ob,[(s*112,y,127,16,18),(s*143,y,182,26,24),(s*(149-j),y-8,232,15,16),
                     (s*(133+3*j),y-12,289-5*j,1,1)],m['Midnight' if j%2 else 'Onyx'],n=32,steps=6,normal=(s,0,0),flute=.024)
    for j in range(-4,5):
        x=27*j
        tube(ob,[(x*.8,-94,101,18,15),(x,-121,181,32,24),(x+7,-129+abs(j)*5,244,25,22),
                 (x-12,-110+abs(j)*8,310-4*abs(j)+6*sin(j*7),1,1)],m['Midnight' if j%2 else 'Onyx'],
             n=32,steps=6,normal=(0,-1,0),flute=.025)
    ob.finish(rig)
    ob=Part('Hair | sculpted windswept crown','head')
    def lock(col,pts,ridge=None):
        tube(ob,pts,m[col],n=64,steps=7,flute=.014)
        if ridge:
            # Narrow secondary ridges pick up light along the same curved section.
            for sign in (-1,1):
                path=[]
                for k in range(2,(len(pts)-1)*6-1):
                    u=k/6
                    p=spline(pts,u)
                    tangent=V(spline(pts,u+.04)[:3])-V(spline(pts,u-.04)[:3])
                    w=V((0,1,0)).cross(tangent).normalized()
                    h=tangent.normalized().cross(w)
                    a=sign*.34
                    c=V(p[:3])+w*p[3]*sin(a)+h*p[4]*cos(a)
                    path.append((*c,max(.1,.022*p[3])))
                tube(ob,path,m[ridge],n=6,steps=1)
    for s in (-1,1):
        lock('Onyx',[(s*89,-1,150,39,40),(s*126,-12,187,42,42),(s*161,-15,215,21,22),(s*194,-8,223,.4,.4)])
        lock('Midnight',[(s*62,23,141,39,29),(s*114,20,169,48,42),(s*171,13,186,24,27),(s*209,6,174-9*s,.5,.5)],'Graphite')
        lock('Onyx',[(s*71,34,156,40,30),(s*119,29,141,49,39),(s*161,17,134,26,23),(s*199,-1,105+16*s,1,1)])
        lock('Midnight',[(s*46,-30,125,42,46),(s*103,-45,92,56,50),(s*135,-53,63,26,29),(s*152,-55,23+14*s,.5,1)],'Graphite')
        lock('Onyx',[(s*79,59,157,25,25),(s*125,67,169,31,35),(s*140,78,204,20,26),(s*130,86,270-7*s,.4,.5)])
    lock('Midnight',[(45,-14,127,35,44),(18,-20,73,51,64),(-51,-34,50,27,47),(-115,-48,18,1,1)],'Graphite')
    lock('Onyx',[(83,27,114,42,37),(77,26,71,45,58),(26,17,33,24,42),(-30,12,17,.4,.6)])
    lock('Midnight',[(38,63,154,31,28),(82,79,105,45,45),(103,72,73,24,31),(95,45,35,1,1)],'Graphite')
    lock('Onyx',[(11,87,160,25,25),(33,99,95,46,49),(1,77,47,34,47),(-73,44,12,.5,.6)],'Graphite')
    lock('Midnight',[(26,112,161,10,16),(77,116,125,32,36),(133,96,114,21,30),(181,67,134,.6,.8)],'Graphite')
    lock('Onyx',[(46,107,155,15,18),(100,109,145,26,32),(128,102,165,20,24),(120,110,215,.6,.8)])
    lock('Onyx',[(-2,103,171,9,18),(-39,124,103,49,49),(-109,97,74,36,50),(-163,57,36,.4,.5)],'Graphite')
    lock('Lagoon',[(-28,115,121,8,12),(-63,125,72,12,18),(-112,100,69,10,16),(-144,93,108,.5,1)],'Cyan')
    lock('Onyx',[(-12,136,171,8,10),(-73,141,122,39,32),(-117,111,155,33,27),(-174,87,216,.6,.6)])
    lock('Cyan',[(-28,135,150,6,10),(-86,148,111,24,26),(-142,131,130,22,25),(-191,99,171,.5,.6)],'Ice')
    lock('Onyx',[(-3,143,173,4,9),(-41,158,145,26,29),(-94,153,170,27,22),(-110,133,237,.6,.6)])
    lock('Cyan',[(-5,152,160,3,4),(-48,173,130,18,21),(-99,166,146,24,25),(-124,152,197,17,23),(-106,148,254,.4,.4)],'Ice')
    lock('Midnight',[(0,150,173,5,10),(-16,161,121,18,26),(-63,141,87,16,25),(-114,107,91,.4,.6)],'Graphite')
    ob.finish(rig)

def jewellery(rig,m):
    chain=Part('Gold | interlocking Cuban chain','body')
    # Arc-length spacing, alternating linked ovals. Back links run under the collar.
    path=[(0,175,513),(32,174,504),(61,169,480),(81,157,451),(94,128,417),
          (100,87,397),(102,24,392),(92,-44,395),(68,-85,400),(0,-106,404)]
    samples=[V(spline(path,j/32)) for j in range((len(path)-1)*32+1)]
    dist=[0.]
    for p,q in zip(samples,samples[1:]):dist.append(dist[-1]+(p-q).length)
    count=round(dist[-1]/17.8)
    def link(i):
        s=1 if i>=0 else -1
        u=abs(i)*dist[-1]/count
        k=next((k for k in range(1,len(samples)) if dist[k]>=u),len(samples)-1)
        p=samples[k-1].lerp(samples[k],(u-dist[k-1])/(dist[k]-dist[k-1]))
        return V((p.x*s,p.y,p.z))
    for j in range(-count,count):
        p=link(j)
        a=(link(j+1)-link(j-1 if j>-count else count-1)).normalized()
        radial=V((p.x*.006,p.y*.006,-.16)).normalized()
        w=a.cross(radial).normalized()
        h=w.cross(a)
        alpha=radians(39 if j%2 else -39)
        ring(chain,p,a*14,(cos(alpha)*w+sin(alpha)*h)*9.4,4.65,m['Bullion'],32,12)
    chain.finish(rig)
    d=Part('Gold | D pendant and bail','Pendant')
    for x,w,col in [(0,7.6,'Bullion'),(-8.2,1.35,'Edge'),(8.2,1.35,'Edge')]:
        pts=[(x,176+13*cos(a),519+19*sin(a),w,3.25) for a in [TAU*j/40 for j in range(40)]]
        # Width axis along X; depth follows the cross section.
        pts=[(*p[:3],p[4],p[3]) for p in pts]
        tube(d,pts,m[col],n=16,steps=1,normal=(1,0,0),loop=True)
    panel(d,m['Bullion'],(0,185,537),(16,15,12),3)
    # The counter is a real opening. Construct corresponding outer and inner
    # contour vertices, then inset the polished rim on both sides.
    def outline(outer=True):
        if outer:
            pts=[(-55,-55),(-38,-55),(-19,-55),(-1,-55)]
            rx,rz=53,55
            end=[(-20,55),(-38,55),(-55,55),(-48,38),(-48,0),(-48,-38)]
        else:
            pts=[(-18,-28),(-13,-28),(-8,-28),(-1,-28)]
            rx,rz=24,28
            end=[(-8,28),(-13,28),(-18,28),(-18,19),(-18,0),(-18,-19)]
        for j in range(1,41):
            a=pi*(j/40-.5)
            pts.append((-1+rx*cos(a),rz*sin(a)))
        return pts+end
    A,B=outline(),outline(False)
    layers=[(.09,170,'Bullion'),(.018,171,'Bullion'),(0,174,'Edge'),(0,189,'Bullion'),
            (.045,191,'Edge'),(.094,192,'Edge'),(.125,190,'Shadow'),(.154,190,'Shadow'),
            (.186,192,'Bullion'),(.81,192,'Stamp'),(.848,190,'Bullion'),(.88,190,'Shadow'),
            (.92,192,'Edge'),(.969,191,'Edge'),(1,188,'Bullion'),(1,174,'Bullion'),(.94,170,'Edge')]
    rows=[]
    for t,y,col in layers:
        row=[d.point((x*(1-t)+u*t,y,591+z*(1-t)+v*t)) for (x,z),(u,v) in zip(A,B)]
        if rows:d.bands(rows[-1],row,m[col],flip=True,soft=False)
        rows.append(row)
    d.bands(rows[-1],rows[0],m['Bullion'],flip=True,soft=False)
    d.finish(rig)
