import pandas as pd

df = pd.read_csv("data/orders.csv")

df["sales"] = (
    df["quantity"]
    * df["unit_price"]
    * (1 - df["discount"])
)

df["total_cost"] = df["quantity"] * df["cost"]
df["gross_profit"] = df["sales"] - df["total_cost"]


def answer_question(question):
    if "退货率" in question and "渠道" in question:
        result = (
            df.groupby("channel")["returned"]
            .mean()
            .sort_values(ascending=False)
        )

        channel = result.index[0]
        rate = result.iloc[0]

        return f"退货率最高的渠道是{channel}，退货率为{rate:.2%}"

    if "销售额" in question and ("商品" in question or "产品" in question):
        result = (
            df.groupby("product_name")["sales"]
            .sum()
            .sort_values(ascending=False)
        )

        product = result.index[0]
        sales = result.iloc[0]

        return f"销售额最高的商品是{product}，销售额为{sales:,.2f}"

    if "毛利率" in question and ("商品" in question or "产品" in question):
        result = (
            df.groupby("product_name")
            .agg(
                sales=("sales", "sum"),
                gross_profit=("gross_profit", "sum"),
            )
        )

        result["gross_margin"] = (
            result["gross_profit"] / result["sales"]
        )

        product = result["gross_margin"].idxmax()
        margin = result.loc[product, "gross_margin"]

        return f"毛利率最高的商品是{product}，毛利率为{margin:.2%}"

    return "暂时无法回答这个问题，请尝试询问渠道退货率、商品销售额或商品毛利率。"


print("电商经营分析助手已启动")
print("输入 quit 退出")

while True:
    question = input("\n请输入问题：")

    if question.lower() == "quit":
        print("分析助手已退出")
        break

    print(answer_question(question))