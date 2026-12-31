# Branding system

The server icon is generated, not drawn from an external asset. Its output is an
original EP monogram using blue and white, with no official Johns Hopkins
shield, seal, or wordmark.

Changes to the icon must update the deterministic generator and regenerate
both files:

```bash
python scripts/generate_server_icon.py --out branding
```

See [branding/README.md](../../branding/README.md) for the public-safe use
boundary.
