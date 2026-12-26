"""Planner, series continuity, original-audio safeguards and object-state regression tests."""
import math,os,sys,tempfile,unittest,wave
from array import array
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(ROOT))
from direct import load,write,compile_plan,frames,choose
from design import design,inherited_cast,project_history
from performance import acting,cue_keys
from studies import clock,make,STUDIES
from appearance import EXPRESSIONS,COMPLEMENTS,garments
import speech,voice,master

def prepare(text):
    s,_=design(text)
    t=clock(s['beats'],[78]*len(s['beats']))
    return s,compile_plan(s,t)

class ProductionTests(unittest.TestCase):
    def test_repeat_eval(self):
        s,_=design('Ruk ruk ruk')
        t=dict(duration=1.4,lines=[dict(text='Ruk ruk ruk',start=.1,end=1.2,words=[
            dict(word=w,start=a,end=b) for w,a,b in [('Ruk',.10,.34),('ruk',.47,.72),('ruk',.87,1.2)]])])
        p=compile_plan(s,t);keys=cue_keys(p);rows=list(frames(s,p))
        self.assertEqual([r['frame'] for r in rows],list(range(1,43)))
        poses=[acting(r['actor'],r,p,s,keys) for r in rows if r['accent']]
        self.assertEqual([r['frame'] for r in rows if r['accent']],[4,15,27])
        self.assertEqual(len({(q['left'],q['right']) for q in poses}),3)

    def test_camera_eval(self):
        self.assertEqual([choose(a,'neutral',False,3,'B',0,1.1) for a in ('run','shock','talk')],
                         [('full','follow'),('reaction','impact'),('ots','push')])
        s=load(ROOT/'story.json');s['beats'][1]['shots'][0]['move']='push'
        p=compile_plan(s,load(ROOT/'voice/timing.json'))
        d=[math.dist(r['camera']['at'],r['camera']['aim']) for r in frames(s,p) if r['shot']==p['takes'][1]['first']]
        self.assertGreater(d[0],d[-1])

    def test_actors_and_blocking(self):
        for text,who in [('Maa ne phone uthaya aur Papa ko diya.\nPapa ne phone rakha.',['Maa','Maa','Papa']),
                         ('Dev ne parcel uthaya aur Tara ko diya.\nTara ne parcel rakha.',['Dev','Dev','Tara'])]:
            s,p=prepare(text)
            self.assertEqual([e['who'] for e in p['events']],who)
            self.assertEqual([e['action'] for e in p['events']],['pickup','give','place'])
            self.assertEqual(p['events'][1]['owner'],p['events'][2]['before'])
            self.assertIsNone(p['events'][-1]['owner'])
        s,p=prepare('जब रोहित ने चाबी उठाई तो मीरा हँसने लगी।')
        self.assertEqual([(x['who'],x['action']) for x in p['takes']],[('रोहित','pickup'),('मीरा','laugh')])
        s,p=prepare('The girl picked up her phone.\nShe called her friend.')
        self.assertEqual([x['who'] for x in p['takes']],['Girl','Girl'])
        self.assertEqual(p['takes'][1]['held'],'phone')

    def test_numbers_and_negative_phrasing(self):
        for text in ('Usne do cup uthaye.\nPhir dono rakh diye.', 'उसने दो कप उठाए।\nफिर दोनों रख दिए।'):
            s,p=prepare(text)
            self.assertEqual([e['owner'] for e in p['events']],[['Lead','right'],['Lead','left'],None,None])
            self.assertFalse(p['needs_direction'])
        _,p=prepare('Usne teen cup uthaye.')
        self.assertTrue(any('requested 3 cup' in v for v in p['needs_direction']))
        for line,a in [('You must not open this door.','no'),('वो भागा नहीं।','no'),
                       ('Kya tum daud sakte ho?','question'),('Who took the key?','question'),
                       ('Didi gadi chala rahi thi.','drive'),('Ab sab koodo!','jump'),('अब सब कूदो!','jump')]:
            s,p=prepare(line)
            self.assertEqual(p['shots'][0]['action'],a,line)
            self.assertFalse(p['events'])

    def test_receiver_reaches_before_reacting(self):
        text='Maa ne phone uthaya aur Papa ko diya.\nPapa ne phone rakha.\nPhir dono hanse.'
        for take in range(1,9):
            story,_=design(text,series='family',take=take)
            p=compile_plan(story,clock(story['beats'],[140,76,60]))
            hit=p['events'][1]['frame']
            r=next(r for r in frames(story,p) if r['frame']==hit)
            pose=acting('Papa',r,p,story,cue_keys(p))
            self.assertEqual(pose['targets']['left']['weight'],1)
            self.assertAlmostEqual(pose['twist'],0)
            self.assertGreaterEqual(pose['lean'],6)
            last=p['takes'][-1]
            self.assertEqual((last['who'],last['action'],last['chorus'],last['camera']),('Papa','laugh',['Maa'],'two'))
            self.assertFalse(last.get('crowd'))

    def test_series_and_history(self):
        a={'lines':['Avi waved.','Tara smiled.'],'series':'June','lock_sets':True,'set':'beach'}
        s,h=design(a)
        self.assertEqual((s,h),design(a))
        b=dict(a,lines=['Tara laughed.','Avi jumped.'])
        other,entry=design(b,[h])
        self.assertEqual(s['lead'],other['lead'])
        for name in s['cast']:
            if name==s['lead']:
                self.assertEqual(s['cast'][name]['identity'],other['cast'][name]['identity'])
                self.assertNotEqual(s['cast'][name]['avatar'],other['cast'][name]['avatar'])
                continue
            for field in ('skin','npc','wardrobe','role'):
                self.assertEqual(s['cast'][name][field],other['cast'][name][field])
        self.assertEqual(s['places']['beach']['set_seed'],other['places']['beach']['set_seed'])
        self.assertNotEqual(h['signature']['opening'],entry['signature']['opening'])
        s['cast']['Tara']['wardrobe']='orchid'
        adopted,_=design(inherited_cast(b,s))
        self.assertEqual(adopted['cast']['Tara']['wardrobe'],'orchid')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'history.json'
            with project_history(path,True) as records:records.extend([h]*513)
            self.assertEqual(len(load(path)),512)
            self.assertNotIn('Tara',path.read_text())
            with project_history(path,False) as records:self.assertEqual(design(a,records)[1]['history_size'],64)

    def test_explicit_overrides_and_time(self):
        a={'cast':{'Ira':{'role':'mom','at':[0,0],'npc':{'hair':8},'wardrobe':'pine'}},
           'lines':[dict(text='Raat ko ghar mein.',camera='cowboy',move='locked',action='hold'),
                    dict(text='Subah ghar mein.',speaker=None,action='talk')]}
        s,p=prepare(a)
        self.assertEqual([v['time'] for v in s['places'].values()],['night','day'])
        self.assertIsNone(p['takes'][1]['speaker'])
        self.assertTrue(all(x['speaker'] is None for x in p['shots'] if x['line']==2))
        self.assertEqual(p['shots'][0]['move'],'locked')
        self.assertEqual(s['cast']['Ira']['wardrobe'],'pine')
        self.assertEqual(s['cast']['Ira']['npc']['hair'],8)
        self.assertEqual(s['cast']['Ira']['at'],[0,0])
        self.assertTrue(s['draft'])

    def test_studies_and_assets(self):
        for name in STUDIES:
            s,t=make(name);p=compile_plan(s,t)
            self.assertFalse(p['needs_direction'],name)
            self.assertEqual(sum(1 for r in frames(s,p)),p['frames'])
        self.assertEqual(len(set(EXPRESSIONS)),48)
        for name in COMPLEMENTS:self.assertEqual(set(garments(name)),{'pants','shirt'})

    def test_timing_and_poses(self):
        s=load(ROOT/'story.json');t=load(ROOT/'voice/timing.json')
        s['beats'][-1]['shots'][0]['hit']=1
        p=compile_plan(s,t)
        self.assertGreater(sum(r['points']['Kabir'][2]>0 for r in frames(s,p)),12)
        t['lines'][0]['words'][0]['start']=False
        with self.assertRaises(ValueError):compile_plan(s,t)
        s,p=prepare({'lines':[dict(text='Avi walked.',action='walk',camera='full',move='locked',
                                      to=[0,-2],metres_per_second=1.45,cues=[dict(job='signal',pose={'right':83}),'step'])]})
        rows=list(frames(s,p));on=next(r for r in rows if r['accent'])
        self.assertEqual(len({tuple(r['camera']['at']) for r in rows if r['shot']==1}),1)
        self.assertEqual({r['shot'] for r in rows},{1,2})
        self.assertEqual(acting('Avi',on,p,s,cue_keys(p))['right'],83)
        self.assertLessEqual(p['takes'][0]['peak_speed'],1.451)

    def test_phonemes_and_stems(self):
        self.assertEqual(speech.viseme('AA1'),'a')
        self.assertEqual(speech.guessed('माँ',0),'closed')
        with self.assertRaises(ValueError):speech.validate_keys([dict(start=0,end=.5,sound='p'),dict(start=.4,end=.6,sound='m')],1)
        scene,timing=make('relay')
        scene['beats'][0]['cues'][0]['layers']=dict(eyes='../unknown.png')
        with self.assertRaisesRegex(ValueError,'3D rig'):compile_plan(scene,timing)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);src=d/'tone.wav'
            with wave.open(str(src),'wb') as fp:
                fp.setparams((1,2,24000,0,'NONE',''))
                fp.writeframes(array('h',(round(2500*math.sin(t*math.pi/24)) for t in range(24000))).tobytes())
            s=dict(voice=str(src),cast={'A':{},'B':{}},speaker_tracks={'A':str(src),'B':str(src)},
                   phonemes={'A':[dict(start=0,end=.2,sound='m')],'B':[dict(start=0,end=.2,sound='aa')]},
                   score=[dict(file=str(src),start=.1,end=.87,volume=.05),dict(file=str(src),start=.7,end=1.,volume=.03)])
            p=dict(duration=1.,frames=30,sfx=[dict(effect='snap',frame=4,volume=.04),dict(effect='snap',frame=21,volume=.02)],words=[])
            speech.add_tracks(s,p)
            qa={};qb={}
            speech.cue_speech('A',2,None,p,qa,False);speech.cue_speech('B',2,None,p,qb,False)
            self.assertEqual(qa['mouth'],0);self.assertGreater(qb['mouth'],0)
            with self.assertRaises(ValueError):voice.locked(s,dict(voice_sha256='wrong'),p)
            self.assertFalse(voice.locked(dict(s,demo=True),{},p))
            old=os.getcwd()
            try:
                os.chdir(ROOT);master.mix(s,p,d)
            finally:os.chdir(old)
            self.assertAlmostEqual(voice.audio(d/'mix.wav')[0],1.,places=4)

if __name__=='__main__':unittest.main()
