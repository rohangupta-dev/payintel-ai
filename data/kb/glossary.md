# Payments glossary

Synthetic glossary for learning purposes.

## ACSC

Accepted, settlement completed. The status in a pacs.002 meaning the payment has settled at the clearing system. Money has moved and cannot be stopped, only recalled.

## Correlation ID

An identifier carried through every system a payment passes, used to trace it in logs. Not to be confused with the end-to-end reference, which comes from the customer.

## End-to-end reference

The payer's own reference for a payment, carried unchanged to the beneficiary. Used for duplicate checks and to derive the idempotency key.

## IBAN

International Bank Account Number. Norwegian IBANs have 15 characters and start with NO. A wrong checksum makes the payment fail validation (E2050).

## Nostro and vostro

A nostro account is our bank's account held at another bank, usually in foreign currency. A vostro account is another bank's account held with us.

## PDNG

Pending. The clearing system has the payment but has not settled it yet. Do not resend a pending payment.

## RTGS

Real-time gross settlement: each payment settles individually and immediately in central bank money. Used for urgent high-value payments.

## UETR

Unique end-to-end transaction reference used to track a cross-border payment in SWIFT gpi.
