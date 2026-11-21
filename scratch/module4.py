import pandas as pd
import numpy as np

df = pd.read_csv("data/transactions.csv")    # df = "DataFrame" = a table

print(df.head(3))                             # first 3 rows (like SELECT ... LIMIT 3)
print(df.shape)                               # (rows, columns)

failed = df[df["status"] == "FAILED"]         # WHERE status = 'FAILED'
print(failed[["transaction_id", "error_code"]])

print(df["status"].value_counts())            # GROUP BY status, COUNT(*)
print(df["amount"].sum())                     # SUM(amount)
print(df.groupby("status")["amount"].sum())   # SUM(amount) GROUP BY status
print(df["error_code"].isna().sum())          # how many rows have NO error code

# NumPy: maths on vectors (preview of Day 5 embeddings)
a = np.array([0.2, 0.5, 0.8])
b = np.array([0.3, 0.4, 0.7])
print(np.dot(a, b))                           # dot product: how "aligned" two vectors are


total = len(df)                    # rows in the full table → 10
failed_count = len(failed)         # rows in the filtered table → 4
failure_rate = failed_count / total * 100
print(f"Failure rate: {failure_rate}%")