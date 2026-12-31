# Bot option decision

| Need | Decision |
| --- | --- |
| Role selection and channel discovery | Native Onboarding and Channels & Roles |
| Moderation and spam alerts | Native Rules Screening, AutoMod, and Audit Log |
| Course requests | Native forum plus bot slash command and automatic threshold action |
| Archive Access | Native Channels & Roles; optional targeted bot role toggle |
| Course channel creation | Course Manager after the non-admin spike passes |
| Term close | Course Manager near the adjustable seasonal target date |
| Legacy conversation references | Human-curated manifest + destination-only Migration Bot |
| Google indexing | Public static summary site; native Discord Web Presence remains a human release gate |
| Legacy history backup | Not implemented; independent preservation needs a separate policy review |

Both bots have a $0 code/runtime requirement when self-hosted on an existing
always-on machine. Hosting still requires electricity, outbound Discord
connectivity, backups, and a second operator. A public web service is not
required for Discord operation, but is used for explicit Google indexing of
approved summaries.
