import json
import unittest
from pathlib import Path
from tools.check_performance import check


class Prevention(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.sample = json.loads((root/'prevention.md').read_text().split('```json')[1].split('```')[0])

    def test_example(self):
        check(self.sample)

    def test_black_partial(self):
        self.sample['blinks'][0]['eyes'][1][0] = 0
        self.assertRaises(ValueError, check, self.sample)

    def test_incomplete_closure(self):
        self.sample['blinks'][0]['eyes'][2][1] = 1
        self.assertRaises(ValueError, check, self.sample)

    def test_mouth(self):
        self.assertRaises(ValueError, check, {'closures':[[3,3]]})

    def test_score_edge(self):
        self.sample['ink']['hidden'][1] = 142
        self.assertRaises(ValueError, check, self.sample)

    def test_missing_reveal(self):
        self.sample['ink']['after'] = 0
        self.assertRaises(ValueError, check, self.sample)

    def test_missing_data(self):
        for value in ({}, {'closures':[]}, {'blinks':[]}):
            self.assertRaises(ValueError, check, value)
