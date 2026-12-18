import os
from openai import OpenAI

if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("没有找到 OPENAI_API_KEY")

client = OpenAI()

response = client.responses.create(
    model="gpt-6.3-astra",
    input="请用一句话解释什么是电商客单价。"
)

print(response.output_text)