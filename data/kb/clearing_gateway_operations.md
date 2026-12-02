# Clearing gateway operations guide

Synthetic guide for learning purposes.

## What the clearing gateway does

The clearing gateway converts payments to the scheme's format, sends them, and receives status reports. One gateway instance exists per scheme: instant, domestic batch, SEPA, RTGS and SWIFT.

## Health dashboard

The dashboard shows queue depth, acknowledgement latency, reject rate and connection status per scheme. Normal acknowledgement latency is under 2 seconds. Above 10 seconds, timeouts (E1045) start to appear.

## Querying the status of a payment

Use the status query in the gateway console with the end-to-end reference. ACSC means settled, PDNG means pending at the scheme, RJCT means rejected with a reason code, and NOT_FOUND means the scheme never received it.

## Reprocessing missing status reports

If the scheme sent a pacs.002 but the hub never received it, ask the scheme for a re-delivery of the status report. This is safer than any manual status change.

## Certificate rotation

Gateway connections use mutual TLS. Certificates are rotated every 12 months in a planned change. An expired certificate stops all traffic to that scheme, so expiry alerts fire 30 days ahead.

## Planned maintenance

Schemes publish maintenance windows at least 5 business days ahead. During a window the gateway queues outgoing payments and sends them when the scheme returns.

## Failover

Failover to the secondary data centre is triggered by the on-call engineer after 3 failed health checks. After failover, check for payments stuck in SENT and query their status.
