"""AST 6.3: protagonist, episode continuity, materials, packaging, GPU requests and QA."""
from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
import sys,tempfile,unittest
from unittest.mock import patch

SKILL=Path(__file__).resolve().parents[1]
ROOT=SKILL/'template'
sys.path.insert(0,str(ROOT))
import deepu,lead,motion,npc,preview_colab,screening,slate
from design import design,inherited_cast,project_history,signature
from direct import compile_plan,load
from studies import clock

def plan(s):
    return compile_plan(s,clock(s['beats'],[75]*len(s['beats'])))

class Casting(unittest.TestCase):
    def test_multilingual(self):
        for text,actor in [
            ('Main bhaaga.','Lead'),('I waved.','Lead'),('मैंने चाबी उठाई।','Lead'),
            ('Maa ne mujhe bulaya.\nMain ruka.','Lead'),('Mom called me.\nI waved.','Lead'),
            ('Main Deepu hoon.\nMaa boli.','Deepu'),('दीपू ने चाबी उठाई।','Deepu'),
            ('Dipu laughed.\nदीपू मुस्कुराया।','Deepu'),('Riya laughed.\nDeepu waved.','Deepu'),
            ('Avi waved.\nTara smiled.','Avi')]:
            with self.subTest(text=text):
                s,d=design(text)
                self.assertEqual((s['lead'],d['lead']),(actor,actor))
                self.assertEqual(s['cast'][actor]['identity'],'Deepu')
                self.assertEqual([k for k,c in s['cast'].items() if 'avatar' in c],[actor])
                self.assertTrue(all('npc' in c for k,c in s['cast'].items() if k!=actor))
                self.assertEqual([w['word'] for w in plan(s)['words']],text.split())
                self.assertEqual([b['line'] for b in s['beats']],text.splitlines())
                if text.startswith('Main Deepu'):self.assertNotIn('Lead',s['cast'])

    def test_reserved_rotation_survives_restart(self):
        with tempfile.TemporaryDirectory() as temp:
            saved=Path(temp)/'channel.json'
            saved.write_text('[{"signature":{}}]')
            seen=[]
            for i in range(11):
                with project_history(saved,True) as records:
                    s,d=design('Avi waved.\nTara smiled.',records,series='village',tries=2)
                    records.append(d)
                    seen.append(s['cast']['Avi']['avatar'])
                    self.assertEqual(d['signature']['hero_look'],seen[-1])
                    self.assertEqual(plan(s)['hero_look'],seen[-1])
            self.assertEqual(seen,list(lead.LOOKS)*2+[lead.LOOKS[0]])
            self.assertNotIn('Avi',saved.read_text())
            self.assertNotIn('waved',saved.read_text())
            self.assertEqual(len(load(saved)),12)
            with self.assertRaisesRegex(ValueError,'reject'):
                with project_history(saved,True) as entries:
                    entries.append(d)
                    raise ValueError('reject')
            self.assertEqual(len(load(saved)),12)

    def test_locations_and_speakers(self):
        b=dict(lead='Ira',cast={'Avi':{'npc':4},'Ira':{}},
               lines=[dict(text='Avi called.',who='Avi',speaker='Avi',set='park'),
                      dict(text='Ira waved.',who='Ira',speaker=None,set='school')])
        original=deepcopy(b)
        s,d=design(b)
        self.assertEqual(b,original)
        self.assertEqual(s['lead'],'Ira')
        self.assertEqual(s['cast']['Avi']['npc']['eyes'],4)
        a=plan(s)
        self.assertEqual(a,plan(s))
        self.assertEqual([k['speaker'] for k in a['takes']],['Avi',None])
        self.assertEqual([k['speaker'] for k in a['shots']],['Avi','Avi',None,None])
        self.assertIn(4,a['hero_shots'])
        self.assertEqual(a['hero_look'],d['hero_look'])
        self.assertEqual(len(s['places']),2)

    def test_import_old_clothes_history(self):
        old=[{'signature':{'clothes':'mint//,deepu-racer,orchid//'}},{'signature':{'clothes':'pine//'}}]
        before=deepcopy(old)
        s,d=design('Main bhaaga.',old)
        self.assertEqual(plan(s)['hero_look'],'deepu-royal')
        self.assertEqual(old,before)
        s,_=design('Main bhaaga.',old+[d])
        self.assertEqual(plan(s)['hero_look'],'deepu-teal')

    def test_fixed_looks_and_continuations(self):
        b=dict(lines=['Avi waved.','Tara smiled.'],hero_look='deepu-street')
        s,h=design(b)
        later=dict(lines=['Tara waved.','Avi smiled.'])
        sequel,_=design(inherited_cast(later,s),[h])
        self.assertEqual((sequel['lead'],sequel['cast']['Avi']['avatar']),('Avi','deepu-racer'))
        self.assertEqual(sequel['cast']['Tara']['npc'],s['cast']['Tara']['npc'])
        resumed,_=design(inherited_cast(dict(later,continue_look=True),s),[h])
        self.assertEqual(resumed['cast']['Avi']['avatar'],'deepu-street')
        changed,_=design(inherited_cast(dict(later,lead='Tara'),s),[h])
        self.assertIn('npc',changed['cast']['Avi'])
        self.assertEqual(changed['cast']['Tara']['identity'],'Deepu')
        self.assertNotEqual(changed['cast']['Avi'].get('identity'),'Deepu')
        with self.assertRaises(ValueError):
            design(inherited_cast(dict(later,continue_look=True,hero_look='deepu-teal'),s))
        self.assertEqual(design(dict(later,hero_look='deepu-royal'),[h])[1]['hero_look'],'deepu-royal')

    def test_protected_actors_and_legacy(self):
        b=dict(lines=['Avi waved.'],cast={'Avi':{'npc':2}})
        s,d=design(b)
        self.assertEqual(s['lead'],'Deepu')
        self.assertEqual(s['cast']['Avi']['npc']['hair'],2)
        self.assertEqual(plan(s)['hero_shots'],[1,2])
        s['cast']['Avi']['npc']=2
        self.assertIn('2',signature(s)['hair'])
        s['beats'][0]['shots'][0].update(camera='close',keep=['Avi'])
        self.assertTrue(any('Deepu' in reason for reason in plan(s)['needs_direction']))
        legacy,_=design(dict(b,lead=False))
        self.assertEqual(list(legacy['cast']),['Avi'])
        legacy.pop('lead')
        self.assertIsNone(plan(legacy)['lead'])
        with self.assertRaises(ValueError):npc.resolve({'npc':1,'shirt':123456})

    def test_reject_contradictions(self):
        for bad in [dict(lead='unknown'),dict(hero_look='red'),dict(continue_look=True),
                    dict(lead=False,hero_look='deepu-teal'),dict(lead='Avi',cast={'Avi':{'npc':2}}),
                    dict(cast={'Deepu':{'npc':3}}),
                    dict(cast={'Avi':{'avatar':'deepu-royal','wardrobe':'mint'}}),
                    dict(cast={'Avi':{'avatar':'deepu-teal'},'Tara':{'avatar':'deepu-racer'}})]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):design(dict(lines=['Avi waved.'],**bad))
        s,_=design('Avi waved.\nTara smiled.')
        s['cast']['Tara']={'at':[2,0],'avatar':'deepu-racer'}
        with self.assertRaisesRegex(ValueError,'single Deepu'):plan(s)

    def test_slate_rotation_and_skipped_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            src=p/'list.jsonl'
            data=[dict(id=str(i),brief='Avi waved.' if i!=2 else '') for i in range(6)]
            src.write_text('\n'.join(map(json.dumps,data)))
            result=slate.plan_many(src,p/'slate',p/'history',True)
            self.assertEqual([r['hero_look'] for r in result['rows'] if r['status']=='draft'],list(lead.LOOKS))
            self.assertEqual(len(load(p/'history')),5)

