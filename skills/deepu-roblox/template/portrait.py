"""Curved face geometry for live R15 actors. The static model library stays immutable.

Coordinates are head-local metres. Every pose has the same vertex order. A shaded
surface under the eyelid moves with the iris, while the eye outline stays put.
Only install() and _material() need Blender; the geometry can be tested in Python.
"""
from math import sqrt, sin, pi, hypot


def surface(person, x):
    a = .282 + (person['face'] % 5 - 2) * .0035
    b = .266 + ((person['face'] // 3) % 3 - 1) * .003
    return -b * max(.001, 1 - abs(x/a)**2.36)**(1/2.36)


class Print:
    def __init__(self, person):
        self.person, self.xyz, self.faces, self.labels = person, [], [], []

    def strip(self, label, count, section):
        for i in range(count):
            x, low, high, raised = section(2*i/(count-1)-1)
            y = surface(self.person, x) - raised
            n = len(self.xyz)
            self.xyz.extend([(x, y, low), (x, y, high)])
            if i:
                self.faces.append((n-2, n, n+1, n-1))
                self.labels.append(label)


def gaze(x, z, blink=0, wink=0):
    """Constrain diagonal looks to the lid and let the pupil disappear during a blink."""
    strength = max(0., 1.-max(0.,blink)-max(0.,wink)) / max(1., hypot(x,z))
    x, z = x*strength, z*strength
    return {'Gaze.L':max(x,0.), 'Gaze.R':max(-x,0.),
            'Look.Up':max(z,0.), 'Look.Down':max(-z,0.)}


def eyes(person, key='Basis'):
    out = Print(person)
    style, brow = person['eye'], person['brow']
    cx = .106 + .003 * (style % 4)
    w, h = .048 + .002*(style % 3), .051 + .002*(style % 5)
    for side in (-1, 1):
        shut = key == 'Blink' or (side == -1 and key == 'Wink.R')
        wide = key == 'Wide'
        gx = .010 * ((key == 'Gaze.L')-(key == 'Gaze.R'))
        gz = .010 * ((key == 'Look.Up')-(key == 'Look.Down'))
        centre = .002 + .002*(brow % 3)
        cant = .002 + (style % 3 - 1)*.001
        # Fold vertically into the lid. Preserve layer depth during the entire
        # blink so the outline cannot cross the sclera on a half-closed eye.
        def oval(label, dx, dz, rx, rz, depth, n=35):
            def section(t):
                q = dx + rx*t
                x = side*cx + q
                u = q / w
                arc = sqrt(max(0.,1.-t*t))
                if shut:
                    z = centre-.009+.006*u*u + side*cant*u
                    radius = .0058*arc**.56 if label == 'Liner' else 0.
                    return x,z-radius,z+radius,depth+.0011*(1.-u*u)
                z = centre + dz + side*cant*u
                r = rz*arc**.92
                if wide and label in ('Liner','White'):
                    r *= 1.13
                    z += .003
                return x,z-r,z+r,depth+.0011*(1.-u*u)
            out.strip(label,n,section)
        oval('Liner',0,0,w,h,.003)
        oval('White',0,-.0018,w-.0056,h-.0078,.0039)
        ix, iz = gx-side*.002, gz-.003
        rw, rh = w*.637, h*.672
        oval('Rim',ix,iz,rw,rh,.0048)
        oval('Iris',ix,iz,rw-.0031,rh-.0037,.0057)
        oval('Honey',ix,iz-.006,rw*.78,rh*.74,.00645)
        oval('Pupil',ix,iz+.002,rw*.765,rh*.826,.00725)
        oval('Window',ix-.0114,iz+.013,.0088,.0092,.0084,19)
        oval('Bounce',ix+.0136,iz-.0138,.00365,.00375,.0082,15)
        def arch(t):
            u = side*t
            x = side*(cx+.0015) + .056*t
            slope = (brow-3)*.0024 + .023*(key=='Angry') - .021*(key=='Worried')
            z = .088+.002*(style%3) + (.009+.001*brow)*(1-t*t) + slope*u
            z += .017*(key=='Lift') - .006*(key=='Angry') + side*.007*(key=='Asymmetry')
            r = (.009+.001*(brow%3)) * (1-.31*u) * max(0.,1-t**8)**.38
            return x,z-r,z+r,.0041
        out.strip('Brow',27,arch)
        if person['id']==0 or person.get('accessory')=='freckles':
            for dx,dz,r in ((.133,-.071,.0031),(.151,-.064,.0039),(.166,-.073,.0028)):
                def dot(t):
                    z=dz+side*.0017
                    size=r*sqrt(max(0.,1.-t*t))
                    return side*dx+t*r,z-size,z+size,.0023
                out.strip('Freckle',11,dot)
    return out


# Full width, full height, corner lift, upper enamel, tongue, asymmetry.
SPEECH = {
    'M':(.163,.012,0,0,0,0), 'sad':(.179,.014,-.029,0,0,0),
    'AA':(.169,.096,.011,.014,.027,0), 'A':(.143,.066,.005,.010,.018,0),
    'O':(.089,.088,.002,.003,.017,0), 'U':(.077,.059,.001,0,.008,0),
    'I':(.191,.036,.014,.016,0,0), 'E':(.182,.059,.008,.018,.010,0),
    'T':(.158,.029,.005,.011,0,0), 'V':(.143,.023,.002,.009,0,-.006),
    'R':(.114,.039,.002,.007,.006,0), 'S':(.176,.026,.007,.012,0,0),
    'grin':(.202,.048,.025,.023,0,.005), 'smile':(.184,.013,.029,0,0,.006),
    'sigh':(.139,.05,-.013,.004,.012,0), 'Rest':(.162,.011,.012,0,0,0),
    'Kiss':(.056,.033,.003,0,.006,0), 'Fear':(.142,.067,-.021,.016,.012,0),
    'Laugh':(.199,.089,.024,.022,.023,.002), 'Smirk':(.168,.012,.017,0,0,.015)
}
ALIASES = {'Closed':'M','Teeth':'S','F':'V','Sad':'sad','Smile':'smile'}


def mouth(person, key='Rest'):
    width,height,curve,enamel,tongue,tilt = SPEECH[ALIASES.get(key,key)]
    if key == 'Rest':
        curve += (person['smile']-4)*.002
        tilt += (person['smile']%3-1)*.003
    out = Print(person)
    # Centre pair 32/33 remains available for projected mouth aperture checks.
    for label,span,depth in [('Line',1.,.003),('Inside',.90,.00385),('Enamel',.748,.0048),
                            ('Tongue',.65,.00485),('Tip',.49,.0056)]:
        def section(t):
            u = span*t
            x = u*width*.5
            mid = -.098 + curve*u*u + tilt*u
            half = .5*height * max(0.,1.-u*u)**(.33 if height<.018 else .52)
            lo,hi = mid-half,mid+half
            if label == 'Inside':
                radius = max(0.,half-.0062)*(1-t**8)
                lo,hi = mid-radius,mid+radius
            elif label == 'Enamel':
                hi -= .0074 + .0009*t*t
                lo = hi - enamel*(1-t**4)
            elif label in ('Tongue','Tip'):
                lo += .0074
                if label=='Tip':
                    lo += tongue*.18
                    hi = lo + tongue*.41*(1-t*t)
                else:
                    hi = lo + tongue*(1-t*t)
            return x,lo,hi,depth
        out.strip(label,33,section)
    return out


SWATCHES = {
    'Liner':'170f19','White':'f5f1ef','Rim':'211321','Iris':'492938','Honey':'814529',
    'Pupil':'130f1d','Window':'fffdf6','Bounce':'e0eaff','Brow':'29161b',
    'Line':'180d17','Inside':'411626','Enamel':'fff6e8','Tongue':'ad293e','Tip':'e25154',
    'Freckle':'894633'
}


def _material(label, person):
    import bpy
    def linear(code):
        vals=[int(code[i:i+2],16)/255 for i in (0,2,4)]
        return tuple(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in vals)+(1.,)
    code = SWATCHES[label]
    if label=='Brow':
        code = person.get('hair_color',code)
    elif label=='Iris':
        code = ('522c27','3a3041','263b42')[person['id']%3]
    elif label=='Honey':
        code = ('894832','67434b','405b59')[person['id']%3]
    name = 'Portrait · '+label+' '+code
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=linear(code)
    shader=m.node_tree.nodes.get('Principled BSDF').inputs
    # A small diffuse contribution keeps the whites in the light of the set;
    # the two pinlights stay legible in shade without a glossy plastic eye.
    mix = .92 if label in ('Window','Bounce') else .62 if label in ('White','Enamel') else .44
    color=linear(code)
    shader['Base Color'].default_value=tuple(c*(1-mix) for c in color[:3])+(1.,)
    shader['Emission Color'].default_value=color
    shader['Emission Strength'].default_value=mix
    shader['Roughness'].default_value=.73
    shader['Specular IOR Level'].default_value=.008
    m['channel']=label
    m['swatch']=code
    return m


def install(obj, person, part):
    """Replace a scene-local print; preserve the object, modifier, keys and binding."""
    import bpy
    if part not in ('eyes','mouth'):
        raise ValueError('Expected eyes or mouth')
    old = obj.data
    if old.get('portrait_version')=='7.2':
        return
    if old.get('label',part.title()+'.Print')!=part.title()+'.Print':
        raise ValueError('Unexpected face part')
    names = list(old.shape_keys.key_blocks.keys())[1:]
    ad = old.shape_keys.animation_data
    if ad and (ad.drivers or ad.nla_tracks):
        raise ValueError('Bake custom facial drivers before converting the print')
    if part=='eyes':
        names += [n for n in ('Look.Up','Look.Down','Asymmetry') if n not in names]
        draw,rest = eyes,'Basis'
    else:
        draw,rest = mouth,('M' if 'M' in names else 'Rest')
    poses = [draw(person, k) for k in [rest,*names]]
    base=poses[0]
    mesh=bpy.data.meshes.new('Portrait · '+person['name']+' '+part)
    mesh.from_pydata(base.xyz,[],base.faces)
    labels=list(dict.fromkeys(base.labels))
    for label in labels:
        mesh.materials.append(_material(label,person))
    for poly,label in zip(mesh.polygons,base.labels,strict=True):
        poly.material_index=labels.index(label)
        poly.use_smooth=True
    for prop in old.keys():
        if prop!='stock_key':
            mesh[prop]=old[prop]
    mesh['portrait_version']='7.2'
    mesh['cast_key']=person['key']
    mesh['label']=part.title()+'.Print'
    obj.data=mesh
    if obj.modifiers.get('R15 bind') or any(m.type=='ARMATURE' for m in obj.modifiers):
        group=obj.vertex_groups.get('Head') or obj.vertex_groups.new(name='Head')
        group.add(list(range(len(mesh.vertices))),1.,'REPLACE')
    obj.shape_key_add(name='Basis')
    for name,pose in zip(names,poses[1:],strict=True):
        if pose.faces!=base.faces:
            raise ValueError('Shape topology differs: '+name)
        k=obj.shape_key_add(name=name,from_mix=False)
        for v,pt in zip(k.data,pose.xyz,strict=True):
            v.co=pt
        if name in old.shape_keys.key_blocks:
            k.value=old.shape_keys.key_blocks[name].value
    if ad and ad.action:
        data=mesh.shape_keys.animation_data_create()
        data.action=ad.action
        if hasattr(ad,'action_slot') and ad.action_slot:
            data.action_slot=ad.action_slot
    mesh.update()
