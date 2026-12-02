# Payment hub architecture overview

Synthetic architecture for learning purposes.

## Components

The payment hub has five main parts: channel gateways (online bank, mobile, corporate API, file upload), the orchestration engine, the validation and enrichment service, the screening services (sanctions and fraud), and the clearing gateways for each scheme.

## Flow of an outgoing payment

Channel receives the order (pain.001) -> validation and enrichment -> duplicate check -> sanctions and fraud screening -> limit check -> routing to a scheme -> clearing gateway sends pacs.008 -> status (pacs.002) updates the payment.

## Payment states

RECEIVED, VALIDATED, SCREENING, HELD, SENT, SETTLED, REJECTED, RETURNED, CANCELLED. A payment in SENT with no status after the scheme's timeout gets error E1045 and stays in SENT until clearing confirms the outcome.

## Duplicate check

The duplicate check compares debtor, creditor, amount and end-to-end reference over the last 24 hours. A match blocks the new payment with E4010.

## Messaging

Components talk over IBM MQ queues for payment processing and Kafka topics for events used by monitoring, reconciliation and analytics. Every message carries the end-to-end reference so a payment can be traced across systems.

## Data stores

Payment state is kept in a relational database. The event history is kept for 13 months online and 10 years in the archive.

## Resilience

Each clearing gateway runs in two data centres in active-passive mode. Failover takes under 5 minutes and is tested every quarter.
