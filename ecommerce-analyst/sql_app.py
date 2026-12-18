import io
import os
import re
import sqlite3

import pandas as pd
import streamlit as st
from openai import OpenAI


st.set_page_config(
    page_title="自然语言数据库分析"
)

app_password = st.secrets.get(
    "APP_PASSWORD",
    ""
)

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("电商数据分析系统")

    password = st.text_input(
        "请输入访问密码",
        type="password"
    )

    if st.button("登录"):
        if password == app_password:
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("密码错误")

    st.stop()

st.title("自然语言数据库分析助手")

st.caption(
    "用中文提问，系统自动生成 SQL 并查询电商数据库"
)


api_key = st.secrets.get(
    "OPENAI_API_KEY",
    os.getenv("OPENAI_API_KEY")
)

if not api_key:
    st.error("没有找到 OPENAI_API_KEY")
    st.stop()

client = OpenAI(api_key=api_key)

@st.cache_resource
def create_database(csv_bytes):
    orders = pd.read_csv(
        io.BytesIO(csv_bytes)
    )

    required_columns = [
        "order_id",
        "order_date",
        "region",
        "customer_id",
        "product_id",
        "product_name",
        "category",
        "quantity",
        "unit_price",
        "discount",
        "cost",
        "channel",
        "returned",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in orders.columns
    ]

    if missing_columns:
        raise ValueError(
            f"缺少字段：{missing_columns}"
        )

    connection = sqlite3.connect(
        ":memory:",
        check_same_thread=False
    )

    orders.to_sql(
        "orders",
        connection,
        if_exists="replace",
        index=False
    )

    return connection, len(orders)


uploaded_file = st.sidebar.file_uploader(
    "上传订单 CSV 文件",
    type=["csv"]
)

if uploaded_file is not None:
    csv_bytes = uploaded_file.getvalue()
    source_name = uploaded_file.name
else:
    default_csv = "data/orders.csv"

    if not os.path.exists(default_csv):
        st.sidebar.warning(
            "云端没有默认数据，请先上传 CSV 文件"
        )
        st.stop()

    with open(default_csv, "rb") as file:
        csv_bytes = file.read()

    source_name = "默认 orders.csv"

try:
    db_connection, row_count = create_database(csv_bytes)

    st.sidebar.success(
        f"当前数据：{source_name}"
    )

    st.sidebar.info(
        f"订单数量：{row_count:,}"
    )

except Exception as error:
    st.error("数据导入失败")
    st.exception(error)
    st.stop()

if "query_history" not in st.session_state:
    st.session_state.query_history = []


schema = """
数据库中有 orders 表。

字段：
order_id, order_date, region, customer_id,
product_id, product_name, category,
quantity, unit_price, discount, cost,
channel, returned

销售额：
quantity * unit_price * (1 - discount)

毛利润：
quantity * unit_price * (1 - discount) - quantity * cost
"""


def clean_sql(sql):
    sql = sql.strip()
    sql = sql.replace("```sql", "")
    sql = sql.replace("```", "")
    sql = sql.strip()
    sql = sql.rstrip(";")
    return sql.strip()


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
        "PRAGMA",
    ]

    for word in forbidden_words:
        if re.search(rf"\b{word}\b", upper_sql):
            raise ValueError(
                f"包含禁止操作：{word}"
            )

    if ";" in sql:
        raise ValueError(
            "不允许执行多条 SQL 语句"
        )

    if "--" in sql or "/*" in sql:
        raise ValueError(
            "不允许使用 SQL 注释"
        )

    return sql


def ensure_limit(sql, max_rows=100):
    has_limit = re.search(
        r"\bLIMIT\b",
        sql,
        re.IGNORECASE
    )

    if has_limit:
        return sql

    return f"{sql} LIMIT {max_rows}"


