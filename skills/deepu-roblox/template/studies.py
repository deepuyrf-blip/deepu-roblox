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

# Each precision study also has an editable director's sheet. Keep the
# source takes (including the deliberate locked-camera tests) intact.
STUDY_PROMPTS={
    'motion-fx':(
        'Track Deepu across the pitch as he brakes with the ball in his left hand. Let the field markings show his speed.',
        'Arc around the crouch and jump. Catch the dust and the short impact wave as his shoes reach the dry turf.',
        'Hold Deepu and Riya in the same frame. Follow the ball out of his left palm and keep the trail attached through the cut.',
        'Move toward Riya as she meets the ball with her right palm. Follow her arm down as she takes the weight.',
        'Arc past the D locket as Deepu applauds. Let the palms separate between the two sparks and open after the last clap.'),
    'transfer':(
        'Find Dev at the diner counter. Keep the parcel on its support until his right palm closes on the sling.',
        'Stay with the lifted parcel. Show both grips at the handoff and follow the weight into Tara’s left hand.',
        'Ease back as Tara brings the label forward. Keep her smile and the same left grip in view.'),
    'seat':(
        'Follow Tara down into the library chair. Check the seat cushion and both planted shoes as her weight settles.',
        'Move from the book to the small blink over its edge. Keep the light soft on her near eye.',
        'Keep the chair in view as Tara leans forward, drives through both feet and straightens.'),
    'paths':(
        'Show the two routes through the park. Keep the planter visible as Dev walks around it and Tara sprints ahead on the right.',
        'Catch Tara at the finish and follow her arms up. Widen to include Dev shrugging behind her.'),
    'traffic':(
        'Follow the car along the lit street. Let the lamps pass over the hood and keep Dev’s hands on the wheel.',),
    'door':(
        'Move alongside Dev in the hallway. Show the knob under his right palm and follow the door as it swings clear.',
        'Move toward Dev as he looks into the opening. Keep the question on his face and the doorway behind him.'),
    'greeting':(
        'Establish the beach and both friends. Keep Tara’s left hand and Dev’s right hand clear against the water at contact.',
        'Widen on the rebound to show both friends lift off. Follow the crowd’s delayed jump and return to the sand.'),
    'cups':(
        'Reveal the kitchen counter and both cups. Show each palm meet its own handle before Ira lifts the pair.',
        'Follow both grips as Ira raises the cups. Keep their rims below the smile and leave the background quiet.'),
    'mystery':(
        'Move past the desk to Neel’s hand on the box. Let the dark lid clear the lit interior before revealing it is empty.',
        'Look from the empty space to Neel’s raised brow. Hold the final glance back into the box.'),
    'snack':(
        'Track Ish’s hand to the apple on the cafeteria table. Hold the stem in view as he lifts it.',
        'Stay on the free side of the face. Follow the apple to his mouth and ease back as he starts chewing.'),
    'relay':(
        'Reveal Avi planting his feet on the sports field. Keep the ball visible in his left hand and follow its arc towards Zoya.',
        'Match the flying ball into Zoya’s eyeline. Keep the catch clear in her right palm and follow her arm as it gives.'),
    'applause':(
        'Move toward Dev in the school hall. Show three distinct palm contacts with a full rebound between each pair.',),
    'journey':(
        'Start at the kitchen ledge. Show Dev taking the parcel by the sling with his right hand.',
        'Reveal Tara waiting on the porch and follow her wave. The parcel stays with Dev inside.',
        'Bring the parcel back into view in the hall. Follow Dev’s right grip until Tara takes it in her left hand.',
        'Match Tara’s left grip back into the kitchen. Show the parcel clearing the furniture as she turns.',
        'Track the parcel down to the ledge. Hold the support in frame as Tara lets the sling go.',
        'Return to Dev in the hall. Let his shoulders ease and move in on the smile.'),
}

