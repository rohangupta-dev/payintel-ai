import pytest

from payintel_ai.payment_service import (
    load_transactions, get_transaction, get_failed_transactions,
    get_payment_statistics, get_error_code_summary,
)

DATA = "data/transactions.csv"

def test_load_transactions():
    assert len(load_transactions(DATA)) == 26

def test_get_transaction_found():
    tx = get_transaction(DATA, "TX1002")
    assert tx["status"] == "FAILED"
    assert tx["error_code"] == "E1045"

def test_get_transaction_not_found():
    assert get_transaction(DATA, "TX9999") is None

def test_get_failed_transactions():
    ids = [t["transaction_id"] for t in get_failed_transactions(DATA)]
    assert ids == ["TX1002", "TX1004", "TX1006", "TX1010", "TX1011", "TX1012",
                   "TX1018", "TX1020", "TX1021", "TX1023", "TX1026"]

def test_payment_statistics():
    # 26 rows: 8 SUCCESS, 11 FAILED, 4 PENDING, 2 HELD, 1 RETURNED
    stats = get_payment_statistics(DATA)
    assert {k: stats[k] for k in ("total", "success", "failed", "pending")} == {
        "total": 26, "success": 8, "failed": 11, "pending": 4,
    }
    assert stats["failure_rate"] == pytest.approx(11 / 26 * 100)

def test_error_code_summary():
    assert get_error_code_summary(DATA) == {
        "E1045": 5, "E2050": 2, "E3050": 1, "E4010": 1, "E5001": 1, "E6020": 1,
        "E7003": 1, "E8100": 1, "E9050": 1, "E6100": 1,
    }