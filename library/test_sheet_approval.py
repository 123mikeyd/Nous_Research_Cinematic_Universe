"""Selection validation fails closed before writing generated output."""
from test_archive import SiteFixture

class SelectionTest(SiteFixture):
    def test_unselected_profile_image_refuses_build_without_writes(self):
        self.build()
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*.html')}
        self.put('characters/coffeeblender.md', '# CoffeeBlender\n\n![Rejected](../images/rejected.png)\n')
        sources = self.sources()
        result = self.build(success=False)
        self.assertIn('unselected', result.stderr.lower())
        self.assertEqual(sources, self.sources())
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*.html')})

    def test_hold_excludes_catalog_and_never_renders_held_art_or_prose(self):
        self.entries.append({'id': 'heartbreaker', 'name': 'Heartbreaker', 'profile': 'characters/heartbreaker.md', 'publication_hold': True})
        for source in ('characters/heartbreaker.md', 'characters/art/heartbreaker.md', 'characters/sheets/heartbreaker.md'):
            self.put(source, '# Heartbreaker\n\nOld private profile.\n\n![Held](../../images/held.png)\n')
        self.put('library/read/characters/removed.html', '<img src="removed.png">')
        self.save_manifest()
        self.build()
        self.assertNotIn('heartbreaker', self.text('library/art-inventory.json'))
        self.assertNotIn('Heartbreaker', self.text('library/index.html'))
        for folder in ('', 'art/', 'sheets/'):
            page = self.text('library/read/characters/' + folder + 'heartbreaker.html')
            self.assertIn('unavailable', page)
            self.assertNotIn('Old private profile', page)
            self.assertNotIn('held.png', page)
        self.assertFalse((self.root / 'library/read/characters/removed.html').exists())
