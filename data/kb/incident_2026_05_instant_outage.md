# Postmortem: instant payments outage, May 2026

Synthetic postmortem for learning purposes.

## Summary

On 17 May 2026 (Constitution Day), instant payments were unavailable for 47 minutes between 11:05 and 11:52. Customers saw "payment could not be completed" errors. It was handled as a Severity 1 incident.

## Timeline

11:05 PAY-VOLUME-DROP alert fired. 11:12 incident bridge opened. 11:30 cause identified. 11:41 certificate replaced. 11:52 traffic back to normal.

## Root cause

The mutual TLS certificate for the instant clearing gateway had expired. The 30-day expiry alert had been routed to an old team mailbox that nobody read after a reorganisation.

## Impact

About 18,000 instant payments were rejected before reaching the scheme. No money was lost and no duplicates were created, because the rejects happened before sending. Many customers retried later themselves.

## What went well

The volume-drop alert caught the outage within minutes, even though no error alert fired. The fallback offering batch payments worked as designed.

## Actions

Route certificate expiry alerts to the on-call rota, not a mailbox (done). Add a weekly report of certificates expiring within 60 days (done). Test the alert routing after every reorganisation (owner: operations manager).
