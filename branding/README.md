# Server icon

The replacement server uses the **official Johns Hopkins University shield
mark** because it is the exact shield used by the Whiting School of Engineering
site and is explicitly available from the university's brand download library.
The approved white shield remains intact and is centered on a Heritage Blue
Discord field with no added lettering, recoloring, crest alteration, or custom
shield geometry.

Official sources:

- [Shield Mark guidance](https://brand.jhu.edu/visual-identity/primary-logo/shield-mark/)
- [University Shield download package](https://brand.jhu.edu/download-resources/university-shield/)
- [Whiting School of Engineering](https://engineering.jhu.edu/)

The `official/` directory contains byte-for-byte copies of the white SVG and
PNG assets from `JHU-Shield.zip`:

- `university.shield.rgb.white.svg`:
  `3d14d7a191757c4aa897c5b489eafb44dec45461a3bc97673381deaf3df352fc`
- `university.shield.rgb.white.png`:
  `b388a29afc52070edd234a0f18d3cc9d24b9d2afc0a3ce604890a70875cb5ce8`

These files remain Johns Hopkins University's intellectual property. Do not
edit them. The generator verifies both hashes before composing the Discord
avatar. The shield guidance permits the mark to be used by itself, permits
cropping, and requires the shield to remain intact. The community's server name
and description continue to state that it is unofficial and not affiliated
with or endorsed by Johns Hopkins University.

The generator uses Heritage Blue `#002D72` from the
[official color guidance](https://brand.jhu.edu/visual-identity/colors/):

```bash
python scripts/generate_server_icon.py --out branding
```

It deterministically creates:

- `server-icon.svg`, an embedded composition using the approved SVG
- `server-icon.png`, a 512 by 512 raster using the approved 4167 by 4167 PNG

If the university updates the official package, review the new
[Shield Mark guidance](https://brand.jhu.edu/visual-identity/primary-logo/shield-mark/),
replace the two official files deliberately, update the pinned hashes in the
generator, and re-review the output at 64, 128, and 512 pixels.
