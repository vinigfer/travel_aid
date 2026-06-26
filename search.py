"""Orchestrates the 3-level SerpApi pipeline into validated itineraries.

Searches outbounds, drills each into returns, keeps only airline-direct,
deduplicates, and stops once enough results are collected (economic strategy).
"""

import config
from serpapi_client import (
    search_outbound,
    search_returns,
    search_booking_options,
    normalize_leg,
)
from filters import leg_is_valid, bookable_direct


def _groups(result):
    """Union the best_flights and other_flights lists of a response."""
    return (result.get("best_flights") or []) + (result.get("other_flights") or [])


def _itinerary_key(outbound_leg, return_leg, price):
    """Build a dedup key from both legs' routes/times plus the price."""
    def times(leg):
        return tuple((s["from"], s["to"], s["departure"], s["arrival"]) for s in leg["segments"])
    return (times(outbound_leg), times(return_leg), price)


def search_itineraries():
    """Search and return (itineraries, ceiling_reached).

    Each itinerary is a dict with keys price, total_duration, outbound_leg,
    return_leg, book_with and airlines. Results are sorted by price ascending;
    ceiling_reached is True when the exploration cap was hit before filling
    MAX_RESULTS.
    """
    found = []
    seen = set()
    outbounds_explored = 0

    for outbound_group in _groups(search_outbound()):
        if outbounds_explored >= config.MAX_OUTBOUNDS_EXPLORED:
            break

        token = outbound_group.get("departure_token")
        if not token:
            continue

        outbound_leg = normalize_leg(outbound_group)
        if not leg_is_valid(outbound_leg, config.EXCLUDED_AIRPORTS, config.MIN_CONNECTION_MIN):
            continue

        outbounds_explored += 1

        for return_group in _groups(search_returns(token)):
            return_leg = normalize_leg(return_group)
            if not leg_is_valid(return_leg, config.EXCLUDED_AIRPORTS, config.MIN_CONNECTION_MIN):
                continue

            booking_token = return_group.get("booking_token")
            if not booking_token:
                continue

            airlines = (
                {s["airline"] for s in outbound_leg["segments"]}
                | {s["airline"] for s in return_leg["segments"]}
            )
            book_with = bookable_direct(search_booking_options(booking_token), airlines)
            if not book_with:
                continue

            price = return_group.get("price", 0)
            key = _itinerary_key(outbound_leg, return_leg, price)
            if key in seen:
                continue
            seen.add(key)

            found.append({
                "price": price,
                "total_duration": return_group.get("total_duration", 0),
                "outbound_leg": outbound_leg,
                "return_leg": return_leg,
                "book_with": book_with,
                "airlines": sorted(a for a in airlines if a),
            })

            if len(found) >= config.MAX_RESULTS:
                found.sort(key=lambda it: it["price"])
                return found, False

    found.sort(key=lambda it: it["price"])
    ceiling_reached = len(found) < config.MAX_RESULTS and outbounds_explored >= config.MAX_OUTBOUNDS_EXPLORED
    return found, ceiling_reached
