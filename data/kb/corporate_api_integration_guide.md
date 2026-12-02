# Corporate payments API integration guide

Synthetic guide for learning purposes.

## Overview

Corporate customers can send payments through a REST API secured with OAuth2 client credentials and mutual TLS. Each request is a single payment, or a batch of up to 500 payments.

## Idempotency keys

Every payment request must include an Idempotency-Key header. If the same key is sent again within 24 hours, the API returns the original result instead of creating a second payment. This makes it safe to retry after a network timeout.

## Rate limits

Each customer may send up to 100 requests per second. Above that the API returns HTTP 429 with a Retry-After header. Clients must back off and retry, reusing the same idempotency key.

## Status updates

Customers get payment status through webhooks (payment.settled, payment.rejected, payment.returned) or by polling the status endpoint. Webhooks are retried for up to 24 hours if the customer's endpoint is down.

## Error responses

Validation errors return HTTP 400 with the field that failed. Business rejects, such as insufficient funds, return HTTP 200 with status REJECTED and a reason code, because the request itself was valid.

## Sandbox

A sandbox environment with test accounts is available for integration testing. Sandbox payments never move real money.

## Versioning

The API is versioned in the URL. A version is supported for at least 18 months after its successor is released.
