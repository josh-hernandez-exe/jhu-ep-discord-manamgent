# Security

Do not report secrets or member data in a public issue.

Use GitHub's private vulnerability reporting if it is enabled. Otherwise,
contact a repository maintainer through a private channel and provide the
smallest synthetic reproduction possible.

Immediate response for a Discord token exposure:

1. Reset the bot token in the Discord Developer Portal.
2. Stop the deployed bot.
3. Rotate affected deployment secrets.
4. Review the audit log and minimally necessary evidence.
5. Revoke obsolete access and update the deployment runbook.

Do not paste the old token into an issue, log, pull request, or chat message.
