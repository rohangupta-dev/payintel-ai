# Postmortem: duplicate salary payments, July 2026

Synthetic incident report for learning purposes.

## Summary

On 25 July 2026, 212 employees of a corporate customer received their salary twice. The customer's pain.001 salary file was processed two times.

## Root cause

The customer's ERP system resent the same pain.001 file after its own connection timed out. The payment hub treated the second file as new because duplicate detection only compared individual payments within a 1-hour window, and the second file arrived 3 hours later.

## Impact

212 duplicate payments, about 9.8 million NOK in total. Recalls (camt.056) recovered 96% of the amount within 5 business days.

## Actions

1. Duplicate detection (E4010) now compares payments within a 24-hour window.
2. File-level duplicate check: a pain.001 file with the same message ID as a file from the last 7 days is rejected.
3. Idempotency keys are required for all file submissions through the corporate API.
