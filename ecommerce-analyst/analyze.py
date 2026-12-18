import pandas as pd

# 读取数据
df = pd.read_csv("data/orders.csv")

# 日期转换
df["order_date"] = pd.to_datetime(df["order_date"])

# 计算核心指标
df["sales"] = df["quantity"] * df["unit_price"] * (1 - df["discount"])
df["total_cost"] = df["quantity"] * df["cost"]
df["gross_profit"] = df["sales"] - df["total_cost"]

total_sales = df["sales"].sum()
order_count = df["order_id"].nunique()
total_quantity = df["quantity"].sum()
gross_profit = df["gross_profit"].sum()
average_order_value = total_sales / order_count
gross_margin = gross_profit / total_sales
return_rate = df["returned"].mean()

print("===== 整体经营指标 =====")
print(f"销售额：{total_sales:,.2f}")
print(f"订单数：{order_count:,}")
print(f"商品销量：{total_quantity:,}")
print(f"客单价：{average_order_value:,.2f}")
print(f"毛利：{gross_profit:,.2f}")
print(f"毛利率：{gross_margin:.2%}")
print(f"退货率：{return_rate:.2%}")

print("\n===== 各地区销售额 =====")
region_summary = (
    df.groupby("region", as_index=False)
      .agg(
          sales=("sales", "sum"),
          orders=("order_id", "nunique"),
          gross_profit=("gross_profit", "sum"),
          return_rate=("returned", "mean"),
      )
)

region_summary["gross_margin"] = (
    region_summary["gross_profit"] / region_summary["sales"]
)

print(region_summary.sort_values("sales", ascending=False).to_string(index=False))

import os
import matplotlib.pyplot as plt

# 按月份汇总
df["month"] = df["order_date"].dt.to_period("M").astype(str)

monthly_summary = (
    df.groupby("month", as_index=False)
      .agg(
          sales=("sales", "sum"),
          orders=("order_id", "nunique"),
          gross_profit=("gross_profit", "sum"),
          return_rate=("returned", "mean"),
      )
)

monthly_summary["gross_margin"] = (
    monthly_summary["gross_profit"] / monthly_summary["sales"]
)

# 创建报告目录
os.makedirs("reports", exist_ok=True)

# 保存月度汇总表
monthly_summary.to_csv(
    "reports/monthly_summary.csv",
    index=False,
    encoding="utf-8-sig"
)

# 绘制销售额趋势图
plt.figure(figsize=(12, 6))
plt.plot(
    monthly_summary["month"],
    monthly_summary["sales"],
    marker="o"
)

plt.title("Monthly Sales Trend")
plt.xlabel("Month")
plt.ylabel("Sales")
plt.xticks(rotation=45)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("reports/monthly_sales.png", dpi=150)
plt.show()

print("\n月度分析已完成")
print(monthly_summary.to_string(index=False))

print("\n===== 各渠道分析 =====")

channel_summary = (
    df.groupby("channel", as_index=False)
      .agg(
          sales=("sales", "sum"),
          orders=("order_id", "nunique"),
          gross_profit=("gross_profit", "sum"),
          return_rate=("returned", "mean"),
      )
)

channel_summary["gross_margin"] = (
    channel_summary["gross_profit"] / channel_summary["sales"]
)

channel_summary["average_order_value"] = (
    channel_summary["sales"] / channel_summary["orders"]
)

print(
    channel_summary
    .sort_values("return_rate", ascending=False)
    .to_string(index=False)
)

print("\n===== 各商品分析 =====")

product_summary = (
    df.groupby(["product_id", "product_name"], as_index=False)
      .agg(
          sales=("sales", "sum"),
          quantity=("quantity", "sum"),
          orders=("order_id", "nunique"),
          gross_profit=("gross_profit", "sum"),
          return_rate=("returned", "mean"),
      )
)

product_summary["gross_margin"] = (
    product_summary["gross_profit"] / product_summary["sales"]
)

print(
    product_summary
    .sort_values("sales", ascending=False)
    .to_string(index=False)
)

print("\n===== 自动经营诊断 =====")

highest_return_channel = channel_summary.loc[
    channel_summary["return_rate"].idxmax()
]

top_sales_product = product_summary.loc[
    product_summary["sales"].idxmax()
]

top_margin_product = product_summary.loc[
    product_summary["gross_margin"].idxmax()
]

print(
    f"退货率最高的渠道是：{highest_return_channel['channel']}，"
    f"退货率为 {highest_return_channel['return_rate']:.2%}"
)

print(
    f"销售额最高的商品是：{top_sales_product['product_name']}，"
    f"销售额为 {top_sales_product['sales']:,.2f}"
)

print(
    f"毛利率最高的商品是：{top_margin_product['product_name']}，"
    f"毛利率为 {top_margin_product['gross_margin']:.2%}"
)

if highest_return_channel["return_rate"] > 0.08:
    print("建议：重点检查该渠道的投放人群、商品描述和售后问题。")

if top_margin_product["gross_margin"] > 0.50:
    print("建议：考虑增加高毛利商品的曝光和营销预算。")

