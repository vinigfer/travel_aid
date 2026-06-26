"""Capture one real round-trip response to samples/ to confirm the API shape.

Makes exactly three live calls (outbound, returns, booking options) and writes
each raw response under samples/ for inspection. Requires SERPAPI_API_KEY.
"""

import json
import os
from serpapi_client import search_outbound, search_returns, search_booking_options

os.makedirs("samples", exist_ok=True)

outbound = search_outbound()
with open("samples/outbound.json", "w", encoding="utf-8") as f:
    json.dump(outbound, f, ensure_ascii=False, indent=2)

groups = (outbound.get("best_flights", []) or []) + (outbound.get("other_flights", []) or [])
token = next((g.get("departure_token") for g in groups if g.get("departure_token")), None)
print("departure_token found:", bool(token))

if token:
    returns = search_returns(token)
    with open("samples/returns.json", "w", encoding="utf-8") as f:
        json.dump(returns, f, ensure_ascii=False, indent=2)
    return_groups = (returns.get("best_flights", []) or []) + (returns.get("other_flights", []) or [])
    booking_token = next((g.get("booking_token") for g in return_groups if g.get("booking_token")), None)
    print("booking_token found:", bool(booking_token))
    if booking_token:
        options = search_booking_options(booking_token)
        with open("samples/booking.json", "w", encoding="utf-8") as f:
            json.dump(options, f, ensure_ascii=False, indent=2)
