"""Text-only front doors and inventory extracted from canonical profiles.

Historical sheet/primary/thumbnail fields deliberately cannot add artwork.
"""
import html
from html.parser import HTMLParser
import json
import posixpath
from urllib.parse import unquote, urlsplit


class Images(HTMLParser):
    def __init__(self, rendered, source):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.paths = []
        self.feed(rendered)

    def handle_starttag(self, tag, attrs):
        if tag != 'img':
            return
        url = dict(attrs).get('src', '')
        parsed = urlsplit(url)
        if parsed.path and not parsed.scheme and not parsed.netloc:
            path = posixpath.normpath(posixpath.join(posixpath.dirname(self.source), unquote(parsed.path)))
            if path not in self.paths:
                self.paths.append(path)


def build(manifest, rendered, document, relative, reader):
    inventory = {}
    rows = []
    for c in sorted(manifest['characters'], key=lambda c: (c['name'].casefold(), c['id'])):
        if c.get('publication_hold'):
            continue
        source = c['profile']
        images = Images(rendered[source], source).paths
        selected = c['selected_references']
        allowed = {ref[key] for ref in selected for key in ('preview', 'original') if ref.get(key)}
        unselected = set(images) - allowed
        if unselected:
            raise ValueError(source + ': unselected local image(s): ' + ', '.join(sorted(unselected)))
        inventory[c['id']] = {'name': c['name'], 'members': [c['id']], 'reader': reader(source), 'art': images}
        search = html.escape(' '.join([c['name'], c['id']] + c.get('aliases', [])), quote=True)
        rows.append('<li data-search="' + search + '"><a href="' + html.escape(relative(reader(source), 'library/index.html')) + '">' + html.escape(c['name']) + '</a></li>')
    home = '<h1>NRCU</h1><div class="doors"><a class="button" href="library/index.html">Characters</a><a class="button" href="library/read/artists/README.html">Art Department</a></div><p><small><a href="library/read/CREDITS.html">Credits</a></small></p>'
    catalog = '<h1>Characters</h1><label for="search">Find a character by name or alias</label><input id="search" type="search" aria-controls="characters"><ul id="characters">' + ''.join(rows) + '</ul><p id="count" role="status"></p>'
    catalog += """<script>const input=document.getElementById('search');const rows=[...document.querySelectorAll('[data-search]')];input.addEventListener('input',()=>{const q=input.value.trim().toLocaleLowerCase();let n=0;for(const row of rows){row.hidden=!row.dataset.search.toLocaleLowerCase().includes(q);if(!row.hidden)n++;}document.getElementById('count').textContent=n+' characters';});</script>"""
    return {'index.html': document('NRCU', home, 'index.html'), 'library/index.html': document('Characters', catalog, 'library/index.html'), 'library/art-inventory.json': json.dumps(inventory, ensure_ascii=False, indent=2) + '\n'}
