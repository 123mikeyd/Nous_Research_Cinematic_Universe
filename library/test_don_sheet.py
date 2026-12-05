"""Protect the supplied Don sheet and retained alternate art."""
import hashlib
import json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class DonSheetTest(unittest.TestCase):
    def test_supplied_original_and_alternate_labels(self):
        c=next(c for c in json.loads((ROOT/'library/characters.json').read_text())['characters'] if c['id']=='don-piedro')
        self.assertEqual(hashlib.sha256((ROOT/c['primary_reference']).read_bytes()).hexdigest(),c['primary_reference_sha256'])
        page=(ROOT/c['reader']).read_text(encoding='utf-8')
        self.assertLess(page.index(c['primary_reference']),page.index(c['sheets'][0]['preview']))
        self.assertIn('Primary supplied character sheet',page)
        self.assertEqual(page.count('>Optional alternate art — '),len(c['sheets']))
        for s in c['sheets']:self.assertIn(s['preview'],page)
        self.assertIn('images/don-piedro-hermes-biggest-fanboy.png',page)
if __name__=='__main__':unittest.main()
