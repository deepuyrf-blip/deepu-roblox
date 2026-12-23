"""Cut patterns, ribbing, topstitching, fasteners, hand forms and footwear."""
import math
from forms import *

LOOKS={
    'teal':('Lagoon / zip bomber','00cdd5','nylon','191a21','cotton','25252e','denim','00cdd5'),
    'varsity':('Cherry / varsity 07','ce203c','knit','fff1d4','leather','345c8a','denim','cf233f'),
    'street':('Mango / pullover','ffab13','cotton','eb570b','cotton','4b5544','cotton','f89013'),
    'racer':('Velocity / racing suit','2357ec','leather','10162a','leather','172039','leather','325eff'),
    'royal':('Jamun / sherwani','4f207d','silk','27153e','silk','fff0cc','silk','71379f')
}
HEMS={'teal':868,'varsity':833,'street':895,'racer':842,'royal':992}
def tones(m,look):
    _,c,f,b,g,p,h,a=LOOKS[look]
    m.update(Main=fabric('D / '+look,c,f),Block=fabric('Contrast',b,g),
             Pant=fabric('Trouser',p,h),Accent=fabric('Trim',a,'leather'),
             Thread=fabric('Twill stitch',{'teal':'12767d','varsity':'edb777','street':'bd6307',
               'racer':'82b7ff','royal':'edb646'}[look],'satin gold' if look=='royal' else 'cotton'))

def arm(s,t):
    return V((s*(268+.379*t),.145*t,485+t*.914))

def arm_space(s):
    n=(arm(s,1)-arm(s,0)).normalized()
    w=V((0,1,0)).cross(n).normalized()
    return lambda p:arm(s,p.z)+p.x*w+p.y*n.cross(w)

def leg(s,z):
    return V((s*(112+(z-815)*.144),7*sin((z-815)*pi/496),z))

def knit(ob,mat,top,bottom,w,d,n=128,amount=1.45):
    loft(ob,[(top,w*.95,d*.96),(top+5,w,d),(bottom-6,w-1,d-1),(bottom,w*.93,d*.94)],
         mat,n,3,2.35,lambda p,a,u,v:p+V((u,v,0))*amount*cos(a*n/4))

def beadline(ob,points,mat,r=1.3):
    tube(ob,points,mat,r,8,4)

def crest(ob,where,scale,front,m):
    # Raised five-point chenille star with a stitched outline.
    x,y,z=where
    path=[(x+scale*sin(k*pi/5)*(.48 if k%2 else 1),y,z-scale*cos(k*pi/5)*(.48 if k%2 else 1)) for k in range(10)]
    c=ob.point((x,y+front*2,z))
    ids=[ob.point(p) for p in path]
    for i in range(10):ob.face([c,ids[i-1],ids[i]],m['Canvas'],flip=front==1)
    tube(ob,path,m['Thread'],2,10,1,loop=True)

