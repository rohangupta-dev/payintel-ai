# Postmortem: wrong FX rate on EUR payments, September 2026

Synthetic postmortem for learning purposes.

## Summary

On 9 September 2026, 1,240 NOK-to-EUR payments were converted with a stale rate for 2 hours and 10 minutes. Customers paid on average 0.8% more than they should have. Severity 2.

## Root cause

The rate service lost its connection to the market data feed and kept serving the last rate it had, instead of failing. The payment hub trusted any rate it received.

## Detection

A corporate customer noticed the difference and called their advisor. No internal alert existed for a rate that stopped changing.

## Impact

The total overcharge was about 210,000 NOK. All affected customers were refunded the difference within 5 business days, with an apology.

## Fix

The rate service now marks a rate as stale after 60 seconds without an update, and the payment hub rejects FX payments with E7010 rather than using a stale rate.

## Actions

Add an alert when a rate has not changed for 5 minutes during market hours (done). Add a reconciliation check comparing applied rates with the market close (done). Review other services that fail silently by serving cached data (owner: architecture board).
