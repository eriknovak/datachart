---
status: accepted
---

# The built docs site is shrunk after each build; the notebooks stay

GitHub Pages allows 1 GB per site. In December 2026 the published docs were
1,085 MB, with about 125 MB more due for each release. Two things filled most
of a version: charts embedded in the pages as base64 PNG text, and the same
large inline styles repeated inside every notebook page. Both come from how
notebooks are rendered to HTML, not from the notebooks themselves, so we fix
the built site and leave its sources alone. A version drops from about 125 MB
to 58 MB.

## Commitments

- **A post-build hook rewrites the built HTML.** `docs/hooks/site_size.py`
  moves each embedded PNG into a WebP file and each inline style of
  5,000 characters or more into a CSS file. `mike` builds through MkDocs, so
  local builds and deploys share this one path.
- **Images stay lossless.** Every WebP file decodes to the pixels of its PNG,
  colours under full transparency included. On these charts lossy WebP at
  quality 90 is no smaller: 18.9 MB against 17.8 MB for one version.
- **Extracted files stay inside their version's folder**, named by their
  content. One used on several pages is stored once, and deleting a version
  is still deleting one folder.
- **The deploy measures the whole site before its single push.** Above 900 MB
  it fails and names the size of each version. `latest` counts as a full
  copy: the branch stores it as a symlink, but GitHub follows symlinks when
  it packs the site.

## Considered options

- **Markdown pages with figures drawn at build time.** Rejected: a version
  would be at most 10 MB smaller than with the hook, for rewriting 44
  notebooks and replacing how they are run and tested. The versions already
  published would still need the hook.
- **Markdown pages with committed figures.** Rejected for the same reason,
  and because the figures go stale. Notebooks redraw them on every build, so
  the site always shows the current library.
- **A reduced-colour PNG.** Rejected: smaller still, at 10.8 MB for one
  version, but it changes pixels on a site whose subject is how charts look.
- **Files shared across versions.** Rejected: about half of all images repeat
  between versions, but sharing them ties the versions together, and removing
  one would need a search for what the others still use.
- **Deleting old versions.** Not needed yet. The cap leaves room for about six
  more releases, and a retention rule can be decided when it is reached.
