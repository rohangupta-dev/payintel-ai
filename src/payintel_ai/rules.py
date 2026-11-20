def is_failed(status: str) -> bool:
    """Return True if the status is 'failed', ignoring case and surrounding whitespace."""
    if status is None:
        raise ValueError("Payment status is missing")
    return status.strip().lower() == "failed"
