import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.assistant import clean_sql, validate_sql, run_sql

passed = 0
failed = 0

def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print("PASS:", name)
    else:
        failed += 1
        print("FAIL:", name)

# 1. Safe queries must be allowed
check("simple SELECT is allowed", validate_sql("SELECT * FROM orders")[0])
check("WITH query is allowed", validate_sql("WITH a AS (SELECT 1) SELECT * FROM a")[0])

# 2. Dangerous queries must be blocked
check("DROP is blocked", not validate_sql("DROP TABLE orders")[0])
check("DELETE is blocked", not validate_sql("DELETE FROM orders")[0])
check("UPDATE is blocked", not validate_sql("UPDATE orders SET profit = 0")[0])
check("two statements are blocked", not validate_sql("SELECT 1; DROP TABLE orders")[0])
check("hidden keyword in a SELECT is blocked",
      not validate_sql("SELECT * FROM orders WHERE 1=1 AND delete = 1")[0])

# 3. The cleaner removes markdown fences
check("clean_sql removes code fences",
      clean_sql("```sql\nSELECT 1;\n```") == "SELECT 1")

# 4. Read-only mode: even a write command must fail at the database level
try:
    run_sql("DELETE FROM orders")
    check("database is read-only", False)
except Exception:
    check("database is read-only", True)

# 5. The data is still intact
rows = run_sql("SELECT COUNT(*) AS n FROM orders")["n"][0]
check("orders table still has 9994 rows", rows == 9994)

print(f"\n{passed} passed, {failed} failed")