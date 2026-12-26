"""Shared picture settings. The planner and Blender use the same defaults."""
from math import isfinite

LOOK='natural'
EXPOSURE=-.18
SHUTTER=.22
PORTRAITS={'close','medium-close','extreme-close','reaction','eye','ots','reverse-ots','three-quarter','medium','cowboy','profile'}
WIDE={'wide','extreme-wide','group','bird','top','drone','two'}
LENSES={'wide':36,'full':41,'group':35,'two':46,'medium':50,'medium-close':56,
        'cowboy':47,'three-quarter':52,'close':64,'reaction':60,'eye':58}

def transform(settings):
    name=settings.get('transform','AgX')
    if name not in ('AgX','Khronos PBR Neutral'):
        raise ValueError('Choose AgX or Khronos PBR Neutral for the picture transform')
    return name

def validate(settings):
    transform(settings)
    if settings.get('look',LOOK)!=LOOK:
        raise ValueError('Set look to "natural" or remove the look field.')
    for key,default,lo,hi in (('exposure',EXPOSURE,-8,8),('shutter',SHUTTER,0,1)):
        v=settings.get(key,default)
        if type(v) not in (int,float) or not isfinite(v) or not lo<=v<=hi:
            raise ValueError(f'{key}: use a number from {lo} to {hi}')
    return LOOK

def lens(cut,angle,move):
    """Hold an entire group in focus, isolate the eyes on singles."""
    if angle in LENSES:cut.setdefault('lens',LENSES[angle])
    stop=10 if angle in WIDE else 7.1
    if angle in PORTRAITS:stop=5.6 if angle in ('medium','cowboy','profile') else 4.5
    if angle in ('insert','macro','extreme-close'):stop=6.3
    if cut.get('protect_hands') or len(cut.get('keep',[]))>1:stop=max(8,stop)
    cut.setdefault('fstop',2.8 if move=='rack' else stop)

def defocus(shot):
    return shot['move']=='rack' or shot['fstop']<8

def palette(place):
    """Linear environment fill, horizon, zenith and sky texture at one cut."""
    sky={
        'day':((.32,.4,.55),(1.19,1.58,2.04),(.115,.45,1.19),.22),
        'golden':((.47,.34,.28),(2.38,1.04,.4),(.255,.44,.78),.26),
        'night':((.068,.093,.185),(.054,.098,.213),(.006,.017,.066),.08)
    }
    when=place.get('time','day')
    fill,low,high,cloud=sky[when]
    if place['set']=='space':
        return (.045,.055,.105),(.009,.013,.041),(.002,.003,.014),0.
    weather=place.get('weather')
    if weather in ('rain','snow','mist'):
        strength={'rain':.51,'snow':.94,'mist':.77}[weather]
        def soften(c,t):
            average=sum(c)/3
            return tuple(strength*((1-t)*x+t*average) for x in c)
        fill=soften(fill,.48)
        low=soften(low,.57)
        high=tuple(.5*a+.5*b for a,b in zip(low,soften(high,.73)))
        cloud=.12
    return fill,low,high,cloud
