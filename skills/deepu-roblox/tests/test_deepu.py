"""Offline checks for the five actor presets. Blender-specific checks travel with the source kit."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'template'))
import deepu,design,speech

class PresetTests(unittest.TestCase):
    def test_series(self):
        self.assertEqual(len(deepu.catalog()),5)
        old={'cast':{'Deepu':{'identity':'D','avatar':'deepu-teal'}}}
        for key in deepu.catalog():
            src={'cast':{'Deepu':{'avatar':key}},'lines':[{'text':'Hello Deepu','who':'Deepu','action':'wave','set':'park'}]}
            brief=design.inherited_cast(src,old)
            story,_=design.design(brief,series='deepu')
            actor=story['cast']['Deepu']
            self.assertEqual((actor['identity'],actor['avatar']),('D',key))
            self.assertFalse(set(actor)&deepu.CONFLICTS)
            self.assertEqual(deepu.resolve(actor)['model'],f'kits/deepu/{key}.blend')
    def test_voice_and_id(self):
        for shape in speech.SHAPES:
            w=deepu.face_weights(dict(mouth=.58,viseme=shape,blink=1,face='grin'))
            self.assertLessEqual(set(w),set(deepu.read()['rig']['morphs']))
            if shape=='closed':self.assertEqual(w['closed'],1)
        for item in [{'avatar':'missing'},{'avatar':'deepu-teal','wardrobe':'tide'},{'avatar':'deepu-royal','model':'other.blend'}]:
            with self.assertRaises(ValueError):deepu.resolve(item)

if __name__=='__main__':unittest.main()
