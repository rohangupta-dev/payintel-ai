import pandas as pd
from payintel_ai.rules import is_failed

def load_transactions(path: str) -> pd.DataFrame:
    """Load all payment transactions from a CSV file."""
    return pd.read_csv(path)

def get_transaction(path: str, transaction_id: str) -> dict | None:
    """Return one transaction as a dict, or None if it doesn't exist."""
    # 1. Load the data (use your function 1).
    df = load_transactions(path)

    # 2. Filter rows where transaction_id equals the one asked for.
    match = df.loc[df["transaction_id"].astype(str) == transaction_id]

    # 3. Nothing found?
    if match.empty:
        return None

    # 4. Turn the first matching row into a dict. Empty cells become None, not NaN:
    #    NaN is not valid JSON, and this dict is sent to the LLM as a tool result.
    row = match.iloc[0].to_dict()
    return {key: (None if pd.isna(value) else value) for key, value in row.items()}

def get_failed_transactions(path: str) -> list[dict]:
    """Return all FAILED transactions as a list of dicts."""
    df = load_transactions(path)                     # 1. load
    failed = df[df["status"].fillna("").map(is_failed)]  # 2. filter status == "FAILED"
    return failed.to_dict(orient="records")          # 3. table → list of dicts



def get_payment_statistics(path: str) -> dict:
    """Return counts by status and the failure rate as a percentage."""
    df = load_transactions(path)
    counts = df["status"].str.strip().str.upper().value_counts()  # e.g. SUCCESS→4, FAILED→4, PENDING→2
    total = len(df)                       # number of rows (Module 4!)
    failed = int(counts.get("FAILED", 0))
    return {
        "total": total,
        "success": int(counts.get("SUCCESS", 0)),  # same pattern as failed
        "failed": failed,
        "pending": int(counts.get("PENDING", 0)),
        "failure_rate": failed / total * 100 if total else 0.0,  # failed / total * 100
    }

def get_error_code_summary(path: str) -> dict:
    """Return how many times each error code occurred."""
    df = load_transactions(path)
    counts = df["error_code"].value_counts()  # Count each code, skipping missing values
    return {code: int(n) for code, n in counts.items()}