from payintel_ai.payment_service import (
    load_transactions, get_transaction, get_failed_transactions,
    get_payment_statistics, get_error_code_summary,
)

DATA = "data/transactions.csv"

def test_load_transactions():
    assert len(load_transactions(DATA)) == 10

def test_get_transaction_found():
    tx = get_transaction(DATA, "TX1002")
    assert tx["status"] == "FAILED"
    assert tx["error_code"] == "E1045"

def test_get_transaction_not_found():
    assert get_transaction(DATA, "TX9999") is None

def test_get_failed_transactions():
    ids = [t["transaction_id"] for t in get_failed_transactions(DATA)]
    assert ids == ["TX1002", "TX1004", "TX1006", "TX1010"]

def test_payment_statistics():
    assert get_payment_statistics(DATA) == {
        "total": 10, "success": 4, "failed": 4, "pending": 2, "failure_rate": 40.0,
    }

def test_error_code_summary():
    assert get_error_code_summary(DATA) == {"E1045": 2, "E2050": 1, "E3050": 1}