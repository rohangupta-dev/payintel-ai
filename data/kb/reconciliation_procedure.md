# Reconciliation procedure

Synthetic procedure for learning purposes.

## Purpose

Reconciliation checks that every payment the hub thinks settled actually settled in the bank's accounts, and the other way round. Differences are called breaks.

## Daily reconciliation

Every business day at 07:00 the reconciliation job compares the hub's settled payments with the camt.053 end-of-day statements from each clearing system and the central bank.

## Intraday reconciliation

For instant payments, a job runs every 15 minutes comparing hub status with camt.054 notifications, so a break is found within the same day.

## Types of break

Missing in hub: the scheme settled a payment the hub shows as SENT or unknown (often after an E1045). Missing in scheme: the hub shows SETTLED but the scheme has no record. Amount break: the amounts differ, usually because of fees or FX.

## Handling a break

Each break becomes a ticket for the reconciliation team. Breaks above 1,000,000 NOK are escalated to the operations manager the same day. A break must be explained and closed within 3 business days.

## Breaks and timeouts

Most "missing in hub" breaks come from acknowledgement timeouts where the pacs.002 was lost. Fix the status through a status-report re-delivery, never by resending the payment.

## Reporting

A weekly report lists open breaks, their age and total value. Finance and risk receive it every Monday.
