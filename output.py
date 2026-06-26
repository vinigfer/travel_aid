"""Rendering of itineraries to a terminal table and a JSON file."""

import json

import config


def _route(leg):
    """Return the airport-code path of a leg, e.g. "POA > GRU > KRK"."""
    segments = leg["segments"]
    if not segments:
        return "?"
    codes = [s["from"] for s in segments] + [segments[-1]["to"]]
    return " > ".join(codes)


def _connections(leg):
    """Return a human-readable list of the leg's connections, or "direct"."""
    if not leg["connections"]:
        return "direct"
    return ", ".join(f"{c['airport']} ({c['duration_min']}min)" for c in leg["connections"])


def print_table(itineraries):
    """Print itineraries as a readable table (price, route, connections, seller)."""
    if not itineraries:
        print("No itineraries matched the criteria.")
        return
    for i, it in enumerate(itineraries, 1):
        print(f"{i:>2}. {it['price']:>9} {config.CURRENCY} | {it['total_duration']} min total | book with: {it['book_with']}")
        print(f"     outbound: {_route(it['outbound_leg'])}  | connections: {_connections(it['outbound_leg'])}")
        print(f"     return:   {_route(it['return_leg'])}  | connections: {_connections(it['return_leg'])}")
        print()


def save_json(itineraries, path):
    """Write the full itinerary details to a UTF-8 JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(itineraries, f, ensure_ascii=False, indent=2)
