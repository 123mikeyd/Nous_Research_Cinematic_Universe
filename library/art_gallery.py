"""One catalog, two simple front doors. Called by build.py after source readers."""
import html
import json
import posixpath
import re
from urllib.parse import unquote, urlsplit
import markdown


def build(root, manifest, cast, document, relative):
    esc = html.escape
    def write(path, text):
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding='utf-8')
    def shell(title, content, output):
        return document(title, '<div class="gallery-shell"><header><a href="'+relative('index.html', output)+'">NRCU / Characters</a></header><main id="content">'+content+'</main></div>', output).replace('</head>', '<link rel="stylesheet" href="'+relative('library/gallery.css', output)+'"></head>')
    inventory = {}
    cards = []
    readme = '# NRCU — Characters\n\nChoose a name for all its art and sheets.\n\n[Search the gallery](https://123mikeyd.github.io/Nous_Research_Cinematic_Universe/)\n\n'
    for c in cast:
        members = [e for e in manifest['characters'] if e['profile'] == c['profile'] and not e.get('publication_hold')]
        art = {}
        blocked = {s['preview'] for e in members for s in e.get('sheets', []) if e.get('alternate_art_approval') == 'individual-Mike-review-required' and s.get('approval_status') != 'approved-supplementary'}
        def add(path, label='Artwork'):
            if path and path not in blocked and urlsplit(path).scheme == '' and path.lower().endswith(('.png','.jpg','.jpeg','.webp','.gif')):
                art.setdefault(path, label)
        for e in members:
            add(e.get('primary_reference'), e.get('primary_reference_label', 'Primary reference'))
            for path in e.get('additional_references', []): add(path)
            for s in e.get('sheets', []):
                label = s.get('label', s.get('style', 'Sheet')).replace('-', ' ')
                if e.get('alternate_art_label'): label = e['alternate_art_label']+' — '+label
                add(s['preview'], label)
        # Include explicitly linked local art from profiles and their sheet pages.
        # Do not follow other character profiles and accidentally attribute their art.
        sources = list(dict.fromkeys([e['profile'] for e in members]+[e['sheets_page'] for e in members if e.get('sheets_page')]))
        for source in sources:
            if not (root/source).exists(): continue
            rendered = markdown.markdown((root/source).read_text(encoding='utf-8'))
            for url in re.findall(r'(?:src|href)="([^"]+)"', rendered):
                parsed = urlsplit(html.unescape(url))
                if not parsed.scheme and not parsed.netloc:
                    add(posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(parsed.path))))
        inventory[c['id']] = {'name':c['name'], 'members':[e['id'] for e in members], 'reader':c['reader'], 'art':list(art)}
        output = c['reader']
        figures = []
        mdpath = 'characters/art/'+c['id']+'.md'
        md = '# '+c['name']+'\n\n[← All characters](../../README.md)\n\n'
        for image, label in art.items():
            url = esc(relative(image, output))
            figures.append('<figure><a href="'+url+'" aria-label="Enlarge '+esc(label)+'"><img loading="lazy" src="'+url+'" alt="'+esc(c['name']+' — '+label)+'"></a><figcaption>'+esc(label)+' <a href="'+url+'" download>Download</a></figcaption></figure>')
            md += '[!['+c['name']+' — '+label+']('+relative(image, mdpath)+')]('+relative(image, mdpath)+')\n\n'
        if c.get('primary_reference_full_width') and figures:
            figures[0] = figures[0].replace('<figure>', '<figure style="grid-column:1/-1">', 1).replace('loading="lazy"', 'style="height:auto;max-height:none" loading="eager"', 1)
        md += '<details>\n<summary>Profile & credits</summary>\n\n[Original profile]('+relative(c['profile'],mdpath)+')\n\n</details>\n'
        write(mdpath, md)
        original = (root/output).read_text(encoding='utf-8')
        detail = re.search(r'<main[^>]*>(.*?)</main>', original, re.S)[1]
        content = '<h1>'+esc(c['name'])+'</h1><p class="quiet">'+str(len(art))+' images · Select art to enlarge</p><section class="art-grid">'+''.join(figures)+'</section>'
        if not art: content += '<p>No artwork in the archive yet.</p>'
        content += '<details class="profile-details"><summary>Profile & credits</summary>'+detail+'</details>'
        write(output, shell(c['name'], content, output))
        preview = c.get('browse_preview')
        picture = '<img loading="lazy" src="{prefix}'+esc(preview)+'" alt="">' if preview else '<span class="no-art">No art yet</span>'
        search = esc(' '.join([c['name'], c['id']]+c.get('aliases', [])))
        cards.append('<article class="character" data-search="'+search+'"><a href="{prefix}'+esc(output)+'">'+picture+'<h2>'+esc(c['name'])+'</h2></a></article>')
        readme += '- ['+c['name']+']('+mdpath+')\n'
    readme += '\n<details>\n<summary>More from the archive</summary>\n\n[Credits](CREDITS.md) · [Stories, videos & archive guide](ARCHIVE-GUIDE.md) · [Djm’s art](artists/djm/index.html) · [Content notice](CONTENT-NOTICE.md)\n\n</details>\n'
    write('README.md', readme)
    script = '''<script>const input=document.querySelector('#search'), cards=[...document.querySelectorAll('.character')];function filter(){const q=input.value.toLocaleLowerCase().trim();let n=0;for(const card of cards){card.hidden=!card.dataset.search.toLocaleLowerCase().includes(q);if(!card.hidden)n++;}document.querySelector('#count').textContent=n+' characters';document.querySelector('#empty').hidden=n!==0;}input.addEventListener('input',filter);document.querySelector('#reset').addEventListener('click',()=>{input.value='';filter();input.focus();});</script>'''
    for output, prefix in [('index.html',''),('library/index.html','../')]:
        content = '<h1>Characters</h1><div class="gallery-search"><label for="search">Find a character</label><input id="search" type="search" placeholder="Name or alias" autocomplete="off"><button id="reset">Clear</button></div><p id="count" class="quiet" role="status">'+str(len(cast))+' characters</p><section class="character-grid">'+''.join(cards).replace('{prefix}',prefix)+'</section><p id="empty" hidden>No characters found.</p><details><summary>More from the archive</summary><p>Collaborative character bible · <a href="'+relative('library/read/CREDITS.html',output)+'">Credits</a> · <a href="'+relative('library/read/ARCHIVE-GUIDE.html',output)+'">Stories & archive</a> · <a href="'+relative('artists/djm/index.html',output)+'">Djm’s art</a></p></details>'+script
        write(output, shell('Characters', content, output))
    write('library/art-inventory.json', json.dumps(inventory, indent=2)+'\n')