def jacket(rig,m,look):
    body=Part('Torso | neck and base layer','body')
    loft(body,[(338,83,78),(372,94,92),(417,91,88),(454,110,103)],m['Toffee'],64,3)
    loft(body,[(410,89,89),(420,151,118),(454,205,138),(572,202,143),(717,194,137),
               (820,199,135),(844,196,132),(852,187,125)],m['Coal'],72,4,2.6)
    ring(body,(0,0,425),(121,0,0),(0,112,15),9,m['Night'],60)
    body.finish(rig)
    open_zip=look in ('teal','varsity')
    gold=look=='royal'
    hoodie=look in ('teal','street')
    var=look=='varsity'
    race=look=='racer'
    side=222 if not race else 211
    end=HEMS[look]
    base=end-(64 if not gold else 26)
    def hem_bind(p):
        # Split the skirt of the sherwani across both thighs. The centre bridge
        # shares their motion so that the embroidered placket stays continuous.
        if p.z<795:return {'body':1}
        follow=smooth((p.z-795)/118)*(.94 if gold or look=='street' else .56)
        left=smooth((p.x+64)/128)
        return {'body':1-follow,'legL':follow*left,'legR':follow*(1-left)}
    coat=Part('Torso | '+LOOKS[look][0],hem_bind)
    # Centre-front gap defined by the open zipper. Knit and hem follow the same block.
    rows=[(406,122,104,92),(422,198,124,100),(455,side+7,142,101),(518,side+4,153,96),
          (608,side-9,155,92),(691,side,150,100),(base-30,side+5,153,111),
          (base,side-4,152,115),(base+7,side-9,148,116),(end-7,side-12,145,121),(end,side-16,140,122)]
    if gold:rows=rows[:6]+[(790,211,149,0),(877,220,151,0),(963,235,154,0),(985,236,154,0),(992,234,153,0)]
    def surface(z,u,extra=0):
        w,d,g=profile(rows,z)
        k=abs(u)
        ripple=(2.3*sin(13*u+z*.014)+1.4*cos(23*u-z*.023))*(.5+.5*abs(u))
        fold=bell(z-base+26+32*sin(u*8),15)*6-bell(z-base+51+21*sin(u*7),13)*6
        if race or gold:fold*=.31
        if z>=base+6 and not gold:ripple=1.6*cos(u*156);fold=0
        return (d+extra+fold+ripple)*max(.001,1-k**2.55)**(1/2.55)
    def front(x,z,extra=0):
        w=profile(rows,z)[0]
        return (x,surface(z,x/w,extra),z)
    prev=None
    for i in range((len(rows)-1)*6+1):
        k=i/6
        z=spline(rows,k)[0]
        w,d,g=profile(rows,z)
        z0=profile(rows,z)[2] if open_zip else 0
        stop=math.acos((z0/w)**(2.55/2))
        row=[]
        for j in range(161 if open_zip else 160):
            a=stop-(pi+2*stop)*j/160
            u=spow(cos(a),2/2.55)
            p=V((w*u,surface(z,u)*(1 if sin(a)>0 else -1),z))
            if abs(sin(a))<1e-6:p.y=0
            row.append(coat.point(p))
        if prev:
            def cloth(j):
                if z>base+6 and not gold:
                    if var and 18<z-base<47 and (z-base<28 or z-base>36):return m['Pearl']
                    return m['Night' if look=='teal' else 'Block' if race else 'Main']
                if look=='teal' and z<463 and 7<j<152:return m['Block']
                if race:
                    if 468<z<=515 or 725<z<=778:return m['Milk']
                    if z>778 or z<461:return m['Block']
                if gold and z>963:return m['Block']
                return m['Main']
            coat.bands(prev,row,cloth,closed=not open_zip,flip=True)
        else:
            top=row
        prev=row
    # Return the shell inwards at collar and waistband; no paper-thin free edges.
    for row,z,topside in [(top,411,True),(prev,end-4,False)]:
        lip=[]
        for idx in row:
            p=paper(coat.verts[idx])
            lip.append(coat.point((p.x*.85,p.y*.82,z)))
        coat.bands(row,lip,m['Block' if gold or race else 'Night' if look=='teal' else 'Main'],
                   closed=not open_zip,flip=not topside)
    # Collar, shoulder yoke and jersey layers.
    if hoodie:
        mat=m['Block' if look=='teal' else 'Main']
        for s in [-1,1]:
            pts=[(s*96,136,487,13,16),(s*131,117,436,36,35),(s*177,58,399,44,49),
                 (s*157,-45,393,56,56),(s*99,-116,412,73,71),(s*38,-151,430,81,69),(-s*16,-147,434,78,62)]
            tube(coat,pts,mat,n=36,steps=6)
            beadline(coat,[(s*100,152,487),(s*128,143,433),(s*172,91,379),(s*157,-12,350),
                           (s*108,-108,343),(s*43,-144,350),(0,-150,358)],m['Night' if look=='teal' else 'Thread'],2.6)
        ball(coat,(0,-124,469),(186,88,116),mat,56,26,2.5)
        if look=='street':
            for s in (-1,1):
                ring(coat,(s*121,148,467),(11,0,0),(0,0,11),3.2,m['Steel'])
                x=s*117
                beadline(coat,[(s*121,149,467),(x,173,482),(x-12*s,174,546),(x-11*s,165,603+18*s)],m['Cord'],4.6)
                beadline(coat,[(x-11*s,165,597+18*s),(x-11*s,165,624+18*s)],m['Jet'],5.6)
            # Curved kangaroo pocket, rolled slant openings and double seam.
            last=None
            for j in range(22):
                t=j/21;z=669+t*137;w=95+77*smooth(t*1.34)
                row=[coat.point(front(w*(k/22-1),z,7+8*sin(t*pi))) for k in range(45)]
                if last:coat.bands(last,row,m['Main'],False,True)
                last=row
            for s in (-1,1):
                edge=[front(s*(95+77*smooth(t*1.34)),669+t*137,9+8*sin(t*pi)) for t in [j/20 for j in range(21)]]
                beadline(coat,edge,m['Block'],7)
                beadline(coat,[(x-4*s,y+6,z) for x,y,z in edge],m['Thread'],1.6)
            for z,w in [(669,95),(806,168)]:beadline(coat,[front(w*k/9,z,10) for k in range(-9,10)],m['Thread'])
    else:
        mat=m['Block' if gold or race else 'Main']
        loft(coat,[(385,105,100),(391,111,105),(424,117,117),(440,141,122)],mat,72,3,2.25)
        for z in ([393,409] if var else [390,432]):
            ring(coat,(0,0,z),(111 if z<415 else 130,0,0),(0,109 if z<415 else 124,0),3.7,
                 m['Thread' if gold else 'Pearl'],56)
    if open_zip:
        for s in [-1,1]:
            edge=[]
            for j in range(39):
                z=424+(end-424)*j/38
                w,d,g=profile(rows,z)
                edge.append(front(s*g,z,3))
            beadline(coat,edge,m['Block' if var else 'Teal'],12 if var else 10)
            beadline(coat,[(x+9*s,y+7,z) for x,y,z in edge],m['Thread'],1.45)
            if var:
                for z in range(470,830,59):
                    x=s*profile(rows,z)[2]
                    p=V(front(x,z,16))
                    ball(coat,p,(9,4,9),m['Milk'],18,10)
                    ring(coat,p+V((0,2,0)),(9,0,0),(0,0,9),1.5,m['Steel'],18,8)
            else:
                beadline(coat,[(x-s*8,y,z) for x,y,z in edge],m['Night'],6)
                for z in range(467,869,7):
                    x=s*profile(rows,z)[2]
                    p=V(front(x,z,8))
                    panel(coat,m['Steel'],p+V((-s*11,3,0)),(10,7,4.6),1.8,n=3)
            x=137 if var else 150
            line=[front(s*(x+50*t),642+108*t,6) for t in [i/15 for i in range(16)]]
            beadline(coat,line,m['Night'],12)
            beadline(coat,[(u-7*s,v+6,w+5) for u,v,w in line],m['Pearl' if var else 'Main'],10)
        if var:
            crest(coat,front(153,543,23),37,1,m)
            for x in (-53,53):
                path=[(x-34,-163,542),(x+34,-163,542),(x+34,-163,658),
                      (x-34,-163,658),(x-34,-163,542)] if x>0 else [(x+40,-163,542),(x-38,-163,542),(x+19,-163,657)]
                for p,q in zip(path,path[1:]):tube(coat,[p,q],m['Canvas'],14,12)
    if race:
        for s in (-1,1):
            for off,mat in [(0,'Milk'),(34,'Block')]:
                line=[front(s*(132+off+24*t),523+142*t,6) for t in [j/10 for j in range(11)]]
                tube(coat,[(*p,13,6) for p in line],m[mat],n=14)
            for z in [700,718,736]:
                beadline(coat,[front(s*x,z+(x-108)*.18,6) for x in range(80,196,7)],m['Block'],5)
        beadline(coat,[front(0,z,6) for z in range(439,835,6)],m['Jet'],7)
        beadline(coat,[front(0,z,13) for z in range(439,835,6)],m['Steel'],2)
        panel(coat,m['Jet'],(0,159,810),(112,18,53),11)
        panel(coat,m['Steel'],(0,170,810),(68,8,38),8)
        panel(coat,m['Block'],(0,175,810),(52,6,26),6)
    if gold:
        for s in [-1,1]:
            for x in [11,20]:
                beadline(coat,[front(x*s,z,5) for z in range(442,988,8)],m['Thread'],2.5)
            for z in [964,981,987]:
                beadline(coat,[front(s*x,z,4) for x in range(0,235,4)],m['Thread'],2.7)
            for i in range(10):
                z=476+48*i
                x=s*(148+6*sin(i))
                beadline(coat,[front(x+s*(8*sin(t*pi*2)),z+t*48,6) for t in [j/12 for j in range(13)]],m['Thread'],1.5)
                for k in [-1,1]:
                    tube(coat,[(*front(x,z+23,6),1),(*front(x+14*k,z+14,6),4.4,2),(*front(x+20*k,z+6,5),.5)],m['Thread'])
                ball(coat,front(x,z+24,7),(4.8,3,4.8),m['Edge'],12,7)
        for z in range(673,929,46):
            p=V(front(0,z,7))
            ball(coat,p,(10,7,10),m['Bullion'])
            ring(coat,p+V((0,4,0)),(9,0,0),(0,0,9),1.7,m['Edge'])
    coat.finish(rig)

