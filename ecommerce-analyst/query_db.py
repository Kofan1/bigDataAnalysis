import sqlite3
import pandas as pd

connection = sqlite3.connect("data/ecommerce.db")

sql = """
SELECT
    region,
    COUNT(*) AS orders,
    SUM(quantity * unit_price * (1 - discount)) AS sales
FROM orders
GROUP BY region
ORDER BY sales DESC
"""

result = pd.read_sql_query(sql, connection)

connection.close()

print(result.to_string(index=False))