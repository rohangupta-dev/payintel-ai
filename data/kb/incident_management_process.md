# Incident management process

Synthetic process for learning purposes.

## Severity levels

Severity 1: a payment scheme is down or customers' money is at risk, for example duplicates being paid. Severity 2: degraded service, such as slow payments or one channel down. Severity 3: minor issues with a workaround.

## Response targets

Severity 1: incident bridge opened within 15 minutes, updates every 30 minutes. Severity 2: response within 1 hour, updates every 2 hours. Severity 3: handled in normal working hours.

## Roles on the bridge

The incident manager runs the bridge and decides. The technical lead coordinates the investigation. The communications lead updates customer service and, if needed, customers. A scribe keeps the timeline.

## First steps

Stop the bleeding before finding the root cause: pause the failing flow, stop automatic retries if they make things worse, and protect customers from duplicates. Then investigate.

## Customer communication during an incident

Customer service gets a holding statement within 30 minutes of a Severity 1. Follow the customer communication guidelines: say what we know, what we don't, and when the next update comes.

## Closing an incident

An incident is closed when service is restored and affected payments are reconciled. Severity 1 and 2 incidents need a postmortem within 5 business days.

## Postmortems

Postmortems are blameless. They record the summary, timeline, root cause, impact and actions, each action with an owner and a due date.
