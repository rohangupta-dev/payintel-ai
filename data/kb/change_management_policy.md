# Change management policy for payment systems

Synthetic policy for learning purposes.

## Types of change

Standard changes are pre-approved and low risk, such as a routine certificate rotation. Normal changes need Change Advisory Board (CAB) approval. Emergency changes fix an active incident and are approved by the incident manager.

## CAB

The CAB meets every Tuesday and Thursday. A normal change must be submitted at least 3 business days before the CAB meeting, with a test result, a rollback plan and the impact on payment schemes.

## Change freeze periods

No normal changes are allowed in the last 3 business days of each month (salary and month-end volumes) or from 20 December to 2 January. Emergency changes are still allowed.

## Feature flags

New payment logic is released behind a feature flag, switched on for a small share of traffic first, and widened only when monitoring is clean. A flag can switch the change off without a deployment.

## Release windows

Production deployments for payment systems happen between 22:00 and 05:00 on weekdays, outside batch cut-offs. Instant payments keep running during deployments.

## Rollback

Every change must be reversible within 30 minutes. If a rollback is not possible, for example a database migration, the change needs an extra review by the architecture board.

## After the change

The implementer checks the health dashboard and the reject rate for 30 minutes after the change and records the result in the change ticket.
