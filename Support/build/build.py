"""Read-only source renderer; generated files live exclusively in Support/site."""
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import shutil
import re
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit

import markdown

ROOT = Path(__file__).resolve().parents[2]
CSS = '''body{margin:0;background:#16191d;color:#e7e8ea;font:18px/1.65 system-ui,sans-serif}main,header{max-width:960px;margin:auto;padding:24px}a{color:#9ccfff}nav{display:flex;flex-wrap:wrap;gap:24px}img{display:block;max-width:100%;height:auto;object-fit:contain}pre{overflow:auto}table{display:block;overflow:auto}h1,h2,h3{line-height:1.25}blockquote{border-left:3px solid #69717d;margin-left:0;padding-left:20px}:focus-visible{outline:3px solid #edbe73}.skip{position:absolute;left:-10000px}.skip:focus{left:24px;top:8px;background:#16191d;padding:8px}'''


SENTINEL = '.nrcu-generated-site'
SIGNATURE = b'NRCU generated site v1\n'
NEUTRAL = '<h1>Page unavailable</h1><p>This page is currently unavailable.</p>'
IMAGE_TYPES = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.avif', '.bmp'}


def canonical(name):
    """Catalog/output paths are literal root-relative POSIX paths, not URLs."""
    if not isinstance(name, str) or not name or name.startswith('/') or '\\' in name or ':' in name or any(ord(c) < 32 for c in name):
        raise ValueError('Unsafe path')
    if any(p in ('', '.', '..') or p.endswith((' ', '.')) or re.match(r'(?i)^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)', p) for p in name.split('/')):
        raise ValueError('Noncanonical path')
    return name


def checked(root, name):
    p = root
    for part in canonical(name).split('/'):
        p = p / part
        if p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()):
            raise ValueError('Links and junctions are not allowed')
    if not p.resolve().is_relative_to(root):
        raise ValueError('Path escapes source root')
    return p


def local_target(url, source):
    decoded = unquote(urlsplit(url).path)
    if decoded.startswith('/') or '\\' in decoded or ':' in decoded or any(ord(c) < 32 for c in decoded):
        raise ValueError('Unsafe local URL')
    target = posixpath.normpath(posixpath.join(posixpath.dirname(source), decoded))
    return 'README.md' if target == '.' else canonical(target)


def output_guard(root):
    output = checked(root, 'Support/site')
    if output.exists():
        if not output.is_dir():
            raise ValueError('Output is not a directory')
        for p in output.rglob('*'):
            checked(root, p.relative_to(root).as_posix())
        if any(output.iterdir()):
            marker = output / SENTINEL
            if not marker.is_file() or marker.read_bytes() != SIGNATURE:
                raise ValueError('Refusing to replace an unowned output directory')
    return output


def reader(source):
    p = Path(source)
    return (p.parent / 'index.html' if p.name == 'README.md' else p.with_suffix('.html')).as_posix()


def relative(target, output):
    return quote(posixpath.relpath(target, posixpath.dirname(output) or '.'), safe='/')


def document(body, output):
    # Source breadcrumbs serve GitHub; the website already has this shared navigation.
    def omit_repeated_nav(match):
        plain = html.unescape(re.sub(r'<[^>]+>', '', match[0])).strip()
        labels = [part.strip() for part in plain.split('·')]
        return '' if len(labels) > 1 and all(label in {'Home', 'Characters', 'Art Department'} for label in labels) else match[0]
    body = re.sub(r'<p>.*?</p>', omit_repeated_nav, body, flags=re.S)
    heading = re.search(r'<h1[^>]*>(.*?)</h1>', body, flags=re.S)
    title = html.unescape(re.sub(r'<[^>]+>', '', heading[1])) if heading else 'NRCU'
    title = html.escape(title + (' · NRCU' if title != 'NRCU' else ''))
    nav = ''.join('<a href="' + relative(path, output) + '">' + label + '</a>' for label, path in [('Home', 'index.html'), ('Characters', 'Characters/index.html'), ('Art Department', 'Art-Department/index.html')])
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><link rel="stylesheet" href="' + relative('assets/site.css', output) + '"></head><body><a class="skip" href="#content">Skip to content</a><header><nav aria-label="Main">' + nav + '</nav></header><main id="content">' + body + '</main></body></html>\n').encode('utf-8')

class Images(HTMLParser):
    def __init__(self, body, source):
        super().__init__()
        self.source = source
        self.paths = set()
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'srcset' in attrs:
            raise ValueError('Alternate image sources are not allowed')
        if tag == 'img':
            parsed = urlsplit(attrs.get('src', ''))
            if parsed.scheme or parsed.netloc or not parsed.path:
                raise ValueError('Only local selected images are allowed')
            self.paths.add(local_target(attrs['src'], self.source))


