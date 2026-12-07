"""Catalog is text-first and uses only canonical profile images."""
import json
from test_archive import SiteFixture

class CatalogTest(SiteFixture):
    def test_two_doors_and_separate_character_catalog(self):
        self.entries[0]['sheets'] = [{'preview': 'images/rejected.png', 'approval_status': 'approved-supplementary'}]
        self.entries[0]['primary_reference'] = 'images/rejected.png'
        self.entries[0]['browse_preview'] = 'images/rejected.png'
        self.save_manifest()
        self.build()
        self.assertTrue((self.root / 'index.html').is_file(), 'Home must be generated')
        home = self.text('index.html')
        self.assertIn('class="doors"', home)
        self.assertIn('library/index.html', home)
        self.assertIn('library/read/artists/README.html', home)
        self.assertNotIn('<img', home)
        catalog = self.text('library/index.html')
        self.assertIn('read/characters/coffeeblender.html', catalog)
        self.assertIn('read/characters/gille.html', catalog)
        self.assertIn('read/artists/README.html', catalog)
        self.assertNotIn('<img', catalog)
        inventory = json.loads(self.text('library/art-inventory.json'))
        self.assertEqual(set(inventory), {'coffeeblender', 'gille'})
        for slug in inventory:
            self.assertEqual(inventory[slug]['members'], [slug])
            self.assertEqual(inventory[slug]['art'], ['images/' + slug + '.png'])
        self.assertNotIn('rejected.png', self.text('library/art-inventory.json'))

    def test_character_with_no_selected_art_is_still_readable(self):
        self.entries[1]['selected_references'] = []
        self.put('characters/gille.md', '# Gille\n\nUnique Gille profile.\n')
        self.save_manifest()
        self.build()
        self.assertEqual(json.loads(self.text('library/art-inventory.json'))['gille']['art'], [])
        self.assertIn('Unique Gille profile.', self.text('library/read/characters/gille.html'))
