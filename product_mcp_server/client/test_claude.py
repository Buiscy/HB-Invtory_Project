import os

import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
model = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")

response = client.messages.create(
    model=model,
    max_tokens=100,
    messages=[{"role": "user", "content": "Say hello in one short sentence."}],
)

print("Model:", model)
print("Answer:", response.content[0].text)
print("Tokens used:", response.usage.input_tokens, "in /", response.usage.output_tokens, "out")