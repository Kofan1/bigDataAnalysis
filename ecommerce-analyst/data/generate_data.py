from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path


SEED = 20251217
ORDER_COUNT = 20_000
START_DATE = date(2025, 1, 1)

REGIONS = {
    "华东": 0.32,
    "华南": 0.25,
    "华北": 0.23,
    "西部": 0.20,
}

CHANNELS = {
    "自然流量": 0.35,
    "广告投放": 0.25,
    "直播": 0.25,
    "合作伙伴": 0.15,
}

PRODUCTS = [
    ("P001", "无线耳机", "数码", 299, 145),
    ("P002", "智能手表", "数码", 699, 360),
    ("P003", "移动电源", "数码", 129, 58),
    ("P004", "咖啡机", "家电", 899, 510),
    ("P005", "空气炸锅", "家电", 459, 245),
    ("P006", "瑜伽垫", "运动", 159, 65),
    ("P007", "跑步鞋", "运动", 399, 190),
    ("P008", "保温杯", "家居", 89, 31),
    ("P009", "床上四件套", "家居", 329, 155),
    ("P010", "护肤套装", "美妆", 269, 112),
]


def weighted_choice(weights: dict[str, float]) -> str:
    values = list(weights)
    return random.choices(values, weights=[weights[v] for v in values], k=1)[0]


def make_row(index: int) -> dict[str, object]:
    order_date = START_DATE + timedelta(days=random.randrange(365))
    month = order_date.month
    region = weighted_choice(REGIONS)
    channel = weighted_choice(CHANNELS)
    product_id, product_name, category, unit_price, cost = random.choice(PRODUCTS)

    # 设置几个可被后续分析发现的业务模式：
    # 华东在下半年增长；无线耳机在 8 月后下滑；广告投放退货率偏高。
    seasonality = 1 + 0.12 * ((month - 1) / 11)
    if region == "华东" and month >= 7:
        seasonality *= 1.18
    if product_id == "P001" and month >= 8:
        seasonality *= 0.58

    quantity = max(1, min(5, int(random.expovariate(1 / (1.2 * seasonality))) + 1))
    discount = round(random.uniform(0, 0.18), 2)
    if channel == "直播":
        discount = round(random.uniform(0.08, 0.28), 2)

    returned_probability = 0.035
    if channel == "广告投放":
        returned_probability += 0.07
    if product_id == "P001" and month >= 8:
        returned_probability += 0.04
    returned = 1 if random.random() < returned_probability else 0

    return {
        "order_id": f"O{index:06d}",
        "order_date": order_date.isoformat(),
        "region": region,
        "customer_id": f"C{random.randint(1, 5000):05d}",
        "product_id": product_id,
        "product_name": product_name,
        "category": category,
        "quantity": quantity,
        "unit_price": unit_price,
        "discount": discount,
        "cost": cost,
        "channel": channel,
        "returned": returned,
    }


def main() -> None:
    random.seed(SEED)
    output_path = Path(__file__).with_name("orders.csv")
    fieldnames = [
        "order_id", "order_date", "region", "customer_id", "product_id",
        "product_name", "category", "quantity", "unit_price", "discount",
        "cost", "channel", "returned",
    ]
    with output_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(make_row(i) for i in range(1, ORDER_COUNT + 1))
    print(f"Generated {ORDER_COUNT:,} orders: {output_path}")


if __name__ == "__main__":
    main()

