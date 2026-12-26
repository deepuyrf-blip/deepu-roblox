"""Temporary calibration fixtures only. These tests never approve a production."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(ROOT))
from direct import compile_plan,frames,load,write
import master
import motion
import pace
import preview_colab
import screening
from studies import make


def calibration(path):
    # Use a short excerpt of the existing kit transient to measure AAC timing.
    raw=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(ROOT/'audio/sfx-kit/snap.wav'),
                                '-ac','1','-ar','48000','-f','s16le','-'])
    peak=max(range(len(raw)//2),key=lambda i:abs(struct.unpack_from('<h',raw,i*2)[0]))
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,48000,0,'NONE',''))
        out.writeframes(bytes(2*48000))
        out.writeframes(raw[2*peak:2*peak+48000].ljust(48000,b'\0'))
        out.writeframes(bytes(2*48000))


def bars(path,n,width=270,still=False):
    # FFmpeg calibration, never Blender footage.
    source=('color=c=teal' if still else 'testsrc2=')+(':' if still else '')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-y','-f','lavfi',
        '-i',f'{source}size={width}x{width*16//9}:rate=30','-frames:v',str(n),'-an','-c:v','libx264',
        '-threads','2','-preset','ultrafast','-crf','12','-pix_fmt','yuv420p',str(path)],check=True)


class ReviewFixtures(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.d=Path(folder.name)

    def test_offset_mix_and_changed_source(self):
        d=self.d
        calibration(d/'tone.wav')
        bars(d/'preview.mp4',30)
        story={'voice':str(d/'tone.wav')}
        plan=dict(voice_sha256=motion.digest(story['voice']),duration=2.5,sfx=[])
        report=dict(request=dict(start=16,end=45),buffer=[270,480])
        sound=screening.with_sound(d,report,story,plan)
        self.assertEqual((sound['first_sample'],sound['stop_sample']),(24000,72000))
        self.assertEqual(sound['sha256'],motion.digest(d/'watch.mp4'))
        data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(d/'watch.mp4'),
                   '-map','0:a:0','-ac','1','-ar','48000','-f','s16le','-'])
        samples=[v[0] for v in struct.iter_unpack('<h',data)]
        # Allow a fraction of a millisecond for AAC smearing at the edge.
        onset=next(i for i,x in enumerate(samples) if abs(x)>1000)
        self.assertLess(abs(onset-24000),32)
        (d/'tone.wav').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'recording changed'):
            screening.with_sound(d,report,story,plan)

    def test_detect_duplicate_decoded_frames_and_brightness_jump(self):
        d=self.d
        bars(d/'flat.mp4',8,still=True)
        review=screening.screen(d/'flat.mp4',[270,480],8,23,[23,26],True)
        self.assertEqual(review['identical_frames'],list(range(24,31)))
        self.assertEqual(review['weak_word_cuts'],[26])
        raw=bytes([24])*14400+bytes([177])*14400
        review=screening.inspect_frames(raw,2,61,{62},True)
        self.assertEqual(review['brightness_jumps'],[62])
        self.assertFalse(review['abrupt_changes'])
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            screening.inspect_frames(raw[:-1],2,61,{62},True)

    def test_frozen_subject_is_distinct_from_camera_motion(self):
        s,t=make('quick-links')
        p=compile_plan(s,t)
        groups=[dict(frames=[]) for _ in p['shots']]
        poses=[]
        for row in frames(s,p):
            f=row['frame']
            groups[row['shot']-1]['frames'].append(dict(row['camera'],regions={}))
            actor={k:0 for k in (*pace.POSE,'yaw','blink','mouth','feet','targets','face')}
            names=row['points']
            poses.append(dict(frame=f,shot=row['shot'],take=row['take'],actors={k:actor for k in names},
                              points={k:[0,0,0] for k in names},marks={},objects={},contacts=[]))
        evidence=[]
        count,stalls=pace.performance_check(p,poses,groups,evidence)
        self.assertEqual(count,p['frames'])
        self.assertFalse(stalls)
        self.assertTrue(all('camera-only movement' in m['review'] for m in evidence))
        groups[0]['frames'][1]=groups[0]['frames'][0]
        self.assertIn(2,pace.performance_check(p,poses,groups)[1])
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            pace.performance_check(p,poses[:-1],groups)

    def test_review_binds_fitted_shots_voice_and_approved_files(self):
        d=self.d
        s,t=make('quick-links')
        p=compile_plan(s,t)
        self.assertFalse(p['sfx'])
        calibration(d/'tone.wav')
        s['voice']=str(d/'tone.wav')
        p.update(revision='a'*20,voice_sha256=motion.digest(s['voice']),master_ready=True)
        planned=pace.planned(p,frames(s,p),s)
        self.assertFalse(planned['errors'])
        write(d/'pace.json',planned)
        write(d/'shot-list.json',pace.cut_list(p))
        marks=[]
        for cut in pace.cut_list(p):
            mark={k:cut[k] for k in ('id','word','hit','job','camera','move')}
            mark.update(first=cut['f'],last=cut['stop']-1,contacts=[],
                        sightlines={str(f):{} for f in [cut['hit'],cut['stop']-1]},
                        review=['rapid cut'] if cut['id'] in planned['rapid'] else [])
            marks.append(mark)
        write(d/'word-proof.json',dict(revision=p['revision'],words=marks))
        stamp=motion.digest(d/'word-proof.json')
        baked=dict(planned,camera_keys_checked=p['frames'],performance_rows=p['frames'],actor_frames=p['frames']*2,prop_frames=0,
                   word_proof_sha256=stamp,sightline_frames=2*len(marks),inspect_words=planned['rapid'])
        write(d/'pace-bake.json',baked)
        (d/'scene.blend').write_bytes(b'test fixture only')
        write(d/'bake.json',dict(blender='4.5.9',revision=p['revision'],word_proof_sha256=stamp,
                                 sha256=motion.digest(d/'scene.blend')))
        req=motion.request(d,p,864,24)
        package=motion.pack(d,req)
        with ZipFile(package) as z:self.assertEqual(sorted(z.namelist()),['request.json','scene.blend'])
        bars(d/'bars.mp4',p['frames'],864)
        result=dict(request=req,job=motion.job_id(req),backend='EEVEE: test fixture',buffer=[864,1536],
                    denoiser='TAA',quality=24,resumed=0,frame_seconds=[.1]*p['frames'],
                    source_hashes={str(i):f'{i:064x}' for i in range(1,p['frames']+1)},
                    video_sha256=motion.digest(d/'bars.mp4'))
        bad=deepcopy(result)
        bad['source_hashes']['2']=bad['source_hashes']['1']
        with self.assertRaisesRegex(ValueError,'Duplicate source'):screening.provenance(bad,d,p)
        with ZipFile(d/'result.zip','w') as z:
            z.writestr('render.json',json.dumps(result))
            z.write(d/'bars.mp4','preview.mp4')
        review_dir,saved=screening.accept(d/'result.zip',d,p,s)
        form=load(review_dir/'review-template.json')
        self.assertFalse(form['look_approved'])
        with self.assertRaisesRegex(ValueError,'twice'):pace.signoff(p,d,form)
        self.assertFalse((d/'review.json').exists())
        # Exercise positive and negative branches entirely inside a temporary test.
        form.update(look_approved=True,pass1='test forwards',pass2='test backwards')
        form['word_review'].update(meaning='unit case',motion='unit case',look='unit case',
                                   findings='short links test case',screening='calibration')
        self.assertEqual(pace.signoff(p,d,form),req)
        for field,value in [('rapid',[]),('inspected',[]),('findings',''),('shots',1),('meaning',''),
                            ('motion',''),('look',''),('preview','../review'),('watch_sha256','e'*64)]:
            other=deepcopy(form)
            other['word_review'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):pace.signoff(p,d,other)
        with self.assertRaises(ValueError):pace.signoff(p,d,dict(form,pass2=form['pass1']))
        with self.assertRaises(ValueError):pace.signoff(p,d,dict(form,revision='f'*20))
        with self.assertRaises(ValueError):pace.signoff(dict(p,master_ready=False),d,form)
        with self.assertRaises(ValueError):pace.signoff(dict(p,voice_sha256='1'*64),d,form)
        for path in (d/'scene.blend',review_dir/'watch.mp4',review_dir/'preview.mp4',d/'word-proof.json'):
            original=path.read_bytes()
            path.write_bytes(b'changed')
            with self.subTest(path=path.name),self.assertRaises(ValueError):pace.signoff(p,d,form)
            path.write_bytes(original)
        saved['review']['identical_frames']=[2]
        write(review_dir/'screening.json',saved)
        with self.assertRaisesRegex(ValueError,'Repeated decoded'):pace.signoff(p,d,form)
        (d/'word-proof.json').write_bytes(b'changed evidence')
        with self.assertRaisesRegex(ValueError,'verify all word cameras'):motion.request(d,p,864,24)

    def test_matching_gpu_config_before_staging_and_identical_frames(self):
        from PIL import Image
        d=self.d
        p=dict(revision='a'*20,cut_mode='word',engine='eevee',frames=2)
        req=dict(revision=p['revision'],engine='eevee',blender='4.5.9',blend_sha256='b'*64)
        cfg=[p['revision'],'4.5.9 LTS','BLENDER_EEVEE_NEXT',req['blend_sha256']]
        def worker(i,colour,config):
            folder=d/f'frames/acct-{i}'
            folder.mkdir(parents=True,exist_ok=True)
            frame=folder/f'{i:06d}.png'
            Image.new('RGB',(1080,1920),colour).save(frame)
            write(folder/'checkpoint.json',dict(config=config,hashes={str(i):motion.digest(frame)}))
        worker(1,'red',cfg)
        worker(2,'green',cfg)
        for tamper in (dict(blender='5.2.3'),dict(engine='cycles'),dict(blend_sha256='c'*64)):
            with self.assertRaisesRegex(ValueError,'inspected Blender'):
                master.preflight(d,p,dict(req,**tamper))
            self.assertFalse((d/'frames/000001.png').exists())
        worker(2,'red',cfg)
        with self.assertRaisesRegex(ValueError,'Identical source'):master.preflight(d,p,req)
        worker(2,'blue',cfg)
        master.preflight(d,p,req)
        self.assertEqual(load(d/'frames/checkpoint.json')['config'],cfg)

    def test_five_gpu_preview_keeps_one_global_clock_and_one_encode(self):
        from PIL import Image
        d=self.d
        self.assertEqual(motion.ranges(1049,1198,5),[(1049,1078),(1079,1108),(1109,1138),(1139,1168),(1169,1198)])
        for count in (0,-1,True,12):
            with self.assertRaises(ValueError):motion.ranges(11,21,count)
        plan=dict(revision='5'*20,frames=30,engine='eevee',shots=[dict(f=i) for i in (1,10,12,16,19,23)])
        (d/'scene.blend').write_bytes(b'fixture for assignment only')
        full=motion.request(d,plan,270,24,'9:19')
        bundle=motion.pack(d,full)
        directory=preview_colab.notebooks(d,full,5)
        self.assertEqual(len(list(directory.glob('*.ipynb'))),5)
        parts=d/'returned'
        parts.mkdir()
        # Run storage and validation only. Numerical colour cards stand in
        # for PNG files; no rendering or production approval takes place.
        for i in (4,2,3,5,1):
            code=''.join(load(directory/f'acct-{i}.ipynb')['cells'][1]['source'])
            compile(code,'part','exec')
            self.assertIn(f"work/'jobs',blender,part=({i},5))",code)
            folder=motion.extract(bundle,d/'work',(i,5))
            req=motion.load(folder/'request.json')
            self.assertEqual(folder.parent.name,f'acct-{i}')
            hashes={}
            for f in range(req['start'],req['end']+1):
                file=folder/f'{f:06d}.png'
                Image.new('RGB',(270,480),(6*f,12*f,0)).save(file)
                hashes[str(f)]=motion.digest(file)
            report=dict(job=motion.job_id(req),request=req,backend=f'EEVEE: fixture {i}',buffer=[270,480],
                        quality=24,denoiser='TAA',resumed=1,frame_seconds=[.01]*(len(hashes)-1),source_hashes=hashes)
            archive=motion.part_zip(folder,report,full,(i,5))
            if i==4:
                result,one=screening.accept(archive,d,plan)
                self.assertIsNone(result)
                self.assertEqual(one,report)
                self.assertFalse(list(d.glob('review-*')))
                with self.assertRaisesRegex(ValueError,'Wrong preview revision'):
                    screening.accept(archive,d,dict(plan,revision='a'*20))
            if i==1:
                with self.assertRaisesRegex(ValueError,'Missing preview worker'):
                    screening.accept(parts,d,plan)
            archive.replace(parts/archive.name)
        result,saved=screening.accept(parts,d,plan)
        self.assertEqual(saved['request'],full)
        self.assertEqual([p['request']['start'] for p in saved['workers']],[9,12,14,16,18])
        self.assertEqual((saved['resumed'],len(saved['frame_seconds'])),(5,6))
        screening.probe(result/'preview.mp4',[270,480],11)
        # A duplicate right on a worker boundary is still a duplicate.
        wrong=deepcopy(saved)
        wrong['source_hashes']['12']=wrong['source_hashes']['11']
        with self.assertRaisesRegex(ValueError,'Duplicate source frame'):
            screening.provenance(wrong,d,dict(plan,cut_mode='word'))
        wrong=deepcopy(saved)
        wrong['workers'][2]['request']['start']+=1
        with self.assertRaisesRegex(ValueError,'Mismatched preview receipt'):
            screening.provenance(wrong,d,plan)
        with ZipFile(parts/archive.name,'a') as z:z.writestr('junk.txt',b'junk')
        with self.assertRaisesRegex(ValueError,'Unexpected worker frame'):
            screening.accept(parts,d,plan)

    def test_cycles_requires_gpu_denoising_support(self):
        scene=SimpleNamespace(cycles=SimpleNamespace())
        for prefs in (SimpleNamespace(),SimpleNamespace(has_oidn_gpu_devices=lambda:False)):
            with self.assertRaisesRegex(ValueError,'OpenImageDenoise'):motion.confirm_oidn(scene,prefs)
        motion.confirm_oidn(scene,SimpleNamespace(has_oidn_gpu_devices=lambda:True))
        self.assertTrue(scene.cycles.use_denoising and scene.cycles.denoising_use_gpu)
        self.assertEqual((scene.cycles.device,scene.cycles.denoiser),('GPU','OPENIMAGEDENOISE'))


if __name__=='__main__':unittest.main()
