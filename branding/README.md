# Server icon

The replacement server uses an original blue-and-white **EP** community mark,
not the Johns Hopkins shield or an official university logo. This avoids
implying university endorsement while staying visually compatible with a
Johns Hopkins-adjacent community.

The generator uses a blue palette and simple geometric letterforms:

```bash
python scripts/generate_server_icon.py --out branding
```

It deterministically creates:

- `server-icon.svg` for version-controlled source
- `server-icon.png` at 512 by 512 pixels for Discord upload

Do not add the university shield, official university wordmark, or an
institutional seal without written brand approval. Keep the server name and
description explicit that the community is unofficial and student-run.