def sleeves(rig,m,look,s,l):
    gold=look=='royal';race=look=='racer';var=look=='varsity'
    transform=arm_space(s)
    def bind(p):
        t=(p-arm(s,0)).dot((arm(s,1)-arm(s,0)).normalized())
        return blend('left' if s>0 else 'right','elbow'+l,(t-121)/98)
    ob=Part('Sleeve | '+l,bind,transform)
    side=.9 if gold or race else 1.
    def warp(p,a,u,v):
        t=p.z
        folds=0
        for j,(z,w,amp) in enumerate([(139,20,5),(180,13,-9),(199,13,8),(222,12,-7),(247,14,8),(260,8,-5)]):
            folds+=bell(t-z-17*sin(a*2+j*.85+s),w)*amp
        folds+=2.8*cos(a*6+t*.026)*smooth((t+20)/130)
        if gold or race:folds*=.42
        return (side*(p.x+folds*u),side*(p.y+folds*v),p.z)
    def color(z):
        if look=='teal':return m['Block' if z<27 or 55<=z<70 else 'Pearl' if z<96 else 'Main']
        if var:return m['Main' if 76<z<=90 or 96<z<=110 else 'Block']
        if race:return m['Milk' if 50<z<89 or 211<z<248 else 'Block' if z<=50 or 138<z<210 else 'Main']
        return m['Main']
    rows=[(-68,25,32,-32*s),(-60,54,74,-24*s),(-34,78,100,-13*s),(0,86,111,-8*s),
          (42,86,110),(93,85,107),(151,86,104),(186,90,108),(231,94,110),(262,96,107),(280,85,93),(291,73,82)]
    loft(ob,rows,color,64,8,2.2,warp)
    knit(ob,m['Block' if race or gold else 'Main' if var else 'Night' if look=='teal' else 'Block'],
         277,338,78*side,85*side,128,1.7 if not gold else .7)
    if gold or var or race:
        for z in [290,321]:
            ring(ob,(0,0,z),(78*side,0,0),(0,85*side,0),3,m['Thread' if gold else 'Pearl'],48)
    if race:
        ball(ob,(s*60,0,16),(26,82,67),m['Jet'],28,18,2.5)
        for z in (149,168,187):
            beadline(ob,[(s*74*cos(a),95*sin(a),z) for a in [j*.15 for j in range(-7,7)]],m['Thread'],3.3)
    if look=='street':
        for z in (67,86):
            ring(ob,(0,0,z),(86,0,0),(0,109,0),4.5,m['Block'],52)
    ob.finish(rig)

