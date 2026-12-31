# Bots and services

The launch server is operable without a custom bot. Discord native Onboarding,
Rules Screening, AutoMod, Audit Log, and forums cover the native release
workflow.

The optional [Course Manager](course-manager/README.md) addresses the remaining
gap: durable course requests, exact course adoption, local catalogue lookup,
Archive Access toggling, operator-visible status, automatic course
creation/restoration, and term closure. The mutations remain deployment-gated
until live permission and capacity spikes pass.

`bots/` is a collection of independent Python application packages. Each bot
owns its own `pyproject.toml`, runtime dependencies, tests, and deployment
files. Root `pyproject.toml`, `uv.lock`, and `.venv` provide one shared
development workspace rather than separate environments per bot.

No paid hosted bot is required.
