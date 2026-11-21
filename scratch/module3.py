import json
import requests

payment = {"id": "TX1002", "amount": 2500, "status": "FAILED", "error_code": None}

# 1. dict -> JSON text   (Jackson: writeValueAsString)
text = json.dumps(payment, indent=2)
print(text)

# 2. JSON text -> dict   (Jackson: readValue)
back = json.loads(text)
print(back["status"], type(back))

# 3. Write to a file and read it back
with open("data/payment.json", "w") as f:
    json.dump(payment, f, indent=2)

with open("data/payment.json") as f:
    loaded = json.load(f)
print("from file:", loaded["id"])

# 4. Call a REST API safely
try:
    r = requests.get("https://jsonplaceholder.typicode.com/posts/1", timeout=10)
    r.raise_for_status()                 # throw if HTTP 4xx/5xx
    data = r.json()                      # response body -> dict
    print("API title:", data["title"])
except requests.RequestException as e:
    print(f"API call failed: {e}")


print(type(text))       # <class 'str'>   ← the JSON text from json.dumps
print(type(back))       # <class 'dict'>  ← after json.loads
print(type(2500))       # <class 'int'>
print(type(None))       # <class 'NoneType'>



def save_payments(payments: list[dict], path: str) -> None:
    with open(path, "w") as f:
        json.dump(payments, f, indent=2)

def load_payments(path: str) -> list[dict]:
    with open(path) as f:
        loaded = json.load(f)
    return loaded

payments = [
    {"id": "TX1001", "amount": 1500, "status": "SUCCESS"},
    {"id": "TX1002", "amount": 2500, "status": "FAILED"},
]
save_payments(payments, "data/payments.json")
print(load_payments("data/payments.json"))