"""Isolated fixtures: never run the builder in the shared checkout."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LIBRARY = Path(__file__).resolve().parent

class SiteFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=LIBRARY.parents[1])
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('build.py', 'art_gallery.py', 'archive.css'):
            self.put('library/' + name, (LIBRARY / name).read_text(encoding='utf-8'))
        self.entries = []
        for slug, name in [('coffeeblender', 'CoffeeBlender'), ('gille', 'Gille')]:
            self.put(f'characters/{slug}.md', f'# {name}\n\n![Selected design](../images/{slug}.png)\n\nUnique {name} profile.\n')
            self.put(f'images/{slug}.png', 'fixture image; never decoded')
            for folder in ('art', 'sheets'):
                self.put(f'characters/{folder}/{slug}.md', f'# {name}\n\n[Read profile](../{slug}.md)\n')
            self.entries.append({'id': slug, 'name': name, 'aliases': [], 'profile': f'characters/{slug}.md', 'reader': f'library/read/characters/{slug}.html', 'sheets_page': f'characters/sheets/{slug}.md', 'sheets': [], 'selected_references': [{'preview': f'images/{slug}.png', 'label': 'Selected design'}], 'browse_preview': f'images/{slug}.png'})
        self.put('README.md', '# NRCU\n\n[Characters](characters/README.md) · [Art Department](artists/README.md)\n')
        self.put('characters/README.md', '# Characters\n\n[CoffeeBlender](coffeeblender.md) · [Gille](gille.md)\n')
        for name in ('CREDITS', 'ARCHIVE-GUIDE', 'CONTENT-NOTICE'):
            self.put(name + '.md', '# ' + name + '\n')
        self.put('artists/README.md', '# Art Department\n\n[Djm](djm/README.md)\n')
        self.put('artists/djm/README.md', '# Djm\n\n[Exhibition](index.html)\n')
        self.put('artists/djm/index.html', '<h1>Exhibition</h1>')
        for folder in ('scenes', 'music-videos', 'squad'):
            self.put(f'{folder}/README.md', '# ' + folder + '\n')
        self.save_manifest()

    def put(self, name, text):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')

    def save_manifest(self):
        self.put('library/characters.json', json.dumps({'characters': self.entries}))

    def build(self, success=True):
        result = subprocess.run([sys.executable, str(self.root / 'library/build.py')], cwd=self.root, text=True, capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def text(self, path):
        return (self.root / path).read_text(encoding='utf-8')

    def sources(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file() and (p.suffix == '.md' or p.name == 'characters.json')}

class ReadOnlyBuildTest(SiteFixture):
    def test_retired_scene_readers_do_not_restore_retired_art(self):
        self.put('scenes/retired.md', '# Retired scene\n\n![Old art](../images/retired.png)\n')
        self.put('library/characters.json', json.dumps({'characters': self.entries, 'retired_pages': ['scenes/retired.md']}))
        self.build()
        page = self.text('library/read/scenes/retired.html')
        self.assertNotIn('retired.png', page)
        self.assertIn('Page unavailable', page)
        self.assertIn('retired.png', self.text('scenes/retired.md'))

    def test_build_never_changes_sources(self):
        before = self.sources()
        self.build()
        self.assertEqual(before, self.sources())
        page = self.text('library/read/characters/coffeeblender.html')
        self.assertEqual(page.count('Unique CoffeeBlender profile.'), 1)
        self.assertEqual(page.count('<img '), 1)

    def test_rebuild_is_byte_deterministic_and_does_not_resurrect_old_sheets(self):
        self.build()
        def generated():
            return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file() and (p.suffix == '.html' or p.name == 'art-inventory.json')}
        before = generated()
        self.entries[0]['sheets'] = [{'preview': 'images/rejected.png', 'original': 'images/rejected-original.png', 'approval_status': 'approved-supplementary'}]
        self.entries[0]['additional_references'] = ['images/rejected.png']
        self.save_manifest()
        sources = self.sources()
        self.build()
        self.assertEqual(before, generated())
        self.assertEqual(sources, self.sources())
        self.build()
        self.assertEqual(before, generated())

if __name__ == '__main__':
    unittest.main()
