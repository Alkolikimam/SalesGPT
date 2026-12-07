import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise RuntimeError("OPENAI_API_KEY .env icinde bulunamadi.")

client = OpenAI(api_key=api_key)

models = client.models.list()

print()
print("==============================")
print("OPENAI GPT MODELLERI")
print("==============================")
print()

model_ids = sorted(
    model.id
    for model in models.data
    if "gpt" in model.id.lower()
)

for model_id in model_ids:
    print(model_id)

print()
print("Toplam:", len(model_ids))