def generate_sql(question):
    response = client.responses.create(
        model="gpt-6.3-astra",
        instructions="""
你是 SQLite 专家。

根据数据库结构，将用户问题转换成 SQL。
只返回一条 SELECT 查询。
不要返回解释。
不要使用 Markdown 代码块。
最多返回 100 行。
""",
        input=f"""
{schema}

用户问题：
{question}
""",
    )

    return clean_sql(
        response.output_text
    )


def explain_result(
    question,
    sql,
    result
):
    response = client.responses.create(
        model="gpt-6.3-astra",
        instructions="""
你是电商经营分析师。

根据 SQL 查询结果回答用户问题。
先给结论，再给数据证据。
不能编造查询结果中没有的数据。
""",
        input=f"""
用户问题：
{question}

执行的 SQL：
{sql}

查询结果：
{result.to_string(index=False)}
""",
    )

    return response.output_text

def ensure_database():
    database_path = "data/ecommerce.db"
    csv_path = "data/orders.csv"

    if not os.path.exists(database_path):
        orders = pd.read_csv(csv_path)

        connection = sqlite3.connect(database_path)

        try:
            orders.to_sql(
                "orders",
                connection,
                if_exists="replace",
                index=False
            )
        finally:
            connection.close()

def run_query(question, connection):
    sql = generate_sql(question)
    sql = validate_sql(sql)
    sql = ensure_limit(sql)

    result = pd.read_sql_query(
        sql,
        connection
    )

    if result.empty:
        raise ValueError(
            "查询没有返回结果，请换一种问法"
        )

    answer = explain_result(
        question,
        sql,
        result
    )

    return sql, result, answer

if st.sidebar.button("退出登录"):
    st.session_state.authenticated = False
    st.rerun()

st.sidebar.header("快捷操作")


if st.sidebar.button("清空查询历史"):
    st.session_state.query_history = []
    st.rerun()


st.sidebar.subheader("示例问题")

st.sidebar.write(
    "哪个地区销售额最高？"
)

st.sidebar.write(
    "哪个渠道退货率最高？"
)

st.sidebar.write(
    "销售额最高的五个商品是什么？"
)

st.sidebar.write(
    "各月份销售额是多少？"
)


question = st.text_input(
    "请输入问题",
    placeholder="例如：哪个地区销售额最高？",
)


if st.button("开始查询") and question:
    try:
        with st.spinner(
            "正在生成 SQL 并查询数据库..."
        ):
            sql, result, answer = run_query(
                question,
                db_connection
            )

        st.subheader("生成的 SQL")
        st.code(
            sql,
            language="sql"
        )

        st.subheader("查询结果")
        st.dataframe(result)

        st.download_button(
            label="下载查询结果 CSV",
            data=result.to_csv(
                index=False,
                encoding="utf-8-sig",
            ),
            file_name="query_result.csv",
            mime="text/csv",
        )

        numeric_columns = (
            result
            .select_dtypes(include="number")
            .columns
            .tolist()
        )

        label_columns = (
            result
            .select_dtypes(exclude="number")
            .columns
            .tolist()
        )

        if numeric_columns and label_columns:
            st.subheader("结果可视化")

            label_column = st.selectbox(
                "选择分类字段",
                label_columns,
            )

            metric_column = st.selectbox(
                "选择指标字段",
                numeric_columns,
            )

            chart_data = result.set_index(
                label_column
            )[[metric_column]]

            st.bar_chart(chart_data)

        st.subheader("分析结果")
        st.write(answer)

        st.session_state.query_history.append(
            {
                "question": question,
                "sql": sql,
                "answer": answer,
            }
        )

    except Exception as error:
        st.error("查询失败")
        st.exception(error)


if st.session_state.query_history:
    st.divider()
    st.subheader("查询历史")

    history_items = reversed(
        st.session_state.query_history
    )

    for index, item in enumerate(
        history_items,
        start=1,
    ):
        title = (
            f"{index}. "
            f"{item['question']}"
        )

        with st.expander(title):
            st.code(
                item["sql"],
                language="sql",
            )

            st.write(
                item["answer"]
            )