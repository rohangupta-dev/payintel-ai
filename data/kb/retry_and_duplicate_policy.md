# Retry and duplicate-prevention policy

Synthetic policy for learning purposes.

## Automatic retries

The payment hub retries automatically only for transient technical failures: connection errors, the beneficiary bank being unreachable (E8100), and HTTP 503 from the clearing gateway. Automatic retries use exponential backoff and stop after 5 attempts or 2 hours, whichever comes first.

Business errors are never retried automatically: invalid account (E2050), insufficient funds (E3050), duplicate detected (E4010), sanctions hold (E5001) and format errors (E7003).

## Timeouts are not failures

An acknowledgement timeout (E1045) means the outcome is unknown, not that the payment failed. The payment may already have settled. Treat it as "status unknown" until the clearing system confirms the status.

## Manual resends

A payment may only be resent manually when all three are true:

1. The clearing system confirms the original payment was not settled.
2. The original payment is cancelled in the payment hub.
3. A second person approves the resend (four-eyes rule).

## Idempotency keys

Every outgoing payment carries an idempotency key derived from the end-to-end reference. If the same key is submitted twice, the payment hub returns the result of the first submission instead of creating a second payment. Resends must reuse the original key unless the original was cancelled.
