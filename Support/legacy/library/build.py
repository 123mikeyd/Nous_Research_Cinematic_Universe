"""Render checked-out Markdown without editing any source or manifest."""
from pathlib import Path
import html
import json
import posixpath
import re
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit
import markdown

ROOT = Path(__file__).resolve().parents[1]


def reader(source):
    return 'library/read/' + source[:-3] + '.html'


def relative(target, output):
    return posixpath.relpath(target, posixpath.dirname(output) or '.')


def document(title, body, output):
    css = html.escape(relative('library/archive.css', output))
    nav = ''.join('<a href="' + relative(target, output) + '">' + name + '</a>' for name, target in [('Characters', 'library/index.html'), ('Art Department', reader('artists/README.md'))])
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + html.escape(title) + ' · NRCU</title><link rel="stylesheet" href="' + css + '">'
            '<style>.reader{max-width:900px;margin:auto;padding:32px 0}.reader img{max-width:100%;height:auto;max-height:none;object-fit:contain}.doors{display:flex;flex-wrap:wrap;gap:24px;margin:36px 0}li{margin:8px 0}</style></head>'
            '<body><a class="skip" href="#content">Skip to content</a><div class="shell"><header class="topbar"><a class="brand" href="' + relative('index.html', output) + '">NRCU</a><nav aria-label="Main">' + nav + '</nav></header><main class="reader" id="content">' + body + '</main></div></body></html>\n')


def rewrite_links(rendered, source, output, root):
    """Rebase local URLs, leaving external URLs and anchors unchanged."""
    def link(match):
        attr, url = match[1], html.unescape(match[3])
        parsed = urlsplit(url)
        if parsed.scheme or parsed.netloc or not parsed.path:
            return match[0]
        target = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(parsed.path)))
        if (root / target).is_dir() and (root / target / 'README.md').is_file():
            target = target.rstrip('/') + '/README.md'
        if target.lower().endswith('.md'):
            target = reader(target)
        path = quote(relative(target, output), safe='/@:+')
        return attr + '="' + html.escape(urlunsplit(('', '', path, parsed.query, parsed.fragment)), quote=True) + '"'
    rendered = re.sub(r"\b(href|src)\s*=\s*([\"'])(.*?)\2", link, rendered, flags=re.I)
    rendered = re.sub(r'<img\b(?![^>]*\bloading=)', '<img loading="lazy"', rendered, flags=re.I)
    return rendered


def build(root=ROOT):
    manifest = json.loads((root / 'library/characters.json').read_text(encoding='utf-8'))
    paths = sorted(p for folder in ('characters', 'scenes', 'music-videos', 'squad', 'artists') for p in (root / folder).rglob('*.md'))
    paths += [root / (name + '.md') for name in ('README', 'CREDITS', 'ARCHIVE-GUIDE', 'CONTENT-NOTICE') if (root / (name + '.md')).is_file()]
    held = set(manifest.get('retired_pages', []))
    for c in manifest['characters']:
        if c.get('publication_hold'):
            held.update((c['profile'], 'characters/art/' + c['id'] + '.md', 'characters/sheets/' + c['id'] + '.md'))
            if c.get('sheets_page'):
                held.add(c['sheets_page'])
    outputs = {}
    rendered_sources = {}
    for path in paths:
        source = path.relative_to(root).as_posix()
        text = path.read_text(encoding='utf-8')
        if source in held:
            text = '# Page unavailable\n\nThis page is currently unavailable.\n'
        rendered = markdown.markdown(text, extensions=['tables', 'fenced_code', 'toc'])
        rendered_sources[source] = rendered
        title = re.search(r'^# +(.+)', text, re.M)
        linked = rewrite_links(rendered, source, reader(source), root)
        outputs[reader(source)] = document(title[1] if title else path.stem, linked, reader(source))
    from art_gallery import build as build_catalog
    outputs.update(build_catalog(manifest, rendered_sources, document, relative, reader))
    for output, text in outputs.items():
        destination = root / output
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding='utf-8', newline='\n')
    # This directory contains generated readers only. Remove orphaned old galleries.
    for stale in (root / 'library/read').rglob('*.html'):
        if stale.relative_to(root).as_posix() not in outputs:
            stale.unlink()
    return {'readers': len(rendered_sources), 'characters': sum(not c.get('publication_hold', False) for c in manifest['characters'])}


if __name__ == '__main__':
    try:
        print(json.dumps(build()))
    except (ValueError, OSError, KeyError) as error:
        sys.exit('Build refused: ' + str(error))