def finger_paths(s):
    # Three softly curled fingers, plus the opposable thumb as in the supplied art.
    def reflect(arr):return [(s*x,y,z,r) for x,y,z,r in arr]
    paths=[reflect([(436,79,823,34),(455,108,809,28),(476,132,820,23),(484,140,835,19)])]
    for i,(x,y,z) in enumerate([(458,55,867),(420,61,885),(382,65,885)]):
        offset=[24,10,-11][i]
        paths.append(reflect([(x-12,y,z-29,24),(x,y,z,24),(x+offset,y+11,z+34,23),
                              (x+offset-4,y+34,z+52-7*i,22),(x+offset-12,y+52,z+54-11*i,19)]))
    return paths

def hand(rig,m,s,l):
    paths=finger_paths(s)
    def bind(p):
        wrist='wrist'+l
        if s*p.x>426 and p.y>84 and p.z<863:
            i=0;v=min(s*p.x-427,p.y-80)
        elif p.z>=842:
            i=min(range(1,4),key=lambda k:min((p-V(q[:3])).length for q in paths[k][1:]))
            v=p.z-paths[i][1][2]+14
        else:return {wrist:1}
        key='Digit%d.%s'%(i,l)
        if v<26:return blend(wrist,key,v/26)
        return blend(key,key+'.tip',(v-32)/20)
    ob=Part('Hand | palm and digits.'+l,bind)
    ball(ob,(s*415,57,840),(72,53,72),m['Toffee'],36,24,2.28)
    ball(ob,(s*395,47,796),(60,52,52),m['Toffee'])
    for i,path in enumerate(paths):
        tube(ob,path,m['Toffee'],n=22,steps=5)
        at=path[-1]
        ball(ob,at[:3],(at[3],)*3,m['Toffee'])
    ob.finish(rig,3.3)

