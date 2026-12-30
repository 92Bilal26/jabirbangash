import copy
import json
import unittest
from pathlib import Path
from scripts.belt_groups import annotate,apply_belt_labels

ROOT=Path(__file__).resolve().parents[1]

class BeltTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog=json.loads((ROOT/'data/catalog.json').read_text(encoding='utf-8'))
        cls.videos=apply_belt_labels(copy.deepcopy(catalog['videos']))

    def test_actual_orange_parts_keep_gaps_without_inventing_records(self):
        orange=[v for v in self.videos if v.get('beltLevel')=='orange' and v.get('beltClass')]
        self.assertEqual(sorted(v['partNumber'] for v in orange),[1,3,4])
        self.assertTrue(all(2 in v['missingParts'] for v in orange))
        self.assertEqual(len({v['id'] for v in self.videos}),len(self.videos))

    def test_actual_belt_tests_and_ambiguous_titles(self):
        confirmed=[v for v in self.videos if v.get('beltTestStatus')=='confirmed']
        review=[v for v in self.videos if v.get('beltTestStatus')=='review']
        self.assertEqual(len(confirmed),9)
        self.assertEqual(len(review),2)
        self.assertTrue(all(v.get('beltLevel') for v in confirmed))
        self.assertTrue(any('Pattern of the test' in v['title'] for v in review))
        self.assertFalse(any('Army, Navy' in v['title'] for v in confirmed+review))

    def test_belt_spellings_and_part_digits(self):
        samples=[('Orange belt part 3','orange',3),('orange belt part ۳','orange',3),('نیلا بیلٹ کلاس ۲','blue',None),('peela belt part 1','yellow',1)]
        for title,belt,part in samples:
            with self.subTest(title=title):
                result=annotate({'title':title,'playlistNames':[]})
                self.assertEqual(result.get('beltLevel'),belt)
                if part is not None:self.assertEqual(result.get('partNumber'),part)

    def test_duplicate_part_numbers_do_not_merge_series(self):
        items=[{'id':'a','title':'Orange belt hook kick part 1'},{'id':'b','title':'Orange belt side kick part 1'},{'id':'c','title':'Orange belt hook kick part 2'},{'id':'d','title':'Orange belt side kick part 2'}]
        labeled=apply_belt_labels(items)
        by={v['id']:v['beltSeriesId'] for v in labeled}
        self.assertEqual(by['a'],by['c'])
        self.assertEqual(by['b'],by['d'])
        self.assertNotEqual(by['a'],by['b'])

if __name__=='__main__':unittest.main(verbosity=2)
