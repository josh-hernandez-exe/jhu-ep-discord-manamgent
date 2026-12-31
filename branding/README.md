# Server icon

The replacement server uses an original **JHU EP community** mark rather than
the university shield or an official division logo. The stacked geometric
`JHU`/`EP` hierarchy stays readable in Discord's circular avatar, and the three
connected nodes represent students, faculty, and alumni participating in the
same community.

The design follows the public Johns Hopkins brand system where it is safe for
an unofficial, student-and-alumni-run community:

- [Heritage Blue `#002D72`](https://brand.jhu.edu/visual-identity/colors/) is
  the primary field.
- [Spirit Blue `#68ACE5`](https://brand.jhu.edu/visual-identity/colors/) is the
  circle and community accent.
- White creates high contrast, with no secondary color competing for
  attention.
- The letters are original geometric sans-serif forms; they are not the
  university wordmark, a division lockup, or a traced/recolored official asset.

The official [primary-logo rules](https://brand.jhu.edu/visual-identity/primary-logo/)
prohibit altering or recreating the university logo system. The
[social-media guidance](https://brand.jhu.edu/applying-the-brand/social-media/)
also says custom profile images cannot use primary logos, lockups, spirit
marks, or secondary unit graphics. The university's [EP marketing and
communications page](https://ep.jhu.edu/media/marketing-and-communications/)
points maintainers to those same identity standards. Accordingly, this mark
does not claim university endorsement.

If this Discord account is later made an official Johns Hopkins-affiliated
social account, do not adapt this image. Request the current approved avatar
template from University Communications and replace the icon through that
review process.

The generator uses those colors and simple geometric letterforms:

```bash
python scripts/generate_server_icon.py --out branding
```

It deterministically creates:

- `server-icon.svg` for version-controlled source
- `server-icon.png` at 512 by 512 pixels for Discord upload

Keep the server name and description explicit that the community is unofficial
and student-and-alumni-run. Do not add the university shield, official university
wordmark, division lockup, spirit mark, or institutional seal without written
brand approval and the appropriate official account relationship.
