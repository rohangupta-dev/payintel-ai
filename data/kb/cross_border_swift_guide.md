# Cross-border SWIFT payments guide

Synthetic guide for learning purposes. Covers non-SEPA international payments sent through correspondent banks.

## How a SWIFT payment travels

The payment goes from our bank to a correspondent bank, and sometimes through an intermediary, before reaching the beneficiary bank. Each hop can add a fee and a delay. Messages are pacs.008 (or legacy MT103).

## Charge options

OUR: the payer pays all fees, so the beneficiary gets the full amount. SHA: fees are shared, each side pays its own bank. BEN: the beneficiary pays all fees, deducted from the amount. The default for non-SEPA payments is SHA.

## Tracking with gpi

Every SWIFT payment has a UETR (unique end-to-end transaction reference). The gpi tracker shows which bank holds the payment now and the fees deducted so far. Use the UETR when a customer asks where their money is.

## Typical delivery times

Most cross-border payments arrive within 1-2 business days. Exotic currencies and long correspondent chains can take up to 5 business days. Never promise a delivery date that depends on another bank.

## Payment stuck at an intermediary

If gpi shows a payment held at an intermediary for more than 2 business days, open a case with the correspondent bank through the investigations queue. Do not resend the payment: the original may still arrive.

## Missing beneficiary details

Some corridors require the beneficiary's full address and purpose of payment. Missing details produce a BE04 reject or a request for information from the correspondent. Ask the customer for the details and amend the payment.

## Sanctioned corridors

Payments to some countries are blocked by policy. A blocked payment is held with E5001 and handled under the AML screening procedure, including its tipping-off rules.
