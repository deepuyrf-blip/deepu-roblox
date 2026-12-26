"""Run with python3 -B -m unittest discover -s tests from the skill folder."""
from copy import deepcopy
import math
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]/"template"
sys.path.insert(0,str(ROOT))
import direct
import performance


class DirectingTest(unittest.TestCase):
    def setUp(self):
        self.story=direct.load(ROOT/"story.json")
        self.timing=direct.load(ROOT/"voice/timing.json")

    def test_voice_clock_preserves_silence_and_repeats(self):
        p=direct.compile_plan(self.story,self.timing)
        rows=list(direct.frames(self.story,p))
        tracks=performance.cue_keys(p)
        self.assertEqual([r["frame"] for r in rows],list(range(1,145)))
        self.assertIsNone(rows[0]["word"])
        self.assertIsNone(rows[-1]["word"])
        onsets=[r for r in rows if r["accent"]]
        self.assertEqual([r["frame"] for r in onsets[:3]],[4,15,27])
        self.assertEqual(len(onsets),len(p["words"]))
        poses=[performance.acting("Kabir",r,p,self.story,tracks) for r in onsets[:3]]
        self.assertGreater(poses[0]["right"],poses[0]["left"])
        self.assertLess(poses[1]["right"],poses[1]["left"])
        self.assertTrue(min(poses[2]["right"],poses[2]["left"])>90)
        self.assertEqual({r["line"] for r in rows},{1,2,3,4})
        self.assertEqual([r["frame"] for r in rows if r["points"]["Pia"][2]>.48],[119,120,121])

    def test_tamper_and_intersection_are_rejected(self):
        a=deepcopy(self.timing)
        a["lines"][0]["words"][1]["word"]="wrong"
        with self.assertRaisesRegex(ValueError,"match"):
            direct.compile_plan(self.story,a)
        b=deepcopy(self.timing)
        b["lines"][0]["words"][1]["start"]=.25
        with self.assertRaisesRegex(ValueError,"overlapping"):
            direct.compile_plan(self.story,b)
        c=deepcopy(self.story)
        c["cast"]["Pia"]["at"]=[-.83,.1]
        with self.assertRaisesRegex(ValueError,"overlap"):
            list(direct.frames(c,direct.compile_plan(c,self.timing)))

    def test_automatic_camera_and_shot_coverage(self):
        self.story['cut_mode']='authored'  # exercise the old clause planner separately
        for beat in self.story["beats"]:
            beat.pop("shots")
        p=direct.compile_plan(self.story,self.timing)
        rows=list(direct.frames(self.story,p))
        self.assertEqual({s["line"] for s in p["shots"]},{1,2,3,4})
        self.assertTrue(all(a["stop"]==b["f"] for a,b in zip(p["shots"],p["shots"][1:])))
        self.assertEqual(rows[-1]["frame"],p["frames"])
        self.assertIn("reaction",{s["camera"] for s in p["shots"]})

    def test_motion_does_not_change_cut_or_voice_clock(self):
        p=direct.compile_plan(self.story,self.timing)
        shot=p["shots"][1]
        shot["move"]="push"
        paths=[]
        for speed in (.45,1.0,1.6):
            shot["speed"]=speed
            group=[r for r in direct.frames(self.story,p) if r["shot"]==2]
            paths.append(group)
        self.assertEqual(len({tuple(r["word"] for r in g) for g in paths}),1)
        distances=[math.dist(g[0]["camera"]["at"],g[-1]["camera"]["at"]) for g in paths]
        self.assertLess(distances[0],distances[1])
        self.assertLess(distances[1],distances[2])

    def test_support_foot_does_not_slide(self):
        for run in (False,True):
            previous=None
            for i in range(301):
                distance=i*.01
                feet=performance.stride(distance,3,run)
                planted={k:distance-y for k,(y,z) in enumerate(feet) if z<1e-6}
                self.assertTrue(planted)
                if previous:
                    for k in planted.keys()&previous.keys():
                        self.assertAlmostEqual(planted[k],previous[k],places=5)
                previous=planted

    def test_preset_math(self):
        self.story['cut_mode']='authored'  # exercise every independent preset
        for field,options in (("camera",direct.ANGLES),("move",direct.MOVES),("ease",direct.EASE)):
            for option in options:
                with self.subTest(preset=option):
                    story=deepcopy(self.story)
                    cut=story["beats"][0]["shots"][0]
                    cut[field]=option
                    if option in ("insert","macro"):
                        cut["target"]=[-.55,-.6,1.6]
                    p=direct.compile_plan(story,self.timing)
                    for r in direct.frames(story,p):
                        self.assertTrue(all(math.isfinite(x) for x in r["camera"]["at"]))
                        self.assertGreater(r["camera"]["focus"],0)


if __name__=="__main__":
    unittest.main()
