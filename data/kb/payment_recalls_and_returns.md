# Payment recalls and returns procedure

Synthetic procedure for learning purposes.

## Recall versus return

A recall is a request from the payer's bank to get a settled payment back (camt.056). A return is the beneficiary bank sending funds back on its own initiative because it could not credit them (pacs.004).

## When to request a recall

Request a recall for a confirmed duplicate payment, a technical error, or suspected fraud. A customer simply changing their mind is not a valid recall reason; they must ask the beneficiary to pay back.

## Approval

Every recall request needs a second person's approval (four-eyes rule) before the camt.056 is sent. The approver checks that the original payment settled and that the reason code is correct.

## Reason codes for recalls

DUPL for a duplicate payment, TECH for a technical problem, FRAD for suspected fraud, CUST for a customer request accepted by the bank. The reason code decides how the beneficiary bank handles the request.

## Answers to a recall

The beneficiary bank answers with a camt.029. If accepted, the funds come back as a pacs.004 return. If rejected, the reason is in the camt.029, for example the beneficiary refused or the funds were already withdrawn.

## Time limits

Duplicates and technical errors: recall within 10 business days of settlement. Fraud: within 13 months. The beneficiary bank has 15 business days to answer.

## What to tell the customer

Tell the customer a recall has been requested and that the outcome depends on the receiving bank and, in many cases, the beneficiary's consent. Never promise the money will come back.