class LookAndPreview(unittest.TestCase):
    def test_settings_and_overrides(self):
        s,_=design(dict(lines=[dict(text='Avi waved.',camera='full',action='wave')]))
        self.assertEqual((s['engine'],s['samples'],s['look']),('eevee',24,'natural'))
        shot=plan(s)['shots'][0]
        self.assertEqual((shot['lens'],shot['fstop']),(41,7.1))
        s['beats'][0]['shots'][0].update(lens=62,fstop=4)
        shot=plan(s)['shots'][0]
        self.assertEqual((shot['lens'],shot['fstop']),(62,4))
        self.assertEqual(plan(dict(s,engine='cycles',look='natural'))['engine'],'cycles')
        for bad in [dict(look='fake'),dict(samples=True),dict(engine='other'),dict(shutter=2)]:
            with self.assertRaises(ValueError):plan(dict(s,**bad))

    def test_request_preview_engine_and_blender(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'scene.blend').write_bytes(b'bundle fixture')
            brief=dict(revision='c'*20,frames=3,shots=[dict(f=1)],engine='eevee')
            for v in motion.VERSIONS:
                motion.save(p/'bake.json',dict(blender=v))
                r=motion.request(p,brief,864,24,'1:3')
                motion.pack(p,r)
                self.assertEqual((r['engine'],r['blender']),('eevee',v))
                code=preview_colab.code(v)
                compile(code,'colab-motion','exec')
                self.assertIn('blender-'+v+'-linux-x64',code)
                report=dict(request=r,job=motion.job_id(r),buffer=[864,1536],backend='EEVEE: GPU fixture',
                            denoiser='TAA',quality=24,resumed=0,frame_seconds=[.1]*3,
                            source_hashes={str(i):'1'*64 for i in range(1,4)})
                self.assertEqual(screening.provenance(report,p,brief),r)
                for diff in (dict(quality=48),dict(backend='OPTIX: test'),dict(denoiser='unknown')):
                    with self.assertRaises(ValueError):screening.provenance(dict(report,**diff),p,brief)
            with patch('motion.subprocess.check_output',side_effect=FileNotFoundError):
                with self.assertRaisesRegex(RuntimeError,'NVIDIA'):motion.eevee_device()

