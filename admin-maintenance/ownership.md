# Ownership and succession

## Required separation of duties

| Responsibility | Minimum coverage |
| --- | --- |
| Server owner | One personal Discord account with 2FA and recovery methods |
| Admin backups | Two trusted people with independent accounts |
| Moderation coverage | Two Moderators and a named backup lead |
| Repository ownership | Two trusted maintainers |
| Bot application ownership | Developer Team with a backup maintainer |
| Hosting and recovery | A backup operator with separately managed access |

No shared personal login, password, or recovery code custody is permitted.

## Monthly review

- Verify the owner account and a backup Admin are reachable.
- Check staff departures and role changes.
- Review server invite ownership and revocation capability.
- Review private channels, integration roles, and AutoMod alerts.
- Review repository and application-team maintainers.
- Test one backup operator against the documented manual course workflow.

## Departure procedure

1. Remove unneeded server roles and integration access.
2. Revoke repository, application-team, and hosting access separately.
3. Transfer ownership deliberately; never by sharing a personal password.
4. Rotate affected bot or deployment secrets.
5. Record the action and review remaining backup coverage.