def make(kind):
    if kind=='school-route':
        # Keep one spoken line and one book across the three locations.
        beat=line('Deepu gali mein dauda, school gate par ruka aur class mein muskuraya.','Deepu','run',4,
                  'Descend past the street façades toward Deepu',
                  dict(job='Drop alongside the first step',view=dict(camera='low',move='lead')),
                  dict(job='Stay with the book in his left hand',view=dict(camera='three-quarter',move='truck-left',show_props=['book'])),
                  dict(job='Follow him past the end of the lane',view=dict(camera='full',move='follow')),
                  dict(job='Find the same hand just outside school',view=dict(camera='wide',move='crane-down',az=-14,show_props=['book'])),
                  dict(job='Let the gate frame his shoulders',pose=dict(turn=7,lean=4)),
                  dict(job='Shift his weight onto the front foot',view=dict(camera='full',move='arc-left',az=-28)),
                  dict(job='Catch the book as he brakes',pose=dict(lean=7,turn=-8),view=dict(camera='cowboy',move='push',az=17,show_props=['book'])),
                  dict(job='Match the book and bent elbow inside',view=dict(camera='medium',move='truck-left',az=-12,show_props=['book'])),
                  dict(job='Reveal the desks behind his shoulder',view=dict(camera='three-quarter',move='pull',az=27)),
                  dict(job='Look across the room',pose=dict(turn=12,gaze=.55)),
                  dict(job='Let the smile reach his eyes',pose=dict(turn=-4,tilt=5,gaze=-.1),
                       view=dict(camera='medium-close',move='arc-right',az=-15)))
        beat.update(place='lane',speaker=None,shots=[
            dict(on=1,hit=4,action='run',to=[.35,-1.55],
                 prompt='Descend past the houses and sweep low with Deepu. Follow the book in his left hand as he runs out of the lane.'),
            dict(on=5,hit=8,action='stop',place='gate',
                 prompt='Cut to the school gate on the same stride. Let him brake on the front foot and catch the book against his side.'),
            dict(on=9,hit=12,action='smile',place='room',face='smile',
                 prompt='Match the left hand in the classroom. Reveal the desks, then arc toward his eyes as the smile spreads. Leave the picture clean.')])
        story=dict(title='Deepu · The first bell',lang='hi',engine='eevee',look='natural',samples=24,demo=True,
                   captions=False,cut_mode='word',motion_fx='auto',seed=720,lead='Deepu',travel_props=['book'],
                   cast={'Deepu':dict(avatar='deepu-teal',identity='Deepu',at=[-.55,.5],yaw=20)},
                   places={'lane':dict(set='street',time='day',theme='heritage',npcs=0,key_side=-1,
                                       props={'book':dict(kind='book',owner='Deepu',hand='left')}),
                           'gate':dict(set='campus',sign='MEADOW SCHOOL',time='day',npcs=0,key_side=-1),
                           'room':dict(set='classroom',time='day',npcs=0,key_side=-1)},beats=[beat])
        return story,clock([beat],[150])
    if kind=='wet-landing':
        # One unmodified line, three scene prompts, nine camera cuts.
        beat=line('Deepu sadak par dauda, phir kooda aur ruk gaya.','Deepu','run',4,
                  'Find Deepu on the rain-dark street',
                  dict(job='Drop to his first stride',view=dict(camera='low',move='lead',az=21)),
                  dict(job='Follow his shoulder past the paving seam',view=dict(camera='three-quarter',move='truck-right',az=-13)),
                  dict(job='Watch his last long stride',view=dict(camera='full',move='follow',az=19)),
                  dict(job='Catch the hips sinking before lift-off',view=dict(camera='full',move='arc-left',az=-25)),
                  dict(job='Rise with both shoes clear of the ground',view=dict(camera='full',move='crane-up',az=15)),
                  dict(job='Follow water dropping onto the wet ground',view=dict(camera='full',move='truck-left',az=-20)),
                  dict(job='Let the shoulders brake and the pendant settle',pose=dict(lean=6,turn=8),
                       view=dict(camera='cowboy',move='arc-right',az=15)),
                  dict(job='Settle his gaze along the street',pose=dict(turn=-12,gaze=-.5,lean=1),
                       view=dict(camera='medium-close',move='push',az=-16)))
        beat.update(speaker=None,shots=[
            dict(on=1,hit=4,action='run',to=[1.05,-1.86],
                 prompt='Bank down from the rainy street to Deepu. Cut low as his shoes drive past the paving seam. Keep the route clear.'),
            dict(on=5,hit=6,action='jump',
                 prompt='Track the crouch and rise with both shoes in view. Let a small splash spread on the wet paving at landing.'),
            dict(on=7,hit=8,action='stop',
                 prompt='Follow the falling droplets into his planted stop. Arc toward the gold D locket as his weight settles, then catch his gaze.')])
        story=dict(title='Deepu · Rain on the street',lang='hi',engine='eevee',look='natural',samples=24,
                   demo=True,captions=False,cut_mode='word',motion_fx='auto',seed=719,lead='Deepu',
                   cast={'Deepu':dict(avatar='deepu-teal',identity='Deepu',at=[-1.05,.35],yaw=43)},
                   places={'set':dict(set='street',time='golden',weather='rain',theme='heritage',npcs=0,
                                      particles=76,key_side=-1)},beats=[beat])
        return story,clock([beat],[120])
    if kind=='rain-focus':
        # The same street viewed in daylight, during a shower and in night mist.
        # Keep actors, landmarks and the action axis fixed through the time cuts.
        street=dict(set='street',set_seed=806,theme='heritage',npcs=0,key_side=-1)
        places={'day':dict(street,time='day'),
                'rain':dict(street,time='day',weather='rain',particles=65),
                'night':dict(street,time='night',weather='mist')}
        cast={'Deepu':dict(identity='Deepu',avatar='deepu-varsity',at=[.86,.81],yaw=-49),
              'Ira':dict(npc=dict(hair=6,eyes=3,nose=2,mouth=6,seed=875),wardrobe='orchid',
                         at=[-.81,-.73],yaw=66,skin='c38360')}
        day=line('Ira ne dekha.','Ira','look_back',3,
                 'Establish Ira on the near side of the avenue',
                 dict(job='Eyes lead toward Deepu',pose={'gaze':.65,'turn':7},
                      view=dict(camera='medium-close',move='truck-left',az=25)),
                 dict(job='Turn the chin as the gaze settles',pose={'gaze':.87,'turn':38},
                      view=dict(camera='reaction',move='push',az=52)),
                 listener='Deepu',camera='drone',move='drone-pass',az=2,el=42,
                 prompt='Fly past the sunlit street toward Ira. Push toward her eyes as she turns to find Deepu across the road.')
        rain=line('Baarish mein Deepu!','Ira','point',3,
                  dict(job='Ira feels a raindrop on her cheek',pose={'pitch':-4,'tilt':4,'turn':18},
                       blink=True,keys=[dict(offset=6,job='Flinch and turn away from the drop',
                                            pose={'pitch':-17,'tilt':-6,'turn':-9,'lean':-5}),
                                        dict(offset=15,job='Notice the wet pavement',
                                             pose={'pitch':5,'tilt':2,'turn':-33,'lean':1})]),
                  dict(job='Shift focus from Ira to Deepu through the rain',
                       pose={'turn':-34,'pitch':3,'gaze':.75},
                       keys=[dict(offset=11,job='Follow the eyes and turn toward Deepu',
                                  pose={'turn':28,'pitch':-3,'gaze':.96})],
                       view=dict(camera='two',move='rack',az=-12,el=6,span=5.1,lens=63,fstop=1.25)),
                  dict(job='Deepu looks up at the clouds',actor='Deepu',pose={'pitch':-14,'turn':-7},
                       view=dict(subject='Deepu',camera='medium',move='arc-left',az=-30)),
                  listener='Deepu',camera='medium-close',move='arc-left',az=39,el=-16,
                  prompt='A drop hits her cheek. Show the wet paving as she looks down, then shift focus to Deepu looking up.')
        night=line('Phir raat.','Deepu','wave',2,
                   'Find the lit street globes beyond the mist',
                   dict(job='Deepu raises his hand toward Ira',pose={'right':92,'turn':-14},
                        view=dict(camera='cowboy',move='truck-right',az=-23,protect_hands=True)),
                   listener='Ira',camera='wide',move='crane-down',az=4,
                   prompt='Descend between misty pools of street light, then clear the silhouette of his raised hand against the sky.')
        beats=[dict(beat,place=place,speaker=None) for beat,place in zip((day,rain,night),places)]
        story=dict(title='Across the street',lang='hi',engine='eevee',look='natural',samples=24,
                   demo=True,seed=806,lead='Deepu',captions=False,cut_mode='word',motion_fx='auto',
                   places=places,cast=cast,beats=beats)
        return story,clock(beats,[45,60,45])
    if kind=='quick-links':
        # Includes four short unstressed words and a change from travel to
        # dialogue. The timings belong to this silent test, never to a voice.
        cast={'Deepu':dict(identity='Deepu',avatar='deepu-street',at=[-1.8,.1],yaw=42),
              'Tara':dict(npc=7,shirt='d15c35',pants='2f4066',at=[1.38,-1.2],yaw=-65)}
        beats=[
            line('मैदान में वो फिर से दौड़ा।','Deepu','run',6,
                 'Open on the path alongside the fence','Track his front foot across the line',
                 'Stay with his racing shoulder','Load the next stride','Push off the planted foot',
                 'Accelerate towards Tara',camera='drone',move='drone-pass',az=14,el=45,
                  to=[-.38,-1.4],keep=['Deepu'],
                  prompt='Fly along the sports fence at sunset. Follow Deepu with small changes of bearing as his front shoe crosses the line.'),
            line('अब तो तुम भी रुको!','Tara','stop',5,'Tara leans towards the runner',
                 'Her brows tighten','Find his eyes over her shoulder','Her elbow rises',
                 {'job':'Show her right palm and his stop','pose':{'right':107,'elbowR':24},
                  'view':{'camera':'two','move':'truck-left'}},listener='Deepu',
                  camera='medium',move='arc-right',az=-28,reaction='surprise',
                  prompt='Arc toward Tara as she leans forward, then track both actors when her palm stops Deepu. Keep their eyelines clear.')]
        story=dict(title='Quick Hindi links',lang='hi',engine='eevee',look='natural',samples=24,
                   demo=True,seed=821,lead='Deepu',captions=False,cut_mode='word',motion_fx='auto',
                   places={'set':dict(set='sports',time='golden',npcs=2)},cast=cast,beats=beats)
        timing=clock(beats,[40,35])
        for row,starts in zip(timing['lines'],[[4,14,18,21,24,28,39],[41,47,50,54,57,72]]):
            for token,a,b in zip(row['words'],starts,starts[1:]):
                token.update(start=(a-1)/30,end=(b-1.25)/30)
            row.update(start=row['words'][0]['start'],end=row['words'][-1]['end'])
        return story,timing
    if kind=='word-cuts':
        # Same action clock as the five-second motion lab. Edit the picture,
        # including the flight and repeated claps, without restarting the rigs.
        story,timing=make('motion-fx')
        story.update(title='Deepu · The last pass',cut_mode='word',motion_strength=.8)
        run,jump,throw,catch,clap=story['beats']
        for b,text in zip(story['beats'],(
            'Bank down over the pitch. Track Deepu with the ball in his left palm, then cut low as he brakes near the line.',
            'Follow his crouch and lift both shoes above the turf. Ease down with his weight and let the landing raise a little dust.',
            'Push past the ball to reveal Riya. Keep the left hand clear as the ball leaves it and follow the release.',
            'Stay on the same arc through the cut. Riya meets the ball with her right palm and absorbs its weight.',
            'Catch the smile above the D locket, then show both claps with the palms opening between contacts.')):
            b['shots'][0]['prompt']=text
        run['shots'][0].update(camera='drone',move='drone-in',az=27,el=43,keep=['Deepu'],span=8.6)
        run['cues'][1].update(view=dict(camera='low',move='lead',az=17,el=-13))
        run['cues'][2].update(view=dict(camera='full',move='follow',az=26))
        jump['shots'][0].pop('motion_fx')
        jump['shots'][0].update(az=57,el=-7)
        jump['cues'][1].update(view=dict(camera='full',move='crane-up',az=18))
        throw['shots'][0].update(camera='insert',move='arc-left',az=22,focus_prop='ball')
        throw['cues'][0].update(job='See the ball in the left hand before release')
        throw['cues'][1].update(view=dict(camera='two',move='truck-right',az=7,el=9))
        # Come down low enough to read both eyelines under the hair.
        catch['shots'][0].update(camera='high',move='crane-down',az=-13,el=18)
        catch['cues'][1].update(job='Follow the ball into the open right hand',
                               view=dict(camera='insert',move='truck-right',focus_prop='ball',az=5))
        catch['cues'][2].update(view=dict(camera='cowboy',move='push',az=-26))
        clap['shots'][0].update(camera='medium-close',move='pull',az=36)
        # Offset the two sightlines so the joined palms clear the D locket
        # at both contacts. The camera rises between the two accents.
        clap['cues'][1].update(view=dict(camera='medium',move='truck-left',az=55,el=-6))
        clap['cues'][2].update(view=dict(camera='cowboy',move='arc-right',az=80,el=17))
        return story,timing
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
        beats[2]['cues'][0]['view']=dict(camera='full',move='pedestal-up',az=24)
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
        beats[0]['cues'][0]['view']=dict(camera='drone',move='drone-in',az=29,el=47,keep=['Dev','Tara'])
        beats[1]['cues'][0]['view']=dict(camera='three-quarter',move='arc-right',az=-20)
        beats[1]['cues'][2]['view']=dict(camera='two',move='pull',az=9)
        counts=[94,40]
    elif kind=='traffic':
        left.update(at=[-2.8,-2.12],yaw=90,wardrobe='ember')
        cast={'Dev':left}
        place=dict(set='street',time='night',traffic=True,palette='twilight',npcs=16)
        beats=[line('Gaadi aage badhi.','Dev','drive',2,'Hands on bar','Accelerate','Brake',
                    to=[2.8,-2.12],camera='full',span=6.9,move='follow',az=24)]
        beats[0]['cues'][0]['view']=dict(camera='drone',move='drone-in',az=46,el=43)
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
        beats[0]['cues'][0]['view']=dict(camera='drone',move='drone-in',az=19,el=42,keep=['Tara','Dev'])
        beats[1]['cues'][0]['view']=dict(camera='group',move='crane-up',az=-16)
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
        beats[0]['cues'][0]['view']=dict(camera='drone',move='drone-in',az=15,el=45,keep=['Avi'],show_props=['ball'])
        beats[1]['cues'][2]['view']=dict(camera='cowboy',move='truck-left',az=-24,show_props=['ball'])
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
                  az=-57,el=16,move='truck-right',object='parcel'),
            line('Dev muskuraya.','Dev','smile',2,'Outside again','Smile',camera='medium',move='push',face='smile')]
        for b,site in zip(beats,('set','porch','hall','set','set','hall')):b['place']=site
        beats[1]['cues'][0]['view']=dict(camera='drone',move='drone-in',az=-20,el=42)
        counts=[51,31,50,36,38,31]
    else:raise ValueError(kind)
    for beat,prompt in zip(beats,STUDY_PROMPTS[kind],strict=True):
        beat['shots'][0]['prompt']=prompt
    story=dict(title='Motion study · '+kind,lang='hi',engine='eevee',look='natural',samples=24,demo=True,captions=False,cut_mode='authored',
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
    ap.add_argument('name',choices=(*STUDIES,'motion-fx','word-cuts','quick-links','rain-focus','wet-landing','school-route'))
    ap.add_argument('destination',type=Path)
    args=ap.parse_args()
    dest=args.destination.expanduser().resolve()
    require(not dest.is_relative_to(ROOT) and not dest.exists(),'Choose a fresh sibling directory')
    s,t=make(args.name)
    from scene_prompts import write_draft
    shutil.copytree(ROOT,dest,ignore=shutil.ignore_patterns('out','__pycache__','drafts','voice','*.blend1','*.pyc'))
    (dest/'voice').mkdir()
    write_draft(s,dest)
    write(dest/'story.json',s)
    write(dest/'voice/timing.json',t)
    print('Silent study:',dest)
