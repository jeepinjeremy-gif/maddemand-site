#!/usr/bin/env python3
"""Builds the Mad Demand website from src/ into docs/ (the folder GitHub Pages serves).

Run:  python3 build.py
Add a blog post: drop a Markdown file into src/blog/ (copy the top block of an existing post), then run the build.
Add a case study: copy a file in src/work/, change the top block and the story, then run the build.
"""
import datetime
import hashlib
import html
import math
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "docs")

SITE_URL = "https://maddemand.com"                      # the final address, used in search and social tags
BOOK = "https://calendly.com/jeremy-blackbearads/30min"  # every "Book a call" button goes here
CUSTOM_DOMAIN = os.environ.get("MD_DOMAIN", "maddemand.com")  # custom domain for GitHub Pages CNAME
META_PIXEL_ID = "1665770407578376"
BASE_PATH = os.environ.get("MD_BASE", "/")               # where the site lives; only the 404 page needs it
YEAR = datetime.date.today().year

LOGO = ('<svg viewBox="0 0 482 389" aria-hidden="true" focusable="false">'
        '<path fill="#2a4dd0" d="M0 84 152 236 321 67V161L155 327 62 234V389H0Z"/>'
        '<path fill="#2a4dd0" d="M259 255 321 193V389H259Z"/>'
        '<path fill="#62d3ee" d="M321 67 388 0H482L321 161Z"/></svg>')
ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')
MENU = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        'aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>')
ICONS = {
    "meta": '<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v2"/><path d="M16 3.1a4 4 0 0 1 0 7.8M22 21v-2a4 4 0 0 0-3-3.9"/>',
    "google": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    "page": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/>',
    "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 9h8M8 13h5"/>',
    "chart": '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-6"/>',
}


def icon(name):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">' + ICONS[name] + "</svg>")


NEW_TAB = '<span class="sr-only"> (opens in a new tab)</span>'


def book_button(label="Book a call", cls="btn"):
    return f'<a class="{cls}" href="{BOOK}" target="_blank" rel="noopener">{label}{NEW_TAB} {ARROW}</a>'


# ---------- reading source files ----------

def read_doc(path):
    raw = open(path, encoding="utf-8").read()
    meta, body = {}, raw
    if raw.startswith("---"):
        _, front, body = raw.split("---", 2)
        for line in front.strip().splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
    return meta, body.strip()


