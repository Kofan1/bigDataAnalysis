import os
import re
import sqlite3
import pandas as pd
from openai import OpenAI

if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("没有找到 OPENAI_API_KEY")

client = OpenAI()
DB_PATH = "data/ecommerce.db"

SCHEMA = """
orders 表字段：

order_id      订单编号
order_date    订单日期
region        地区
customer_id   客户编号
product_id    商品编号
product_name  商品名称
category      商品类别
quantity      数量
unit_price    单价
discount      折扣
cost          成本
channel       渠道
returned      是否退货，1表示退货，0表示未退货

销售额计算方式：
quantity * unit_price * (1 - discount)

毛利润计算方式：
quantity * unit_price * (1 - discount) - quantity * cost
"""

def clean_sql(sql):
    sql = sql.strip()
    sql = sql.replace("```sql", "")
    sql = sql.replace("```", "")
    sql = sql.strip().rstrip(";").strip()
    return sql


def validate_sql(sql):
    upper_sql = sql.upper().strip()

    if not upper_sql.startswith("SELECT"):
        raise ValueError("只允许执行 SELECT 查询")

    forbidden_words = [
        "DROP",
        "DELETE",
        "UPDATE",
        "INSERT",
        "ALTER",
        "CREATE",
        "ATTACH",
        "DETACH",
        "PRAGMA"
    ]

    for word in forbidden_words:
        if re.search(rf"\b{word}\b", upper_sql):
            raise ValueError(f"查询包含禁止操作：{word}")

    if ";" in sql:
        raise ValueError("暂不允许多条 SQL 语句")

    return sql


def generate_sql(question):
    response = client.responses.create(
        model="gpt-6.3-astra",
        instructions="""
你是一个 SQL 专家。
根据表结构把用户问题转换成 SQLite SELECT 查询。
只返回 SQL，不要返回解释，不要使用 Markdown 代码块。
销售额必须使用：
quantity * unit_price * (1 - discount)
最多返回 100 行。
""",
        input=f"""
{SCHEMA}

用户问题：
{question}
"""
    )

    return clean_sql(response.output_text)


def answer_question(question):
    sql = generate_sql(question)
    validate_sql(sql)

    print("\n生成的 SQL：")
    print(sql)

    connection = sqlite3.connect(DB_PATH)
    result = pd.read_sql_query(sql, connection)
    connection.close()

    response = client.responses.create(
        model="gpt-6.3-astra",
        instructions="""
你是电商数据分析师。
根据 SQL 查询结果回答用户问题。
先给结论，再给关键数据。
不要编造查询结果中没有的数据。
""",
        input=f"""
用户问题：
{question}

SQL 查询结果：
{result.to_string(index=False)}
"""
    )

    return response.output_text


print("自然语言数据库分析助手已启动")
print("输入 quit 退出")

while True:
    question = input("\n请输入问题：")

    if question.lower() == "quit":
        break

    try:
        print("\n分析结果：")
        print(answer_question(question))
    except Exception as error:
        print(f"\n查询失败：{error}")