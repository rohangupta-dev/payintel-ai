# Monitoring and alerting guide for payments

Synthetic guide for learning purposes.

## Golden signals

For every scheme the team watches four signals: volume (payments per minute), latency (time to acknowledgement), errors (reject and timeout rate) and saturation (queue depth).

## Key alerts

PAY-ACK-LATENCY fires when acknowledgement latency is above 10 seconds for 5 minutes. PAY-TIMEOUT-RATE fires when more than 1% of payments end with E1045 in 10 minutes. PAY-QUEUE-DEPTH fires when more than 5,000 payments wait in a gateway queue.

## Business alerts

PAY-VOLUME-DROP fires when volume falls more than 50% below the same time last week, which can mean a silent outage. PAY-DUPLICATE-SPIKE fires when E4010 blocks exceed 50 in an hour.

## Who gets alerted

Severity 1 alerts page the on-call engineer and the incident manager. Other alerts go to the payments operations channel during working hours.

## Dashboards

Each scheme has a dashboard with the golden signals, plus a business view of settled value per hour. Dashboards show the last 7 days for comparison.

## Tracing

Every payment carries a correlation ID through all components. Searching the trace by end-to-end reference shows each step and its latency.

## Alert hygiene

An alert that fires without needing action is tuned or removed. The team reviews noisy alerts every month.
