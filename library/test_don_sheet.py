"""Readable source links and retained original image links."""
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
from test_archive import SiteFixture

class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.urls = []
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        self.urls.extend(value for key, value in attrs if key in ('href', 'src'))

class ReaderLinksTest(SiteFixture):
    def test_links_work_from_nested_readers_and_preserve_fragments_queries(self):
        self.put('scenes/linked.md', "# Linked\n\n[Profile](../characters/gille.md?view=1#design)\n\n[Artists](../artists/)\n\n<img src='../images/gille.png' alt='Full design'>\n")
        self.build()
        page = self.text('library/read/scenes/linked.html')
        self.assertIn('../characters/gille.html?view=1#design', page)
        self.assertIn('../artists/README.html', page)
        self.assertIn('../../../images/gille.png', page)
        self.assertIn('loading="lazy"', page)
        for file in self.root.rglob('*.html'):
            for url in Links(file.read_text(encoding='utf-8')).urls:
                parsed = urlsplit(url)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                self.assertTrue((file.parent / unquote(parsed.path)).exists(), str(file) + ' -> ' + url)
        self.assertIn('../../../../artists/djm/index.html', self.text('library/read/artists/djm/README.html'))
        self.assertIn('../coffeeblender.html', self.text('library/read/characters/art/coffeeblender.html'))
