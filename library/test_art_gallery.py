"""Catalog coverage and direct-gallery regressions. Run after build.py."""
import json
import unittest
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
ROOT=Path(__file__).resolve().parents[1]
class Links(HTMLParser):
    def __init__(self,text):
        super().__init__();self.links=[];self.feed(text)
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ('src','href'):self.links.append(v)
class GalleryTest(unittest.TestCase):
    def test_complete_catalog_and_art(self):
        manifest=json.loads((ROOT/'library/characters.json').read_text())['characters']
        inventory=json.loads((ROOT/'library/art-inventory.json').read_text())
        self.assertEqual({m['id'] for m in manifest if not m.get('publication_hold')},{i for c in inventory.values() for i in c['members']})
        for c in manifest:
            if c.get('publication_hold'):continue
            entry=next(v for v in inventory.values() if c['id'] in v['members'])
            for sheet in c.get('sheets',[]):
                if c.get('alternate_art_approval')=='individual-Mike-review-required' and sheet.get('approval_status')!='approved-supplementary':continue
                self.assertIn(sheet['preview'],entry['art'])
            for image in entry['art']:self.assertTrue((ROOT/image).is_file(),image)
        self.assertIn('heartbreaker',inventory)
        self.assertIn('emozilla',inventory)
        self.assertGreaterEqual(len(inventory['nous-girl']['art']),10)
    def test_gallery_links_resolve(self):
        inventory=json.loads((ROOT/'library/art-inventory.json').read_text())
        for source in ['index.html','library/index.html']+[c['reader'] for c in inventory.values()]:
            for url in Links((ROOT/source).read_text(encoding='utf-8')).links:
                p=urlsplit(url)
                if p.scheme or p.netloc or not p.path:continue
                self.assertTrue((ROOT/source).parent.joinpath(unquote(p.path)).exists(),source+' -> '+url)
if __name__=='__main__':unittest.main()
