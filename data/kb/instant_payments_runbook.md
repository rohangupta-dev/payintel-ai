# Instant payments runbook

Synthetic runbook for learning purposes. Applies to the domestic instant payment scheme.

## Service levels

An instant payment must be accepted or rejected end to end within 10 seconds, 24 hours a day, every day of the year. The maximum amount per instant payment is 1,000,000 NOK. Larger amounts must go as a domestic batch or urgent RTGS payment.

## Amount above the limit

A payment above 1,000,000 NOK sent as instant is rejected immediately with error E6100 (amount above channel limit). Nothing reaches the clearing system. Advise the customer to send it as an urgent or batch payment instead.

## Scheme timeout

If the scheme does not confirm within 10 seconds, the payment is treated like any other acknowledgement timeout: error E1045, status unknown. Check the clearing status before telling the customer anything.

## Liquidity in the instant settlement account

Instant payments settle against a prefunded account at the central bank. If the balance falls below 50,000,000 NOK, the treasury desk is alerted automatically and tops it up. If it reaches zero, new instant payments are rejected until it is refunded.

## Weekend and night operations

Instant payments run around the clock, but support staffing is reduced outside 07:00-22:00. Severity 1 issues outside those hours page the on-call engineer through the incident process.

## Fallback when the scheme is down

If the instant scheme is unavailable for more than 15 minutes, the payment hub stops accepting instant payments and offers customers a domestic batch payment instead. It never converts payments silently: the customer must choose.

## Checking an instant payment

Use the payment hub's transaction view to find the scheme reference, then query the scheme's status API. ACSC means settled, RJCT means rejected with a reason code, and no record means the scheme never received it.
