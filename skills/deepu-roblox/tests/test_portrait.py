"""Coverage for face poses and continuous action paths. No rendering."""
from copy import deepcopy
import math
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'template'))
from test_scene_prompts import solo
from direct import compile_plan, frames, camera
import glide, natural, npc, pace, portrait


def samples():
    return [dict(name=str(i),id=i,face=i%9,eye=i%5,brow=i%3,smile=i%8) for i in range(12)]

class Faces(unittest.TestCase):
    def test_synthetic_prints(self):
        self.assertEqual(len(samples()),12)
        for actor in samples():
            with self.subTest(actor=actor['name']):
                base=portrait.eyes(actor)
                self.assertGreater(len(base.xyz),1000)
                for k in ('Blink','Wink.R','Wide','Gaze.L','Gaze.R','Look.Up','Look.Down','Lift','Worried','Angry'):
                    p=portrait.eyes(actor,k)
                    self.assertEqual((base.faces,base.labels),(p.faces,p.labels))
                    self.assertTrue(all(y<portrait.surface(actor,x)-.0009 for x,y,z in p.xyz))
                    if k=='Blink':
                        for face,label in zip(p.faces,p.labels):
                            if label in ('Liner','Brow','Freckle'):continue
                            a,b,c,d=[p.xyz[i] for i in face]
                            self.assertEqual((a,b),(d,c),label)
                for k in (*portrait.SPEECH,*portrait.ALIASES):
                    m=portrait.mouth(actor,k)
                    self.assertEqual(len(m.xyz),330)
                    self.assertTrue(all(y<portrait.surface(actor,x)-.0029 for x,y,z in m.xyz))

    def test_speech_interiors_disappear_at_rest(self):
        actor=samples()[0]
        for shape in ('Rest','M','Closed','AA','A','O','Smile','Laugh','S'):
            mesh=portrait.mouth(actor,shape)
            height=mesh.xyz[33][2]-mesh.xyz[32][2]
            if shape in ('Rest','M','Closed','Smile'):
                self.assertLess(height,.016)
                for i in range(132,len(mesh.xyz),2):
                    self.assertEqual(mesh.xyz[i],mesh.xyz[i+1])
            else:self.assertGreater(height,.02)

    def test_lids_suppress_diagonal_gaze(self):
        for x,z in [(-1.,-.82),(.9,.7),(0.,.4)]:
            for blink in (0.,.3,1.):
                gaze=portrait.gaze(x,z,blink)
                self.assertLessEqual(math.hypot(*gaze.values()),1-blink+1e-7)
                self.assertFalse(gaze['Look.Up']*gaze['Look.Down'])
                self.assertFalse(gaze['Gaze.L']*gaze['Gaze.R'])

    def test_blink_preserves_layer_order_while_eye_is_open(self):
        # At half blink the outline used to cross the sclera and pupils, leaving
        # an opaque black oval for a frame on either side of each closure.
        for actor in samples():
            base = portrait.eyes(actor)
            for key in ('Blink','Wink.R'):
                target = portrait.eyes(actor,key)
                for a,b in zip(base.xyz,target.xyz):
                    self.assertEqual(a[:2],b[:2],(actor['name'],key))
                for label in ('White','Iris','Pupil','Window','Bounce'):
                    i = base.labels.index(label)
                    a,b,c,d = base.faces[i]
                    opened = base.xyz[c][2]-base.xyz[b][2]
                    closed = target.xyz[c][2]-target.xyz[b][2]
                    self.assertGreater(opened,0)
                    self.assertEqual(closed,0)


class Paths(unittest.TestCase):
    def scene(self,location='street',override=None):
        s,t=solo('I saw the lights come on',location=location)
        s.update(camera_rhythm='action',transform='Khronos PBR Neutral')
        if override:s['beats'][0]['cues'][3]['view']=override
        p=compile_plan(s,t)
        r=list(frames(s,p))
        report=pace.planned(p,r,s)
        self.assertFalse(report['errors'])
        return p,r,report

    def test_track_does_not_restart_on_words(self):
        p,r,report=self.scene()
        self.assertEqual(glide.cuts(p),[1])
        self.assertEqual(report['summary']['paths'],1)
        self.assertEqual(len(p['words']),len(p['shots']))
        self.assertEqual(len(report['aerials']),1)
        self.assertEqual(natural.transform(p),'Khronos PBR Neutral')
        for v in r:
            self.assertEqual(v['camera'],camera(p['shots'][0],v['points'],{'Deepu':1},v['frame']))
        f=glide.flight([v['camera']['at'] for v in r])
        self.assertLess(f['height_change'],-1.)
        self.assertGreater(f['horizontal'],1.)
        self.assertGreater(f['entry_mps'],f['exit_mps'])

    def test_explicit_cue_changes_view(self):
        p,r,report=self.scene('office',dict(camera='close',move='push'))
        self.assertEqual(glide.cuts(p),[1,p['words'][3]['f']])
        self.assertEqual([s['camera'] for s in p['shots']],['high']*3+['close']*3)
        self.assertEqual(report['summary']['paths'],2)

    def test_corrupted_path_rejected(self):
        p,r,_=self.scene()
        for k,value in [('rail_start',2),('lens',280),('place','elsewhere')]:
            q=deepcopy(p);q['shots'][2][k]=value
            with self.assertRaises(ValueError):pace.validate(q)
        g=[dict(shot=s['id'],frames=[dict(e['camera'],frame=e['frame']) for e in r if e['shot']==s['id']]) for s in p['shots']]
        q=deepcopy(g);q[1]['frames'][0]['at'][1]+=3
        with self.assertRaisesRegex(ValueError,'jump'):pace.measure(p,q)
        g[2]['frames'][0]['lens']+=10
        with self.assertRaisesRegex(ValueError,'jump'):pace.measure(p,g)

    def test_bank_and_colour(self):
        track=[glide.fly_in(t/50,(7,179,53),(3,-179,11)) for t in range(51)]
        self.assertEqual(track[0][:3],(7,179,53))
        self.assertEqual(track[-1][:3],(3,181,11))
        self.assertTrue(all(0<=v[3]<=1.6 for v in track))
        with self.assertRaises(ValueError):glide.fly_in(.1,(7,1,130),(3,0,40))
        self.assertEqual(natural.transform({}),'AgX')
        with self.assertRaises(ValueError):natural.validate(dict(transform='Raw'))

    def test_direction_keeps_explicit_lenses(self):
        from studies import make
        s,t=make('motion-fx')
        s.update(cut_mode='word',camera_rhythm='action')
        p=compile_plan(s,t)
        r=pace.planned(p,frames(s,p),s)
        self.assertFalse(r['errors'])
        self.assertEqual(len(r['directed_exteriors']),5)
        self.assertEqual(glide.cuts(p),[t['f'] for t in p['takes']])
