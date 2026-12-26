"""Regression cases for the speech clock, camera edit and continuous acting."""
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(ROOT))
from business import owner_at
from continuity import state
from design import design,draft_clock
from direct import compile_plan,frames,load,rack_progress
import pace
import performance
from studies import make,clock,line


def study(name='word-cuts'):
    s,t=make(name)
    s['cut_mode']='word'
    s['motion_fx']='auto'
    p=compile_plan(s,t)
    return s,t,p,list(frames(s,p))


def one_line(text,action='talk',hit=1,setting='classroom',**kw):
    jobs=[f'Look at mark {chr(65+i)}' for i,_ in enumerate(text.split())]
    beat=line(text,'Ira',action,hit,*jobs,**kw)
    s=dict(lead=False,cast={'Ira':dict(npc=1,at=[0,0])},
           places={'set':dict(set=setting,npcs=0)},beats=[beat],motion_fx='auto')
    return s,clock([beat],[max(32,len(jobs)*10)])


class WordCameras(unittest.TestCase):
    def test_walk_plants_and_run_has_a_flight_phase(self):
        for run,speed in [(False,1.65),(True,4.7)]:
            for travel in (.25,1.21,3.005,5.416):
                previous=[None,None]
                airborne=0
                phases=[]
                for i in range(501):
                    distance=travel*i/500
                    feet,phase=performance.locomotion(distance,travel,speed,run)
                    phases.append(phase)
                    if i in (0,500):
                        self.assertTrue(all(abs(lag)<1e-8 and not z for lag,z in feet))
                    if min(z for _,z in feet)>.001:airborne+=1
                    for n,(lag,z) in enumerate(feet):
                        self.assertLessEqual(abs(lag),.4)
                        self.assertTrue(0<=z<=.228)
                        support=distance-lag if z==0 else None
                        if previous[n] is not None and support is not None:
                            self.assertAlmostEqual(support,previous[n])
                        previous[n]=support
                self.assertEqual(phases,sorted(phases))
                self.assertEqual(phases[-1],int(phases[-1]))
                self.assertEqual(airborne>0,run)

    def test_run_phase_survives_cuts_and_changes_of_camera_speed(self):
        s,t,p,rows=study()
        def run_poses(plan):
            tracks=performance.cue_keys(plan)
            return [performance.acting('Deepu',r,plan,s,tracks) for r in frames(s,plan) if r['take']==1]
        poses=run_poses(p)
        self.assertEqual(len(poses),33)
        self.assertEqual(poses[-1]['step_phase'],3)
        self.assertGreater(sum(min(z for _,z in q['feet'])>.001 for q in poses),5)
        for a,b in zip(poses,poses[1:]):
            self.assertTrue(0<=b['step_phase']-a['step_phase']<.17)
            self.assertLess(abs(b['right']-a['right']),18)
        for shot in p['shots'][:3]:shot['speed']=.16
        self.assertEqual(run_poses(p),poses)

    def test_full_rack_lands_inside_the_active_camera(self):
        s,t,p,rows=study('rain-focus')
        rack,=[v for v in p['shots'] if v['move']=='rack']
        self.assertEqual((rack['f'],rack['stop'],rack['subject'],rack['listener']),(67,85,'Ira','Deepu'))
        self.assertEqual(set(rack['keep']),{'Ira','Deepu'})
        path=[r['camera'] for r in rows if r['shot']==rack['id']]
        self.assertGreater(math.dist(path[0]['at'],path[-1]['at']),.25)
        self.assertGreater(path[-1]['focus']-path[0]['focus'],.6)
        for length,lead in [(4,0),(5,3),(18,0),(65,10),(80,77)]:
            sample=dict(rack,stop=rack['f']+length,hit=rack['f']+lead)
            values=[rack_progress(sample,f) for f in range(sample['f'],sample['stop'])]
            self.assertEqual((values[0],values[-1]),(0,1))
            self.assertEqual(values,sorted(values))
            self.assertGreaterEqual(len(set(values)),4)
        s['beats'][1]['cues'][1]['view']['keep']=['Ira']
        with self.assertRaisesRegex(ValueError,'both rack subjects'):compile_plan(s,t)
        s,t=make('quick-links')
        s['beats'][1]['cues'][1].update(view=dict(camera='two',move='rack'))
        with self.assertRaisesRegex(ValueError,'four frames'):compile_plan(s,t)

    def test_bite_and_sip_use_the_free_side_of_the_face(self):
        for action,kind in [('eat','apple'),('drink','cup'),('eat_at_face','apple')]:
            for hand,side in [('right',1),('left',-1)]:
                s,t=make('snack')
                s['cut_mode']='word'
                a,b=s['beats']
                a['shots'][0].update(object=kind,hand=hand)
                b['shots'][0].update(object=kind,hand=hand,action=action)
                a['line']=t['lines'][0]['text']='Ish ne '+kind+' uthaya.'
                t['lines'][0]['words'][2]['word']=kind
                if action=='drink':
                    b['line']=t['lines'][1]['text']='Aur phir piya.'
                    t['lines'][1]['words'][2]['word']='piya.'
                p=compile_plan(s,t)
                shot=p['shots'][-1]
                self.assertEqual(shot['purpose'],'sip' if action=='drink' else 'bite')
                self.assertEqual(shot['show_props'],[kind])
                self.assertTrue(shot['protect_hands'])
                self.assertEqual((shot['az']-p['takes'][-1]['headings']['Ish'])*side,57)
                self.assertEqual(owner_at(p,'set',kind,shot['hit'])[0],['Ish',hand])

    def test_automatic_dialogue_pair_geography_and_contact_priority(self):
        s,_=design('Avi asked Tara.')
        p=compile_plan(s,draft_clock(s))
        self.assertEqual((p['shots'][0]['camera'],p['shots'][0]['listener']),('two','Tara'))
        self.assertEqual(p['shots'][-1]['subject'],'Tara')
        s,t=one_line('Ira in the park now','talk',5,'park')
        p=compile_plan(s,t)
        self.assertEqual([(w['word'],w['move']) for w in pace.cut_list(p) if w['camera']=='drone'],
                         [('Ira','drone-in')])
        s,t=make('transfer')
        s['cut_mode']='word'
        s['places']['set']['set']='park'
        p=compile_plan(s,t)
        for e in p['events']:
            self.assertNotEqual(p['shots'][e['shot']-1]['camera'],'drone')

    def test_advancing_bearings_are_measured_after_arc_and_truck_offsets(self):
        s,t=one_line('One and two','talk',3)
        a,b,c=s['beats'][0]['cues']
        a['view']=dict(camera='medium',az=0,move='arc-right')
        b['view']=dict(camera='medium-close',move='truck-left')
        p=compile_plan(s,t)
        rows=list(frames(s,p))
        i=p['shots'][1]['f']-1
        def bearing(cam):
            x,y,_=[a-b for a,b in zip(cam['at'],cam['aim'])]
            return math.degrees(math.atan2(x,-y))
        self.assertGreaterEqual(abs(bearing(rows[i-1]['camera'])-bearing(rows[i]['camera'])),14)
        b['view']['az']=1
        self.assertEqual(compile_plan(s,t)['shots'][1]['az'],1)

    def test_exact_occurrences_and_source_frames(self):
        for text in ('रुको रुको रुको, फिर से रुको!', 'Ruk ruk, phir ruk!', 'Wait, wait and wait!'):
            s,t=one_line(text,'stop',2)
            raw=deepcopy((s,t))
            p=compile_plan(s,t)
            self.assertEqual((s,t),raw)
            self.assertEqual(p['cut_mode'],'word')
            self.assertEqual(len(p['takes']),1)
            self.assertEqual([x['word'] for x in pace.cut_list(p)],text.split())
            rows=list(frames(s,p))
            self.assertFalse(pace.planned(p,rows,s)['errors'])
            self.assertEqual([r['frame'] for r in rows],list(range(1,p['frames']+1)))
            self.assertEqual([r['shot'] for r in rows if r['accent']],list(range(1,len(text.split())+1)))
            self.assertIsNone(rows[0]['word'])
            self.assertIsNone(rows[-1]['word'])
            self.assertEqual(rows[-1]['visual'],len(text.split()))
            for i,shot in enumerate(p['shots'],1):
                self.assertEqual((shot['id'],shot['first'],shot['last'],shot['take']),(i,i,i,1))
                self.assertTrue(all(r['shot']==i for r in rows[shot['f']-1:shot['stop']-1]))

    def test_voiced_production_has_no_phrase_mode(self):
        s,t=make('transfer')
        self.assertEqual(compile_plan(s,t)['cut_mode'],'authored')
        with self.assertRaisesRegex(ValueError,'cut_mode:word'):
            compile_plan(dict(s,voice='voice/original.wav'),t)
        s.pop('cut_mode')
        p=compile_plan(dict(s,voice='voice/original.wav'),t)
        self.assertEqual(len(p['words']),len(p['shots']))
        with self.assertRaisesRegex(ValueError,'cut_mode'):
            compile_plan(dict(s,cut_mode='line'),t)

    def test_rapid_connectors_use_matching_views_with_a_real_change(self):
        s,t,p,rows=study('quick-links')
        r=pace.planned(p,rows,s)
        self.assertEqual((r['rapid'],r['matched']),([2,3,4,5,8,9,10],[3,4,5,8,9,10]))
        self.assertFalse(r['errors'])
        for i in r['matched']:
            a,b=p['shots'][i-2:i]
            self.assertEqual((a['camera'],a['subject']),(b['camera'],b['subject']))
            self.assertTrue(pace.changed(rows[a['stop']-2]['camera'],rows[b['f']-1]['camera']))
        self.assertGreater(r['aerials'][0]['vertical_m'],.1)
        self.assertGreater(r['aerials'][0]['horizontal_m'],.5)
        for group in (p['shots'][1:5],p['shots'][6:10]):
            def bearing(view):
                dx,dy,_=[a-b for a,b in zip(view['at'],view['aim'])]
                return math.degrees(math.atan2(dx,-dy))
            steps=[bearing(rows[b['f']-1]['camera'])-bearing(rows[a['stop']-2]['camera'])
                   for a,b in zip(group,group[1:])]
            self.assertTrue(all(3<abs(step)<10 and step*steps[0]>0 for step in steps),steps)
            self.assertEqual(len({s.get('lead_room') for s in group}),1)

    def test_look_room_keeps_faces_on_their_side(self):
        s,t=one_line('Ruko phir suno','talk',2)
        s['cast']['Ira']['yaw']=55
        cues=s['beats'][0]['cues']
        cues[0].update(view={'camera':'medium-close','az':5,'move':'push'})
        cues[1].update(view={'camera':'reaction','az':-8,'lead_room':-.18})
        p=compile_plan(s,t)
        self.assertGreater(p['shots'][0]['lead_room'],.08)
        self.assertEqual(p['shots'][1]['lead_room'],-.18)
        cues[0]['view']['lead_room']=.8
        with self.assertRaisesRegex(ValueError,'lead_room'):compile_plan(s,t)

    def test_fast_clock_requires_review_and_will_not_drop_words(self):
        s,t=one_line('अब भी चलो')
        row=t['lines'][0]
        row.update(start=.101,end=.5)
        for w,a,b in zip(row['words'],(.101,.112,.249),(.111,.17,.5)):
            w.update(start=a,end=b)
        with self.assertRaisesRegex(ValueError,'share a frame'):compile_plan(s,t)
        s['fast_words']=True
        p=compile_plan(s,t)
        self.assertTrue(p['needs_direction'])
        self.assertEqual([w['f'] for w in p['words']],[4,5,8])
        t['reviewed_frames']=[[2,5]]
        p=compile_plan(s,t)
        self.assertFalse(p['needs_direction'])
        self.assertEqual([w['start'] for w in p['words']],[.101,.112,.249])
        self.assertEqual(p['shots'][1]['f'],5)
        p['frame_adjustments'][0]['frame']=6
        with self.assertRaisesRegex(ValueError,'onset'):pace.validate(p)
        row['words'][2]['start']=.122
        row['words'][1]['end']=.121
        with self.assertRaisesRegex(ValueError,'too fast'):compile_plan(s,t)

    def test_time_take_and_view_tampering(self):
        s,t,p,rows=study()
        for table,index,key,value in [
            ('shots',1,'first',1),('shots',1,'last',3),('shots',2,'hit',4),
            ('words',0,'stop',3),('words',3,'f',2),('words',8,'start',0.0),
            ('shots',9,'take',1),('shots',5,'subject','Riya'),('takes',1,'f',33),
            ('takes',1,'hit',1),('motion_fx',0,'shot',4),('events',1,'take',1),
            ('motion_fx',4,'last_shot',8),('shots',1,'move','locked')]:
            with self.subTest(table=table,index=index,key=key):
                corrupted=deepcopy(p)
                corrupted[table][index][key]=value
                with self.assertRaises(ValueError):pace.validate(corrupted)
        with self.assertRaises(ValueError):pace.planned(p,rows[:-1],s)
        rows[8]['accent']=True
        with self.assertRaises(ValueError):pace.planned(p,rows,s)

    def test_reused_camera_or_focus_only_is_not_a_new_shot(self):
        s,t,p,rows=study()
        i=p['shots'][1]['f']-1
        old=rows[i-1]['camera']
        rows[i]['camera']=dict(old,focus=old['focus']+.6)
        self.assertIn(2,pace.planned(p,rows,s)['duplicate_views'])
        rows[i]['camera']=dict(old,lens=old['lens']+.4)
        self.assertIn(2,pace.planned(p,rows,s)['weak_cuts'])
        rows[i]['camera']=dict(old,lens=old['lens']+32,roll=16.)
        self.assertIn(2,pace.planned(p,rows,s)['weak_cuts'])
        self.assertFalse(pace.changed(old,dict(old,aim=[x+2*(y-x) for x,y in zip(old['at'],old['aim'])])))

    def test_dolly_lens_compensation_cannot_reuse_the_same_composition(self):
        s,t=one_line('Ira looks here')
        p=compile_plan(s,t)
        rows=list(frames(s,p))
        i=p['shots'][1]['f']-1
        a=rows[i-1]['camera']
        a['regions']={'head:Ira':[.25,.36,.72,.67]}
        b=dict(a,at=[x+1.33*(y-x) for x,y in zip(a['aim'],a['at'])],
               lens=a['lens']*1.33,regions={'head:Ira':[.26,.35,.73,.67]})
        rows[i]['camera']=b
        report=pace.planned(p,rows,s)
        self.assertIn(2,report['weak_cuts'])
        delta=report['cut_changes'][0]
        self.assertEqual(delta['angle_deg'],0)
        self.assertGreater(delta['camera_m'],.1)
        self.assertLess(delta['head_shift_uv'],.02)
        b['regions']['head:Ira']=[.34,.43,.6,.58]
        self.assertNotIn(2,pace.planned(p,rows,s)['weak_cuts'])

    def test_explicit_per_word_camera_does_not_change_the_performance(self):
        s,t,p,rows=study('transfer')
        s['beats'][0]['cues'][1].update(view=dict(camera='close',move='arc-left',az=42,lens=78))
        edited=compile_plan(s,t)
        self.assertEqual(edited['shots'][1]['lens'],78)
        self.assertEqual(edited['takes'],p['takes'])
        before,after=performance.cue_keys(p),performance.cue_keys(edited)
        self.assertEqual(edited['events'],p['events'])
        for a,b in zip(rows,frames(s,edited),strict=True):
            self.assertEqual((a['distance'],a['points']),(b['distance'],b['points']))
            for actor in a['points']:
                self.assertEqual(performance.acting(actor,a,p,s,before),performance.acting(actor,b,edited,s,after))

    def test_prop_focus_flight_contact_and_take_ownership(self):
        s,t,p,rows=study()
        self.assertEqual([(e['shot'],e['take']) for e in p['events']],[(7,3),(10,4)])
        self.assertEqual(p['shots'][5]['detail_hand'],['Deepu','left'])
        self.assertEqual(p['shots'][8]['detail_hand'],['Riya','right'])
        self.assertEqual(p['shots'][8]['focus_prop'],'ball')
        trail,=[e for e in p['motion_fx'] if e['kind']=='trail']
        self.assertEqual((trail['f'],trail['stop'],trail['shot'],trail['last_shot']),(81,109,7,9))
        self.assertEqual([r['frame'] for r in rows if trail['id'] in r['motion_fx']],list(range(81,109)))
        self.assertEqual([owner_at(p,'set','ball',f)[0] for f in (80,81,108,109)],
                         [['Deepu','left'],None,None,['Riya','right']])
        self.assertTrue(all(e['last_shot']==e['shot'] for e in p['motion_fx']
                            if e['kind'] in ('punch_zoom','shake','focus_pull')))
        self.assertEqual([e['f'] for e in p['motion_fx'] if e['kind']=='punch_zoom'],[109,131,139])

    def test_pass_velocity_and_ready_hand_survive_the_cut(self):
        from business import single_target
        from interaction import pass_tangents
        for kind in ('word-cuts','relay'):
            s,t,p,rows=study(kind)
            release,catch=p['events']
            for event in (release,catch):
                point=lambda f:single_target(event,event['who'],f)[event['hand']]
                f=event['frame']
                self.assertEqual(point(f),dict(target=event['target'],weight=1.))
                v=event['hand_velocity']
                self.assertLessEqual(math.hypot(*v),.135001)
                for a,b in ((f-1,f),(f,f+1)):
                    step=[y-x for x,y in zip(point(a)['target'],point(b)['target'])]
                    self.assertGreater(sum(x*y for x,y in zip(v,step)),0)
            self.assertGreater(release['hand_velocity'][2],0)
            self.assertLess(catch['hand_velocity'][2],0)
            curves=performance.cue_keys(p)
            actor=catch['who']
            poses=[performance.acting(actor,rows[f-1],p,s,curves)
                   for f in (release['frame'],release['frame']+4,catch['frame']-2)]
            self.assertGreater(poses[1][catch['hand']],poses[0][catch['hand']])
            self.assertGreater(poses[2]['targets'][catch['hand']]['weight'],.95)
        a,b=deepcopy(release),deepcopy(catch)
        for e in (a,b):
            del e['hand_velocity']
            e['shot']=e['take']
        # Respect fully authored grips and very short custom paths.
        actions=[dict(take,contact=[0,0,1]) for take in p['takes']]
        pass_tangents(a,b,actions,s['cast'])
        self.assertFalse(any('hand_velocity' in e for e in (a,b)))
        a['flight']=3
        pass_tangents(a,b,p['takes'],s['cast'])
        self.assertFalse(any('hand_velocity' in e for e in (a,b)))

    def test_cross_set_prop_cannot_duplicate_at_word_cuts(self):
        s,t,p,rows=study('journey')
        for r in rows:
            self.assertEqual(sum(state(p,k,'parcel',r['frame'])[0] for k in ('hall','set')),1)
        for e in p['transitions']:
            self.assertEqual(rows[e['frame']-1]['shot'],e['shot'])
        self.assertEqual(pace.preview_range(p)[1]-pace.preview_range(p)[0],149)

    def test_drone_paths_require_real_height_and_motion(self):
        for move in ('drone-in','drone-pass','drone-rise'):
            s,t=one_line('मैदान में तेज दौड़ो','run',4,'sports',to=[.89,-1.1],camera='drone',move=move)
            p=compile_plan(s,t)
            rows=list(frames(s,p))
            report=pace.planned(p,rows,s)
            self.assertFalse(report['errors'])
            self.assertEqual(len(report['aerials']),1)
            for r in rows[:p['shots'][0]['stop']-1]:r['camera']=rows[0]['camera']
            self.assertTrue(any('drone needs' in msg for msg in pace.planned(p,rows,s)['errors']))
        s,t=one_line('Go back',camera='drone',move='drone-in')
        with self.assertRaisesRegex(ValueError,'indoors'):compile_plan(s,t)
        s,t=make('quick-links')
        s['beats'][0]['cues'][1].update(view=dict(camera='drone',move='drone-in'))
        with self.assertRaisesRegex(ValueError,'six frames'):compile_plan(s,t)

    def test_reject_incoherent_word_settings(self):
        for view in [dict(camera='wrong'),dict(move='bogus'),dict(az=math.nan),
                     dict(camera='macro'),dict(focus_prop='vanished'),dict(action='stop'),
                     dict(subject='absent'),dict(move='drone-rise'),dict(keep=['absent'])]:
            with self.subTest(view=view):
                s,t=one_line('Who are you')
                s['beats'][0]['cues'][1]['view']=view
                with self.assertRaises(ValueError):compile_plan(s,t)

    def test_extra_keys_direct_the_pause_without_an_audio_edit(self):
        s,t=one_line('Riya stops','stop',2)
        t['duration']+=1
        p=compile_plan(s,t)
        self.assertEqual(pace.planned(p,frames(s,p),s)['undirected_pauses'][0]['word'],2)
        cue=s['beats'][0]['cues'][1]
        cue['keys']=[dict(offset=17,pose={'turn':-12},job='Find the coach'),
                     dict(offset=32,pose={'turn':8},job='Look back at the line')]
        ep=compile_plan(s,t)
        self.assertFalse(pace.planned(ep,frames(s,ep),s)['undirected_pauses'])
        self.assertEqual([w['f'] for w in ep['words']],[w['f'] for w in p['words']])
        curves=performance.cue_keys(ep)
        for k in ep['words'][1]['acting_keys']:
            r=list(frames(s,ep))[k['frame']-1]
            self.assertIsNone(r['word'])
            self.assertAlmostEqual(performance.acting('Ira',r,ep,s,curves)['turn'],k['pose']['turn'])
        for invalid in (0,999,-1,.5,True):
            cue['keys'][0]['offset']=invalid
            with self.assertRaises(ValueError):compile_plan(s,t)

    def test_direction_blocks_placeholders_repetitions_and_empty_holds(self):
        s,t=one_line('I was here','hold',2)
        s['beats'][0]['cues']=['Word 1: show face','Word 2: show face','TODO']
        p=compile_plan(s,t)
        r=pace.planned(p,frames(s,p),s)
        self.assertEqual((r['idle_takes'],r['repeated_jobs'],r['undirected_words']),([1],[2],[3]))
        self.assertTrue(r['errors'])
        story,_=design('Avi ran to school.\nAvi waved.')
        self.assertEqual(story['cut_mode'],'word')
        draft=compile_plan(story,draft_clock(story))
        self.assertTrue(pace.planned(draft,frames(story,draft),story)['undirected_words'])

    def test_geometric_match_and_counted_objects(self):
        a=dict(regions={'head:Ira':[.3,.3,.7,.7]})
        b=dict(regions={'head:Ira':[.4,.4,.6,.6]})
        self.assertEqual(pace.match_error(a,b,'Ira'),(0.,2.))
        s,t,p,rows=study('cups')
        counts=[x for x in p['shots'] if x['purpose']=='count']
        self.assertTrue(counts)
        self.assertTrue(all(len(set(x['show_props']))==2 and x['protect_hands'] for x in counts))
        self.assertEqual(pace.cut_list(p),json.loads(json.dumps(pace.cut_list(p))))

    def test_door_and_handoff_evidence_survives_the_next_cut(self):
        s,t,p,rows=study('door')
        for event in p['events']:
            shot=p['shots'][event['shot']-1]
            self.assertEqual(shot['purpose'],'door')
            self.assertIn(event['key'],shot['show_props'])
        s,t,p,rows=study('transfer')
        a,b=p['shots'][6:8]
        for shot in (a,b):
            self.assertTrue(shot['protect_hands'])
            self.assertEqual(shot['keep'],['Dev','Tara'])
        self.assertEqual([owner_at(p,'set','parcel',f)[0] for f in (37,38,88,89)],
                         [None,['Dev','right'],['Dev','right'],['Tara','left']])

    def test_resolution_and_light_gate(self):
        s,t,p,rows=study()
        s.update(samples=8,demo=False)
        s['places']['set']['key_power']=0
        errors=pace.planned(p,rows,s)['errors']
        self.assertTrue(any('24 samples' in err for err in errors))
        self.assertTrue(any('key light' in err for err in errors))


if __name__=='__main__':unittest.main()