class Distribution(unittest.TestCase):
    def test_two_short_music_beds_end_on_time(self):
        from array import array
        import math,subprocess,wave
        from master import mix
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for name,samples in [('voice',bytes(48000)),('bed',array('h',(
                    round(2600*math.sin(t*math.pi/24)) for t in range(2400))).tobytes())]:
                with wave.open(str(d/(name+'.wav')),'wb') as f:
                    f.setparams((1,2,24000,0,'NONE',''))
                    f.writeframes(samples)
            score=[dict(file=str(d/'bed.wav'),start=a,end=b,volume=.15,fade=0)
                   for a,b in ((.05,.77),(.56,.94))]
            mix(dict(voice=str(d/'voice.wav'),score=score),dict(duration=1,frames=30,sfx=[]),d)
            raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(d/'mix.wav'),
                                         '-ac','1','-f','s16le','-'],timeout=10)
            sound=array('h',raw)
            self.assertEqual(len(sound),48000)
            for offset in (8000,19000,30000,41000):
                self.assertGreater(max(sound[offset:offset+1000]),100)
            self.assertLess(max(sound[-1900:]),5)

    def test_worker_ranges(self):
        from workers import assignment
        p=Path('out')/'cut'
        self.assertEqual(assignment({'frames':8},p,'acct-2','5:8'),(p/'frames/acct-2',range(5,9)))
        self.assertEqual(assignment({'frames':8},p,None,None),(p/'frames',range(1,9)))
        for worker,span in (('acct-1',None),('../acct-2','4:8'),('acct-0','1:2'),(None,'0:8'),(None,'7:9'),(None,'7:6')):
            with self.assertRaises(ValueError):assignment({'frames':8},p,worker,span)

    def test_master_collection(self):
        from PIL import Image
        from direct import write
        from master import preflight
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            plan=dict(frames=3,engine='eevee',revision='a'*20)
            config=[plan['revision'],'4.5.9 LTS','BLENDER_EEVEE_NEXT']
            def worker(label,frames,conf=config):
                folder=d/'frames'/label
                folder.mkdir(exist_ok=True,parents=True)
                hashes={}
                for f in frames:
                    path=folder/f'{f:06d}.png'
                    Image.new('RGB',(1080,1920),(f,0,0)).save(path)
                    hashes[str(f)]=motion.digest(path)
                write(folder/'checkpoint.json',dict(config=conf,hashes=hashes))
            worker('acct-2',[3])
            with self.assertRaisesRegex(ValueError,'Missing worker'):preflight(d,plan)
            worker('acct-1',[1,2],[plan['revision'],'5.2.3','BLENDER_EEVEE'])
            with self.assertRaisesRegex(ValueError,'Mixed Blender'):preflight(d,plan)
            worker('acct-1',[1,2,3])
            with self.assertRaisesRegex(ValueError,'two workers'):preflight(d,plan)
            self.assertFalse((d/'frames/checkpoint.json').exists())
            worker('acct-1',[1,2])
            preflight(d,plan)
            preflight(d,plan)
            self.assertEqual(set(load(d/'frames/checkpoint.json')['hashes']),{'1','2','3'})
            (d/'frames/acct-2/000003.png').write_bytes(b'partial transfer')
            with self.assertRaisesRegex(ValueError,'corrupt frame'):preflight(d,plan)

