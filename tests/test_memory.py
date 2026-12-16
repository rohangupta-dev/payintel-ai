"""Long-term memory: LangGraph store with namespaces, persisted across restarts."""

from payintel_ai.agent import memory


def test_save_and_search(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", str(tmp_path / "m.jsonl"))
    memory.save("TX1002", "Timeout, but the payment settled (ACSC)", "Late acknowledgement")
    hits = memory.search("timeout settled")
    assert hits and hits[0]["transaction_id"] == "TX1002"


def test_namespaces_keep_teams_apart(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", str(tmp_path / "m.jsonl"))
    memory.save("TX1002", "Timeout, settled", "Late ack", namespace=("payments-ops", "client-A"))
    assert memory.search("timeout settled", namespace=("payments-ops", "client-A"))
    assert memory.search("timeout settled", namespace=("payments-ops", "client-B")) == []


def test_memory_survives_a_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", str(tmp_path / "m.jsonl"))
    memory.save("TX1050", "Rejected by beneficiary bank", "Closed account")
    monkeypatch.setattr(memory, "_store", None)  # simulate a new process
    assert memory.search("rejected beneficiary")[0]["transaction_id"] == "TX1050"


def test_latest_investigation_of_a_transaction_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", str(tmp_path / "m.jsonl"))
    memory.save("TX1002", "Timeout, status unknown", "Unknown")
    memory.save("TX1002", "Timeout, settled after all", "Late acknowledgement")
    hits = memory.search("timeout")
    assert len(hits) == 1 and hits[0]["root_cause"] == "Late acknowledgement"
