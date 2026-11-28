# ISO 20022 payment messages: quick guide

A short guide to the ISO 20022 messages the payment operations team sees most often. Synthetic content for learning.

## pain.001 - Customer credit transfer initiation

Sent by a corporate customer to its bank to initiate one or many payments, for example a monthly salary file. The bank validates it and creates one interbank payment per transaction.

## pacs.008 - FI to FI customer credit transfer

The interbank message that moves a customer payment from the debtor's bank to the creditor's bank. It carries the amount, the debtor and creditor, their accounts and banks, and the end-to-end reference that follows the payment all the way.

## pacs.002 - Payment status report

Reports the status of a previous message such as a pacs.008. Common status codes:

- ACSC: accepted, settlement completed.
- ACCP: accepted, customer profile checks passed, not yet settled.
- PDNG: pending, still being processed.
- RJCT: rejected. A reason code explains why, for example AC04 (closed account) or AM04 (insufficient funds).

A missing pacs.002 after a pacs.008 is what triggers error E1045 (acknowledgement timeout).

## pacs.004 - Payment return

Returns the funds of a settled payment back to the payer's bank, for example when the creditor account turns out to be closed after settlement. A return always refers to the original pacs.008.

## camt.056 - Recall request (FI to FI payment cancellation request)

Asks the receiving bank to cancel or return a payment that was sent by mistake, such as a duplicate or a payment to the wrong beneficiary. The receiving bank is not obliged to accept: it needs the beneficiary's consent once funds are credited.

## camt.029 - Resolution of investigation

The answer to a camt.056 recall request: either the funds will be returned (followed by a pacs.004) or the recall is rejected with a reason.
