#!/usr/bin/env python3
"""
AfterCare card generator.

One HTML file = one A4 sheet (front page + back page), 8 cards of 91 x 60 mm
with 3 mm bleed and square corners. Each card tears into two halves, and both
halves carry the same token.
Raw tokens are written only onto the cards, as a QR code and as a backup code
to type, never into a manifest or the terminal. Delete the HTML files after printing.

SETUP:  pip3 install qrcode
USAGE:  python3 generate_cards.py --count 20 --domain after-care.eu
"""

import argparse
import base64
import hashlib
import os
import secrets
from html import escape

try:
    import qrcode
except ImportError:
    print("Run: pip3 install qrcode")
    raise SystemExit(1)


CARDS_PER_ROW = 2
ROWS_PER_SHEET = 4
CARDS_PER_SHEET = CARDS_PER_ROW * ROWS_PER_SHEET

# Millimetres. The sheet is centred on the page, so front and back line up
# when the paper is flipped on the long edge.
PAGE_W, PAGE_H = 210, 297
CARD_W, CARD_H = 91, 60
BLEED = 3
GAP = 2 * BLEED
LEFT = (PAGE_W - CARDS_PER_ROW * CARD_W - (CARDS_PER_ROW - 1) * GAP) / 2
TOP = (PAGE_H - ROWS_PER_SHEET * CARD_H - (ROWS_PER_SHEET - 1) * GAP) / 2

INK = "#17102b"
NIGHT = "#0a0a10"
LILAC = "#a78bfa"
VIOLET = "#4b32ab"
GREY = "#5d566f"

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def asset_uri(name, mime):
    with open(os.path.join(ASSETS, name), "rb") as handle:
        return f"data:{mime};base64," + base64.b64encode(handle.read()).decode("ascii")


def generate_token():
    # 16 random bytes, URL-safe, no padding. The app hashes those raw bytes.
    return secrets.token_urlsafe(16)


def token_to_url(token, domain):
    return f"https://{domain}/connect#et={token}"


# Capitals and digits without I, L, O and U, so nothing is mistaken for 1, 0 or V.
CODE_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
# Width of each character in Poppins Regular, in thousandths of the font size.
CODE_WIDTHS = dict(zip(CODE_ALPHABET, [
    628, 320, 575, 589, 629, 628, 635, 546, 631, 630, 674, 613, 772, 707, 513, 504,
    778, 692, 530, 599, 861, 703, 579, 788, 608, 587, 541, 676, 976, 621, 584, 541,
]))


def backup_code(token):
    """The token to type if the QR code is damaged: 7 groups of 4 characters.

    26 characters carry the 16 raw bytes, 5 bits each, with two zero bits at the
    end. The last 2 are a check for typos: the low 10 bits of the first two bytes
    of SHA-256 over the raw bytes.
    """
    raw = base64.urlsafe_b64decode(token + "==")
    check = int.from_bytes(hashlib.sha256(raw).digest()[:2], "big") & 0x3FF
    number = (int.from_bytes(raw, "big") << 2) << 10 | check
    code = "".join(CODE_ALPHABET[(number >> (5 * i)) & 31] for i in range(27, -1, -1))
    return [code[i:i + 4] for i in range(0, 28, 4)]


