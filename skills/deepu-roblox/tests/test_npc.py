"""Offline checks for the NPC library, continuity and casting."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'template'))
import npc,design,speech

class ModularTests(unittest.TestCase):
    def test_parts(self):
        self.assertTrue(npc.verify())
        catalog=npc.catalog()
        self.assertEqual(len(catalog),65)
        for i in range(1,11):
            p=npc.choose('guest',111,i)
            self.assertEqual([p[k] for k in npc.FEATURES],[i]*4)
            for key in speech.SHAPES:
                w=npc.weights(dict(face='angry',blink=.8,gaze=.3,viseme=key,mouth=.6))
                self.assertLessEqual(set(w['mouth']),set(catalog[f'Mouth.{i:02d}']['shapes']))
                self.assertAlmostEqual(sum(w['mouth'].values()),1)
        for bad in [0,11,True,{'eyes':0},{'hair':-1},{'mouth':1.5},{'nos':2}]:
            with self.assertRaises(ValueError):npc.resolve({'npc':bad})
        for k in ('avatar','model','hair_id'):
            with self.assertRaises(ValueError):npc.resolve({'npc':2,k:'custom'})
    def test_repeat_cast(self):
        # Exercise an explicitly all-NPC cast as in 6.1; ordinary stories use the hero.
        a={'lines':['Avi waved.','Tara smiled.'],'series':'School','lead':False}
        b=dict(a,lines=['Tara laughed.','Avi jumped.'])
        s,_=design.design(a)
        t,_=design.design(b)
        for name,v in s['cast'].items():
            self.assertIn('npc',v)
            self.assertEqual(v['npc'],t['cast'][name]['npc'])
            self.assertEqual(npc.palette(v,v['npc']),npc.palette(t['cast'][name],t['cast'][name]['npc']))
        later=design.inherited_cast(dict(b,cast={'Avi':{'npc':{'hair':9}}}),s)
        self.assertEqual(later['cast']['Avi']['npc'],{**s['cast']['Avi']['npc'],'hair':9})
    def test_priority(self):
        default,_=design.design({'cast':{'Deepu':{},'Ira':{'role':'student','shirt':'837453'}},
                                 'lines':[{'who':'Deepu','text':'Deepu waved.'}]})
        self.assertEqual(default['cast']['Deepu']['avatar'],'deepu-teal')
        self.assertIsNone(default['cast']['Ira']['wardrobe'])
        cast={'Deepu':{'avatar':'deepu-royal'},'Tara':{'npc':3},'Avi':{'role':'bald principal'}}
        story,_=design.design({'cast':cast,'lines':[{'who':'Tara','text':'Tara waved.'}]})
        self.assertFalse(npc.enabled(story['cast']['Deepu']))
        self.assertEqual(story['cast']['Tara']['npc']['nose'],3)
        self.assertEqual(story['cast']['Avi']['npc']['hair'],0)
        self.assertTrue(npc.enabled({'at':[0,0]}))
        self.assertTrue(npc.enabled({'wardrobe':'pine'}))
        with self.assertRaises(ValueError):npc.resolve({'wardrobe':'pine','hair_id':'4599157519'})
        self.assertFalse(npc.enabled({'model':'custom.blend'}))

if __name__=='__main__':unittest.main()
