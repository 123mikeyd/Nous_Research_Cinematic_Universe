"""Real isolated builds. Image fixtures are bytes, never decoded."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import os
import unittest

KIT = Path(__file__).resolve().parents[1]


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=KIT)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.put('README.md', '# NRCU\n\n## Characters\n[Characters](Characters/README.md)\n\n## Art Department\n[Art Department](Art-Department/README.md)\n')
        self.put('Characters/README.md', '# Characters\n[Coffee](CoffeeBlender/README.md)\n')
        self.put('Art-Department/README.md', '# Art Department\n[Djm](Djm/README.md)\n')
        self.put('Art-Department/Djm/README.md', '# Djm\n')
        self.put('CREDITS.md', '# Credits\n')
        self.put('CONTENT-NOTICE.md', '# Content notice\n')
        self.profile = 'Characters/CoffeeBlender/README.md'
        self.preview = 'Characters/CoffeeBlender/references/anime.webp'
        self.put(self.profile, '# CoffeeBlender\n\n![Design](references/anime.webp)\n')
        self.put(self.preview, b'\x00fixture\xff-not-a-decoded-image')
        self.put('Characters/CoffeeBlender/references/other.png', b'other')
        self.put('Characters/Heartbreaker/references/held.png', b'held')
        self.put('Characters/old.png', b'old')
        self.entries = [{'id': 'coffeeblender', 'name': 'CoffeeBlender', 'profile': self.profile, 'aliases': [], 'selected_references': [{'preview': self.preview, 'label': 'Design'}]}]
        self.manifest()
        self.put('Support/catalog/routes.json', '{"redirects": {}, "retired": []}')

    def put(self, name, data):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode('utf-8'))

    def manifest(self, retired=None):
        self.put('Support/catalog/characters.json', json.dumps({'characters': self.entries, 'retired_pages': retired or []}))

    def build(self, **kwargs):
        path = KIT / 'build.py'
        self.assertTrue(path.exists(), 'builder implementation is missing')
        spec = importlib.util.spec_from_file_location('builder_under_test', path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.build(self.root, **kwargs)

    def snapshot(self, output=False):
        base = self.root / 'Support/site' if output else self.root
        return {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in base.rglob('*') if p.is_file() and (output or 'Support/site/' not in p.relative_to(base).as_posix())}

    def page(self, name):
        return (self.root / 'Support/site' / name).read_text(encoding='utf-8')

    def test_source_front_doors_and_read_only_deterministic_build(self):
        self.put('Support/preserved/secret.md', '# PRIVATE')
        self.put('legacy/old.md', '# OLD')
        before = self.snapshot()
        self.build()
        first = self.snapshot(True)
        self.build()
        self.assertEqual(before, self.snapshot())
        self.assertEqual(first, self.snapshot(True))
        self.assertIn('<h2 id="characters">Characters</h2>', self.page('index.html'))
        self.assertIn('<h2 id="art-department">Art Department</h2>', self.page('index.html'))
        self.assertIn('href="Characters/index.html"', self.page('index.html'))
        self.assertIn('href="../../index.html"', self.page('Art-Department/Djm/index.html'))
        self.assertFalse((self.root / 'index.html').exists())
        self.assertNotIn('Support/preserved/secret.html', first)
        self.assertNotIn('legacy/old.html', first)
        self.assertEqual((self.root / self.preview).read_bytes(), (self.root / 'Support/site' / self.preview).read_bytes())

    def test_rebuild_preserves_output_directory_for_preview_server(self):
        self.build()
        before = Path.cwd()
        output = self.root / 'Support/site'
        try:
            os.chdir(output)
            self.build()
            self.assertEqual(Path.cwd(), output)
        finally:
            os.chdir(before)

    def test_page_title_and_one_navigation_row(self):
        self.put(self.profile, '# CoffeeBlender\n\n[Characters](../README.md) · [Art Department](../../Art-Department/README.md) · [Home](../../README.md)\n\nCoffeeBlender likes coffee.\n\n![Design](references/anime.webp)\n')
        self.build()
        page = self.page('Characters/CoffeeBlender/index.html')
        self.assertIn('<title>CoffeeBlender · NRCU</title>', page)
        self.assertEqual(page.count('>Art Department</a>'), 1)
        self.assertIn('CoffeeBlender likes coffee.', page)
        self.assertIn('Skip to content', page)

    def test_unselected_images_fail_before_any_output_write(self):
        self.build()
        before = self.snapshot(True)
        for text in ['# Remote\n![remote](https://example.org/image.png)', '# Extra\n![Design](references/anime.webp)\n![Other](references/other.png)', '# Alternate remote\n<img src="references/anime.webp" srcset="https://example.org/a.png 2x">']:
            with self.subTest(text=text):
                self.put(self.profile, text)
                with self.assertRaises(ValueError):
                    self.build()
                self.assertEqual(before, self.snapshot(True))
        self.entries[0]['selected_references'] = []
        self.put(self.profile, '# Imageless character')
        self.manifest()
        self.build()
        self.assertNotIn(self.preview, self.snapshot(True))

    def test_held_retired_and_obsolete_fields_cannot_restore_art(self):
        self.entries[0]['sheets'] = [{'preview': 'Support/preserved/rejected.png'}]
        self.entries.append({'id': 'heartbreaker', 'profile': 'Characters/Heartbreaker/README.md', 'publication_hold': True})
        self.put('Characters/Heartbreaker/README.md', '# PRIVATE\n![Held](references/held.png)')
        self.put('Characters/Heartbreaker/sheets.md', '# PRIVATE\n![Held](references/held.png)')
        self.put('Characters/old.md', '# PRIVATE\n![Old](old.png)')
        self.put('Support/preserved/rejected.png', b'rejected')
        self.manifest(['Characters/old.md'])
        self.build()
        for path in ['Characters/Heartbreaker/index.html', 'Characters/Heartbreaker/sheets.html', 'Characters/old.html']:
            self.assertIn('Page unavailable', self.page(path))
            self.assertNotIn('PRIVATE', self.page(path))
            self.assertNotIn('<img', self.page(path))
        self.assertFalse(any('rejected' in x or 'held.png' in x for x in self.snapshot(True)))

    def test_links_spaces_fragments_queries_and_single_asset_copy(self):
        original = 'Characters/CoffeeBlender/references/full size #1.png'
        self.put(original, b'original bytes\x00\xff')
        self.put('Characters/CoffeeBlender/notes #1.md', '# Notes')
        self.put(self.profile, '# Coffee\n![Design](references/anime.webp)\n[Full](references/full%20size%20%231.png?download=1#view)\n[Notes](notes%20%231.md?q=a%20b#notes)\n[Directory](../../Art-Department/Djm/)\n[External](https://example.org/a?q=1#x)\n')
        self.put('Art-Department/Djm/README.md', '# Djm\n![Same](../../Characters/CoffeeBlender/references/anime.webp)')
        self.build()
        page = self.page('Characters/CoffeeBlender/index.html')
        self.assertIn('href="notes%20%231.html?q=a%20b#notes"', page)
        self.assertIn('href="references/full%20size%20%231.png?download=1#view"', page)
        self.assertIn('href="../../Art-Department/Djm/index.html"', page)
        self.assertEqual((self.root / original).read_bytes(), (self.root / 'Support/site' / original).read_bytes())
        self.assertEqual([self.preview], [p for p in self.snapshot(True) if p.endswith('anime.webp')])

    def test_output_sentinel_and_stale_cleanup_are_bounded(self):
        self.put('Support/site/KEEP.txt', 'unowned output')
        before = self.snapshot(True)
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual(before, self.snapshot(True))
        (self.root / 'Support/site/KEEP.txt').unlink()
        self.build()
        self.put('Support/site/stale.html', 'old generated page')
        self.put('Support/outside.txt', 'keep me')
        self.build()
        self.assertFalse((self.root / 'Support/site/stale.html').exists())
        self.assertTrue((self.root / 'Support/outside.txt').exists())

    def test_path_escape_and_preserved_assets_fail_without_writes(self):
        self.build()
        before = self.snapshot(True)
        self.put('Support/preserved/private.png', b'private')
        self.put('outside.png', b'outside')
        for url in ['../../../outside.png', '%2e%2e/%2e%2e/%2e%2e/outside.png', '/outside.png', 'C:/secret.png', '..%5c..%5cSupport/preserved/private.png', '../../Support/preserved/private.png', '../../outside.png']:
            with self.subTest(url=url):
                self.put('Art-Department/Djm/README.md', '# Djm\n[Unsafe](' + url + ')')
                with self.assertRaises(ValueError):
                    self.build()
                self.assertEqual(before, self.snapshot(True))

    def test_legacy_routes_are_neutral_and_targets_checked(self):
        routes = {'redirects': {'library/read/characters/coffeeblender.html': 'Characters/CoffeeBlender/index.html'}, 'retired': ['library/read/characters/heartbreaker.html']}
        self.put('Support/catalog/routes.json', json.dumps(routes))
        self.build()
        self.assertIn('href="../../../Characters/CoffeeBlender/index.html"', self.page('library/read/characters/coffeeblender.html'))
        self.assertNotIn('<img', self.page('library/read/characters/coffeeblender.html'))
        self.assertIn('Page unavailable', self.page('library/read/characters/heartbreaker.html'))
        before = self.snapshot(True)
        for bad in [{'redirects': {'../outside.html': 'index.html'}}, {'redirects': {'index.html': 'Characters/index.html'}}, {'redirects': {'old.html': 'missing.html'}}]:
            self.put('Support/catalog/routes.json', json.dumps(bad))
            with self.assertRaises(ValueError):
                self.build()
            self.assertEqual(before, self.snapshot(True))

    def test_active_html_and_hidden_remote_media_are_rejected(self):
        self.build()
        before = self.snapshot(True)
        for text in ['<script>alert(1)</script>', '<iframe src="https://example.org"></iframe>', '<div style="background:url(https://example.org/x.png)">x</div>', '<img src="https://example.org/x.png">', '<a href="javascript:alert(1)">x</a>', '<img src="../../Characters/CoffeeBlender/references/anime.webp" onerror="alert(1)">']:
            self.put('Art-Department/Djm/README.md', text)
            with self.assertRaises(ValueError):
                self.build()
            self.assertEqual(before, self.snapshot(True))

    def test_failed_first_build_creates_no_output(self):
        self.put(self.profile, '# Unselected image\n![Other](references/other.png)')
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.build()
        self.assertFalse((self.root / 'Support/site').exists())
        self.assertEqual(before, self.snapshot())

    def test_symlinks_are_refused_without_following_them(self):
        target = self.root / 'private'
        target.mkdir()
        (target / 'keep.txt').write_text('keep', encoding='utf-8')
        link = self.root / 'Support/site'
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError as error:
            self.skipTest('Symlink capability unavailable: ' + str(error))
        self.addCleanup(lambda: link.unlink() if link.is_symlink() else None)
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual('keep', (target / 'keep.txt').read_text(encoding='utf-8'))
        link.unlink()
        asset = self.root / self.preview
        asset.unlink()
        asset.symlink_to(target / 'keep.txt')
        with self.assertRaises(ValueError):
            self.build()
        self.assertFalse(link.exists())

    def test_generated_collisions_fail_before_output_changes(self):
        self.build()
        before = self.snapshot(True)
        self.put('Characters/CoffeeBlender/index.md', '# Collides with README')
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual(before, self.snapshot(True))

    def test_directory_links_can_reach_root_front_door(self):
        self.put('Art-Department/Djm/README.md', '# Djm\n[Home](../../?from=art#top)')
        self.build()
        self.assertIn('href="../../index.html?from=art#top"', self.page('Art-Department/Djm/index.html'))

    @unittest.skipUnless(os.name == 'nt', 'Windows junction test')
    def test_windows_junction_output_and_source_are_rejected(self):
        target = self.root / 'private'
        target.mkdir()
        (target / 'keep.txt').write_text('keep', encoding='utf-8')
        for name in ['Support/site', 'Art-Department/linked']:
            link = self.root / name
            proc = subprocess.run(['cmd.exe', '/c', 'mklink', '/J', str(link), str(target)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            try:
                with self.assertRaises(ValueError):
                    self.build()
                self.assertEqual('keep', (target / 'keep.txt').read_text(encoding='utf-8'))
            finally:
                link.rmdir()

    def test_installed_cli_uses_support_build_parent_root(self):
        self.put('Support/build/build.py', (KIT / 'build.py').read_bytes())
        proc = subprocess.run([__import__('sys').executable, str(self.root / 'Support/build/build.py')], cwd=KIT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual({'pages': 7, 'assets': 1, 'legacy_routes': 0}, json.loads(proc.stdout))
        self.assertTrue((self.root / 'Support/site/index.html').is_file())
        self.assertFalse((self.root / 'index.html').exists())

    def test_manual_image_removal_survives_rebuild_with_stale_allowlist(self):
        self.build()
        self.put(self.profile, '# CoffeeBlender\n\nManually removed artwork.\n')
        before = self.snapshot()
        self.build()
        self.build()
        self.assertEqual(before, self.snapshot())
        self.assertNotIn('<img', self.page('Characters/CoffeeBlender/index.html'))
        self.assertNotIn(self.preview, self.snapshot(True))
        self.assertIn('Manually removed artwork.', self.page('Characters/CoffeeBlender/index.html'))


if __name__ == '__main__':
    unittest.main()
