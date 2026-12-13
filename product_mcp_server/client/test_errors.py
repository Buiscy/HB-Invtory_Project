import sys
from pathlib import Path

# Let Python find server/server.py so we can import from it
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

import server  # noqa: E402
from server import call_api  # noqa: E402

# Test 7: the Product API returns an error status
print("7. Product API returns an error (force_error=true):")
data, error = call_api("/api/v1/products", {"force_error": "true"})
print(error)

# Test 8: the Product API is slower than the timeout
print("\n8. Product API is too slow (750 ms delay vs 0.5 s timeout):")
server.TIMEOUT_SECONDS = 0.5  # shorten the timeout for this test only
data, error = call_api("/api/v1/products", {"simulate_delay_ms": 750})
print(error)