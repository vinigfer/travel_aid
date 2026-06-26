"""Pure filter functions deciding whether a leg/itinerary meets the criteria.

Each function operates on the normalized leg shape produced by
serpapi_client.normalize_leg.
"""


def has_excluded_airport(leg, excluded):
    """Return True if any connection of the leg uses an excluded airport."""
    return any(c["airport"] in excluded for c in leg["connections"])


def connection_min_ok(leg, min_minutes):
    """Return True if every connection lasts at least min_minutes."""
    return all(c["duration_min"] >= min_minutes for c in leg["connections"])


def has_overnight(leg):
    """Return True if any connection spans into a later calendar day.

    A connection is "overnight" when the next flight departs on a later
    calendar day than the previous flight arrives.
    """
    # Times are "YYYY-MM-DD HH:MM" (guaranteed by normalize_leg), so splitting
    # on the space yields the date part, and ISO dates compare correctly as
    # strings.
    segments = leg["segments"]
    for i in range(len(segments) - 1):
        arrival_date = segments[i]["arrival"].split(" ")[0]
        departure_date = segments[i + 1]["departure"].split(" ")[0]
        if departure_date > arrival_date:
            return True
    return False


def leg_is_valid(leg, excluded, min_minutes):
    """Return True if the leg passes all filters (excluded, min, no overnight)."""
    return (
        not has_excluded_airport(leg, excluded)
        and connection_min_ok(leg, min_minutes)
        and not has_overnight(leg)
    )


def _normalize_name(name):
    """Lowercase and trim a seller/airline name for comparison."""
    return name.strip().lower()


def bookable_direct(booking_result, flight_airlines):
    """Return the seller name if the itinerary is bookable directly with an airline.

    booking_options has no boolean "is airline" field; the only seller id is the
    `book_with` string. We match it against the operating airline names using
    whole-word token subsets to avoid false positives with short names (e.g.
    "LOT" must not match "Lots of Travel"). Returns None if no airline-direct
    option exists.
    """
    airlines = {_normalize_name(a) for a in flight_airlines if a}
    for option in booking_result.get("booking_options", []):
        sale = option.get("together") or option.get("departing") or option
        book_with = sale.get("book_with", "")
        if not book_with:
            continue
        seller = _normalize_name(book_with)
        seller_tokens = set(seller.split())
        for airline in airlines:
            airline_tokens = set(airline.split())
            if not airline_tokens:
                continue
            if seller == airline or airline_tokens <= seller_tokens or seller_tokens <= airline_tokens:
                return book_with
    return None