class Assets(unittest.TestCase):
    def test_every_part_and_hero(self):
        from PIL import Image
        assets=SKILL/'assets'
        self.assertEqual(set(lead.LOOKS),set(deepu.catalog()))
        self.assertTrue(npc.verify())
        refs=load(assets/'NPC/references.json')
        self.assertEqual(set(refs),set(npc.catalog()))
        self.assertEqual(len(refs),65)
        for name,record in refs.items():
            self.assertEqual(record['mesh'],'Parts/'+name+'.blend')
            self.assertTrue((assets/'NPC'/record['mesh']).is_file())
            self.assertTrue((assets/'NPC'/record['preview']).is_file())
        for p in assets.rglob('*.png'):
            with Image.open(p) as im:im.verify()
        self.assertEqual(len(list(assets.rglob('*.png'))),92)
        self.assertEqual(len(list(assets.rglob('*.glb'))),16)
        self.assertEqual(len(list((assets/'NPC/Characters').glob('*.blend'))),10)
        for k in lead.LOOKS:
            original=ROOT/deepu.resolve(dict(avatar=k))['model']
            self.assertEqual(motion.digest(original),motion.digest(assets/'Deepu/Blender'/original.name))
        self.assertEqual(motion.digest(npc.LIBRARY),motion.digest(assets/'NPC/NPC-Parts.blend'))
        checks=load(assets/'Deepu/checks.json')
        self.assertEqual(len({k['identity'] for k in checks}),1)
        self.assertEqual(len({k['necklace'] for k in checks}),1)

    def test_gallery(self):
        gallery=SKILL/'assets/index.html'
        links=[]
        class Parser(HTMLParser):
            def handle_starttag(self,tag,attrs):
                for key,url in attrs:
                    if key in ('src','href') and not url.startswith('#'):links.append(url)
        Parser().feed(gallery.read_text(encoding='utf8'))
        self.assertIn('Word-Shots-6.4.blend',links)
        for extension,count in (('.blend',86),('.png',92),('.glb',16)):
            available={str(f.relative_to(gallery.parent)) for f in gallery.parent.rglob('*'+extension)}
            self.assertEqual(len(available),count)
            self.assertEqual(available,{s for s in links if s.endswith(extension)})
        for url in links:
            path=(gallery.parent/url).resolve()
            self.assertTrue(path.is_relative_to(SKILL) and path.is_file(),url)

    def test_phone_copy(self):
        from base64 import b64decode
        from io import BytesIO
        from PIL import Image
        links,buttons,pics=[],[],[]
        class Parser(HTMLParser):
            def handle_starttag(self,tag,attrs):
                fields=dict(attrs)
                if tag=='img':pics.append(fields['src'])
                if tag=='input':buttons.append(fields['id'])
                if tag=='label':links.append(fields['for'])
                if tag=='a' and not fields['href'].startswith('#'):raise AssertionError('Phone viewer requires external files')
        Parser().feed((SKILL/'assets/Deepu-6.4-Phone.html').read_text(encoding='utf8'))
        self.assertEqual(len(set(buttons)),92)
        self.assertEqual(links,buttons)
        self.assertEqual(len(pics),92)
        for src in pics:
            data,encoded=src.split(',',1)
            self.assertEqual(data,'data:image/jpeg;base64')
            with Image.open(BytesIO(b64decode(encoded,validate=True))) as im:im.verify()

if __name__=='__main__':unittest.main()
