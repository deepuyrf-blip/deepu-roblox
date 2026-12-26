"""Timing, camera, casting and continuity tests for the motion effects."""
from pathlib import Path
import sys
import unittest
from copy import deepcopy
from math import dist
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'template'))
from design import design
from direct import compile_plan,frames
from motion_fx import KINDS
from studies import make,clock


def events(plan,kind):
    return [e for e in plan['motion_fx'] if e['kind']==kind]


def study(name,**options):
    s,t=make(name)
    s.update({'motion_fx':'auto',**options})
    return s,compile_plan(s,t)


class MotionFX(unittest.TestCase):
    def test_demo_and_shot_boundaries(self):
        s,p=study('motion-fx')
        self.assertEqual(set(KINDS)-{'focus_pull','splash'},{e['kind'] for e in p['motion_fx']})
        self.assertEqual(p['needs_direction'],[])
        self.assertEqual(p['frames'],150)
        rows=list(frames(s,p))
        for e in p['motion_fx']:
            shot=p['shots'][e['shot']-1]
            self.assertTrue(shot['f']<=e['f']<e['stop']<=shot['stop'])
            self.assertEqual([r['frame'] for r in rows if e['id'] in r['motion_fx']],list(range(e['f'],e['stop'])))
        self.assertEqual(rows,list(frames(s,p)))

    def test_mute_preserves_performance_and_word_clock(self):
        a,p=study('motion-fx')
        b,q=study('motion-fx',motion_fx='off')
        self.assertEqual(q['motion_fx'],[])
        self.assertEqual(p['words'],q['words'])
        self.assertEqual(p['sfx'],q['sfx'])
        self.assertEqual(p['events'],q['events'])
        for r,v in zip(frames(a,p),frames(b,q),strict=True):
            fc=r.pop('camera');bc=v.pop('camera')
            if not set(r['motion_fx']) & {e['id'] for e in p['motion_fx'] if e['kind'] in ('shake','punch_zoom')}:
                self.assertEqual(fc,bc)
            del r['motion_fx'],v['motion_fx']
            self.assertEqual(r,v)
        self.assertEqual(study('motion-fx',motion_strength=0)[1]['motion_fx'],[])

    def test_landing_follows_actual_floor_and_not_apex(self):
        s,t=make('greeting')
        s.update(motion_fx='auto')
        jump=s['beats'][1]['shots'][0]
        jump['move']='follow'
        for weather in ('clear','rain','snow'):
            s['places']['set'].update(weather=weather,ground_z=.36)
            p=compile_plan(s,t)
            shot=p['shots'][1]
            landing=shot['apex']+shot['air_half']
            self.assertGreater(landing,shot['hit'])
            rows=list(frames(s,p))
            self.assertGreater(rows[landing-2]['points']['Dev'][2],.36)
            self.assertAlmostEqual(rows[landing-1]['points']['Dev'][2],.36)
            self.assertEqual([x['f'] for x in events(p,'dust')],[landing] if weather=='clear' else [])
            self.assertEqual(events(p,'shake')[0]['f'],landing)
        s['places']['set'].update(set='hallway',weather='clear')
        self.assertFalse(events(compile_plan(s,t),'dust'))

    def test_hands_count_each_clap_and_preserve_effects(self):
        s,t=make('applause')
        s.update(motion_fx='auto')
        cue=s['beats'][0]['cues'][2]
        cue.update(effect='heart',motion_fx=dict(kind='sparks',color='66CCFF',strength=.8))
        p=compile_plan(s,t)
        sparks=events(p,'sparks')
        self.assertEqual([e['f'] for e in sparks],p['shots'][0]['clap_frames']['Dev'])
        self.assertEqual(len(sparks),3)
        self.assertTrue(all(e['palms'] for e in sparks))
        self.assertEqual(sparks[1]['source'],'cue')
        self.assertEqual(sparks[1]['color'],'66ccff')
        self.assertEqual(p['words'][2]['cue']['effect'],'heart')
        self.assertIn('motion_fx',p['words'][2]['evidence']['controls'])
        self.assertEqual([e['frame'] for e in p['sfx']],[e['f'] for e in sparks])
        self.assertEqual(study('greeting')[1]['motion_fx'][0]['at'],study('greeting')[1]['events'][0]['target'])

    def test_run_respects_easing_and_parallel_actor(self):
        s,p=study('paths')
        one,=events(p,'speed_lines')
        self.assertEqual(one['actor'],'Tara')
        rows=list(frames(s,p))
        self.assertLess(one['stop'],p['shots'][0]['stop'])
        self.assertTrue(all(r['points']['Tara']==rows[one['stop']-1]['points']['Tara'] for r in rows[one['stop']:]))
        self.assertEqual(events(study('traffic')[1],'speed_lines')[0]['actor'],'Dev')

    def test_mute_one_accent_and_protect_eyeline(self):
        s,t=make('applause')
        s['motion_fx']='auto'
        s['beats'][0]['cues'][1].update(motion_fx='off')
        s['beats'][0]['cues'][2].update(motion_fx=dict(kind='sparks',strength=0))
        p=compile_plan(s,t)
        self.assertEqual([e['f'] for e in p['motion_fx']],p['shots'][0]['clap_frames']['Dev'][-1:])
        self.assertEqual(len(p['sfx']),3)
        from performance import acting,cue_keys
        s,t=make('greeting')
        s['beats'][0]['shots'][0].update(motion_fx=['shake','sparks'])
        p,q=compile_plan(s,t),compile_plan(dict(s,motion_fx='off'),t)
        a,b=cue_keys(p),cue_keys(q)
        for r,v in zip(frames(s,p),frames(s,q),strict=True):
            for name in s['cast']:
                self.assertEqual(acting(name,r,p,s,a),acting(name,v,q,s,b))

    def test_ball_stops_at_catch_and_resets_at_cut(self):
        s,p=study('relay')
        a,b=events(p,'trail')
        self.assertEqual(a['stop'],b['f'])
        self.assertEqual(b['f'],p['shots'][1]['f'])
        self.assertEqual((a['f'],b['stop']),tuple(e['frame'] for e in p['events']))
        self.assertTrue(all(x['prop']=='ball' for x in (a,b)))
        self.assertEqual(p['events'][-1]['owner'],['Zoya','right'])
        self.assertEqual(events(p,'punch_zoom')[0]['f'],b['stop'])

    def test_fixed_camera_and_explicit_override(self):
        original,clock_data=make('greeting')
        original.update(motion_fx='auto')
        self.assertEqual(events(compile_plan(original,clock_data),'shake'),[])
        original['beats'][1]['shots'][0]['motion_fx']='shake'
        self.assertEqual(len(events(compile_plan(original,clock_data),'shake')),1)
        original['beats'][1]['shots'][0]['motion_fx']='off'
        original['beats'][1]['cues'][0]['motion_fx']='shake'
        self.assertEqual(events(compile_plan(original,clock_data),'shake'),[])

    def test_bounded_camera_recovers(self):
        s,p=study('motion-fx',motion_strength=1.5)
        ref,q=study('motion-fx',motion_fx='off')
        rows=list(frames(s,p));baseline=list(frames(ref,q))
        for k in ('shake','punch_zoom'):
            e,=events(p,k)
            values=[]
            for n in range(e['f']-1,e['stop']-1):
                a,b=rows[n]['camera'],baseline[n]['camera']
                self.assertLessEqual(abs(a['roll']-b['roll']),.94)
                self.assertLess(dist(a['at'],b['at']),.09)
                self.assertAlmostEqual(a['focus'],b['focus'])
                self.assertLessEqual(a['lens']/b['lens'],1.13501)
                values.append(abs(a['roll']-b['roll']) if k=='shake' else abs(a['lens']-b['lens']))
            self.assertGreater(max(values),.1)
            self.assertAlmostEqual(values[-1],0.)

    def test_legacy_and_manual_word_cue(self):
        story,t=make('relay')
        self.assertEqual(compile_plan(story,t)['motion_fx'],[])
        story['motion_fx']='manual'
        story['beats'][0]['cues'][0].update(motion_fx=dict(kind='trail',hand='left',frames=90))
        p=compile_plan(story,t)
        e,=p['motion_fx']
        self.assertEqual((e['hand'],e['f'],e['stop']),('left',p['words'][0]['f'],p['shots'][0]['stop']))
        self.assertEqual(story['beats'][0]['cues'][0]['motion_fx']['frames'],90)

    def test_design_default_and_unchanged_cast(self):
        brief=dict(lines=[dict(text='Deepu tez dauda.'),'Deepu ne ball fenki.','Riya ne pakdi.'])
        a,_=design(brief)
        b,_=design(dict(brief,motion_fx='off',motion_strength=.8))
        self.assertEqual(a['motion_fx'],'auto')
        for k in ('cast','seed','places','beats'):self.assertEqual(a[k],b[k])
        plan=compile_plan(a,clock(a['beats'],[60,60,60]))
        self.assertEqual([x['action'] for x in plan['takes']],['run','throw','catch'])
        self.assertEqual(len(plan['shots']),len(plan['words']))
        self.assertTrue(events(plan,'trail'))
        b=deepcopy(brief)
        b['lines'][0].update(motion_strength=.5,motion_fx=['speed_lines','punch_zoom'])
        c,_=design(b)
        self.assertEqual(a['cast'],c['cast'])
        self.assertEqual(c['beats'][0]['shots'][0]['motion_strength'],.5)
        p=compile_plan(c,clock(c['beats'],[60,60,60]))
        self.assertEqual(events(p,'speed_lines')[0]['strength'],.5)
        for text in ('Deepu did not run.','Deepu nahi dauda.','दीपू नहीं दौड़ा।','Deepu smiled.'):
            story,_=design(text)
            self.assertFalse(compile_plan(story,clock(story['beats'],[60]))['motion_fx'])

    def test_invalid_settings_fail_at_plan(self):
        s,t=make('applause')
        for value in ('blurrr',[],['shake','shake'],None,False,dict(kind='shake',frames=2),
                      dict(kind='punch_zoom',color='000000'),dict(kind='trail',hand='foot'),
                      dict(kind='trail',prop='absent'),dict(kind='trail',prop='bag',hand='left'),
                      dict(kind='sparks',at=[0,1]),dict(kind='dust',color='red'),
                      dict(kind='speed_lines'),dict(kind='shake',strength=True),dict(kind='dust',power=.8)):
            with self.subTest(value=value),self.assertRaises(ValueError):
                s['beats'][0]['shots'][0]['motion_fx']=value
                compile_plan(s,t)
        for value in (float('nan'),-1,1.501,True,'1'):
            with self.assertRaises(ValueError):design(dict(lines=['Deepu ran.'],motion_strength=value))
        with self.assertRaises(ValueError):design(dict(lines=['Deepu ran.'],motion_fx='loud'))

if __name__=='__main__':unittest.main()