def inline_md(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return text


def markdown(md):
    """Small Markdown converter: paragraphs, ## and ### headings, lists, quotes."""
    out = []
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = [ln.rstrip() for ln in block.strip().splitlines()]
        first = lines[0]
        if first.startswith("### "):
            out.append(f"<h3>{inline_md(first[4:])}</h3>")
        elif first.startswith("## "):
            out.append(f"<h2>{inline_md(first[3:])}</h2>")
        elif all(re.match(r"^\s*[-*] ", ln) or ln.startswith("  ") for ln in lines):
            items = []
            for ln in lines:
                if re.match(r"^\s*[-*] ", ln):
                    items.append(re.sub(r"^\s*[-*] ", "", ln))
                else:
                    items[-1] += " " + ln.strip()
            out.append("<ul>" + "".join(f"<li>{inline_md(i)}</li>" for i in items) + "</ul>")
        elif all(re.match(r"^\s*\d+[.)] ", ln) or ln.startswith("  ") for ln in lines):
            items = []
            for ln in lines:
                if re.match(r"^\s*\d+[.)] ", ln):
                    items.append(re.sub(r"^\s*\d+[.)] ", "", ln))
                else:
                    items[-1] += " " + ln.strip()
            out.append("<ol>" + "".join(f"<li>{inline_md(i)}</li>" for i in items) + "</ol>")
        elif first.startswith(">"):
            quote = " ".join(ln.lstrip("> ").strip() for ln in lines)
            out.append(f"<blockquote><p>{inline_md(quote)}</p></blockquote>")
        else:
            out.append(f"<p>{inline_md(' '.join(ln.strip() for ln in lines))}</p>")
    return "\n".join(out)


def smart_quotes(markup):
    """Curly quotes and apostrophes in visible text only (never inside tags or scripts)."""
    parts = re.split(r"(<script.*?</script>|<style.*?</style>|<[^>]+>)", markup, flags=re.S)
    for i, part in enumerate(parts):
        if i % 2 == 1 or not part:
            continue
        part = re.sub(r"(\w)'(\w)", "\\1\u2019\\2", part)
        part = re.sub(r"(\w)'", "\\1\u2019", part)
        part = re.sub(r"'(\d\ds)", "\u2019\\1", part)
        part = re.sub(r"(^|[\s(\[])'", "\\1\u2018", part)
        part = re.sub(r"'", "\u2019", part)
        part = re.sub(r'(^|[\s(\[>])"', "\\1\u201c", part)
        part = part.replace('"', "\u201d")
        parts[i] = part
    return "".join(parts)


def read_minutes(text):
    words = len(re.sub(r"<[^>]+>", " ", text).split())
    return max(2, math.ceil(words / 230))


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%B ") + str(d.day) + d.strftime(", %Y")


# ---------- page shell ----------

def rel(depth):
    return "./" if depth == 0 else "../" * depth


CSS_VERSION = hashlib.md5(open(os.path.join(ROOT, "assets/css/site.css"), "rb").read()).hexdigest()[:8]
JS_VERSION = hashlib.md5(open(os.path.join(ROOT, "assets/js/site.js"), "rb").read()).hexdigest()[:8]


def head(title, desc, path, depth, og_type="website", extra=""):
    r = rel(depth)
    base = f'<base href="{BASE_PATH}">\n' if path == "/404.html" else ""
    if path == "/404.html":
        r = ""
    t, d = html.escape(title), html.escape(desc)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>(function(h){{h.classList.add("js");if(/[?&]motion=off/.test(location.search))h.classList.add("no-motion");setTimeout(function(){{if(!window.mdReady){{window.mdLate=true;h.classList.remove("js")}}}},4000)}})(document.documentElement)</script>
{base}<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{SITE_URL}{path}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Mad Demand">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{SITE_URL}{path}">
<meta property="og:image" content="{SITE_URL}/assets/img/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0a0c12">
<link rel="icon" href="{r}assets/img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{r}assets/img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{r}assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700&amp;family=Poppins:wght@500;600;700&amp;display=swap">
<link rel="stylesheet" href="{r}assets/css/site.css?v={CSS_VERSION}">
<!-- Meta Pixel Code -->
<script>
!function(f,b,e,v,n,t,s)
{{if(f.fbq)return;n=f.fbq=function(){{n.callMethod?
n.callMethod.apply(n,arguments):n.queue.push(arguments)}};
if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
n.queue=[];t=b.createElement(e);t.async=!0;
t.src=v;s=b.getElementsByTagName(e)[0];
s.parentNode.insertBefore(t,s)}}(window, document,'script',
'https://connect.facebook.net/en_US/fbevents.js');
fbq('init', '{META_PIXEL_ID}');
fbq('track', 'PageView');
</script>
<noscript><img height="1" width="1" style="display:none" alt="" src="https://www.facebook.com/tr?id={META_PIXEL_ID}&amp;ev=PageView&amp;noscript=1" /></noscript>
<!-- End Meta Pixel Code -->
{extra}</head>
<body>
"""


def header(depth, active, path=""):
    r = "" if path == "/404.html" else rel(depth)
    home = r or "./"
    links = []
    for key, label in (("work", "Work"), ("services", "Services"), ("about", "About"), ("blog", "Blog")):
        cur = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{r}{key}/"{cur}>{label}</a>')
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{home}" aria-label="Mad Demand home">{LOGO}<span>MAD DEMAND</span></a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu">{MENU}</button>
    <nav class="nav" id="site-nav" aria-label="Main">
      {"".join(links)}
      {book_button("Book a call", "btn btn-sm")}
    </nav>
  </div>
</header>
<main id="main">
"""


def footer(depth, path=""):
    r = "" if path == "/404.html" else rel(depth)
    home = r or "./"
    return f"""</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="foot-grid">
      <div class="foot-brand">
        <a class="brand" href="{home}" aria-label="Mad Demand home">{LOGO}<span>MAD DEMAND</span></a>
        <p>Paid media that drives demand.</p>
      </div>
      <div>
        <h2>Pages</h2>
        <ul><li><a href="{r}work/">Work</a></li><li><a href="{r}services/">Services</a></li><li><a href="{r}about/">About</a></li><li><a href="{r}blog/">Blog</a></li></ul>
      </div>
      <div>
        <h2>Talk to us</h2>
        <ul><li><a href="{BOOK}" target="_blank" rel="noopener">Book a call{NEW_TAB}</a></li><li><a href="{r}privacy/">Privacy</a></li></ul>
      </div>
    </div>
    <div class="foot-bottom"><span>&copy; {YEAR} Mad Demand LLC</span><a href="#top" onclick="window.scrollTo(0,0);return false;">Back to top</a></div>
  </div>
</footer>
<script src="{r}assets/js/site.js?v={JS_VERSION}" defer></script>
</body>
</html>
"""


def cta(heading="Book a call and we'll look at your ads together."):
    return f"""<section class="cta dark glow">
  <div class="wrap">
    <h2>{heading}</h2>
    {book_button()}
  </div>
</section>
"""


# ---------- shared blocks ----------

LOGOS = [("nunaturals", "NuNaturals", 600, 134), ("taosbakes", "Taos Bakes", 420, 169),
         ("ottos", "Otto's Naturals", 600, 510), ("healthgarden", "Health Garden", 154, 80),
         ("intermountain", "Intermountain Nutrition", 600, 132), ("ujido", "Ujido", 600, 518),
         ("allsprouts", "All Sprouts", 342, 203), ("spacemilk", "Spacemilk", 600, 99), ("jojos", "JOJO's", 448, 165)]

REVIEWS = [
    ("I've had some pretty bad experiences with ad agencies\u2026 tens of thousands of dollars essentially just flushed "
     "down the toilet. [\u2026] my website is hitting numbers it has never seen before this time of year.",
     "Tamara M.", "eCommerce founder"),
    ("Jeremy is absolutely amazing!! He gave us a 16X ROAS in just our first month and increased our top end by 30%! "
     "He is a must for the growth of your business! HIGHLY RECOMMEND!!", "Nathan M.", "Founder"),
    ("Jeremy is Detailed and Executes on every project given to him. He is getting 13.26x on every dollar spent for "
     "Cold Traffic!", "Kevin T.", "VP of Marketing"),
]

# Results that have no case study page of their own.
RESULTS_ONLY = [
    {"name": "Ingredient manufacturer", "kind": "B2B lead gen", "before": "256 leads", "after": "$100K",
     "what": "We brought in 256 leads in their first month on $5,000 in ad spend, and they closed $100K in business.",
     "tags": "Lead gen"},
    {"name": "Protein powder brand", "kind": "Ecommerce", "before": "$5K", "after": "$40K",
     "what": "The store was doing $5K to $10K a month when we started, and four months later it closed a month at over $40K.",
     "tags": "Meta ads, Landing pages, Messaging"},
    {"name": "Protein powder brand", "kind": "Ecommerce", "before": "$1K", "after": "$20K",
     "what": "Their monthly sales grew from $1K to $20K in the first month.",
     "tags": ""},
]


def logo_height(w, h, area=2600, max_w=120, max_h=44):
    """Shown height for a logo so wide and square logos cover about the same area."""
    ratio = w / h
    shown = min(max_h, (area / ratio) ** .5)
    if shown * ratio > max_w:
        shown = max_w / ratio
    return round(shown, 1)


def logos_block(r):
    items = "".join(f'<li style="--h:{logo_height(w, h)}px"><img src="{r}assets/img/logos/{f}.webp" '
                    f'alt="{html.escape(n)}" width="{w}" height="{h}" loading="lazy"></li>' for f, n, w, h in LOGOS)
    return f'<ul class="logos" role="list">{items}</ul>'


STAR = ('<svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path fill="currentColor" '
        'd="M10 1.5l2.6 5.5 6 .8-4.4 4.2 1.1 6-5.3-2.9-5.3 2.9 1.1-6L1.4 7.8l6-.8z"/></svg>')


def reviews_block():
    cards = []
    for quote, name, role in REVIEWS:
        cards.append(f'<figure class="review"><div class="stars" role="img" aria-label="5 out of 5 stars">{STAR * 5}</div>'
                     f'<blockquote><p>\u201c{html.escape(quote, quote=False)}\u201d</p></blockquote>'
                     f'<figcaption><strong>{name}</strong>{role}</figcaption></figure>')
    return f'<div class="reviews">{"".join(cards)}</div>'


# The funnel on the home page: where customers stop, what we do there and what we watch.
# Each step: band label, where they stop, what we do, what we watch, and a related post ("" for none).
# Sources: the old home steps, his playbook (what each number shows and how fast) and the lead gen post.
FUNNEL = {
    # (label, where they stop, why it happens, blog post). Sources for every line are in BUILD-NOTES.md.
    "store": ("Online store", "Sales", [
        ("The ad", "They see your ad and keep scrolling.", [
            "They can't tell what you're selling in one second.",
            "The ad doesn't name a problem they actually have.",
            "They've seen the same ad so many times that they tune it out.",
        ], "if-a-stranger-cant-get-your-ad-in-one-second-it-isnt-ready"),
        ("The page", "They click your ad and leave the page.", [
            "The page is slow to load on their phone.",
            "The top of the page doesn't match the ad they clicked.",
            "There's so much going on that they can't tell what to do next.",
        ], "make-the-path-from-your-ad-to-the-checkout-short-and-obvious"),
        ("The cart", "They add to cart and never start checkout.", [
            "Shipping isn't free on the thing they came to buy.",
            "The offer isn't good enough.",
            "The cart pushes more products at them before they've paid.",
        ], ""),
        ("The checkout", "They start checkout and don't finish.", [
            "The shipping cost shows up for the first time.",
            "They have to make an account before they can pay.",
            "The discount from the ad isn't applied, so they leave to find a code.",
        ], "make-the-path-from-your-ad-to-the-checkout-short-and-obvious"),
    ]),
    "leads": ("Lead gen", "Clients", [
        ("The ad", "They see your ad and keep scrolling.", [
            "They can't tell what you do in one second.",
            "The ad doesn't say who it's for, so they don't see themselves in it.",
            "It doesn't name the problem they're trying to fix.",
        ], "if-a-stranger-cant-get-your-ad-in-one-second-it-isnt-ready"),
        ("The booking", "They click your ad and never book a call.", [
            "The campaign is set to find people who fill out forms, not people who book.",
            "The ads are reaching the wrong people.",
            "Nobody follows up with new leads.",
        ], "set-your-lead-gen-campaigns-to-find-people-who-book-a-call"),
        ("The call", "They book a call but aren't a fit or don't show up.", [
            "Nothing sorts out the people who aren't a fit before they land on the calendar.",
            "What happens after they book doesn't get them to the call.",
        ], "set-your-lead-gen-campaigns-to-find-people-who-book-a-call"),
        ("The close", "They show up and don't become a client.", [
            "The offer isn't strong enough to say yes to.",
            "The sales call isn't closing them.",
        ], ""),
    ]),
}
FUNNEL_WIDTHS = (100, 84, 68, 52, 36)  # band widths in percent, top to bottom, then the result at the bottom


def funnel_block(r):
    modes = list(FUNNEL)
    seg = "".join(f'<button type="button" class="seg" data-mode="{m}" aria-pressed="{str(i == 0).lower()}">'
                  f'{FUNNEL[m][0]}</button>' for i, m in enumerate(modes))
    bands, panels = [], []
    for i in range(4):
        w, nxt = FUNNEL_WIDTHS[i], FUNNEL_WIDTHS[i + 1]
        inset = round((w - nxt) / 2 / w * 100, 2)
        names = "".join(f'<span class="m-{m}">{FUNNEL[m][2][i][0]}</span>' for m in modes)
        sel = "true" if i == 0 else "false"
        bands.append(f'<button type="button" class="fn-band" role="tab" id="fn-tab-{i + 1}" aria-selected="{sel}" '
                     f'aria-controls="fn-{modes[0]}-{i + 1}" tabindex="{0 if i == 0 else -1}" '
                     f'style="--w:{w}%;--inset:{inset}%;--i:{i}"><span class="fn-num">{i + 1}</span>'
                     f'<span class="fn-name">{names}</span></button>')
    for m in modes:
        panels.append(f'<div class="fn-set" data-mode="{m}"><p class="fn-set-title">{FUNNEL[m][0]}</p>')
        for i, (label, stop, why, post) in enumerate(FUNNEL[m][2]):
            more = (f'<a class="fn-more link-arrow" href="{r}blog/{post}/">Read more'
                    f'<span class="sr-only"> about {label.lower()} on our blog</span></a>') if post else ""
            active = " is-active" if (m == modes[0] and i == 0) else ""
            panels.append(f'<div class="fn-panel{active}" id="fn-{m}-{i + 1}" '
                          f'data-mode="{m}" data-step="{i + 1}">'
                          f'<div class="fn-step"><i>{i + 1}</i>{label}</div><h3>{stop}</h3>'
                          f'<p class="fn-why">Why it happens</p><ul class="fn-reasons" role="list">'
                          f'{"".join(f"<li>{w}</li>" for w in why)}</ul>{more}</div>')
        panels.append("</div>")
    outs = "".join(f'<span class="m-{m}">{FUNNEL[m][1]}</span>' for m in modes)
    return f"""<div class="funnel" data-mode="{modes[0]}">
      <div class="fn-switch" role="group" aria-label="Show the steps for">{seg}</div>
      <div class="fn-body">
        <div class="fn-shape">
          <div class="fn-bands" role="tablist" aria-label="Steps where customers get stuck" aria-orientation="vertical">{"".join(bands)}</div>
          <div class="fn-out" style="--w:{FUNNEL_WIDTHS[4]}%" aria-hidden="true">{outs}</div>
          <div class="fn-dots" aria-hidden="true"></div>
        </div>
        <div class="fn-panels">{"".join(panels)}</div>
      </div>
    </div>"""


def dot_grid(kind):
    """The crowd of dots in the Meta 2020 vs now cards. Each dot is a person; the build fixes which ones light up."""
    cols, rows, step = 14, 7, 20
    specific = [(1, 5), (2, 1), (3, 3), (5, 0), (5, 6), (6, 3), (8, 1), (8, 5), (10, 3), (11, 0), (12, 5), (13, 2)]
    general = [(0, 1), (0, 4), (1, 2), (2, 6), (3, 0), (3, 5), (4, 2), (4, 4), (5, 1), (6, 5), (6, 0), (7, 3),
               (7, 6), (8, 2), (9, 0), (9, 4), (9, 6), (10, 1), (10, 5), (11, 3), (11, 6), (12, 0), (12, 2), (13, 4),
               (13, 6), (2, 3), (4, 6), (7, 1), (1, 0), (12, 3)]
    parts = []
    if kind == "then":
        parts.append(f'<rect class="box" x="{step + 1}" y="{step + 1}" width="{5 * step - 2}" height="{4 * step - 2}" rx="8"/>')
    else:
        for n, (c, rw) in enumerate(specific):
            parts.append(f'<circle class="halo" cx="{c * step + 10}" cy="{rw * step + 10}" r="9" style="--d:{n * 70}ms"/>')
    for rw in range(rows):
        for c in range(cols):
            cls = ["p"]
            if kind == "then" and 1 <= c <= 5 and 1 <= rw <= 4:
                cls.append("in")
                d = ((c - 1) + (rw - 1) * 5) * 30
            elif kind == "now":
                d = 0
                if (c, rw) in specific:
                    cls.append("s")
                    d = specific.index((c, rw)) * 70
                if (c, rw) in general:
                    cls.append("g")
                    d = d or general.index((c, rw)) * 25
            else:
                d = 0
            style = f' style="--d:{d}ms"' if d else ""
            parts.append(f'<circle class="{" ".join(cls)}" cx="{c * step + 10}" cy="{rw * step + 10}" r="4.6"{style}/>')
    label = ("A crowd of people shown as dots, with a box drawn around one group." if kind == "then"
             else "A crowd of people shown as dots. The dots that light up are the people who see the ad.")
    return (f'<svg class="dots" viewBox="0 0 {cols * step} {rows * step}" role="img" aria-label="{label}">'
            + "".join(parts) + "</svg>")


def card_html(c, r):
    tags = "".join(f'<span class="tag">{t.strip()}</span>' for t in c["tags"].split(",") if t.strip())
    big = (f'{c["before"]} <span class="to"><span class="arrow" aria-hidden="true">\u2192</span>'
           f'<span class="sr-only">to</span> {c["after"]}</span>')
    if not c["before"]:
        big = c["after"]
    size = " long" if len(c["before"] + c["after"]) >= 13 else ""
    inner = (f'<div class="who"><strong>{c["name"]}</strong>{c["kind"]}</div>'
             f'<div class="big{size}">{big}</div><p class="what">{c["what"]}</p><div class="tags">{tags}</div>')
    if c.get("slug"):
        return f'<a class="case-card" href="{r}work/{c["slug"]}/">{inner}<span class="more">Read the case study</span></a>'
    return f'<div class="case-card">{inner}</div>'


# ---------- build ----------

def write(path, content):
    full = os.path.join(OUT, path.lstrip("/"))
    if full.endswith("/"):
        full += "index.html"
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(smart_quotes(content))
    return full


def fill(body, r, extra=None):
    tokens = {"{{ROOT}}": r, "{{BOOK}}": BOOK, "{{BOOK_BUTTON}}": book_button(), "{{ARROW}}": ARROW,
              "{{LOGOS}}": logos_block(r), "{{REVIEWS}}": reviews_block(), "{{CTA}}": cta(), "{{NEW_TAB}}": NEW_TAB,
              "{{FUNNEL}}": funnel_block(r), "{{DOTS:then}}": dot_grid("then"), "{{DOTS:now}}": dot_grid("now")}
    tokens.update(extra or {})
    for k, v in tokens.items():
        body = body.replace(k, v)
    body = re.sub(r"\{\{ICON:(\w+)\}\}", lambda m: icon(m.group(1)), body)
    body = re.sub(r"\{\{CTA:(.+?)\}\}", lambda m: cta(m.group(1)), body)
    left = re.findall(r"\{\{[^}]+\}\}", body)
    if left:
        raise SystemExit(f"Unfilled tokens: {left}")
    return body


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    urls = []

    # Case studies
    cases = []
    for fn in sorted(os.listdir(os.path.join(SRC, "work"))):
        if fn.endswith(".html"):
            meta, body = read_doc(os.path.join(SRC, "work", fn))
            meta["slug"] = fn[:-5]
            meta["body"] = body
            cases.append(meta)
    cases.sort(key=lambda c: int(c.get("order", 99)))

    def cards(items, r):
        return '<div class="cards">' + "".join(card_html(c, r) for c in items) + "</div>"

    for i, c in enumerate(cases):
        r = rel(2)
        nxt = cases[(i + 1) % len(cases)]
        nxt_label = f"{nxt['before']} to {nxt['after']}" if nxt['before'] else nxt.get('next_label', nxt['after'])
        nums = [n.split("|") for n in c["nums"].split(";;")]
        bignums = "".join(f'<div><strong>{v.strip()}</strong><span>{l.strip()}</span></div>' for v, l in nums)
        page = head(c["title"], c["description"], f"/work/{c['slug']}/", 2)
        page += header(2, "work")
        page += f"""<section class="page-head dark glow">
  <div class="wrap">
    <a class="back" href="{r}work/">&larr; All work</a>
    <h1>{c['headline']}</h1>
    <dl class="facts">
      <div><dt>Business</dt><dd>{c['name']}</dd></div>
      <div><dt>Channels</dt><dd>{c['channels']}</dd></div>
      <div><dt>Timeframe</dt><dd>{c['timeframe']}</dd></div>
    </dl>
    <div class="bignums" style="--n:{len(nums)}">{bignums}</div>
  </div>
</section>
<section class="section">
  <div class="wrap">
    <div class="prose">
{fill(c['body'], r)}
      <p class="fineprint">These are real results from a real ad account, and results vary.</p>
    </div>
    <div class="prose next-case">
      <p>Next case study: {nxt['name'].lower()}</p>
      <a class="link-arrow" href="{r}work/{nxt['slug']}/">{nxt_label}</a>
    </div>
  </div>
</section>
"""
        page += cta() + footer(2)
        write(f"/work/{c['slug']}/", page)
        urls.append(f"/work/{c['slug']}/")

    # Work index
    r = rel(1)
    page = head("Our work | Mad Demand", "Real ad accounts we've run for ecommerce and lead gen brands, with the numbers behind each result.", "/work/", 1)
    page += header(1, "work")
    page += f"""<section class="page-head dark glow">
  <div class="wrap">
    <h1>Here's what our ads have done.</h1>
    <div class="bar"></div>
  </div>
</section>
<section class="section soft">
  <div class="wrap">
    {cards(cases + RESULTS_ONLY, r)}
    <p class="fineprint">These are real results from real ad accounts, and results vary.</p>
  </div>
</section>
"""
    page += cta() + footer(1)
    write("/work/", page)
    urls.append("/work/")

    # Blog posts
    posts = []
    for fn in sorted(os.listdir(os.path.join(SRC, "blog"))):
        if fn.endswith(".md"):
            meta, body = read_doc(os.path.join(SRC, "blog", fn))
            meta["slug"] = fn[:-3]
            meta["html"] = markdown(body)
            meta["minutes"] = read_minutes(meta["html"])
            posts.append(meta)
    posts.sort(key=lambda p: (p.get("date", ""), p.get("order", "99")), reverse=False)
    posts.sort(key=lambda p: p.get("date", ""), reverse=True)

    def post_cards(items, r):
        out = []
        for p in items:
            out.append(f'<a class="post-card" href="{r}blog/{p["slug"]}/"><span class="cat">{p.get("category", "")}</span>'
                       f'<h3>{html.escape(p["title"])}</h3><p>{html.escape(p["description"])}</p>'
                       f'<span class="meta">{p["minutes"]} min read</span></a>')
        return '<div class="posts">' + "".join(out) + "</div>"

    for p in posts:
        r = rel(2)
        others = [q for q in posts if q["slug"] != p["slug"]][:2]
        page = head(f"{p['title']} | Mad Demand", p["description"], f"/blog/{p['slug']}/", 2, og_type="article")
        page += header(2, "blog")
        page += f"""<section class="page-head dark glow">
  <div class="wrap">
    <a class="back" href="{r}blog/">&larr; All posts</a>
    <h1>{html.escape(p['title'])}</h1>
    <div class="byline"><img src="{r}assets/img/jeremy.webp" alt="" width="44" height="44"><div><strong>Jeremy Hammer</strong>{nice_date(p['date'])} &middot; {p['minutes']} min read</div></div>
  </div>
</section>
<section class="section">
  <div class="wrap">
    <article class="prose">
{p['html']}
    </article>
    <div class="author-box"><img src="{r}assets/img/jeremy.webp" alt="" width="72" height="72"><p>I'm <strong>Jeremy Hammer</strong>, and I run Mad Demand. I've run paid ads for nine years and managed over $14 million in ad spend for ecommerce and lead gen brands.</p></div>
  </div>
</section>
<section class="section soft">
  <div class="wrap">
    <div class="section-head"><h2>Here are two more posts you might like.</h2></div>
    {post_cards(others, r)}
  </div>
</section>
"""
        page += cta() + footer(2)
        write(f"/blog/{p['slug']}/", page)
        urls.append(f"/blog/{p['slug']}/")

    # Blog index
    r = rel(1)
    page = head("Blog | Mad Demand", "What we've learned running Meta and Google ads for ecommerce and lead gen brands, written by Jeremy Hammer.", "/blog/", 1)
    page += header(1, "blog")
    page += f"""<section class="page-head dark glow">
  <div class="wrap">
    <h1>Here's what we've learned from running ad accounts.</h1>
    <div class="bar"></div>
  </div>
</section>
<section class="section soft">
  <div class="wrap">
    {post_cards(posts, r)}
  </div>
</section>
"""
    page += cta() + footer(1)
    write("/blog/", page)
    urls.append("/blog/")

    # Simple pages
    featured = [c for c in cases if c.get("featured") == "yes"]
    for fn, path, depth, active in (("home.html", "/", 0, ""), ("services.html", "/services/", 1, "services"),
                                    ("about.html", "/about/", 1, "about"), ("privacy.html", "/privacy/", 1, ""),
                                    ("404.html", "/404.html", 0, "")):
        meta, body = read_doc(os.path.join(SRC, "pages", fn))
        r = "" if path == "/404.html" else rel(depth)
        extra = {"{{CASES_FEATURED}}": cards(featured, r), "{{POSTS_LATEST}}": post_cards(posts[:2], r)}
        page = head(meta["title"], meta["description"], path, depth) + header(depth, active, path)
        page += fill(body, r, extra) + footer(depth, path)
        write(path, page)
        if path != "/404.html":
            urls.append(path)

    # Search engine files and GitHub Pages settings
    today = datetime.date.today().isoformat()
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += [f"<url><loc>{SITE_URL}{u}</loc><lastmod>{today}</lastmod></url>" for u in sorted(urls)]
    sitemap.append("</urlset>")
    open(os.path.join(OUT, "sitemap.xml"), "w").write("\n".join(sitemap) + "\n")
    open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    if CUSTOM_DOMAIN:
        open(os.path.join(OUT, "CNAME"), "w").write(CUSTOM_DOMAIN + "\n")
    print(f"Built {len(urls)} pages, {len(cases)} case studies, {len(posts)} posts into docs/")


if __name__ == "__main__":
    main()
