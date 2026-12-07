# Build the source library

Edit the Markdown and approved artwork in `Characters/` and `Art-Department/`. The repository's `README.md` is the front door, with a Characters section and an Art Department section. Each section has its own source `README.md`; the builder does not create a second catalogue or gallery.

From the repository root:

```sh
python -m pip install -r Support/build/requirements.txt
python -m unittest discover -s Support/build/tests -v
python Support/build/build.py
```

Python 3.12+ is supported; CI uses Python 3.14. The renderer is pinned to `Markdown==3.11.1`. Tests use standard-library `unittest` and isolated temporary source fixtures; image fixtures are never decoded.

## Source and output

The builder reads only these Markdown sources:

- `README.md`, `CREDITS.md`, `CONTENT-NOTICE.md`
- All `.md` files beneath `Characters/` and `Art-Department/`

It never overwrites sources. Generated output is exclusively `Support/site/`, not a root `index.html` or committed site. Ignore `Support/site/` and Python `__pycache__/` in version control.

Mappings:

| Source | Generated path within Support/site |
| --- | --- |
| `README.md` | `index.html` |
| `Characters/README.md` | `Characters/index.html` |
| `Characters/CoffeeBlender/README.md` | `Characters/CoffeeBlender/index.html` |
| `Art-Department/Djm/README.md` | `Art-Department/Djm/index.html` |
| `Characters/CoffeeBlender/notes.md` | `Characters/CoffeeBlender/notes.html` |

Every page uses restrained dark styling at `assets/site.css`, uncropped responsive images, and Home / Characters / Art Department navigation. There is no separate generated character catalogue.

Use source-relative Markdown links, including directory links. Spaces and literal `#` in URL filenames should be encoded as `%20` and `%23`; query strings and fragments are preserved. Local links must resolve to published Markdown or an image in one of the two active source trees. External HTTP(S) and mail links are retained. Root-absolute URLs, path escapes, preserved/legacy assets, symlinks/junctions, active HTML, alternate image sources and remote embedded images fail closed. Raster image extensions supported: PNG, JPEG, WebP, GIF, AVIF, BMP; raw SVG and arbitrary binary/HTML downloads are deliberately not copied.

Only referenced image bytes are copied, once at their canonical relative path. A linked full-size image is copied as well as an embedded preview. Unreferenced images, legacy sheet fields and preserved files cannot add output. No image transcoding or fixture decoding occurs.

## Selection catalogue

`Support/catalog/characters.json`:

```json
{
  "characters": [
    {
      "id": "coffeeblender",
      "name": "CoffeeBlender",
      "profile": "Characters/CoffeeBlender/README.md",
      "aliases": [],
      "selected_references": [
        {
          "preview": "Characters/CoffeeBlender/references/anime.webp",
          "label": "Selected design"
        }
      ]
    }
  ],
  "retired_pages": []
}
```

Catalogue paths are literal, canonical, root-relative POSIX file paths (not URL-encoded paths). For every active profile, embedded local image paths must be a subset of `selected_references[].preview`. Removing an image line from a character README is enough: a stale selection entry never restores it, and rebuilds stop copying an image once no active Markdown references it. Reviewed additions require a selection update; new unselected embeds refuse the build before any writes. Imageless profiles are allowed even with a stale nonempty allowlist. The parent migration audit, not the ongoing renderer, checks the exact retained set. Query/fragment variants refer to the same image. Historical fields such as `sheets`, `original`, `thumbnail`, `reader`, or `browse_preview` have no publishing effect. A full-size original is published only when explicitly linked by active Markdown.

`publication_hold: true` neutralizes the specified profile; for a directory `README.md`, it also neutralizes all Markdown under that character directory and prevents any of its assets from being copied. `retired_pages` identifies exact canonical Markdown paths to neutralize. Held/retired source prose and images are not rendered. Keep rejected or preserved material outside both active source trees: the builder intentionally renders all active Markdown, not an inferred approval list for arbitrary documents.

## Legacy page routes

`Support/catalog/routes.json`:

```json
{
  "redirects": {
    "library/read/characters/coffeeblender.html": "Characters/CoffeeBlender/index.html"
  },
  "retired": [
    "library/read/characters/heartbreaker.html"
  ]
}
```

Routes use literal root-relative `.html` paths. Redirect targets must be exact generated canonical page paths. A moved route is a neutral image-free page with a link to its new location, not an automatic redirect. A retired route says only that the page is unavailable. Colliding, escaping or missing-target routes refuse the build. These legacy paths exist only in the generated artifact; no legacy source directories are needed at main's root. Old asset URLs are not redirected or promised.

## Safety and rebuilds

All rendering, selection checks, route checks, asset reads and output collision checks finish before any output write or stale deletion. An invalid first build creates no output; an invalid later build leaves existing output untouched. Successful rebuilds remove stale files only inside `Support/site/` and produce byte-identical output for unchanged sources.

The builder creates `.nrcu-generated-site` inside its output. It refuses to replace a nonempty directory without the exact ownership marker, and rejects output/source links and junctions. Do not manually mark an unrelated directory as generated. The output location is fixed; there is deliberately no `--output` override. A disk or process failure during the final write stage is not transactional: rerun the build after resolving that failure.

## GitHub Pages

Install this kit's `pages.yml` as `.github/workflows/pages.yml`, and its renderer, requirements, tests and this document under `Support/build/`. The workflow installs requirements, tests fixtures, builds `Support/site`, uploads only that artifact and deploys it through the official Pages actions. It triggers on pushes to `main` and manual dispatch; deployment is restricted to `main`. Checkout credentials are not persisted. Deployment alone receives Pages write and OIDC permissions.

An administrator must select the GitHub Actions Pages build source. The workflow does not change unrelated repository settings or force Pages enablement. Official action release tags were resolved through GitHub's release and Git reference APIs and pinned to their commit SHAs; `action-pins.json` in the handoff kit records that lookup. No publication is performed by this kit itself.
