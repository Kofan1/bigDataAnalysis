import sqlite3
import pandas as pd

csv_path = "data/orders.csv"
db_path = "data/ecommerce.db"

df = pd.read_csv(csv_path)

connection = sqlite3.connect(db_path)

df.to_sql(
    "orders",
    connection,
    if_exists="replace",
    index=False
)

connection.close()

print(f"数据库已创建：{db_path}")
print(f"写入订单数：{len(df):,}")