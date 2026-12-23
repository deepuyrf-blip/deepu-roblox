"""Plan collision-free ground routes. All distances and bounds use scene metres."""
import math,heapq

OUTDOOR=('city','downtown','oldtown','market','suburb','meadow','plaza','forest','hills',
         'beach','sports','park','campus','space','street')
INDOOR=('living','classroom','diner','library','bedroom','kitchen','hallway','cafeteria','bathroom','office','school')
PAVED=('plaza','street','park','city','downtown','oldtown','market','suburb','campus')

def bounds(place):
    """Floor footprint: [minX,minY,maxX,maxY,topZ,name]."""
    rows=[]
    if place['set'] in PAVED:
        for k in (-1,1):
            def footprint(cx,y,w,d,h,name):
                x=k*cx
                rows.append([x-w/2,y-d/2,x+w/2,y+d/2,h,name])
            footprint(3.9,1.21,1.68,.55,.51,'bench')
            footprint(5.4,1.18,1.57,1.49,5,'planter')
            footprint(4.55,1.1,.14,.14,3.8,'lamp')
            footprint(4.55,9.52,.14,.14,3.8,'back lamp')
            for j in range(1,4):
                footprint(5.4+.8*j,10.15+j*.95,1.57,1.49,5,'tree bed')
    for i,b in enumerate(place.get('solids',[])):
        if len(b)<4 or not all(math.isfinite(v) for v in b[:5]) or b[0]>=b[2] or b[1]>=b[3]:
            raise ValueError('solids: expected [xmin,ymin,xmax,ymax,topZ]')
        rows.append([*b[:4],b[4] if len(b)>4 else 10,'solid '+str(i+1)])
    for a in place.get('assets',[]):
        if 'footprint' not in a:continue
        x,y,z=a.get('at',(0,0,0)); w,d,h=a['footprint']
        if min(w,d,h)<=0:raise ValueError('asset footprint needs positive world dimensions')
        rows.append([x-w/2,y-d/2,x+w/2,y+d/2,z+h,a['file']])
    return rows

def expanded(rect,margin):
    x,y,X,Y=rect[:4]
    return (x-margin,y-margin,X+margin,Y+margin)

def inside(p,rect):
    return rect[0]<=p[0]<=rect[2] and rect[1]<=p[1]<=rect[3]

def intersects(a,b,r):
    lo,hi=0.,1.
    for j in range(2):
        u=b[j]-a[j]
        if abs(u)<1e-9:
            if not r[j]<=a[j]<=r[j+2]:return False
        else:
            m,n=sorted(((r[j]-a[j])/u,(r[j+2]-a[j])/u))
            lo,hi=max(lo,m),min(hi,n)
            if lo>hi:return False
    return True

def valid(p):
    return len(p)==2 and -10<p[0]<10 and -6<=p[1]<=1.3

def route(a,b,obstacles,radius=.60):
    if not (valid(a) and valid(b)):raise ValueError('Movement outside performance zone')
    rs=[expanded(r,radius) for r in obstacles if r[4]>.025]
    blocks=[r for r in obstacles if r[4]>.025]
    for r,src in zip(rs,blocks):
        if inside(a,r) or inside(b,r):raise ValueError(f'Position intersects {src[5]}: move endpoint or prop')
    def free(u,v):return not any(intersects(u,v,r) for r in rs)
    if free(a,b):return [list(a),list(b)]
    nodes=[a,b]
    for r in rs:
        x,y,X,Y=expanded(r,.045)
        for v in [(x,y),(x,Y),(X,y),(X,Y)]:
            if valid(v) and not any(inside(v,w) for w in rs):nodes.append(v)
    todo=[(0.,0,[0])];seen=set()
    while todo:
        dist,i,path=heapq.heappop(todo)
        if i in seen:continue
        if i==1:return [list(nodes[j]) for j in path]
        seen.add(i)
        for j,v in enumerate(nodes):
            if j not in seen and free(nodes[i],v):
                heapq.heappush(todo,(dist+math.dist(nodes[i],v),j,path+[j]))
    raise ValueError('No clear ground route. Change blocking or split the move.')

def length(path):
    return sum(math.dist(a,b) for a,b in zip(path,path[1:]))

def sample(path,dist):
    for a,b in zip(path,path[1:]):
        step=math.dist(a,b)
        if dist<=step and step>1e-7:
            return [x+(y-x)*max(0.,dist/step) for x,y in zip(a,b)]
        dist-=step
    return list(path[-1])

def heading(path,dist):
    a=sample(path,max(0,dist-.25))
    b=sample(path,dist+.25)
    return math.degrees(math.atan2(b[0]-a[0],a[1]-b[1]))

def terrain(place,xy):
    for r in place.get('platforms',[]):
        if inside(xy,r):return r[4]
    return place.get('ground_z',0.)

def lanes(place):
    """Reserve non-overlapping pedestrian slots including the full sway of each lane."""
    count=place.get('npcs',0)
    if not count:return []
    kind=place['set']
    indoor=kind in INDOOR
    blockers=bounds(place)
    # Keep the centre free for walking leads. Furniture lives beyond the reserved strip.
    result=[]
    for j in range(1 if indoor else 10):
        y=2.53 if indoor else 2.42+.97*j
        drift=0 if indoor or j%2==0 else .76
        # 3/5/9 staggered slots at small counts. At full density use all safe columns.
        cols=12 if indoor else max(4,min(16,math.ceil(count/7)+1))
        if drift:cols=min(15,cols)
        for k in sorted(range(cols),key=lambda k:abs(k-(cols-1)/2)):
            x=(k-(cols-1)/2)*(1.36 if indoor else 1.28)+(.14 if j%2 else -.14)
            if any(o[0]-.62-drift<=x<=o[2]+.62+drift and o[1]-.62<=y<=o[3]+.62 for o in blockers):continue
            if abs(x)+drift>10.10:continue
            if kind=='street' and y>10.5:continue
            result.append((x,y,j,drift))
            if len(result)==count:return result
    raise ValueError(f'Only {len(result)} safe pedestrian slots in {kind}; reduce npcs or clear obstacles')
