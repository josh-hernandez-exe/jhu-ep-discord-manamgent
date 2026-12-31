# Contributing

## Before a change

1. Read `.github/copilot-instructions.md`.
2. Find the relevant system page in `docs/systems/README.md`.
3. Check `docs/execution-plan.md` for release gates and blocked capabilities.
4. Use synthetic data only.
5. Install the locked workspace with `uv sync --locked --all-packages`; do not
   create a separate environment inside a bot.

## Change requirements

- Keep server governance, code behavior, and documentation consistent.
- Add focused tests for behavior you introduce or fix.
- Never commit credentials, invite links, live Discord identifiers, member
  data, or private message content.
- Keep the manual fallback operable when a bot or third-party service is down.

## Commit format

Use Conventional Commits:

- `feat: add course request workflow`
- `fix: reject stale confirmation plans`
- `docs: update migration release checklist`
- `chore: pin bot runtime dependencies`

## Review checklist

- The exact request is covered.
- The least-privileged Discord permission model is preserved.
- Failures are visible and recoverable.
- Relevant tests and documentation checks pass.
- Dependency changes update the root `uv.lock`.
- A future maintainer can operate the feature without the original author.
