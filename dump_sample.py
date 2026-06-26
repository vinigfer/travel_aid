import json
import os
from serpapi_client import buscar_idas, buscar_voltas, buscar_booking_options

os.makedirs("samples", exist_ok=True)

idas = buscar_idas()
with open("samples/idas.json", "w", encoding="utf-8") as f:
    json.dump(idas, f, ensure_ascii=False, indent=2)

grupos = (idas.get("best_flights", []) or []) + (idas.get("other_flights", []) or [])
token = next((g.get("departure_token") for g in grupos if g.get("departure_token")), None)
print("departure_token encontrado:", bool(token))

if token:
    voltas = buscar_voltas(token)
    with open("samples/voltas.json", "w", encoding="utf-8") as f:
        json.dump(voltas, f, ensure_ascii=False, indent=2)
    gv = (voltas.get("best_flights", []) or []) + (voltas.get("other_flights", []) or [])
    bt = next((g.get("booking_token") for g in gv if g.get("booking_token")), None)
    print("booking_token encontrado:", bool(bt))
    if bt:
        opts = buscar_booking_options(bt)
        with open("samples/booking.json", "w", encoding="utf-8") as f:
            json.dump(opts, f, ensure_ascii=False, indent=2)
