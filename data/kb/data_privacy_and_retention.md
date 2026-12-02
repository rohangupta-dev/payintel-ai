# Data privacy and retention rules for payment data

Synthetic rules for learning purposes.

## Personal data in payments

Names, account numbers (IBAN), addresses, phone numbers, email addresses and payment messages are personal data under GDPR. Access is limited to staff who need it for their role.

## Logs

Application logs must not contain full account numbers, card numbers or customer names. Mask them, for example show only the last 4 digits of an IBAN. Correlation IDs, not personal data, are used to trace payments.

## AI tools

Personal data may only be sent to AI tools approved by the bank, which run inside the bank's environment or under a data processing agreement. Redact personal data from prompts where the task does not need it.

## Retention periods

Payment records and messages are kept for 10 years for accounting and anti-money-laundering rules. Application logs are kept for 90 days. Call recordings are kept for 1 year.

## Customer data requests

A customer may ask for a copy of their data. Requests are handled by the privacy office within 30 days. Payment operations forwards such requests and does not answer them directly.

## Sharing with other banks

Data is shared with other banks only as needed to execute, investigate or recall a payment, through scheme messages or the investigations queue, never by email.

## Breaches

A suspected data breach must be reported to the privacy office within 1 hour. The bank must notify the data protection authority within 72 hours if the breach is confirmed.
