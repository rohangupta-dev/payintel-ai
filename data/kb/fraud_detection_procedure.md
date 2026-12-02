# Fraud detection and payment hold procedure

Synthetic procedure for learning purposes.

## Fraud holds

The real-time fraud engine scores every outgoing payment. A high score puts the payment on hold with error E9050 (held for fraud review) before it is sent to clearing. Nothing leaves the bank while the hold is active.

## Who decides

Only the fraud team may release or cancel a payment held with E9050. Payment operations must not release, resend or modify it, and must not call it fraud when talking to the customer before the fraud team has decided.

## Review times

The fraud team reviews holds within 1 hour during 07:00-22:00 and within 4 hours at night. They may call the customer to confirm the payment.

## Authorised push payment fraud

In APP fraud the customer is tricked into sending money themselves, for example by a fake investment or a person posing as the bank. Warning signs: a new beneficiary, an unusually large amount, urgency, and a request for secrecy.

## Money mule accounts

A mule account receives stolen money and passes it on quickly. Incoming payments to accounts flagged as possible mules are held for review. If fraud is confirmed after settlement, the fraud team requests a recall with reason FRAD.

## Talking to the customer

Say the payment is "being verified for your security" and that the bank may contact them. Never ask for passwords or one-time codes, and remind the customer that the bank never asks for them.

## False positives

About 9 in 10 fraud holds are released as genuine. The fraud team records each decision so the scoring model can be retrained.