def trousers(rig,m,look,s,l):
    var=look=='varsity';street=look=='street';race=look=='racer';gold=look=='royal'
    def bind(p):
        if p.z<878:return blend('body','leg'+l,(p.z-762)/116)
        return blend('leg'+l,'knee'+l,(p.z-991)/130)
    def trouser_space(p):
        centre=leg(s,p.z)
        release=smooth((p.z-HEMS[look])/67)
        # The hip volume is shared with the seat mesh. Gather the fabric under
        # each different waistband before letting it drape over the thigh.
        centre.x*=.86+.14*release
        return centre+V((p.x*(.65+.35*release),p.y*(.70+.30*release),0))
    ob=Part('Trouser | tailored leg.'+l,bind,trouser_space)
    w=.82 if gold else .89 if race else .92 if var else 1.09 if street else 1.
    rows=[(776,88,99),(814,111,128),(877,119,134),(930,123,134),(1010,120,128),
          (1060,114,123),(1099,114,125),(1155,111,117),(1211,119,125),(1244,113,116),
          (1263,99,100),(1275,87,92)]
    def warp(p,a,u,v):
        z=p.z
        bump=1.6*sin(a*7+z*.021)+2.1*cos(a*5-z*.015)
        for j,(start,amp,wide) in enumerate([(1104,-6,17),(1135,6,22),(1168,-6,15),(1218,7,16),(1248,-5,13)]):
            bump+=amp*bell(z-start-26*sin(2*a+.8*j+s*.8),wide)
        if gold:bump*=1.24
        if race:bump*=.45
        if z<935:bump*=.38
        fac=w+(1-w)*smooth((995-z)/155)
        return ((p.x+bump*u)*fac,p.y*fac+bump*v,p.z)
    loft(ob,rows,m['Pant'],64,7,2.18,warp)
    def at(a,z,offset):
        u,v=spow(cos(a),2/2.18),spow(sin(a),2/2.18)
        x,y=profile(rows,z)
        p=warp(V((x*u,y*v,z)),a,u,v)
        return (p[0]+offset*u,p[1]+offset*v,z)
    a=.34 if s>0 else pi-.34
    for delta in [0,.069]:
        beadline(ob,[at(a+delta,z,1) for z in range(839,1260,7)],m['Thread' if var or race else 'Stitch' if not gold else 'Cord'],1.35)
    if look=='teal' or street:
        flap=m['Pant']
        x=s*53
        panel(ob,flap,(x,111,1024),(132,51,186),14,rot=s*3,tilt=-s*21)
        panel(ob,m['Night' if not street else 'Block'],(x,134,976),(133,13,71),9,rot=s*5,tilt=-s*21)
        panel(ob,flap,(x,142,967),(135,21,72),9,rot=s*5,tilt=-s*21)
        for k in (-1,1):
            u=x+k*54
            beadline(ob,[(u,155-s*k*21,z-s*k*4) for z in [940,953,981,992]],m['Stitch'],1.45)
        beadline(ob,[(x+k*52,156-s*k*20,991-s*k*4) for k in (-1,0,1)],m['Stitch'],1.4)
        panel(ob,m['Accent'],(x+s*29,139,1018),(20,8,43),2.5,rot=s*10,tilt=-s*21)
        if street:
            for z in (1147,1171):
                tube(ob,[at(j*TAU/64,z,2) for j in range(64)],m['Block'],5,10,1,normal=(0,0,1),loop=True)
    if var:
        for step in [0,6]:
            beadline(ob,[at(pi/2-s*t*.96,850+step+70*t,3) for t in [i/16 for i in range(17)]],m['Thread'])
        loft(ob,[(1231,100,104),(1236,114,119),(1280,109,111),(1290,103,105)],m['Pant'],64,3,2.15)
        ring(ob,(0,0,1243),(114,0,0),(0,118,0),2,m['Thread'],52)
    else:
        z=1325 if gold else 1309
        knit(ob,m['Pant' if look!='teal' else 'Night'],1246,z,93*w,94*w)
    if race:
        for k in (-.13,.08):
            beadline(ob,[at(a+k,z,2) for z in range(862,1257,8)],m['Main' if k<0 else 'Milk'],8)
        ball(ob,(0,89,1068),(83,39,96),m['Block'],36,24,2.8)
        for z in [1032,1059,1086]:
            beadline(ob,[(-55,119,z-8),(0,131,z),(55,119,z-8)],m['Main'],6)
    ob.finish(rig)

