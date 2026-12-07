# Build the NRCU website

The website reads Markdown and `library/characters.json`. It never edits them.
No Git checkout, image decoder, external service, or runtime network dependency is
needed: a downloaded repository ZIP works too.

From the repository root:

```sh
python -m pip install -r library/requirements.txt
python -m unittest discover -s library -p "test_*.py" -v
python library/build.py
python -m http.server 8767 --bind 127.0.0.1
```

Open `http://127.0.0.1:8767/`. The home page has two destinations: Characters
and Art Department. The character index is searchable text, without thumbnails.

## Sources and editing

- Each `characters/*.md` profile contains its selected designs and profile prose.
  Readers render that content once; the builder adds no second gallery.
- `characters/art/*.md` and `characters/sheets/*.md` are compatibility link pages.
  Keep those Markdown stubs so their old HTML reader routes remain available.
- `artists/README.md` is the Art Department; `artists/<slug>.md` introduces
  each artist. Existing HTML exhibitions, including `artists/djm/index.html`,
  remain unchanged.
- The builder renders every checked-out `.md` file under `characters`, `scenes`,
  `music-videos`, `squad`, and `artists`, plus root `README.md`, `CREDITS.md`,
  `ARCHIVE-GUIDE.md`, and `CONTENT-NOTICE.md` when present.
- `path/name.md` becomes `library/read/path/name.html`. Relative Markdown links
  follow that mapping; directory links with a README open its reader. Images and
  existing HTML exhibitions remain at their original paths. Queries and fragments
  survive rewriting. Images are lazy-loaded and displayed without cropping.

## Manifest interface

`library/characters.json` is an object with a `characters` list. Each active entry
requires `id`, `name`, `profile` (repository-relative Markdown path), and
`selected_references` (a list of objects with repository-relative `preview`,
`label`, and optional `original`). `aliases` is an optional list of search names.
CoffeeBlender and Gille use separate entries and separate profiles.

Every local image embedded in an active profile must belong to that entry's
`selected_references` previews or originals. An unexpected image makes the build
fail before any generated file is changed. Correct the source or selection through
review; the builder never repairs, promotes, or restores artwork automatically.

`publication_hold: true` excludes an entry from the index and inventory. Its
checked-out profile, art, and sheet reader routes display only a neutral unavailable
message, even if stale held content remains in a source. The builder does not remove
original source files or images: those require a separate publication audit.

The top-level `retired_pages` list gives legacy Markdown sources whose generated readers must also show only the neutral unavailable message. Original historical sources remain preserved.

Historical `sheets`, `primary_reference`, `additional_references`, `browse_preview`,
and `reader` fields do not drive output. The canonical reader comes from `profile`.
A browsing preview is not a canonical selection and is never displayed in the index.

## Generated files

The builder owns only these output locations:

- `index.html`
- `library/index.html`
- `library/art-inventory.json`
- `library/read/**/*.html`

Orphaned HTML readers in `library/read` are removed after successful generation so
old galleries cannot linger. Do not put handwritten HTML in that generated folder.
All source Markdown, the manifest, image bytes, and artist exhibitions are untouched.

The inventory is keyed by character ID. Each entry retains `name`, `members`
(a one-element ID list), `reader`, and `art` for consumers. `art` contains only unique
local image paths actually embedded in the canonical profile, in source order;
unused selections and obsolete sheet fields cannot add art.

Tests create tiny isolated fixtures beside the repository, never invoke the builder
in the working checkout, and never decode images. They cover source preservation,
deterministic rebuilds, obsolete-sheet injection, separate identities, no-image
profiles, held pages, old routes, source-link rebasing, and the two front doors.
A final publication audit should separately verify all local links against the
checked-out repository files. Building does not publish, upload, commit, or push.
