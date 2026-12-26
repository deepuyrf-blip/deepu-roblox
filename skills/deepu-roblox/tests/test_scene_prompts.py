"""Local tests for prompt-first direction, the opening and event-driven motion."""
from copy import deepcopy
import json
import math
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'template'))
import pace,scene_prompts,slate
from design import design,draft_clock
from direct import compile_plan,frames
from studies import make,clock,line


def solo(text,act='talk',location='street',**kwargs):
    words=text.split()
    b=line(text,'Deepu',act,len(words),*[f'Find the moving mark {i}' for i in range(len(words))],**kwargs)
    return (dict(lead='Deepu',cut_mode='word',cast={'Deepu':dict(avatar='deepu-teal',at=[0,0])},
                 places={'set':dict(set=location,npcs=0)},beats=[b]),
            clock([b],[max(24,len(words)*11)]))


class PromptFirst(unittest.TestCase):
    def test_each_study_includes_a_distinct_direction_for_every_action(self):
        from studies import STUDIES
        for case in (*STUDIES,'word-cuts','wet-landing','school-route','quick-links','rain-focus','motion-fx'):
            with self.subTest(case=case):
                story,timing=make(case)
                body,missing=scene_prompts.sheet(story)
                self.assertEqual(missing,[])
                copy=dict(story,cut_mode='word',motion_fx='auto')
                p=compile_plan(copy,timing)
                timed,missing=scene_prompts.timed(copy,p)
                self.assertEqual(missing,[])
                for t in p['takes']:
                    self.assertIn(t['prompt'],body)
                    self.assertIn(t['prompt'],timed)
                self.assertEqual(len(p['shots']),len(p['words']))
                if case!='motion-fx':
                    report=pace.planned(p,frames(copy,p),copy)
                    self.assertEqual(report['errors'],[])
                    self.assertEqual(report['summary']['moving_shots'],len(p['shots']))

    def test_exact_script_and_three_actions_in_three_languages(self):
        for text,expected in [
            ('Deepu dauda, ruka aur peeche muda.',('run','stop','look_back')),
            ('दीपू दौड़ा, कूदा और रुक गया।',('run','jump','stop')),
            ('Deepu ran, stopped and waved.',('run','stop','wave')),
            ('Riya took a step, stopped and turned.',('walk','stop','look_back')),
            ('Riya bahar nikli, ruki aur darr gayi.',('walk','stop','shock')),
            ('Deepu ne darwaza khola, andar gaya aur darr gaya.',('open','walk','shock')),
            ('Deepu ne ball uthai, Riya ko di aur muskura diya.',('pickup','give','smile'))]:
            with self.subTest(text=text):
                s,_=design(dict(lines=[text],set='street'))
                self.assertEqual([b['line'] for b in s['beats']],[text])
                self.assertEqual(tuple(t['action'] for t in scene_prompts.draft_takes(s)),expected)
                body,missing=scene_prompts.sheet(s)
                self.assertIn(text,body)
                self.assertEqual(missing,[1,2,3])
                p=compile_plan(s,draft_clock(s))
                self.assertEqual([w['word'] for w in p['words']],text.split())
                self.assertEqual(len(p['shots']),len(text.split()))
                self.assertEqual(scene_prompts.timed(s,p)[1],missing)

    def test_hand_action_and_expression_share_a_line(self):
        s,_=design('Deepu raised his hand and smiled.')
        self.assertEqual([x['action'] for x in scene_prompts.draft_takes(s)],['wave','smile'])
        self.assertEqual(len(compile_plan(s,draft_clock(s))['shots']),6)

    def test_unpunctuated_recordings_and_two_word_actions(self):
        for text,actions in (
            ('Deepu dauda kooda ruka','run jump stop'),
            ('दीपू दौड़ा रुका और पीछे देखा','run stop look_back'),
            ('Deepu ran stopped and smiled','run stop smile'),
            ('Deepu dauda ruka aur muda','run stop look_back'),
            ('Deepu ne usse dekha aur bhaag gaya.','notice run'),
            ('Deepu darwaza kholke bahar aaya aur muskuraya','open walk smile'),
            ('Deepu bhaaga, ruk gaya aur peeche dekha.','run stop look_back'),
            ('Deepu bahar nikla, ruka aur wapas mud gaya.','walk stop look_back'),
            ('Deepu dauda dauda','run'),('Deepu dauda nahi','no')):
            with self.subTest(line=text):
                s,_=design(dict(lines=[text],set='street'))
                draft=list(scene_prompts.draft_takes(s))
                self.assertEqual([r['action'] for r in draft],actions.split())
                p=compile_plan(s,draft_clock(s))
                self.assertEqual([r['action'] for r in p['takes']],actions.split())
                self.assertEqual([r['word'] for r in p['words']],text.split())
                self.assertEqual(len(p['shots']),len(text.split()))

    def test_notice_leads_with_eyes_in_a_clean_frame(self):
        from performance import acting,cue_keys
        s,t=solo('Usne us taraf dekha','notice')
        p=compile_plan(s,t)
        keys=cue_keys(p)
        poses={r['frame']:acting('Deepu',r,p,s,keys) for r in frames(s,p)}
        hit=p['takes'][0]['hit']
        self.assertGreater(abs(poses[hit-4]['gaze']),.55)
        self.assertLess(abs(poses[hit-4]['turn']),3)
        self.assertGreater(abs(poses[hit+2]['turn']),16)
        self.assertFalse(p['motion_fx'])

    def test_voiced_project_cannot_skip_prompt_requirements_by_leaving_demo_on(self):
        import studio
        with self.assertRaisesRegex(ValueError,'silent studies'):
            studio.prepare({'demo':True,'voice':'voice/original.wav'})

    def test_short_form_brief_and_prompt_edits_keep_cast_stable(self):
        text=(ROOT/'scene-prompts.md').read_text(encoding='utf8')
        brief=json.loads(re.search(r'```json\n(.*?)\n```',text,re.S)[1])
        s,_=design(brief)
        a=brief['lines'][0]
        self.assertEqual([t['prompt'] for t in s['beats'][0]['shots']],a['prompts'])
        self.assertEqual(scene_prompts.sheet(s)[1],[])
        a['prompts'][0]='A new track past the kerb at sunset.'
        other,_=design(brief)
        for k in ('seed','cast','places'):self.assertEqual(s[k],other[k])
        a['prompts'].pop()
        with self.assertRaisesRegex(ValueError,'one prompt'):design(brief)

    def test_repeats_and_connectors_are_not_extra_actions(self):
        for text in ('Deepu aur Ira school mein the.','Ruko, ruko, ruko!','Deepu did not run.'):
            s,_=design(text)
            self.assertEqual(len(list(scene_prompts.draft_takes(s))),1)
            p=compile_plan(s,draft_clock(s))
            self.assertEqual(len(p['shots']),len(text.split()))
            self.assertNotIn('run',[x['action'] for x in p['takes']])

    def test_implicit_word_mode_has_the_same_actions_before_and_after_recording(self):
        for text,expected in [('Deepu dauda, ruka aur peeche muda.',['run','stop','look_back']),
                              ('Ruko, ruko, ruko!',['stop']),('Deepu clapped, clapped, clapped.',['clap'])]:
            s,_=design(dict(lines=[text],set='street'))
            s['beats'][0].pop('shots')
            draft=list(scene_prompts.draft_takes(s))
            self.assertEqual([x['action'] for x in draft],expected)
            for duration in (90,225):
                p=compile_plan(s,clock(s['beats'],[duration]))
                self.assertEqual([(t['on'],t['action']) for t in p['takes']],[(t['on'],t['action']) for t in draft])
                self.assertEqual(scene_prompts.sheet(s)[1],scene_prompts.timed(s,p)[1])

    def test_draft_suggestion_is_not_a_finished_direction(self):
        s,t=make('wet-landing')
        shot=s['beats'][0]['shots'][0]
        del shot['prompt']
        body,missing=scene_prompts.sheet(s)
        self.assertEqual(missing,[1])
        shot['prompt']=body.split('**Draft suggestion:** ')[1].splitlines()[0]
        self.assertEqual(scene_prompts.sheet(s)[1],[1])
        self.assertEqual(scene_prompts.timed(s,compile_plan(s,t))[1],[1])

    def test_one_line_crosses_three_locations_with_the_same_book(self):
        study,t=make('school-route')
        b=study['beats'][0]
        brief=dict(lead='Deepu',cast=study['cast'],places=study['places'],narrated=True,time='day',
                   travel_props=['book'],lines=[dict(text=b['line'],place='lane',shots=b['shots'],cues=b['cues'])])
        s,_=design(brief)
        for story in (study,s):
            p=compile_plan(story,t)
            for row in pace.cut_list(p):
                self.assertEqual(row['scene_prompt'],p['takes'][row['take']-1]['prompt'])
            self.assertEqual(len(p['shots']),12)
            self.assertEqual(len(p['takes']),3)
            self.assertEqual([w['word'] for w in p['words']],b['line'].split())
            self.assertFalse(pace.planned(p,frames(story,p),story)['errors'])
            self.assertEqual([(e['previous'],e['place'],e['frame'],e['owner']) for e in p['transitions']],
                             [('lane','gate',52,['Deepu','left']),('gate','room',100,['Deepu','left'])])
            for text,missing in (scene_prompts.sheet(story),scene_prompts.timed(story,p)):
                self.assertFalse(missing)
                self.assertEqual(text.count(b['line']),1)
                self.assertEqual(re.findall(r'\*\*Place:\*\* (\w+)',text),['lane','gate','room'])
        b['shots'][1]['place']='undefined-place'
        for f in (lambda:design(brief),lambda:compile_plan(study,t),lambda:scene_prompts.sheet(study)):
            with self.assertRaisesRegex(ValueError,'unknown shot place'):f()

    def test_cue_action_gets_own_prompt_and_preserves_input(self):
        s,t=solo('Deepu smiled and waved.',prompt='Arc toward his eyes as his smile spreads.')
        s['beats'][0]['cues'][2].update(do='wave',prompt='Watch the hand clear his shoulder and settle back.')
        original=deepcopy(s)
        p=compile_plan(s,t)
        self.assertEqual(s,original)
        for body,missing in (scene_prompts.sheet(s),scene_prompts.timed(s,p)):
            self.assertEqual(missing,[])
            self.assertIn('W1–2',body)
            self.assertIn('W3–4',body)
            self.assertIn('clear his shoulder',body)

    def test_sheet_safe_rewrite_and_no_timing_needed(self):
        s,_=make('wet-landing')
        s['voice']='voice/not-aligned.wav'
        with TemporaryDirectory() as d:
            path,missing=scene_prompts.write_draft(s,d)
            self.assertFalse(missing)
            self.assertIn('Deepu sadak par',path.read_text(encoding='utf8'))
            scene_prompts.write_draft(s,d)
            path.write_text('My own notes',encoding='utf8')
            with self.assertRaisesRegex(ValueError,'Preserve edits'):scene_prompts.write_draft(s,d)
            self.assertEqual(path.read_text(encoding='utf8'),'My own notes')

    def test_stale_or_copied_prompt_is_flagged(self):
        s,t=make('wet-landing')
        a,b,c=s['beats'][0]['shots']
        b['prompt']='  '+a['prompt'].upper()+'  '
        c['prompt']='TODO: write this later'
        self.assertEqual(scene_prompts.sheet(s)[1],[2,3])
        self.assertEqual(scene_prompts.timed(s,compile_plan(s,t))[1],[2,3])
        c['prompt']=s['beats'][0]['line']
        self.assertEqual(scene_prompts.sheet(s)[1],[2,3])

    def test_slate_outputs_an_untimed_sheet_for_each_success(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            source=root/'items.jsonl'
            source.write_text(json.dumps(dict(id='abc',brief='Deepu ran, stopped and waved.')),encoding='utf8')
            result=slate.plan_many(source,root/'slate',root/'history')
            row,=result['rows']
            self.assertEqual(row['prompts_to_write'],[1,2,3])
            self.assertTrue((root/'slate'/row['prompts']).is_file())
            self.assertFalse((root/'history').exists())


class FilmRules(unittest.TestCase):
    def test_fast_first_drone_keeps_the_word_clock_and_has_more_travel(self):
        s,t=make('word-cuts')
        p=compile_plan(s,t)
        r=pace.planned(p,frames(s,p),s)
        self.assertEqual((r['opening']['camera'],r['opening']['f']),('drone',1))
        self.assertFalse(r['errors'])
        self.assertGreater(r['aerials'][0]['entry_mps'],r['aerials'][0]['mean_mps'])
        s['beats'][0]['shots'][0].update(speed=1.04,ease='smooth')
        q=compile_plan(s,t)
        old=pace.planned(q,frames(s,q),s)
        self.assertGreater(r['aerials'][0]['path_m'],1.25*old['aerials'][0]['path_m'])
        self.assertEqual([(w['word'],w['f']) for w in p['words']],[(w['word'],w['f']) for w in q['words']])
        self.assertEqual([x['points'] for x in frames(s,p)],[x['points'] for x in frames(s,q)])

    def test_opening_falls_back_for_indoor_or_short_word_and_respects_authored_view(self):
        s,t=solo('Deepu found the light','talk','classroom')
        p=compile_plan(s,t)
        self.assertEqual((p['shots'][0]['camera'],p['shots'][0]['move']),('high','crane-down'))
        self.assertNotIn('drone',[c['camera'] for c in p['shots']])
        s['places']['set']['set']='street'
        s['beats'][0]['cues'][0]['view']=dict(camera='medium',move='truck-right',speed=.85)
        p=compile_plan(s,t)
        self.assertEqual((p['shots'][0]['camera'],p['shots'][0]['speed']),('medium',.85))
        s['beats'][0]['cues'][0].pop('view')
        w=t['lines'][0]['words'][0]
        t['lines'][0]['start']=w['start']=0.
        w['end']=.04
        t['lines'][0]['words'][1]['start']=.1
        p=compile_plan(s,t)
        self.assertNotEqual(p['shots'][0]['camera'],'drone')
        self.assertEqual(p['shots'][1]['camera'],'drone')

    def test_quiet_dialogue_needs_no_effect_even_in_a_long_line(self):
        for act in ('talk','point','question','look_back'):
            s,t=solo('Deepu ne bas itna kaha phir sab chup the',act,'classroom')
            p=compile_plan(s,t)
            self.assertFalse(p['motion_fx'])
            self.assertFalse(any('effect' in msg.lower() for msg in pace.planned(p,frames(s,p),s)['errors']))

    def test_wet_ground_motion_survives_the_cut_and_respects_off(self):
        s,t=make('wet-landing')
        p=compile_plan(s,t)
        report=pace.planned(p,frames(s,p),s)
        self.assertFalse(report['errors'])
        self.assertFalse(p['needs_direction'])
        self.assertEqual((len(p['takes']),len(p['shots'])),(3,9))
        self.assertGreaterEqual(len(report['summary']['angles']),5)
        event,=[e for e in p['motion_fx'] if e['kind']=='splash']
        self.assertEqual(event['f'],p['takes'][1]['apex']+p['takes'][1]['air_half'])
        self.assertEqual(event['stop']-event['f'],13)
        self.assertGreater(event['last_shot'],event['shot'])
        self.assertEqual([r['frame'] for r in frames(s,p) if event['id'] in r['motion_fx']],
                         list(range(event['f'],event['stop'])))
        self.assertFalse(any(e['kind']=='dust' for e in p['motion_fx']))
        self.assertIn('splash',scene_prompts.timed(s,p)[0])
        self.assertFalse(compile_plan(dict(s,motion_fx='off'),t)['motion_fx'])
        s['beats'][0]['shots'][2]['motion_fx']='off'
        muted=compile_plan(s,t)
        self.assertTrue(all(e['stop']<=muted['takes'][2]['f'] for e in muted['motion_fx']))
        for weather in ('clear','snow'):
            s['places']['set']['weather']=weather
            self.assertFalse({'dust','splash'}&{e['kind'] for e in compile_plan(s,t)['motion_fx']})

    def test_tiny_run_and_blink_only_hold_do_not_pass_as_acting(self):
        s,t=solo('Deepu ran over there','run',to=[.01,0])
        p=compile_plan(s,t)
        self.assertEqual(pace.planned(p,frames(s,p),s)['short_routes'][0]['actor'],'Deepu')
        self.assertFalse(p['motion_fx'])
        s,t=solo('Deepu stayed right here','hold')
        s['beats'][0]['cues'][1]['blink']=True
        p=compile_plan(s,t)
        self.assertEqual(pace.planned(p,frames(s,p),s)['idle_takes'],[1])

    def test_frozen_actor_across_edits_is_independent_of_camera_and_bystander(self):
        s,t=solo('Deepu ab bhi yahin hai','talk')
        p=compile_plan(s,t)
        rows=[]
        for row in frames(s,p):
            f=row['frame']
            rows.append(dict(row,actors={'Deepu':dict(blink=f%2,mouth=math.sin(f))},
                             marks={'hand:Deepu:right':[0,0,1],'head:Other:Head':[f,0,1]}))
        observed=[]
        self.assertEqual(list(pace.subject_motion(p,iter(rows),observed)),rows)
        self.assertEqual(observed,[dict(actor='Deepu',place='set',first=1,last=p['frames'])])
        for r in rows:r['marks']['hand:Deepu:right'][0]=.001*r['frame']
        observed=[]
        list(pace.subject_motion(p,iter(rows),observed))
        self.assertFalse(observed)

if __name__=='__main__':unittest.main()
