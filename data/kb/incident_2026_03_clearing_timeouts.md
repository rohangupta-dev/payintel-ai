# Postmortem: clearing acknowledgement timeouts, March 2026

Synthetic incident report for learning purposes.

## Summary

On 12 March 2026 between 09:10 and 10:45, about 1,400 outgoing payments failed with E1045 (acknowledgement timeout). The clearing system had processed the payments, but its pacs.002 status reports never reached the payment hub.

## Root cause

A TLS certificate on the clearing gateway's response channel expired at 09:08. The gateway rejected the connection that carries pacs.002 status reports, so the payment hub never received acknowledgements, while the outgoing pacs.008 messages kept flowing normally on a different channel.

## Impact

No money was lost and no payment failed for real: all 1,400 payments had settled. But operators manually resent 37 payments before the root cause was known, creating 37 duplicate payments that had to be recalled with camt.056.

## Actions

1. Certificate expiry monitoring with alerts 30 days before expiry, for every channel.
2. A hold on manual resends during any E1045 spike above 50 payments in 10 minutes.
3. The retry and duplicate-prevention policy was updated: timeouts are "status unknown", not failures.
