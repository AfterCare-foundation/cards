# AfterCare cards

Generates printable sheets of AfterCare paper cards. Each card carries a random
token in a QR code (`https://<domain>/connect#et=<token>`), and the same token as a
backup code to type if the QR code is damaged. The token is never stored anywhere else, so generated sheets must **not** be committed.

## Usage

    python generate_cards.py --count 200 --domain after-care.eu --output aftercare-cards

Setup: `pip3 install qrcode`. Keep the `assets/` folder next to the script.

Output: `sheet-001.html`, `sheet-002.html`, ... (8 cards per A4 sheet, front page and
back page, with crop marks). Fonts and logo are embedded, so a sheet loads nothing from the network.

## Printing

- Card: 91 x 60 mm, two 44 mm halves around a 3 mm tear strip. Square corners, 3 mm bleed.
- Paper: A4, 250 g. Scale 100%, margins none, background graphics on.
- Print both sides and flip on the **long** edge.
- Cut on the crop marks, then perforate the dashed line. The printed line is only a guide.

## Notes

- Tokens: `secrets.token_urlsafe(16)` (128 bits).
- Backup code: 28 characters in 7 groups, from `0-9 A-Z` without I, L, O and U. 26 carry the raw
  16 bytes (5 bits each, two zero bits at the end), 2 catch typos (low 10 bits of the first two bytes
  of SHA-256 over the raw bytes). **The app does not accept it yet: no large print run before it does.**
- The app must hash the raw 16 decoded bytes of the token. See the backend `docs/CRYPTO.md`.
- Output folder and `sheet-*.html` are git-ignored.

## License

AGPL-3.0. See `LICENSE`. Not covered by it: the Poppins typeface in `assets/`
([SIL Open Font License 1.1](https://openfontlicense.org/)), and the AfterCare name and logo, which are not licensed for reuse.
