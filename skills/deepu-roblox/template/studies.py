"""Small silent motion studies, each with its own clock. Run in a fresh template."""
from pathlib import Path
from copy import deepcopy
import argparse
import shutil
from direct import write,load,require

ROOT=Path(__file__).resolve().parent

def clock(beats,frame_counts):
    require(len(beats)==len(frame_counts),'One duration per line')
    lines=[]
    j=0
    for b,frames in zip(beats,frame_counts):
        text=b['line']
        words=text.split()
        length=frames/30
        step=(length-.2)/len(words)
        tokens=[dict(word=w,start=round(j/30+.1+i*step,6),end=round(j/30+.1+(i+.84)*step,6)) for i,w in enumerate(words)]
        lines.append(dict(text=text,start=tokens[0]['start'],end=tokens[-1]['end'],words=tokens))
        j+=frames
    return dict(source='illustrative silent blocking only',duration=j/30,lines=lines)

def line(text,who,action,hit,*jobs,listener=None,**settings):
    require(len(text.split())==len(jobs),text)
    return dict(line=text,place='set',who=who,listener=listener,
                shots=[dict(on=1,action=action,hit=hit,**settings)],
                cues=[{'job':j,'interpret':False} if isinstance(j,str) else j for j in jobs])

def make(kind):
    left=dict(at=[-.76,0],yaw=90,wardrobe='saffron',npc=1,skin='b8764b')
    right=dict(at=[.76,0],yaw=-90,wardrobe='mint',npc=6,skin='ffc27f')
    cast={'Dev':left,'Tara':right}
    if kind=='motion-fx':
        cast={'Deepu':dict(identity='Deepu',avatar='deepu-racer',at=[-4.16,.58],yaw=52),
              'Riya':dict(npc=dict(hair=7,eyes=3,nose=7,mouth=7),role='friend',shirt='db513c',pants='293b5e',skin='e69765',
                          at=[1.52,-.16],yaw=-38)}
        place=dict(set='sports',time='day',palette='ocean',npcs=6,roles=['athlete','coach'],
                   props={'ball':dict(kind='ball',owner='Deepu',hand='left',color='ff914f')})
        beats=[
            line('Deepu tez dauda.','Deepu','run',3,'Start with the ball','Accelerate','Brake at the line',
                 camera='full',move='follow',to=[-1.55,-.91],az=23,show_props=['ball']),
            line('Phir kooda!','Deepu','jump',2,'Crouch','Jump and settle on the ground',
                 camera='full',move='arc-right',az=39,span=4.35,face='determined',
                 motion_fx=['dust',dict(kind='shockwave',strength=.85),dict(kind='shake',strength=.7)]),
            line('Ball fenki.','Deepu','throw',2,'Find Riya','Release from the left hand',
                 listener='Riya',camera='two',move='locked',object='ball',hand='left'),
            line('Riya ne pakdi!','Riya','catch',3,'Follow the ball','Reach out','Catch and absorb',
                 listener='Deepu',camera='two',move='push',object='ball',hand='right',face='grin'),
            line('Waah! Taali taali!','Deepu','clap',2,'Open palms','First clap','Second clap and reopen',
                 camera='cowboy',move='arc-left',az=53,face='happy',clap_on=[2,3],protect_hands=True)]
        counts=[30,38,24,26,32]
    elif kind=='transfer':
        place=dict(set='diner',time='golden',palette='berry',npcs=3,roles=['chef','waiter','guest'])
        beats=[
            line('Dev ne parcel uthaya.','Dev','pickup',4,'Locate the courier','Look down',
                 {'job':'Parcel on the counter','pose':{'pitch':14}},
                 {'job':'Right hand grips','sfx':'click'},listener='Tara',object='parcel',camera='two',move='push',az=8),
            line('Phir Tara ko diya.','Dev','give',4,'Raise the parcel','Meet her eyes','Hands approach',
                 {'job':'Pass ownership','sfx':'pop'},listener='Tara',object='parcel',
                 camera='two',move='arc-left',az=-5,face='smile',reaction='happy'),
            line('Mera parcel!','Tara','cheer',1,{'job':'Keep the parcel','pose':{'left':73,'elbowL':28}},
                 {'job':'Show the label','pose':{'left':80,'turn':29,'elbowL':12}},camera='medium',az=-52,move='pull',face='grin',prop='parcel')]
        counts=[51,51,32]
    elif kind=='seat':
        left.update(at=[0,-.16],yaw=-18,wardrobe='orchid',npc=6)
        cast={'Tara':left}
        place=dict(set='library',time='day',palette='orchard',npcs=2)
        beats=[
            line('Tara yahan baithi.','Tara','sit',2,'Check chair','Lower weight','Feet planted',camera='full',az=38,move='arc-left'),
            line('Kitaab padhi.','Tara','read',1,'Hold book',{'job':'Blink over page','blink':True},camera='cowboy',az=21,move='push'),
            line('Phir khadi hui.','Tara','stand',2,'Lean forward','Stand up','Recover',camera='full',move='locked')]
        counts=[45,36,42]
    elif kind=='paths':
        left.update(at=[-1.75,.18],yaw=0,wardrobe='pine')
        right.update(at=[1.33,0],yaw=0,wardrobe='cobalt')
        place=dict(set='park',time='day',palette='mint',npcs=10,weather='leaves',particles=35,
                   assets=[dict(file='kits/kaykit-furniture/cactus_medium_A.gltf',at=[-1.75,-1.54,0],
                                scale=.63,footprint=[.58,.55,1.25])])
        beats=[
            line('Dono alag chale.','Dev','walk',2,'Start together','Different routes','Clear the planter',
                 listener='Tara',to=[-1.75,-3.22],camera='wide',move='locked',
                 tracks={'Tara':{'action':'run','to':[1.33,-4.35],'metres_per_second':3.1}}),
            line('Tara pehle pahunchi!','Tara','celebrate',2,'First runner','Arms up','Dev reacts',listener='Dev',
                 face='happy',camera='two',move='arc-right',tracks={'Dev':{'action':'shrug','hit':3,'face':'confused'}})]
        counts=[94,40]
    elif kind=='traffic':
        left.update(at=[-2.8,-2.12],yaw=90,wardrobe='ember')
        cast={'Dev':left}
        place=dict(set='street',time='night',traffic=True,palette='twilight',npcs=16)
        beats=[line('Gaadi aage badhi.','Dev','drive',2,'Hands on bar','Accelerate','Brake',
                    to=[2.8,-2.12],camera='full',span=6.9,move='follow',az=24)]
        counts=[75]
    elif kind=='door':
        left.update(at=[0,0],yaw=0,wardrobe='sea')
        cast={'Dev':left}
        place=dict(set='hallway',time='day',palette='sunrise',npcs=3)
        beats=[line('Usne darwaza khola.','Dev','open',2,'Find handle',{'job':'Touch handle','sfx':'click'},'Door swings',
                    camera='full',move='arc-left',az=47,object='door'),
               line('Kaun hai?','Dev','question',1,{'job':'Look around','bubble':'Hello?'},'Listen',face='confused',camera='medium',az=42,move='push')]
        counts=[44,34]
    elif kind=='greeting':
        place=dict(set='beach',time='golden',palette='ocean',npcs=8,roles=['surfer','fisherman'])
        beats=[line('Ek high five!','Tara','high_five',3,'Wind up','Reach up',{'job':'Palms meet','sfx':'snap'},
                    listener='Dev',camera='two',move='arc-left',face='happy',hand='left',receive_hand='right'),
               line('Yay!','Dev','jump',1,{'job':'Celebrate','effect':'burst'},chorus=['Tara'],crowd_jump=True,camera='group',move='locked',face='laugh')]
        counts=[42,36]
    elif kind=='cups':
        left.update(at=[.21,-.11],yaw=-8,role='mom',wardrobe='5f3276g7xc',npc=8,skin='ffc392')
        cast={'Ira':left}
        place=dict(set='kitchen',time='day',palette='mint',npcs=0)
        beats=[
            line('ईरा ने दो कप उठाए।','Ira','pickup',5,'Find Ira','Check both sides',
                 {'job':'Show two separate cups','quantity':dict(kind='cup',count=2)},
                 'One per hand',{'job':'Lift both cups','sfx':'click'},object='cup',camera='full',az=-17,move='push',face='determined'),
            line('दोनों मेरे हैं!','Ira','smile',2,{'job':'Show both grips','pose':{'left':48,'right':48}},
                 {'job':'Raise a cup','pose':{'left':60,'right':69}},
                 {'job':'A small smile','blink':True},camera='medium',move='truck-right',face='smile',protect_hands=True)]
        counts=[65,36]
    elif kind=='mystery':
        cast={'Neel':dict(at=[0,-.43],yaw=8,wardrobe='cobalt',npc=5,skin='d78750')}
        place=dict(set='office',time='night',palette='twilight',npcs=0)
        beats=[
            line('Neel ne box khola.','Neel','open',4,'Examine the desk','Pause','Trace the hinge',
                 {'job':'Lift lid','sfx':'click'},camera='full',az=-28,move='push',face='worried',object='box'),
            line('Kuch bhi nahi?','Neel','question',3,'Check inside','Check again',{'job':'Raise brow','brow':.8,'effect':'question'},
                 camera='medium-close',az=-23,move='pull',face='confused')]
        counts=[61,39]
    elif kind=='snack':
        cast={'Ish':dict(at=[-.2,-.16],yaw=6,role='pupil',wardrobe='8sbvxs8fn8',npc=2,skin='fab272')}
        place=dict(set='cafeteria',npcs=4,time='day',roles=['pupil','lunch lady','teacher'],palette='sunrise')
        beats=[
            line('Ish ne seb uthaya.','Ish','pickup',4,'Approach snack','Watch the stem','Show apple','Grip apple',
                 camera='cowboy',az=-26,move='truck-left',object='apple',face='neutral'),
            line('Aur phir khaya.','Ish','eat_at_face',3,'Bring it up','Find mouth','Bite and chew',
                 camera='medium-close',move='push',face='smile',az=23,object='apple',protect_hands=True)]
        counts=[49,49]
    elif kind=='relay':
        left.update(at=[-1.58,-.15],yaw=27,wardrobe='9fnbpnh4hg',npc=3)
        right.update(at=[1.58,-.08],yaw=-22,wardrobe='qjvjp5q37q',npc=10,skin='b97951')
        cast={'Zoya':right,'Avi':left}
        place=dict(set='sports',npcs=12,roles=['coach','athlete'],palette='berry')
        beats=[
            line('Avi threw the ball.','Avi','throw',2,'Plant feet and wind up','Release the ball','Follow its flight','Eyes on ball',listener='Zoya',
                 camera='two',move='locked',object='ball',hand='left',face='determined'),
            line('Zoya caught it!','Zoya','catch',2,'Track with eyes',{'job':'Secure the ball','sfx':'hit'},'Absorb the force',listener='Avi',
                 camera='two',move='push',object='ball',hand='right',face='grin')]
        counts=[39,42]
    elif kind=='applause':
        left.update(at=[0,-.18],yaw=9)
        cast={'Dev':left}
        place=dict(set='school',time='day',npcs=3,palette='mint')
        beats=[line('Dev: taali, taali, taali!','Dev','clap',2,'Wind up','First clap','Rebound and clap','Final clap',
                    camera='cowboy',az=-20,move='push',face='happy',clap_on=[2,3,4],protect_hands=True)]
        counts=[67]
    elif kind=='journey':
        place=dict(set='kitchen',time='day',npcs=0,palette='mint')
        beats=[
            line('Dev ne parcel uthaya.','Dev','pickup',4,'Find Dev','Eyes down','On the counter','Right grip',
                 object='parcel',camera='two',listener='Tara',az=8,move='push'),
            line('Tara bahar thi.','Tara','wave',2,'Outside','Call Dev','Wait',camera='full',move='locked'),
            line('Usne Tara ko diya.','Dev','give',4,'Arrive with parcel','Look at Tara','Offer','Pass',
                 object='parcel',listener='Tara',camera='two',move='arc-left',face='smile',reaction='happy'),
            line('Tara laut aayi.','Tara','carry',2,'Return','Keep left grip','Steady',camera='two',
                 listener='Dev',object='parcel',move='push'),
            line('Parcel rakh diya.','Tara','place',2,'Check ledge','Set down','Release',camera='cowboy',
                 az=-33,move='locked',object='parcel'),
            line('Dev muskuraya.','Dev','smile',2,'Outside again','Smile',camera='medium',move='push',face='smile')]
        for b,site in zip(beats,('set','porch','hall','set','set','hall')):b['place']=site
        counts=[51,31,50,36,38,31]
    else:raise ValueError(kind)
    story=dict(title='Motion study · '+kind,lang='hi',engine='eevee',look='natural',samples=24,demo=True,captions=False,
                 seed=701+len(kind),cast=cast,places={'set':place},beats=beats)
    if kind=='motion-fx':story.update(lead='Deepu',motion_fx='auto')
    if kind=='journey':
        story['travel_props']=['parcel']
        story['places'].update(porch=dict(set='suburb',actors=['Tara'],npcs=0),
                               hall=dict(set='hallway',npcs=0,time='day',palette='mint'))
    return story,clock(beats,counts)

STUDIES=('transfer','seat','paths','traffic','door','greeting','cups','mystery','snack','relay','applause','journey')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('name',choices=(*STUDIES,'motion-fx'))
    ap.add_argument('destination',type=Path)
    args=ap.parse_args()
    dest=args.destination.expanduser().resolve()
    require(not dest.is_relative_to(ROOT) and not dest.exists(),'Choose a fresh sibling directory')
    s,t=make(args.name)
    shutil.copytree(ROOT,dest,ignore=shutil.ignore_patterns('out','__pycache__','drafts','voice','*.blend1','*.pyc'))
    (dest/'voice').mkdir()
    write(dest/'story.json',s)
    write(dest/'voice/timing.json',t)
    print('Silent study:',dest)