def shoes(rig,m,look,s,l):
    rot=Matrix.Rotation(-s*.255,3,'Z')
    def loc(p):return rot@V((p.x,p.y,0))+V((184*s,0,p.z))
    ob=Part('Sneaker | '+l,'ankle'+l,loc)
    gold=look=='royal';race=look=='racer';var=look=='varsity';street=look=='street'
    # Profile follows the heel, instep, toe and a separate vulcanised sole.
    sole=m['Tyre'] if gold or race else m['Sole']
    loft(ob,[(1460,99,162,0,54),(1469,111,169,0,54),(1486,112,171,0,54),
             (1509,113,172,0,54),(1518,109,168,0,54),(1520,103,162,0,54)],sole,80,3,2.8)
    loft(ob,[(1472,111,170,0,54),(1476,114,173,0,54),(1483,114,173,0,54),
             (1486,112,171,0,54)],m['Thread' if gold else 'Accent' if race or street else 'Cord'],80,2,2.8)
    for i in range(9):
        panel(ob,m['Tyre'],(0,-87+34*i,1517),(148 if i in (0,8) else 190,22,6),3,n=4)
    if gold:
        loft(ob,[(1290,85,89),(1321,93,98),(1378,96,113,0,12),(1414,99,142,0,37),
                 (1443,101,165,0,53),(1470,105,165,0,54)],m['Block'],64,4,2.3)
        for z in (1302,1327):
            ring(ob,(0,0,z),(96,0,0),(0,102,0),5,m['Thread'],52)
        for side in (-1,1):
            beadline(ob,[(side*91,6,1325),(side*78,91,1390),(side*54,166,1430),(0,220,1449)],m['Thread'],4)
        tube(ob,[(0,207,1455,44,16),(0,222,1442,30,16),(0,227,1420,17,11),(0,215,1409,2,3)],m['Main'],n=24,steps=6)
        ball(ob,(0,226,1411),(9,9,9),m['Edge'])
        ob.finish(rig);return
    color=m['Accent']
    leather=m['Milk' if var else 'Jet']
    loft(ob,[(1282,82,86),(1296,94,99),(1346,96,108,0,4),(1390,98,131,0,26),
             (1412,101,154,0,43),(1437,103,165,0,52),(1468,104,166,0,52)],leather,72,4,2.55)
    loft(ob,[(1274,81,89),(1278,99,105),(1301,102,107),(1317,96,99)],m['Jet'],64,3,2.45)
    loft(ob,[(1311,96,105),(1316,103,111),(1344,104,114),(1354,98,113)],color,64,3,2.45)
    # Tongue, toe, eyestays and four individually bent flat laces.
    tube(ob,[(0,82,1269,42,10),(0,97,1285,53,22),(0,113,1338,54,22),
             (0,148,1377,57,18),(0,190,1411,61,16),(0,199,1426,63,11)],m['Milk'],n=32,steps=5,normal=(0,.88,-.48))
    ball(ob,(0,164,1428),(79,52,31),m['Milk'],40,22,2.38)
    for k in (-1,1):
        tube(ob,[(k*97,-1,1344,13,5),(k*85,83,1318,22,9),(k*64,109,1333,22,10),
                 (k*59,151,1371,17,10),(k*65,180,1407,19,10),(k*79,187,1445,13,7),
                 (k*85,179,1468,10,5)],color,n=20,steps=4,normal=(0,.94,-.34))
        tube(ob,[(k*90,-80,1360,12,6),(k*102,-16,1383,19,6),(k*104,62,1413,19,6),
                 (k*90,135,1427,13,6),(k*79,161,1420,5,5)],m['Jet' if var else 'Milk'],n=16,normal=(k,0,0))
    for i,(z,y) in enumerate([(1327,135),(1347,149),(1367,166),(1386,183),(1403,198)]):
        x=58-3*i
        for sign in (-1,1):
            ring(ob,(sign*x,y,z),(8,0,0),(0,4,7),2.7,m['Steel'],16,8)
        tube(ob,[(-x,y,z,6.4,4),(-x*.7,y+9,z-2,7,4),(1,y+12,z-3,7.4,4),
                 (.7*x,y+9,z+1,7,4),(x,y,z,6.4,4)],m['Cord' if not race else 'Jet'],n=12,normal=(0,.84,-.54))
    loft(ob,[(1431,95,160,0,52),(1438,106,168,0,52),(1462,108,168,0,52),(1469,104,166,0,52)],
         m['Jet' if not var else 'Main'],72,3,2.7)
    if street or race:
        for z,y in [(1314,135),(1373,175)]:
            panel(ob,color,(0,y+11,z),(151,16,25),7)
            panel(ob,m['Tyre'],(47*s,y+21,z),(29,7,18),4)
    ob.finish(rig)

def dress(rig,m,look):
    tones(m,look)
    jacket(rig,m,look)
    hips=Part('Trouser | seat','body',lambda p:(p.x*(.92+.08*smooth((p.z-843)/45)),p.y,p.z) if look=='racer' else p)
    loft(hips,[(785,181,117),(817,200,129),(862,204,131),(900,181,122),(926,108,98),(935,60,68)],
         m['Pant'],64,4,2.55)
    hips.finish(rig)
    for s,l in [(-1,'R'),(1,'L')]:
        sleeves(rig,m,look,s,l)
        hand(rig,m,s,l)
        trousers(rig,m,look,s,l)
        shoes(rig,m,look,s,l)
