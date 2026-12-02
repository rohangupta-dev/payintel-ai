# Postmortem: rejected supplier payment file, October 2026

Synthetic postmortem for learning purposes.

## Summary

On 30 October 2026, a large corporate customer's supplier payment file with 12,400 payments was rejected in full with E7003. The suppliers were paid one day late. Severity 2.

## Root cause

The customer's ERP system had been upgraded and wrote the control sum with a comma as the decimal separator. File validation correctly rejected the file because the control sum did not match.

## Why it took long

The rejection was sent as a pain.002 to the customer's system, which nobody monitored after the upgrade. Our operations team only learned of it when the customer called the next morning.

## Impact

All 12,400 payments were executed one business day late after the customer re-sent a corrected file. The bank was not at fault, so no compensation was paid, but the customer asked for faster warnings.

## Actions

Operations now calls the customer when a file above 10,000 payments is rejected in full (done). The corporate API guide now explains control sum formatting (done).

## Lessons

A correct rejection can still be a bad customer experience. For large files, the human follow-up matters as much as the validation.
