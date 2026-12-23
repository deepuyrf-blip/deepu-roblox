"""V6.1 regressions. No render, model download or private recording required."""
from copy import deepcopy
import json
import os
import wave
import subprocess
from array import array
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(ROOT))
from direct import compile_plan,load,write,frames
from design import design
from business import owner_at
from continuity import state
from performance import acting,cue_keys
from studies import clock,make
from interaction import arc
import motion,preview_colab,screening,slate,lipcheck,speech,master

class Interactions(unittest.TestCase):
    def test_new_projects_and_legacy(self):
        story,_=design('Ira picked up the parcel in the kitchen.\nIra went to school.\nIra placed the parcel.')
        p=compile_plan(story,clock(story['beats'],[72]*3))
        self.assertEqual(p['transitions'][0]['owner'],['Ira','right'])
        self.assertEqual(p['transitions'][0]['place'],'school')
        self.assertFalse(p['needs_direction'])
        story['travel_props']=False
        self.assertNotIn('transitions',compile_plan(story,clock(story['beats'],[72]*3)))

    def test_owner_absent_then_returns(self):
        s,t=make('journey')
        p=compile_plan(s,t)
        self.assertEqual([c['frame'] for c in p['transitions']],[86,136])
        for f in range(1,238):
            self.assertEqual(sum(state(p,k,'parcel',f)[0] for k in ('hall','set')),1)
        self.assertEqual(owner_at(p,'set','parcel',70)[0],['Dev','right'])
        self.assertIsNone(owner_at(p,'set','parcel',100)[0])
        self.assertEqual(owner_at(p,'hall','parcel',119)[0],['Tara','left'])
        self.assertEqual(owner_at(p,'set','parcel',136)[0],['Tara','left'])
        self.assertIsNone(owner_at(p,'set','parcel',183)[0])
        self.assertNotIn('parcel',p['props']['porch'])

    def test_reject_mislabeled_or_stranded_items(self):
        for selection in (['parcel','parcel'],['x'],'yes'):
            s,t=make('journey')
            s['travel_props']=selection
            with self.assertRaises(ValueError):compile_plan(s,t)
        s,t=make('journey')
        for site in ('set','hall'):s['places'][site]['props']={'parcel':dict(at=[.2,0,1])}
        with self.assertRaisesRegex(ValueError,'starting set'):compile_plan(s,t)
        s,t=make('journey')
        s['beats'][-1]['shots'][0].update(action='pickup',prop='parcel')
        with self.assertRaisesRegex(ValueError,'still in set'):compile_plan(s,t)

    def test_hinglish_catch_and_gaze(self):
        s,_=design('Riya ne ball phenki.\nMeera ne ball pakdi.')
        p=compile_plan(s,clock(s['beats'],[55,61]))
        self.assertEqual([e['action'] for e in p['events']],['throw','catch'])
        s,t=make('relay')
        p=compile_plan(s,t)
        a,b=p['events']
        self.assertEqual(arc(a['target'],b['target'],0),a['target'])
        self.assertAlmostEqual(arc(a['target'],b['target'],.5)[2],2.115)
        keys=cue_keys(p)
        rows=list(frames(s,p))
        poses=[acting('Zoya',r,p,s,keys) for r in rows[11:55]]
        self.assertTrue(all(q['tracking']=='ball' and q['blink']==1 for q in poses))
        self.assertLess(poses[21]['pitch'],poses[-1]['pitch']-5)
        a=acting('Avi',rows[9],p,s,keys)
        self.assertGreater(a['left'],a['right'])
        s['beats'][0]['shots'][0]['follow_flight']=False
        p=compile_plan(s,t)
        self.assertNotIn('tracking',acting('Avi',rows[9],p,s,cue_keys(p)))

    def test_clap_contacts_and_sound(self):
        s,t=make('applause')
        p=compile_plan(s,t)
        self.assertEqual([v['frame'] for v in p['sfx']],[19,35,50])
        self.assertEqual(p['shots'][0]['clap_frames']['Dev'],[19,35,50])
        s['beats'][0]['cues'][2]['sfx']=None
        self.assertEqual([v['frame'] for v in compile_plan(s,t)['sfx']],[19,50])
        s['places']['set']['props']={'ball':dict(owner='Dev')}
        with self.assertRaisesRegex(ValueError,'both hands'):compile_plan(s,t)

    def test_repeated_counted_and_negated_claps(self):
        for text,count in [('ताली, ताली, ताली!',3),('Taali taali taali!',3),
                ('Dev: taali, taali, taali!',3),('Riya ne teen baar taali bajayi.',3),
                ('रिया ने दो बार ताली बजाई।',2),('Avi clapped twice and smiled.',2),
                ('Ira clapped three times.',3),('Riya ne taali nahi bajayi.',0)]:
            s,_=design(text)
            p=compile_plan(s,clock(s['beats'],[92]))
            lead=p['shots'][0]
            claps=lead.get('clap_frames',{}).get(lead['who'],[])
            self.assertEqual(len(claps),count,text)
            self.assertEqual(claps,[e['frame'] for e in p['sfx']],text)
            if count:self.assertIn(lead['hit'],claps)
            self.assertEqual([w['word'] for w in p['words']],text.split())
        s,_=design('Riya ne teen baar taali bajayi.\nTaali, taali, taali!\nRiya ne taali nahi bajayi.')
        p=compile_plan(s,clock(s['beats'],[90,68,88]))
        self.assertEqual([v['action'] for v in p['shots']],['clap','clap','no'])
        self.assertEqual(len(p['sfx']),6)
        self.assertEqual(len(s['places']),1)
        s,t=make('applause')
        cut=s['beats'][0]['shots'][0]
        cut['clap_count']=3
        with self.assertRaisesRegex(ValueError,'either'):compile_plan(s,t)
        del cut['clap_on']
        cut['clap_count']=10
        with self.assertRaisesRegex(ValueError,'Too little time'):
            compile_plan(s,clock(s['beats'],[30]))

    def test_word_sound_marker_validation(self):
        s,t=make('transfer')
        cue=s['beats'][0]['cues'][3]
        cue['sync_ms']=34.5
        self.assertEqual(compile_plan(s,t)['sfx'][0]['sync_ms'],34.5)
        cue['sync_ms']=-2
        with self.assertRaisesRegex(ValueError,'sync_ms'):compile_plan(s,t)
        old=Path.cwd()
        try:
            os.chdir(ROOT)
            files=sorted(Path('audio/sfx-kit').glob('*.wav'))
            controls=[dict(frame=1,effect=f.stem) for f in files]
            points=master.cue_points(controls)
            self.assertEqual(len(points),11)
            self.assertTrue(all(p['trim_samples']==p['accent_sample']>0 for p in points))
            with self.assertRaisesRegex(ValueError,'sync_ms'):
                master.cue_points([dict(frame=1,effect='click',sync_ms=9999)])
        finally:os.chdir(old)

    def test_phone_order_and_audio_clock(self):
        s,_=design('Avi smiled.')
        t=dict(duration=.3,lines=[dict(text='Avi smiled.',start=.02,end=.26,words=[
            dict(word='Avi',start=.02,end=.03),dict(word='smiled.',start=.03,end=.26)])])
        original=deepcopy(t)
        with self.assertRaisesRegex(ValueError,'two onsets'):compile_plan(s,t)
        s['fast_words']=True
        p=compile_plan(s,t)
        self.assertEqual(t,original)
        self.assertEqual([w['f'] for w in p['words']],[1,2])
        self.assertEqual([r['word'] for r in p['frame_adjustments']],[1])
        self.assertTrue(any('reviewed_frames' in r for r in p['needs_direction']))
        t['reviewed_frames']=[[1,1]]
        self.assertFalse(compile_plan(s,t)['needs_direction'])
        s['voice']='local.wav'
        p.update(envelope=[.6]*p['frames'],phonemes={'Avi':[dict(start=0,end=.05,sound='म'),dict(start=.05,end=.11,sound='आ')]})
        audit=lipcheck.audit(s,p)
        self.assertEqual(audit['frames'][0]['actors']['Avi']['shape'],'closed')
        self.assertEqual(audit['frames'][1]['actors']['Avi']['shape'],'a')
        self.assertEqual(audit['summary']['words'],2)
        self.assertEqual(speech.viseme('फ़'),'f')
        self.assertEqual(speech.viseme('OO1'),'u')

    def test_unrepresentable_word_timing(self):
        from direct import separate_onsets
        with self.assertRaisesRegex(ValueError,'too fast'):
            separate_onsets({'lines':[{'words':[{'start':x} for x in (.002,.005,.015)]}]},12)

    def test_foley_accent_at_contact_and_near_head(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            with wave.open(str(d/'silence.wav'),'wb') as snd:
                snd.setparams((1,2,48000,0,'NONE',''))
                snd.writeframes(bytes(48000*2))
            old=Path.cwd()
            try:
                os.chdir(ROOT)
                events=[dict(effect='snap',frame=f,volume=.25) for f in (2,19)]
                master.mix(dict(voice=str(d/'silence.wav')),dict(duration=1,sfx=events),d)
            finally:os.chdir(old)
            raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(d/'mix.wav'),'-ac','1','-f','s16le','-'])
            values=array('h',raw)
            if sys.byteorder!='little':values.byteswap()
            for f in (2,19):
                goal=(f-1)*1600
                top=max(range(max(0,goal-4400),goal+4800),key=lambda i:abs(values[i]))
                self.assertLess(abs(top-goal),120)
            report=load(d/'mix-cues.json')['effects']
            self.assertGreater(report[0]['trim_samples'],0)
            self.assertEqual(report[1]['delay_samples']+report[1]['accent_sample'],18*1600)
            with self.assertRaises(ValueError):master.accent(dict(events[0],sync_ms=500),0,.24)

