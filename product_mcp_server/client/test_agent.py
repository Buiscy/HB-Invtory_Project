import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_service.agent import answer_question  # noqa: E402

logging.basicConfig(level=logging.WARNING)
logging.getLogger("hbntory.agent").setLevel(logging.INFO)

QUESTIONS = [
    "Tell me about the Holberton Student Laptop.",                           # product details
    "Where can I get the 8-Port Managed Switch?",                            # where available
    "What products does the stone branch have?",                             # branch stock
    "I need 2 27 inch lab monitors and 2 24 inch compact monitors. Where should I go?",  # shopping list
    "Do you have the UltraMega Gaming Phone X?",                             # product that doesn't exist
    "What's the weather like today?",                                        # out of scope
]


async def main():
    total_in = total_out = 0
    for number, question in enumerate(QUESTIONS, start=1):
        print(f"\n{'=' * 70}\n{number}. Q: {question}")
        result = await answer_question(question)
        print(f"\nA: {result['answer']}")
        print("\nTools used:", [call["tool"] for call in result["tool_calls"]] or "none")
        print("Tokens:", result["usage"])
        total_in += result["usage"]["input_tokens"]
        total_out += result["usage"]["output_tokens"]

    cost = total_in * 0.10 / 1_000_000 + total_out * 0.50 / 1_000_000
    print(f"\n{'=' * 70}\nTotal tokens: {total_in} in / {total_out} out  (~${cost:.4f} on Haiku 5.5)")


asyncio.run(main())