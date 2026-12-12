"""Makes the favicons and the social share image (og.png) from the logo.

Run:  python3 tools/make_icons.py
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "assets", "img")
INK = (10, 12, 18)
BLUE = (42, 77, 208)
CYAN = (98, 211, 238)
# The M, traced from the logo (same shapes as the SVG in build.py), in a 482 x 389 box.
SHAPES = [
    (BLUE, [(0, 84), (152, 236), (321, 67), (321, 161), (155, 327), (62, 234), (62, 389), (0, 389)]),
    (BLUE, [(259, 255), (321, 193), (321, 389), (259, 389)]),
    (CYAN, [(321, 67), (388, 0), (482, 0), (321, 161)]),
]

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
       '<rect width="512" height="512" rx="112" fill="#0a0c12"/>'
       '<g transform="translate(63 100) scale(.8)">'
       '<path fill="#2a4dd0" d="M0 84 152 236 321 67V161L155 327 62 234V389H0Z"/>'
       '<path fill="#2a4dd0" d="M259 255 321 193V389H259Z"/>'
       '<path fill="#62d3ee" d="M321 67 388 0H482L321 161Z"/></g></svg>\n')


def icon(size, rounded):
    big = size * 8
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if rounded:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * 112 / 512), fill=INK)
    else:
        d.rectangle([0, 0, big, big], fill=INK)
    scale = big / 512 * 0.8
    ox, oy = big / 512 * 63, big / 512 * 100
    for color, pts in SHAPES:
        d.polygon([(ox + x * scale, oy + y * scale) for x, y in pts], fill=color)
    return im.resize((size, size), Image.LANCZOS)


def main():
    open(os.path.join(IMG, "favicon.svg"), "w").write(SVG)
    icon(32, True).save(os.path.join(IMG, "favicon-32.png"))
    icon(180, False).convert("RGB").save(os.path.join(IMG, "apple-touch-icon.png"))
    # Social share image: the logo artwork, scaled to 1200 wide and cropped to 1200 x 630.
    logo = Image.open(os.path.join(ROOT, "brand", "mad-demand-logo.png")).convert("RGB")
    h = round(logo.height * 1200 / logo.width)
    logo = logo.resize((1200, h), Image.LANCZOS)
    top = (h - 630) // 2
    logo.crop((0, top, 1200, top + 630)).save(os.path.join(IMG, "og.png"), optimize=True)
    print("Made favicon.svg, favicon-32.png, apple-touch-icon.png and og.png")


if __name__ == "__main__":
    main()