class BatchTests(unittest.TestCase):
    def test_isolated_failure_and_stable_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            src=path/'sources.jsonl'
            entries=[dict(id=k,brief=brief) for k,brief in [('A','Avi dauda.'),('a','Avi smiled.'),
                ('../z','Skipped.'),('B','रिया ने ताली बजाई।'),('C','')]]
            src.write_text('\n'.join(map(json.dumps,entries)))
            report=slate.plan_many(src,path/'drafts',path/'history',True)
            self.assertEqual((report['planned'],report['failed']),(2,3))
            self.assertEqual(len(load(path/'history')),2)
            target=slate.select(path/'drafts','B',path/'project')
            self.assertEqual(load(target)['beats'][0]['line'],entries[3]['brief'])
            self.assertTrue(load(target)['draft'] and load(target)['demo'])
            with self.assertRaises(ValueError):slate.select(path/'drafts','B',path/'project')
            write(path/'drafts/draft-A.json',{})
            with self.assertRaisesRegex(ValueError,'changed'):slate.select(path/'drafts','A',path/'project2')

class MotionTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
        self.plan=dict(revision='1234567890abcdefabcd',frames=4,shots=[dict(f=1),dict(f=4)])
        (self.d/'scene.blend').write_bytes(b'for packaging tests only')
        self.req=motion.request(self.d,self.plan,270,4,'2:4')
        self.job=motion.job_id(self.req)
        self.package=motion.pack(self.d,self.req)

    def test_strict_package_and_notebook(self):
        folder=motion.extract(self.package,self.d/'cache')
        self.assertEqual(folder.name,self.job)
        self.assertEqual(motion.load(folder/'request.json'),self.req)
        nb=self.d/'run.ipynb'
        preview_colab.notebook(nb)
        code=''.join(load(nb)['cells'][1]['source'])
        compile(code,'Colab','exec')
        self.assertIn(repr(Path(motion.__file__).read_text()),code)
        self.assertNotIn(str(self.d),code)
        for span in ('0:1','1:5','1-4','3:2'):
            with self.assertRaises(ValueError):motion.request(self.d,self.plan,270,4,span)
        with self.assertRaises(ValueError):motion.validate(dict(self.req,runner_sha256='0'*64))
        with ZipFile(self.package,'a') as z:z.writestr('../unwanted',b'x')
        with self.assertRaises(ValueError):motion.extract(self.package,self.d/'elsewhere')

    def test_resume_requires_intact_pixels(self):
        from PIL import Image
        r=motion.resumable(self.d,self.req,'test')
        for f in (2,3,4):
            pic=self.d/f'{f:06d}.png'
            Image.new('RGB',(270,480),(0,f,0)).save(pic)
            r['hashes'][str(f)]=motion.digest(pic)
        motion.save(self.d/'checkpoint.json',r)
        self.assertEqual(motion.resumable(self.d,self.req,'test'),r)
        (self.d/'000003.png').write_bytes((self.d/'000004.png').read_bytes())
        (self.d/'000004.png').write_bytes(b'partial')
        self.assertEqual(list(motion.resumable(self.d,self.req,'test')['hashes']),['2'])
        with self.assertRaisesRegex(ValueError,'backend'):motion.resumable(self.d,self.req,'other')

    def test_provenance_and_damage(self):
        report=dict(request=self.req,job=self.job,buffer=[270,480],backend='OPTIX: test',
                    source_hashes={str(i):'2'*64 for i in (2,3,4)},frame_seconds=[.16,.15],resumed=1,
                    denoiser='OPENIMAGEDENOISE',quality='BALANCED',video_sha256='0'*64)
        self.assertEqual(screening.provenance(report,self.d,self.plan),self.req)
        for change in (dict(buffer=[270,477]),dict(source_hashes={}),dict(resumed=0),dict(job='wrong')):
            with self.assertRaises(ValueError):screening.provenance(dict(report,**change),self.d,self.plan)
        result=self.d/'result.zip'
        with ZipFile(result,'w') as z:
            z.writestr('render.json',json.dumps(report))
            z.writestr('preview.mp4',b'incomplete')
        with self.assertRaisesRegex(ValueError,'hash mismatch'):screening.accept(result,self.d,self.plan)
        (self.d/'scene.blend').write_bytes(b'new version')
        with self.assertRaisesRegex(ValueError,'scene changed'):screening.provenance(report,self.d,self.plan)

    def test_timestamps_and_picture_alerts(self):
        screening.timestamps([0,.033333,.066667],3,30)
        with self.assertRaises(ValueError):screening.timestamps([0,.0333,.06667,.06667],4,30)
        raw=b''.join(bytes([v])*14400 for v in [0]+[111]*8+[255,77])
        check=screening.inspect_frames(raw,11,12,{13,22})
        self.assertEqual(check,dict(dark=[12],white=[21],holds=[[13,20]],abrupt_changes=[21]))
        with self.assertRaises(ValueError):screening.inspect_frames(raw[:-1],11,12,set())
