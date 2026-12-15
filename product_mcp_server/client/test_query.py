import sys

import httpx

URL = "http://127.0.0.1:5002/api/v1/query"

TESTS = [
    ("product details", {"question": "What is the price of the 27 inch Lab Monitor?"}),
    ("where available", {"question": "Which branches have the Holberton Student Laptop 14?"}),
    ("branch stock", {"question": "What does the holb branch have in stock?"}),
    ("shopping list", {"question": "Can one branch give me 2 Student Laptop 14s and 2 27 inch Lab Monitors?"}),
    ("not enough stock", {"question": "I need 10 Holberton Student Laptop 14s. Where can I get them?"}),
    ("unknown branch", {"question": "What does the downtown branch have?"}),
    ("out of scope", {"question": "Can you write me a poem?"}),
    ("empty question", {"question": ""}),
    ("missing field", {"text": "hello"}),
]

# Optional: run only one test by number, e.g. `python client/test_query.py 2`
selected = int(sys.argv[1]) if len(sys.argv) > 1 else None

for number, (label, body) in enumerate(TESTS, start=1):
    if selected and number != selected:
        continue
    print(f"\n{'=' * 70}\n{number}. {label}: {body}")
    response = httpx.post(URL, json=body, timeout=60)
    data = response.json()
    print(f"Status: {response.status_code}")
    if "answer" in data:
        print(f"Answer: {data['answer']}")
        print("Tools:", [f"{c['tool']}{' (' + c['error'] + ')' if c['error'] else ''}" for c in data["tool_calls"]] or "none")
    else:
        print(data)