def qr_svg(url, x, y, size):
    """QR code as one vector path. The quiet zone is the white card around it."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        border=0,
    )
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    path = "".join(
        f"M{col} {row}h1v1h-1z"
        for row, line in enumerate(matrix)
        for col, dark in enumerate(line)
        if dark
    )
    return (
        f'<g transform="translate({x} {y}) scale({size / len(matrix):.5f})">'
        f'<path class="qr" d="{path}" fill="{INK}" shape-rendering="crispEdges"/></g>'
    )


def text(x, y, size, content, fill=INK, bold=False, end=False, lang="en"):
    weight = 600 if bold else 400
    anchor = ' text-anchor="end"' if end else ""
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" lang="{lang}"{anchor}>{escape(content)}</text>'
    )


TEAR_LINE = (
    '<line x1="455" y1="0" x2="455" y2="600" stroke="#8f8a9c" '
    'stroke-width="2" stroke-dasharray="6 5"/>'
)


# Card artwork uses 10 units per millimetre: 910 x 600, plus 30 of bleed.
def front_art():
    return "".join([
        f'<rect x="-30" y="-30" width="485" height="660" fill="{NIGHT}"/>',
        f'<rect x="455" y="-30" width="485" height="660" fill="{LILAC}"/>',
        '<use href="#logo-left"/><use href="#logo-right"/>',
        TEAR_LINE,
        # Both languages on each half: nobody knows who gets which one.
        text(42, 501, 36, "AfterCare", "#f4f4f6", bold=True),
        text(42, 531, 22, "Anonymous STI notification", "#f4f4f6", bold=True),
        text(42, 559, 22, "Anonyme STI-Benachrichtigung", "#f4f4f6", lang="de"),
        text(868, 501, 36, "AfterCare", bold=True, end=True),
        text(868, 531, 22, "Anonymous STI notification", bold=True, end=True),
        text(868, 559, 22, "Anonyme STI-Benachrichtigung", end=True, lang="de"),
    ])


def code_line(x, y, token):
    """The backup code from the left to the right margin of one half, with equal gaps."""
    width, min_gap = 368, 6
    groups = backup_code(token)
    # A code with many wide letters gets slightly smaller, so the groups stay apart.
    units = sum(CODE_WIDTHS[char] for group in groups for char in group) / 1000
    size = round(min(17, (width - min_gap * (len(groups) - 1)) / units), 2)
    widths = [sum(CODE_WIDTHS[char] for char in group) * size / 1000 for group in groups]
    gap = (width - sum(widths)) / (len(groups) - 1)
    parts, left = [], x + 36
    for group, group_width in zip(groups, widths):
        parts.append(text(round(left, 1), y, size, group, GREY))
        left += group_width + gap
    return "".join(parts)


def back_half(x, token, domain):
    left = x + 36
    side = left + 233
    parts = [
        text(left, 60, 34, "AfterCare", VIOLET, bold=True),
        text(left, 90.7, 22, "Anonymous STI notification", bold=True),
        text(left, 118.7, 22, "Anonyme STI-Benachrichtigung", lang="de"),
        qr_svg(token_to_url(token, domain), left, 146, 205),
    ]
    for i, line in enumerate(["Free", "No names", "Nothing", "for sale"]):
        parts.append(text(side, 166.4 + 26 * i, 21, line, bold=True))
    for i, line in enumerate(["Kostenlos", "Ohne Namen", "Kein Verkauf"]):
        parts.append(text(side, 293.4 + 26 * i, 21, line, lang="de"))
    parts += [
        text(left, 388, 22, "One half each. Scan in the app", bold=True),
        text(left, 416, 22, "at home, then throw it away.", bold=True),
        text(left, 449, 22, "Je eine H\u00e4lfte. Zu Hause in der", lang="de"),
        text(left, 477, 22, "App scannen, dann wegwerfen.", lang="de"),
        text(left, 526, 25, domain, VIOLET, bold=True),
        # Far from the QR code, so one stain does not ruin both. The app explains it.
        code_line(x, 570, token),
    ]
    return "".join(parts)


def back_art(token, domain):
    return back_half(0, token, domain) + TEAR_LINE + back_half(470, token, domain)


def card_position(index):
    row, col = divmod(index, CARDS_PER_ROW)
    return LEFT + col * (CARD_W + GAP), TOP + row * (CARD_H + GAP)


def crop_marks():
    """Trim lines, drawn only in the page margin so they never touch a card."""
    near, far = BLEED + 0.5, BLEED + 3.5
    right = PAGE_W - LEFT
    bottom = PAGE_H - TOP
    lines = []
    for col in range(CARDS_PER_ROW):
        for x in (LEFT + col * (CARD_W + GAP), LEFT + col * (CARD_W + GAP) + CARD_W):
            lines += [(x, TOP - far, x, TOP - near), (x, bottom + near, x, bottom + far)]
    for row in range(ROWS_PER_SHEET):
        for y in (TOP + row * (CARD_H + GAP), TOP + row * (CARD_H + GAP) + CARD_H):
            lines += [(LEFT - far, y, LEFT - near, y), (right + near, y, right + far, y)]
    return "".join(
        f'<line x1="{a:g}" y1="{b:g}" x2="{c:g}" y2="{d:g}" stroke="#111" stroke-width=".2"/>'
        for a, b, c, d in lines
    )


def page_html(cards, caption):
    placed = ""
    for index, art in enumerate(cards):
        x, y = card_position(index)
        placed += f'<g class="card" transform="translate({x:g} {y:g}) scale(.1)">{art}</g>\n'
    return f'''<svg class="page" viewBox="0 0 {PAGE_W} {PAGE_H}" xmlns="http://www.w3.org/2000/svg">
<text x="{PAGE_W / 2:g}" y="9" font-size="2.4" fill="#555" text-anchor="middle">{escape(caption)}</text>
{crop_marks()}
{placed}</svg>'''


def sheet_html(tokens, domain, sheet_no, sheet_count):
    label = f"Sheet {sheet_no} of {sheet_count}, {len(tokens)} cards. Print at 100%, both sides, flip on the LONG edge."
    front = page_html([front_art() for _ in tokens], f"AfterCare, front. {label}")
    # The front has no token on it, so the back needs no mirroring: only a
    # part-filled last row has to be moved to sit behind its front.
    slots = list(tokens)
    if len(slots) % CARDS_PER_ROW:
        slots.insert(len(slots) - 1, None)
    back = page_html(
        [back_art(token, domain) if token else "" for token in slots],
        f"AfterCare, back. {label}",
    )
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>AfterCare sheet {sheet_no} of {sheet_count}</title>
<style>
@font-face{{font-family:Poppins;font-weight:400;src:url({asset_uri("poppins-regular.woff2", "font/woff2")}) format("woff2")}}
@font-face{{font-family:Poppins;font-weight:600;src:url({asset_uri("poppins-semibold.woff2", "font/woff2")}) format("woff2")}}
@page{{size:A4 portrait;margin:0}}
*{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
html,body{{margin:0;padding:0;background:#e8e8e8}}
text{{font-family:Poppins,"Helvetica Neue",Helvetica,Arial,sans-serif}}
.page{{display:block;width:210mm;height:296.9mm;margin:0 auto 8mm;background:#fff}}
@media print{{
  html,body{{background:#fff}}
  .page{{margin:0;break-inside:avoid}}
  .page+.page{{break-before:page}}
}}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<image id="logo-left" href="{asset_uri("logo-left.svg", "image/svg+xml")}" x="226.5" y="48" width="227.5" height="442"/>
<image id="logo-right" href="{asset_uri("logo-right.svg", "image/svg+xml")}" x="464" y="48" width="213" height="442"/>
</defs></svg>
{front}
{back}
</body>
</html>'''


def chunk_sheets(tokens):
    return [tokens[i:i + CARDS_PER_SHEET] for i in range(0, len(tokens), CARDS_PER_SHEET)]


def clear_previous_sheets(out_dir):
    for name in os.listdir(out_dir):
        if name.startswith("sheet-") and name.endswith(".html"):
            os.remove(os.path.join(out_dir, name))


def main():
    parser = argparse.ArgumentParser(description="AfterCare card sheets. Tokens are not saved outside the QR codes.")
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--domain", type=str, default="after-care.eu")
    parser.add_argument("--output", type=str, default="aftercare-cards")
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be at least 1")

    tokens = [generate_token() for _ in range(args.count)]
    sheets = chunk_sheets(tokens)
    out_dir = os.path.abspath(args.output)
    os.makedirs(out_dir, exist_ok=True)
    clear_previous_sheets(out_dir)

    for index, sheet_tokens in enumerate(sheets, start=1):
        path = os.path.join(out_dir, f"sheet-{index:03d}.html")
        html = sheet_html(sheet_tokens, args.domain, index, len(sheets))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(html)

    print(f"Wrote {len(sheets)} sheet(s), {args.count} card(s), to {out_dir}")
    print("The tokens are readable on the cards. Delete this folder after printing.")
    print("""
For each sheet-NNN.html:
  1. Open in a browser, then print
  2. Paper: A4 portrait, 250 g. Scale: 100%. Margins: none. Background graphics: ON
  3. Print both sides, flip on the LONG edge
  4. Cut on the crop marks (square corners) and perforate the dashed centre line
""")


if __name__ == "__main__":
    main()