class Render(HTMLParser):
    TAGS = set('h1 h2 h3 h4 h5 h6 p a img ul ol li strong em b i del s blockquote pre code hr br table thead tbody tfoot tr th td div span details summary dl dt dd sup sub small abbr'.split())
    ATTRS = set('id class title alt width height align colspan rowspan start open loading'.split())
    VOID = {'img', 'hr', 'br'}

    def __init__(self, text, source, pages, root, assets, blocked):
        super().__init__(convert_charrefs=False)
        self.source, self.pages, self.root, self.assets, self.blocked = source, pages, root, assets, blocked
        self.parts = []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag not in self.TAGS:
            raise ValueError('Unsupported active HTML element')
        result = []
        if len({k for k, _ in attrs}) != len(attrs):
            raise ValueError('Duplicate HTML attributes')
        for key, value in attrs:
            if key == 'style' and tag in ('td', 'th') and re.fullmatch(r'text-align: (left|right|center);?', value or ''):
                pass
            elif key not in self.ATTRS and not (key == 'href' and tag == 'a') and not (key == 'src' and tag == 'img'):
                raise ValueError('Unsupported HTML attribute')
            if key in ('src', 'href'):
                if not value:
                    raise ValueError('Empty URL')
                parsed = urlsplit(value)
                if parsed.scheme or parsed.netloc:
                    if tag == 'img' or parsed.scheme not in ('https', 'http', 'mailto') or (parsed.scheme in ('http', 'https') and not parsed.netloc):
                        raise ValueError('Unsafe or remote media URL')
                elif parsed.path:
                    target = local_target(value, self.source)
                    path = checked(self.root, target)
                    if path.is_dir():
                        target = canonical(target + '/README.md')
                    if target in self.pages:
                        dest = reader(target)
                    else:
                        if not target.startswith(('Characters/', 'Art-Department/')) or Path(target).suffix.lower() not in IMAGE_TYPES or self.blocked(target):
                            raise ValueError('Link is not a published page or active image: ' + target)
                        path = checked(self.root, target)
                        if not path.is_file():
                            raise ValueError('Referenced image does not exist: ' + target)
                        dest = target
                        if target not in self.assets:
                            self.assets[target] = path.read_bytes()
                    if tag == 'img' and target in self.pages:
                        raise ValueError('Image URL points to a document')
                    value = urlunsplit(('', '', relative(dest, reader(self.source)), parsed.query, parsed.fragment))
                elif tag == 'img':
                    raise ValueError('Image URL is empty')
            result.append(key + ('' if value is None else '="' + html.escape(value, quote=True) + '"'))
        self.parts.append('<' + tag + (' ' if result else '') + ' '.join(result) + '>')

    def handle_endtag(self, tag):
        if tag not in self.TAGS:
            raise ValueError('Unsupported HTML closing element')
        if tag not in self.VOID:
            self.parts.append('</' + tag + '>')

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        self.parts.append('&#' + name + ';')


def build(root=ROOT):
    root = Path(root).resolve()
    output = output_guard(root)
    sources = [checked(root, name) for name in ('README.md', 'CREDITS.md', 'CONTENT-NOTICE.md') if (root / name).is_file()]
    for folder in ('Characters', 'Art-Department'):
        for p in checked(root, folder).rglob('*'):
            checked(root, p.relative_to(root).as_posix())
            if p.is_file() and p.suffix == '.md':
                sources.append(p)
    manifest = json.loads(checked(root, 'Support/catalog/characters.json').read_text(encoding='utf-8'))
    held = {canonical(p) for p in manifest.get('retired_pages', [])}
    held_dirs = []
    for entry in manifest['characters']:
        canonical(entry['profile'])
        if entry.get('publication_hold'):
            held.add(entry['profile'])
            if Path(entry['profile']).name == 'README.md':
                held_dirs.append(posixpath.dirname(entry['profile']) + '/')
    def blocked(path):
        return path in held or any(path.startswith(d) for d in held_dirs)
    pages = {}
    for p in sorted(sources):
        source = p.relative_to(root).as_posix()
        pages[source] = NEUTRAL if blocked(source) else markdown.markdown(p.read_text(encoding='utf-8'), extensions=['tables', 'fenced_code', 'toc'])
    for entry in manifest['characters']:
        if entry.get('publication_hold'):
            continue
        source = entry['profile']
        if source not in pages or blocked(source):
            raise ValueError('Active profile is unavailable')
        expected = {canonical(r['preview']) for r in entry['selected_references']}
        if not Images(pages[source], source).paths <= expected:
            raise ValueError('Profile contains unselected embedded images: ' + source)
    assets, files = {}, {}
    def add(name, data):
        canonical(name)
        if name.casefold() in {p.casefold() for p in files}:
            raise ValueError('Generated path collision: ' + name)
        files[name] = data
    for source, body in pages.items():
        rendered = Render(body, source, pages, root, assets, blocked)
        add(reader(source), document(''.join(rendered.parts), reader(source)))
    routes = json.loads(checked(root, 'Support/catalog/routes.json').read_text(encoding='utf-8'))
    canonical_pages = set(files)
    for old, target in routes.get('redirects', {}).items():
        canonical(old)
        canonical(target)
        if not old.endswith('.html') or target not in canonical_pages:
            raise ValueError('Legacy route requires a canonical HTML target')
        body = '<h1>Page moved</h1><p><a href="' + relative(target, old) + '">Continue to the current page</a>.</p>'
        add(old, document(body, old))
    for old in routes.get('retired', []):
        if not canonical(old).endswith('.html'):
            raise ValueError('Retired route must be HTML')
        add(old, document(NEUTRAL, old))
    for name, data in assets.items():
        add(name, data)
    add('assets/site.css', CSS.encode('utf-8'))
    add(SENTINEL, SIGNATURE)
    # Preflight every destination before creating or deleting anything.
    names = {n.casefold() for n in files}
    for name in files:
        if any(p.as_posix().casefold() in names for p in Path(name).parents if p.as_posix() != '.'):
            raise ValueError('File/directory output collision')
    output_guard(root)
    if output.exists():
        # Keep the directory itself: a Windows preview server may use it as its cwd.
        for child in output.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    for name, data in sorted(files.items()):
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    return {'pages': len(pages), 'assets': len(assets), 'legacy_routes': len(routes.get('redirects', {})) + len(routes.get('retired', []))}


if __name__ == '__main__':
    try:
        print(json.dumps(build()))
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit('Build refused: ' + str(error))
