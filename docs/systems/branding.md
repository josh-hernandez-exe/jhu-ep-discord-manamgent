# Branding system

The server icon is generated, not drawn from an external asset. Its output is
an original stacked `JHU`/`EP` community mark using the official primary brand
colors, Heritage Blue and Spirit Blue, plus white. A small three-node bridge
represents students, faculty, and alumni.

It contains no official university shield, seal, wordmark, division lockup,
spirit mark, or secondary unit graphic. That boundary follows the JHU
primary-logo and social-media avatar rules while allowing this unofficial
community to retain recognizable color and naming cues. Faculty participation
does not convert the server into an official university social account.

Changes to the icon must update the deterministic generator and regenerate
both files. Check the generated PNG at 512px and a downscaled 64px preview
before release:

```bash
python scripts/generate_server_icon.py --out branding
```

See [branding/README.md](../../branding/README.md) for the public-safe use
boundary.
