# Bots and services

The launch server is operable without a custom bot. Discord native Onboarding,
Rules Screening, AutoMod, Audit Log, and forums cover the native release
workflow.

The [Course Manager](course-manager/README.md) addresses the routine course
lifecycle gap: durable course requests, exact course adoption, local catalogue lookup,
Archive Access toggling, operator-visible status, automatic course
creation/restoration, and term closure. The server can exist before deployment,
but ordinary course creation and restoration are bot-owned once the bot is
released. Mutations remain deployment-gated until live permission and capacity
spikes pass.

The separate [Migration Bot](migration-bot/README.md) publishes
human-authored, approved conversation guides in the replacement server. It is
not installed in the legacy server, does not read old Discord messages, and
does not enable Discord Web Presence.

See [Bot interaction flows](interaction-flows.md) for the member, faculty,
Moderator, and Admin command matrix.

`bots/` is a collection of independent Python application packages. Each bot
owns its own `pyproject.toml`, runtime dependencies, tests, and deployment
files. Root `pyproject.toml`, `uv.lock`, and `.venv` provide one shared
development workspace rather than separate environments per bot.

No paid hosted bot is required.
