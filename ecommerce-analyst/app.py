import os
import pandas as pd
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="电商经营分析助手")

st.title("电商经营分析助手")

df = pd.read_csv("data/orders.csv")

st.sidebar.header("分析筛选")

region_options = ["全部"] + sorted(df["region"].unique().tolist())
channel_options = ["全部"] + sorted(df["channel"].unique().tolist())

selected_region = st.sidebar.selectbox(
    "选择地区",
    region_options
)

selected_channel = st.sidebar.selectbox(
    "选择渠道",
    channel_options
)

if selected_region != "全部":
    df = df[df["region"] == selected_region].copy()

if selected_channel != "全部":
    df = df[df["channel"] == selected_channel].copy()

st.sidebar.write(f"当前数据量：{len(df):,} 条订单")

df["sales"] = (
    df["quantity"]
    * df["unit_price"]
    * (1 - df["discount"])
)

df["total_cost"] = df["quantity"] * df["cost"]
df["gross_profit"] = df["sales"] - df["total_cost"]

df["order_date"] = pd.to_datetime(df["order_date"])

total_sales = df["sales"].sum()
total_orders = df["order_id"].nunique()
average_order_value = total_sales / total_orders
return_rate = df["returned"].mean()

st.subheader("核心经营指标")

col1, col2, col3, col4 = st.columns(4)

col1.metric("销售额", f"{total_sales:,.2f}")
col2.metric("订单数", f"{total_orders:,}")
col3.metric("客单价", f"{average_order_value:,.2f}")
col4.metric("退货率", f"{return_rate:.2%}")

monthly_sales = (
    df.assign(month=df["order_date"].dt.to_period("M").astype(str))
      .groupby("month")["sales"]
      .sum()
)

st.subheader("月度销售趋势")
st.line_chart(monthly_sales)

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

region_summary = (
    df.groupby("region")
      .agg(
          sales=("sales", "sum"),
          orders=("order_id", "nunique"),
          return_rate=("returned", "mean"),
          gross_profit=("gross_profit", "sum"),
      )
)

region_summary["gross_margin"] = (
    region_summary["gross_profit"]
    / region_summary["sales"]
)

monthly_summary = (
    df.assign(
        month=df["order_date"].dt.to_period("M").astype(str)
    )
    .groupby("month")
    .agg(
        sales=("sales", "sum"),
        orders=("order_id", "nunique"),
        return_rate=("returned", "mean"),
    )
)

region_monthly_summary = (
    df.assign(
        month=df["order_date"].dt.to_period("M").astype(str)
    )
    .groupby(["region", "month"])
    .agg(
        sales=("sales", "sum"),
        orders=("order_id", "nunique"),
        returned_orders=("returned", "sum"),
    )
)

region_monthly_summary["return_rate"] = (
    region_monthly_summary["returned_orders"]
    / region_monthly_summary["orders"]
)

st.subheader("自动经营提醒")

# 月度销售变化
monthly_change = monthly_sales.pct_change()

latest_month = monthly_sales.index[-1]
latest_change = monthly_change.iloc[-1]

if latest_change < -0.10:
    st.warning(
        f"{latest_month} 月销售额环比下降 "
        f"{abs(latest_change):.2%}，建议检查商品、渠道和促销活动。"
    )
else:
    st.success(
        f"{latest_month} 月销售额环比变化为 "
        f"{latest_change:.2%}，暂未发现明显销售下滑。"
    )

# 渠道退货率异常
overall_return_rate = df["returned"].mean()
high_return_channels = channel_summary[
    channel_summary["return_rate"] > overall_return_rate * 1.5
]

if len(high_return_channels) > 0:
    for channel, row in high_return_channels.iterrows():
        st.warning(
            f"{channel} 渠道退货率为 {row['return_rate']:.2%}，"
            f"明显高于整体退货率 {overall_return_rate:.2%}。"
        )
# 商品近期销售变化
product_monthly = (
    df.assign(
        month=df["order_date"].dt.to_period("M").astype(str)
    )
    .groupby(["month", "product_name"])["sales"]
    .sum()
    .unstack(fill_value=0)
)

if len(product_monthly) >= 6:
    previous_three_months = product_monthly.iloc[-6:-3].mean()
    recent_three_months = product_monthly.iloc[-3:].mean()

    product_change = (
        (recent_three_months - previous_three_months)
        / previous_three_months
    ).sort_values()

    declining_products = product_change[
        product_change < -0.15
    ]

    for product, change in declining_products.items():
        st.warning(
            f"{product} 最近三个月销售额较此前三个月下降 "
            f"{abs(change):.2%}，建议重点检查。"
        )

st.subheader("渠道概览")
st.dataframe(channel_summary.style.format("{:.2f}"))

st.subheader("商品概览")
st.dataframe(product_summary.style.format("{:.2f}"))

st.subheader("下载分析数据")

st.download_button(
    label="下载渠道分析 CSV",
    data=channel_summary.to_csv(
        encoding="utf-8-sig"
    ),
    file_name="channel_summary.csv",
    mime="text/csv"
)

st.download_button(
    label="下载商品分析 CSV",
    data=product_summary.to_csv(
        encoding="utf-8-sig"
    ),
    file_name="product_summary.csv",
    mime="text/csv"
)

question = st.text_input(
    "请输入经营问题",
    placeholder="例如：哪个渠道表现最差？"
)

if st.button("开始分析") and question:
    client = OpenAI()

    data_context = f"""
渠道汇总：
{channel_summary.round(4).to_string()}

商品汇总：
{product_summary.round(4).to_string()}

地区汇总：
{region_summary.round(4).to_string()}

月度汇总：
{monthly_summary.round(4).to_string()}

地区月度汇总：
{region_monthly_summary.round(4).to_string()}
"""

    response = client.responses.create(
        model="gpt-6.3-astra",
        instructions="""
你是专业的电商经营分析师。

请严格遵守以下规则：

1. 先输出核心结论，再输出数据分析，最后输出建议。
2. 所有数字必须来自提供的数据，禁止编造。
3. 涉及环比时，明确比较月份和计算方向。
4. 区分销售额、订单量、客单价、毛利率和退货率。
5. 事实和推测必须分开表达。
6. 数据不足时，明确说明“当前数据无法判断”。
7. 不要把全国数据当成某个地区的数据。
8. 建议必须对应具体数据问题。
9. 如果发现趋势变化，要说明变化幅度。
10. 输出使用清晰的中文标题、表格和项目符号。
""",
        input=f"""
{data_context}

用户问题：
{question}
"""
    )

    st.subheader("分析结果")
    st.write(response.output_text)

    report = f"""# 电商经营分析报告

## 筛选条件

地区：{selected_region}
渠道：{selected_channel}

## 大模型分析结果

{response.output_text}
"""

    st.download_button(
        label="下载经营分析报告",
        data=report,
        file_name="business_analysis_report.md",
        mime="text/markdown"
    )