# Mad Demand website

The website for Mad Demand (maddemand.com). It's a plain static site: no framework, no database, nothing to keep updated.
GitHub Pages hosts it for free from the `docs/` folder.

## How it's put together

- `src/pages/` has the home, services, about, privacy and 404 pages.
- `src/work/` has one file per case study. The block at the top of each file sets the card, the headline and the big numbers.
- `src/blog/` has one Markdown file per blog post.
- `assets/` has the styles (`assets/css/site.css`) and the images.
- `build.py` turns all of that into the finished site in `docs/`.

## Making a change

1. Edit the file in `src/` (or add a new post in `src/blog/` by copying an existing one).
2. Run `python3 build.py` to rebuild `docs/`.
3. Run `python3 tools/check_site.py` to check for broken links, missing images and banned words. Names that must never
   appear on the site are listed in `tools/private-terms.txt`, which stays on this computer and is never uploaded.
4. Commit and push. GitHub Pages picks up the new `docs/` folder within a minute or two.

## Settings in build.py

- `BOOK` is the booking link every "Book a call" button opens.
- `MD_DOMAIN=maddemand.com` (set when building) writes the `CNAME` file GitHub Pages needs for the custom domain.
- `MD_BASE` is the folder the site lives in. Use `/maddemand-site/` while it's on the github.io address, and `/` once maddemand.com points at it.

## Tracking

There are no cookies, analytics or ad pixels on the site, so it needs no cookie banner. Any pixel added later has to wait
for the visitor's consent before it loads, and the privacy page has to be updated first.
