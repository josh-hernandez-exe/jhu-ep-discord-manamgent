# Incidents and outages

## Bot or automation failure

1. Pause mutations.
2. Record operation IDs and observed state; do not collect message bodies.
3. Use the manual course workflow.
4. Repair token, permission, catalogue, or database state.
5. Preview reconciliation before resuming.
6. Verify one course and then re-enable the approved subset.

A timeout after a Discord mutation is uncertain, not a safe retry signal.

## Invite failure

- Revoke only the known affected invite.
- Publish a factual replacement through the approved channel.
- Record the replacement owner and expiry outside Git.
- Never mass-DM or scrape a legacy member list.

## Permission failure

- Stop the batch.
- Do not grant Administrator to make a test pass.
- Record the exact category/channel and role/member exception.
- Revert only scoped changes with recorded before-state.

## Legacy server outage

Keep the independently useful new resource summaries available. Remove broken
link claims or mark the outage. Do not represent the migration as a complete
backup or claim that original content remains available.
