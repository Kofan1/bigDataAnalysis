import pandas as pd

df = pd.read_csv("data/orders.csv")
df["order_date"] = pd.to_datetime(df["order_date"])

df["sales"] = (
    df["quantity"]
    * df["unit_price"]
    * (1 - df["discount"])
)

df["total_cost"] = df["quantity"] * df["cost"]
df["gross_profit"] = df["sales"] - df["total_cost"]

print("===== 评测基准答案 =====")

# 1. 销售额最高地区
region_sales = df.groupby("region")["sales"].sum()
print(
    f"1. 销售额最高地区：{region_sales.idxmax()}，"
    f"{region_sales.max():,.2f}"
)

# 2. 退货率最高渠道
channel_return_rate = df.groupby("channel")["returned"].mean()
print(
    f"2. 退货率最高渠道：{channel_return_rate.idxmax()}，"
    f"{channel_return_rate.max():.2%}"
)

# 3. 毛利率最高商品
product_summary = (
    df.groupby("product_name")
      .agg(
          sales=("sales", "sum"),
          gross_profit=("gross_profit", "sum")
      )
)

product_summary["gross_margin"] = (
    product_summary["gross_profit"]
    / product_summary["sales"]
)

print(
    f"3. 毛利率最高商品：{product_summary['gross_margin'].idxmax()}，"
    f"{product_summary['gross_margin'].max():.2%}"
)

# 4. 月度销售额最高月份
monthly_sales = (
    df.assign(
        month=df["order_date"].dt.to_period("M").astype(str)
    )
    .groupby("month")["sales"]
    .sum()
)

print(
    f"4. 销售额最高月份：{monthly_sales.idxmax()}，"
    f"{monthly_sales.max():,.2f}"
)

# 5. 华东最近三个月趋势
east_china = df[df["region"] == "华东"].copy()

east_monthly = (
    east_china.assign(
        month=east_china["order_date"]
        .dt.to_period("M")
        .astype(str)
    )
    .groupby("month")
    .agg(
        sales=("sales", "sum"),
        orders=("order_id", "nunique"),
        return_rate=("returned", "mean")
    )
)

print("\n5. 华东最近三个月：")
print(east_monthly.tail(3).round(4).to_string())