# Bulk and salary payments runbook

Synthetic runbook for learning purposes.

## What a bulk file is

Corporate customers send many payments in one pain.001 file, such as salaries or supplier payments. One file can hold up to 50,000 payments.

## File validation

The whole file is checked first: schema, control sum and number of transactions. If the control sum does not match the payments, the whole file is rejected with error E7003 and nothing is paid.

## Partial rejects

After file validation, each payment is checked on its own. Invalid payments are rejected individually, for example with E2050 for a bad account, while the rest of the file is processed. The customer gets a pain.002 listing each rejected payment.

## Duplicate files

If a file with the same message ID or the same control sum and creation time arrives again within 7 days, it is blocked as a duplicate file. This rule was added after the July 2026 duplicate salary incident.

## Salary days

Salary files must arrive before 15:30 the business day before the pay date. Files later than that are executed on the next business day (E6020), which may mean late salaries.

## Releasing a held file

A file held for duplicate checking or for amount approval is released only by two people (four-eyes rule) after comparing it with the previous file.

## Customer reports

Corporate customers can download a status report per file showing paid, rejected and pending payments, with reason codes.
