# PayIntel payment operations runbook (synthetic)

All error codes and procedures below are synthetic, for learning only.

## E1045 - Downstream acknowledgement timeout

- Category: TIMEOUT
- Severity: HIGH
- What it means: The payment passed validation and was sent to the clearing system, but no acknowledgement came back within 30 seconds. The payment may or may not have settled.
- Next steps:
  1. Check the clearing system's health dashboard for an ongoing incident.
  2. Check the payment's acknowledgement status in the clearing system.
  3. Never resend the payment until you have confirmed it did not settle. A blind resend can pay the beneficiary twice.

## E2050 - Invalid creditor account

- Category: INVALID_ACCOUNT
- Severity: MEDIUM
- What it means: The beneficiary account failed validation. It may be closed, mistyped, or in the wrong format.
- Next steps:
  1. Ask the payer to confirm the beneficiary account details.
  2. Do not retry the payment unchanged. It will fail again.

## E3050 - Insufficient funds

- Category: INSUFFICIENT_FUNDS
- Severity: LOW
- What it means: The debtor account did not have enough funds when the payment was executed.
- Next steps:
  1. Notify the customer.
  2. Retry only on the customer's request, after funds are available.
