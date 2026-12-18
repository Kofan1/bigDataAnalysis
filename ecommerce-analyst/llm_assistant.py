import os
import pandas as pd
from openai import OpenAI

if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("没有找到 OPENAI_API_KEY")

client = OpenAI()
MODEL = "gpt-5.6-luna"

df = pd.read_csv("data/orders.csv")

df["sales"] = (
    df["quantity"]
    * df["unit_price"]
    * (1 - df["discount"])
)

df["total_cost"] = df["quantity"] * df["cost"]
df["gross_profit"] = df["sales"] - df["total_cost"]

channel_summary = (
    df.groupby("channel")
      .agg(
          sales=("sales", "sum"),
          orders=("order_id", "nunique"),
          return_rate=("returned", "mean"),
          gross_profit=("gross_profit", "sum"),
      )
)

channel_summary["gross_margin"] = (
    channel_summary["gross_profit"]
    / channel_summary["sales"]
)

product_summary = (
    df.groupby("product_name")
      .agg(
          sales=("sales", "sum"),
          quantity=("quantity", "sum"),
          return_rate=("returned", "mean"),
          gross_profit=("gross_profit", "sum"),
      )
)

product_summary["gross_margin"] = (
    product_summary["gross_profit"]
    / product_summary["sales"]
)

data_context = f"""
这是 2025 年电商经营汇总数据。

渠道汇总：
{channel_summary.round(4).to_string()}

商品汇总：
{product_summary.round(4).to_string()}
"""

instructions = """
你是一个电商经营分析助手。

请根据提供的汇总数据回答问题：
1. 不要编造数据。
2. 涉及数字时，引用具体指标。
3. 先给结论，再给证据。
4. 最后给出可执行建议。
5. 如果数据不足以回答，要明确说明。
"""

print("大模型电商分析助手已启动")
print("输入 quit 退出")

while True:
    question = input("\n请输入经营问题：")

    if question.lower() == "quit":
        break

    response = client.responses.create(
        model=MODEL,
        instructions=instructions,
        input=f"""
{data_context}

用户问题：
{question}
""",
    )

    print("\n分析结果：")
    print(response.output_text)