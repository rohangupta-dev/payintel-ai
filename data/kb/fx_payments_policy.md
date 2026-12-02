# Foreign exchange in payments

Synthetic policy for learning purposes.

## When FX applies

FX applies when the payer's account currency differs from the payment currency, for example a NOK account paying EUR. The conversion happens when the payment is executed.

## Rates

Private customers get the bank's published rate plus a margin of 1.5%. Corporate customers get the rate in their agreement, or a rate booked in advance with the trading desk.

## Rate validity

A quoted rate is valid for 30 seconds in the online bank. If the customer confirms after that, a new rate is quoted. A booked corporate rate is valid until its value date.

## Rate source failure

If the rate service is unavailable, FX payments are rejected with error E7010 (FX rate unavailable) instead of using an old rate. The customer can try again later. Payments without FX are not affected.

## Amount differences

FX payments often create small amount breaks in reconciliation because of fees deducted by correspondent banks. Breaks below 50 NOK on FX payments are closed automatically.

## Errors in a rate

If a wrong rate was applied, the bank corrects it in the customer's favour or refunds the difference. Corrections need four-eyes approval and are reported to the FX risk team.

## Customer information

The confirmation shows the rate, the margin, the fees and the amount debited, so the customer can check the conversion.
