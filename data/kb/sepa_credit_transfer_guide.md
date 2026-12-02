# SEPA credit transfer guide

Synthetic guide for learning purposes.

## What SEPA covers

SEPA credit transfers move euro payments between banks in the Single Euro Payments Area. They use ISO 20022 messages: pain.001 from the customer, pacs.008 between banks and pacs.002 for status.

## Mandatory data

A SEPA credit transfer needs the payer's IBAN, the beneficiary's IBAN, the beneficiary name, the amount in EUR and an end-to-end reference. The BIC is optional for SEPA. Missing mandatory data gives error E7003.

## Settlement times

SEPA credit transfers submitted before 14:00 Oslo time settle the next business day (D+1). After 14:00 they settle on D+2. See the cut-off and settlement guide for other schemes.

## SEPA Instant

SEPA Instant credit transfers settle within 10 seconds, all year round. Our bank's maximum per SEPA Instant payment is 100,000 EUR. Above that the payment is rejected with E6100.

## Charges

SEPA payments always use charge option SHA: each side pays its own bank's fees. The beneficiary receives the full amount sent.

## Recalls of SEPA payments

A SEPA recall (camt.056) must be sent within 10 business days of settlement for duplicates or technical errors, and within 13 months for suspected fraud. The beneficiary bank must answer within 15 business days.

## Returns

If the beneficiary bank cannot credit a SEPA payment, it returns the funds with a pacs.004 and a reason code, for example AC04 for a closed account. Returns must happen within 3 business days.
