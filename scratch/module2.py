# 1. dict = HashMap
payment = {"id": "TX1002", "amount": 2500, "currency": "NOK", "status": "FAILED", "error_code": "E1045"}
print(payment["status"])            # FAILED
print(payment.get("reason"))        # None  (safe lookup, like map.get())

# 2. list = ArrayList
payments = [
    {"id": "TX1001", "amount": 1500, "status": "SUCCESS"},
    {"id": "TX1002", "amount": 2500, "status": "FAILED"},
    {"id": "TX1003", "amount": 700,  "status": "PENDING"},
    {"id": "TX1004", "amount": 900,  "status": "FAILED"}
]

# 3. for loop + f-string
for p in payments:
    print(f"{p['id']}: {p['status']} ({p['amount']} NOK)")

# 4. function with type hints
def is_failed(p: dict) -> bool:
    return p["status"] == "FAILED"

# 5. list comprehension = stream().filter().map().collect()
failed_ids = [p["id"] for p in payments if is_failed(p)]
print(failed_ids)                   # ['TX1002']

# 6. exceptions = try/catch
try:
    print(payment["missing_key"])
except KeyError as e:
    print(f"No such field: {e}")

# 7. Count number of status's in payments
def count_by_status(payments: list[dict]) -> dict[str, int]:
    counts = {}
    for p in payments:
        status = p["status"]                          # blank 1
        counts[status] = counts.get(status, 0) + 1
    return counts                                     # blank 2

print(count_by_status(payments))


# 7. Count number of status's in payments using Counter
from collections import Counter
print(Counter(p["status"] for p in payments))
# Counter({'SUCCESS': 1, 'FAILED': 1, 'PENDING': 1})

# 7. Count number of status's in payments using pandas
import pandas as pd
print(pd.DataFrame(payments)["status"].value_counts())


print(dict(Counter(p["status"] for p in payments)))

print(pd.DataFrame(payments)["status"].value_counts().to_dict())