from app.tokens import count_tokens
from app.usage import today_usage

LIMIT = 8000

messages = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Summarise the plot of Dune in 3 sentences."},
]
n = count_tokens(messages)
print(f"count_tokens(messages) = {n}")

if n > LIMIT:
    print(f"REFUSED: request of {n} tokens exceeds limit {LIMIT}")
else:
    print("allowed")

print("today:", today_usage())