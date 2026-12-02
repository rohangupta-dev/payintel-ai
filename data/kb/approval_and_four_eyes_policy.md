# Approval and four-eyes policy

Synthetic policy for learning purposes.

## The four-eyes rule

Some actions need two different people: one who prepares the action and one who approves it. The same person may never do both. The payment hub enforces this with separate maker and checker roles.

## Actions that always need a second approver

Manually resending a payment, releasing a payment blocked as a duplicate (E4010), requesting a recall (camt.056), changing a standing beneficiary in bulk, and any manual correction to a payment's amount or account.

## Amount thresholds

Urgent RTGS payments above 50,000,000 NOK need a second approver. Corporate bulk files with a total above 100,000,000 NOK need approval from two authorised signatories at the customer and a check by operations.

## What the approver checks

The approver confirms the evidence, not just the request: for a resend, that clearing shows the original did not settle and that it is cancelled; for a recall, that the original settled and the reason code is correct.

## Emergency changes

In a Severity 1 incident the incident manager may approve an urgent action alone, but it must be reviewed by a second person within 24 hours and recorded in the incident log.

## Audit trail

Every approval stores who prepared it, who approved it, when, and the evidence they saw. Approvals are kept for 10 years and reviewed by internal audit every quarter.

## Automated agents

Software agents, including AI assistants, may prepare actions but may never approve them. Every action that changes money or customer data needs a human approver.
