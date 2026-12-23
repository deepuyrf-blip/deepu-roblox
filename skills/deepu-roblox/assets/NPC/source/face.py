"""Parametric expression meshes in head-local space. All facial components are geometry."""
from forms import *
from body import wrap,cheek

# Top lid height, lower lid height, outer corner rise, eyebrow angle and arch.
EYES=[(13,21,8,14,5),(8,18,-2,-9,3),(26,22,0,0,12),(13,19,12,19,3),
      (8,16,5,10,4),(16,23,8,-3,10),(6,4,3,-2,12),(17,18,3,-10,4),
      (21,21,2,-14,-3),(11,18,7,9,4)]
def eyes(m,k):
    ob=Part('Eyes.%02d'%k,wrap)
    up,down,slope,brow,arch=EYES[k-1]
    for s in [-1,1]:
        def at(u,v,depth):
            h=sqrt(max(.00001,1-u*u))
            z=-7-slope*u
            if k==7:z-=11*h
            return (s*(55+u*35),depth+3+5*h*(1-v*v),z+h*(down if v>0 else up)*v)
        start=len(ob.verts)
        if k!=7:
            prev=None
            for j in range(29):
                u=-.999+1.998*j/28
                row=[ob.point(at(u,v/7,0)) for v in range(-7,8)]
                if prev:ob.bands(prev,row,m['Sclera'],False,flip=s<0)
                prev=row
            # Iris, limbal ring, pupil and two corneal highlights. They conform
            # to the white of the eye, including narrow and slanted eye styles.
            for du,dv,rx,rz,depth,material in [
                (-.055,0,.50,.97,1.2,'Rim'),(-.055,0,.45,.91,1.65,'Iris'),
                (-.055,-.07,.28,.70,2.25,'Pupil'),(-.055+s*.16,-.38,.119,.221,3.1,'Glint'),
                (-.055-s*.135,.36,.045,.085,3.0,'Glint')]:
                rings=[]
                for i in range(7):
                    r=.005+.995*i/6
                    row=[]
                    for j in range(30):
                        a=TAU*j/30;u=du+rx*r*cos(a);v=dv+rz*r*sin(a)
                        dep=depth+.95*(1-r*r)
                        row.append(ob.point(at(u,v,dep),
                            {'Gaze.L':at(u+s*.315,v,dep),'Gaze.R':at(u-s*.315,v,dep)}))
                    if rings:ob.bands(rings[-1],row,m[material],flip=s<0)
                    else:ob.face(row,m[material],flip=s>0)
                    rings.append(row)
        for edge in ([-1] if k==7 else [-1,1]):
            path=[]
            for j in range(18):
                u=-.999+1.998*j/17
                w=(5.4 if k==7 else 3.3 if edge<0 else 1.22)*(.54+.46*sin(pi*j/17))
                path.append((*at(u,edge,1.8),w,w*.84))
            tube(ob,path,m['Rim'],n=10,steps=2)
        if k in (3,6,7,8,9):
            for i in range(2 if k in (6,7,8) else 1):
                x,y,z=at(.76+.12*i,-1,2)
                tube(ob,[(x,y,z,3.6),(x+9*s,y,z+1+3*i,3.9),(x+(17+4*i)*s,y-2,z-6+4*i,.45)],m['Rim'])
        end=len(ob.verts)
        angles=[]
        for j in range(9):
            u=j/4-1
            width=(6.7 if k<6 or k==10 else 4.9)*(1-.75*max(u,0)**3)
            angles.append((s*(54+39*u),6,-48-brow*u*.72-arch*(1-u*u),width,4.5))
        tube(ob,angles,m['Brows'],n=14,steps=4)
        for i in range(start,len(ob.verts)):
            p=paper(ob.verts[i])
            y=p.y-cheek(p.x,p.z)
            def shape(key,z,d=y):
                ob.shapes.setdefault(key,{})[i]=xyz(wrap((p.x,d,z)))
            u=(abs(p.x)-55)/35
            if i<end:
                mid=-7-u*slope
                shape('Blink',mid+(p.z-mid)*.095,1+(y-2)*.39)
                if s<0:shape('Wink.R',mid+(p.z-mid)*.095,1+(y-2)*.39)
                shape('Wide',mid+(p.z-mid)*1.13)
            else:
                shape('Lift',p.z-10)
                shape('Angry',p.z+4-(16-brow*.72)*u)
                shape('Worried',p.z-2+(10+brow*.72)*u)
    return ob.finish()

# Width, projection, ridge height, tip height, asymmetry, alar wings.
NOSES=[(16,19,-1,37,4,0),(19,17,12,38,0,0),(14,23,-3,39,2,3),(23,18,8,37,0,8),
       (18,14,15,36,0,6),(17,24,-4,41,5,2),(18,22,6,36,-3,5),(22,24,3,40,0,6),
       (14,17,-4,38,1,1),(20,18,3,40,0,3)]
