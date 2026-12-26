"""Natural-only planning, depth cues, expressive poses and asset compatibility."""
import json,sys,unittest
from pathlib import Path
from copy import deepcopy

ROOT=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(ROOT))
from direct import compile_plan,frames
from design import design
from performance import acting,cue_keys,eyelids
from studies import make,clock
from natural import LOOK,EXPOSURE,SHUTTER,defocus,palette
import npc

class Natural(unittest.TestCase):
    def test_only_one_look(self):
        s,t=make('motion-fx')
        self.assertEqual(s.pop('look'),LOOK)
        self.assertEqual(compile_plan(s,t)['look'],'natural')
        for invalid in (None,False,0,'default','game','studio','bright',{}):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError,'natural'):compile_plan(dict(s,look=invalid),t)
                with self.assertRaisesRegex(ValueError,'natural'):design(dict(lines=['Deepu waved.'],look=invalid))
        s['places']['set']['look']='other'
        with self.assertRaisesRegex(ValueError,'natural'):compile_plan(s,t)
        s['places']['set'].pop('look')
        s['beats'][1]['shots'][0]['look']='other'
        with self.assertRaisesRegex(ValueError,'natural'):compile_plan(s,t)

    def test_same_take_ignores_photo_settings(self):
        text=['Deepu bola.','Riya ne ball pakdi.']
        a,x=design(dict(lines=text))
        b,y=design(dict(lines=text,look='natural',shutter=0,exposure=.45))
        self.assertEqual((a['look'],a['exposure'],a['shutter']),(LOOK,EXPOSURE,SHUTTER))
        self.assertEqual(x['signature'],y['signature'])
        for k in ('seed','cast','places','beats'):self.assertEqual(a[k],b[k])
        p=compile_plan(b,clock(b['beats'],[65,64]))
        self.assertEqual((p['look'],p['exposure'],p['shutter']),(LOOK,.45,0))
        for key,invalid in [('exposure',float('nan')),('exposure',True),('shutter',-.1),('shutter',2)]:
            with self.assertRaises(ValueError):design({'lines':text,key:invalid})

    def test_eye_focus_and_group_stops(self):
        s,t=make('greeting')
        q=s['beats'][0]['shots'][0]
        for angle,on in [('wide',False),('group',False),('two',False),('close',True),('medium',True)]:
            q.update(camera=angle,move='locked')
            shot=compile_plan(s,t)['shots'][0]
            self.assertEqual(defocus(shot),on)
        q.update(protect_hands=True,move='locked')
        self.assertFalse(defocus(compile_plan(s,t)['shots'][0]))
        q.update(fstop=3.4,lens=68)
        shot=compile_plan(s,t)['shots'][0]
        self.assertTrue(defocus(shot))
        self.assertEqual((shot['fstop'],shot['lens']),(3.4,68))
        q.pop('fstop')
        q.update(move='rack')
        self.assertEqual(compile_plan(s,t)['shots'][0]['fstop'],2.8)

    def test_weather_keeps_the_actor(self):
        s,t=make('motion-fx')
        before=compile_plan(s,t)
        sky={}
        for time in ('day','golden','night'):
            for weather in ('clear','rain','mist','snow'):
                p=s['places']['set']
                p.update(weather=weather,time=time)
                sky[time,weather]=palette(p)
                self.assertLess(sky[time,'clear'][2][0],sky[time,'clear'][1][0])
                after=compile_plan(s,t)
                self.assertEqual(after['words'],before['words'])
                self.assertEqual(after['events'],before['events'])
        self.assertEqual(len(set(sky.values())),12)
        self.assertEqual(palette(dict(set='space'))[-1],0)
        for key,value in [('key_side',0),('key_power',-1),('key_power',float('nan'))]:
            bad=deepcopy(s)
            bad['places']['set'][key]=value
            with self.assertRaises(ValueError):compile_plan(bad,t)

    def test_no_alternate_actor_builder(self):
        self.assertFalse((ROOT/'faces').exists())
        self.assertFalse((ROOT/'hair').exists())
        for options in ({},{'wardrobe':'tide'},{'npc':5,'wardrobe':'mint'},{'skin':'ac7862'}):
            self.assertTrue(npc.enabled(options))
            self.assertIn('eyes',npc.resolve(options,'Riya'))
        for k in ('hair_id','hair_offset','outfit','style'):
            with self.assertRaisesRegex(ValueError,'npc.hair'):npc.resolve({k:'none'})
        self.assertFalse(npc.enabled({'model':'user.blend'}))
        self.assertFalse(npc.enabled({'avatar':'deepu-royal'}))

    def test_prints_have_no_character_overrides(self):
        folder=ROOT/'outfits'
        entries=json.loads((folder/'catalog.json').read_text())
        self.assertEqual(len({row['id'] for row in entries}),111)
        for row in entries:
            data=json.loads((folder/row['id']/'outfit.json').read_text())
            self.assertFalse({'body','hair','head','face'} & (row.keys()|data.keys()))
            self.assertEqual(row['id'],data['id'])
        story,timing=make('greeting')
        spec=next(iter(story['cast'].values()))
        spec.update(wardrobe=None,pants_id='mint')
        with self.assertRaisesRegex(ValueError,'base wardrobe'):compile_plan(story,timing)

    def test_automatic_lens_follows_reframing(self):
        story,timing=make('greeting')
        cut=story['beats'][0]['shots'][0]
        for key in ('lens','fstop'):cut.pop(key,None)
        cut.update(camera='wide',move='locked')
        first=compile_plan(story,timing)['shots'][0]
        self.assertFalse({'lens','fstop'}&cut.keys())
        cut['camera']='close'
        second=compile_plan(story,timing)['shots'][0]
        self.assertEqual([first['lens'],second['lens']],[36,64])
        self.assertGreater(first['fstop'],second['fstop'])

    def test_asymmetric_blinks_and_accents(self):
        values=[eyelids(f,35) for f in range(1000)]
        hits=[f for f,v in enumerate(values) if v==0]
        self.assertGreater(len(hits),6)
        self.assertGreater(len(set(b-a for a,b in zip(hits,hits[1:]))),1)
        self.assertTrue(all(values[f+2]<values[f-2] for f in hits))
        s,t=make('relay')
        p=compile_plan(s,t)
        keys=cue_keys(p)
        for r in frames(s,p):
            shot=p['shots'][r['shot']-1]
            active=shot['who']
            pose=acting(active,r,p,s,keys)
            if r['frame']==shot['hit']:self.assertEqual(pose['blink'],1)

    def test_directed_blink_gets_one_reaction(self):
        story=json.loads((ROOT/'story.json').read_text())
        p=compile_plan(story,json.loads((ROOT/'voice/timing.json').read_text()))
        keys=cue_keys(p)
        closed=[r['frame'] for r in frames(story,p) if r['take']==3
                and acting('Pia',r,p,story,keys)['blink']<.35]
        self.assertEqual(closed,[79,80,81])

    def test_sleeve_follow_through_and_authored_pose(self):
        s,_=design(dict(lines=[dict(text='Deepu waves now',action='wave',hit=2,camera='full')]))
        t=clock(s['beats'],[72])
        p=compile_plan(s,t)
        keys=cue_keys(p)
        rows=list(frames(s,p))
        actor=p['shots'][0]['who']
        values=[acting(actor,r,p,s,keys) for r in rows]
        self.assertGreater(max(q['wristR'] for q in values),4)
        self.assertGreater(max(q['cloth_swing'] for q in values)-min(q['cloth_swing'] for q in values),.3)
        self.assertTrue(all(q['feet']==[(0,0),(0,0)] for q in values))
        s['beats'][0]['cues'][1]['pose']={'wristR':-7,'tilt':3}
        p=compile_plan(s,t)
        self.assertEqual(p['takes'][0]['hit'],p['shots'][1]['hit'])
        val=acting(actor,rows[p['takes'][0]['hit']-1],p,s,cue_keys(p))
        self.assertEqual((val['wristR'],val['tilt']),(-7,3))

    def test_mobile_shading_and_necklace(self):
        folder=ROOT.parent/'assets/Deepu/Mobile'
        files=list(folder.glob('*.glb'))
        self.assertEqual(len(files),5)
        for path in files:
            with path.open('rb') as fp:
                head=fp.read(20)
                data=json.loads(fp.read(int.from_bytes(head[12:16],'little')))
            mats={m['name']:m['pbrMetallicRoughness'] for m in data['materials']}
            self.assertGreaterEqual(mats['Toffee']['roughnessFactor'],.61)
            self.assertGreater(mats['Cyan']['roughnessFactor'],.5)
            self.assertGreater(mats['Stamp']['metallicFactor'],.9)
            self.assertGreater(mats['D / '+path.stem[6:]]['roughnessFactor'],.51)

if __name__=='__main__':unittest.main()