def nose(m,k):
    w,d,top,z,x,wing=NOSES[k-1]
    ob=Part('Nose.%02d'%k,wrap)
    a=.22 if k in (1,3,6,9) else .47
    loft(ob,[(top,4,3,0,-1),(top+5,w*a,d*.34,0,.2),(z-13,w*.74,d*.58,x*.45,d*.18),
             (z-8,w*.93,d*.66,x*.76,d*.34),(z-3,w,d*.62,x,d*.40),
             (z+2,w*.87,d*.47,x,d*.33),(z+6,w*.47,d*.25,0,d*.14)],
         m['Skin'],32,3,2.8 if k in (1,6) else 2)
    for s in (-1,1):
        if wing:ball(ob,(s*(w-wing*.6),5,z-3),(wing+1,wing*1.23,wing+1),m['Skin'],20,12)
    # Seat every small detail on the local nasal surface, including the asymmetric tips.
    from mathutils.bvhtree import BVHTree
    surface=BVHTree.FromPolygons(ob.verts,ob.faces)
    def depth_at(u,v):
        hit=surface.ray_cast((u*S,-.5,-v*S),(0,1,0))[0]
        return -hit.y/S-cheek(u,v) if hit is not None else 0
    for s in (-1,1):
        u=s*w*.54+x*.6
        ball(ob,(u,depth_at(u,z+1)-.49,z+1),(w*.168,1.8,1.7),m['Shadow'],16,9)
    if k==10:
        for x,z in [(-11,24),(-5,29),(6,21),(10,28),(1,31),(-13,33),(8,34),(-2,19)]:
            ball(ob,(x,depth_at(x,z)-.22,z),(1.25,1.1,1.2),m['Freckles'],12,7)
    return ob.finish()

# Half width, centre, height, smile curvature, cant, upper teeth, lower teeth, tongue.
MOUTHS=[(55,76,30,11,1,.54,.44,0),(53,78,42,8,3,.25,0,.5),
        (54,76,27,11,8,.51,.45,0),(49,81,34,-6,0,.47,.46,0),
        (49,78,34,7,2,.54,0,.28),(55,77,34,8,1,.58,.39,0),
        (45,78,38,7,0,.65,0,.27),(51,78,33,7,1,.23,0,.32),
        (44,81,47,-13,1,.25,0,.22),(51,79,31,-6,6,.48,.46,0)]
SPEECH={'Rest':(39,80,3,2,0,0,0,0),'Closed':(39,80,2,0,0,0,0,0),
        'A':(40,80,43,2,0,.16,0,.32),'E':(42,80,22,4,0,.45,.05,.24),
        'I':(47,78,16,6,1,.54,.33,0),'O':(23,80,43,-1,0,0,0,.18),
        'U':(16,78,29,0,0,0,0,.1),'F':(34,78,13,1,0,.7,0,.08),
        'R':(33,79,25,1,0,.24,0,.18),'Teeth':MOUTHS[3],'Kiss':(14,79,17,0,0,0,0,0),
        'Smile':MOUTHS[0],'Laugh':MOUTHS[1],'Sad':(41,84,5,-12,0,0,0,0),'Fear':MOUTHS[8]}

def mouth(m,k):
    ob=Part('Mouth.%02d'%k,wrap)
    shape=MOUTHS[k-1]
    def borders(u,spec):
        w,z,h,lift,tilt,upper,lower,tongue=spec
        f=max(.0001,1-u*u)
        t=z-.41*h-lift*u*u-tilt*u
        size=h*f**(.33 if spec in (MOUTHS[3],MOUTHS[9]) else .64)
        cap=smooth((.99-abs(u))/.14)
        top=upper*cap
        if k==5:top*=smooth((abs(u)-.038)/.058)
        if k==7:top*=smooth((.50-abs(u))/.07)
        if k==8 and upper>0:top+=.35*max(0,1-abs(abs(u)-.61)/.15)
        bottom=lower*cap
        tongue*=smooth((.80-abs(u))/.34)
        top=min(top,.965-bottom-tongue)
        lip=1.85*f**.24
        return [t-lip,t,t+size*.013,t+size*(.013+top),t+size*(.987-bottom-tongue),
                t+size*(.987-bottom),t+size*.987,t+size,t+size+lip]
    def point(u,j,spec):
        z=borders(u,spec)[j]
        return (u*spec[0],(1.2,3.1,3.4,3.8,3.3,3.6,3.35,3.1,1.2)[j]+1.95*(1-u*u),z)
    prev=None
    colors=['Lip','Cavity','Tooth','Cavity','Tongue','Tooth','Cavity','Lip']
    for i in range(85):
        u=-.9998+i*1.9996/84
        row=[ob.point(point(u,j,shape),{key:point(u,j,v) for key,v in SPEECH.items()}) for j in range(9)]
        if prev:
            for j,ch in enumerate(colors):
                if j in (2,5) and k in (4,6,7,9,10) and i in (15,29,43,57,71):ch='Shadow'
                ob.face([prev[j],prev[j+1],row[j+1],row[j]],m[ch])
        prev=row
    if k==6:
        # Braces follow the upper incisor contour. Tuck the metal into the
        # head on a full closure rather than leaving a wire over closed lips.
        first=len(ob.verts)
        def bracket(u,spec):
            row=borders(u,spec)
            return (u*spec[0],8,(row[2]+row[3])*.5)
        for i in range(-2,3):
            u=i*.31
            panel(ob,m['Metal'],bracket(u,shape),(9,4,8),1.9,n=4)
        tube(ob,[bracket(i/12,shape) for i in range(-10,11)],m['Metal'],1.26,8,1)
        for i in range(first,len(ob.verts)):
            p=paper(ob.verts[i]);u=p.x/shape[0]
            dz=p.z-bracket(u,shape)[2]
            for key,spec in SPEECH.items():
                x,y,z=bracket(u,spec)
                d=p.y-cheek(p.x,p.z)
                if spec[2]*spec[5]<8:d=-12
                ob.shapes[key][i]=xyz(wrap((x,d,z+dz)))
    return ob.finish()
