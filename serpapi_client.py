"""Thin wrapper around the SerpApi Google Flights engine.

Exposes the three calls of the round-trip flow (outbound search, return search,
booking options) plus a helper that normalizes a raw flight group into a leg.
"""

import serpapi
import config


def _base_params():
    """Build the shared query params for every google_flights request."""
    return {
        "engine": "google_flights",
        "departure_id": config.ORIGIN,
        "arrival_id": config.DESTINATION,
        "outbound_date": config.DEPARTURE_DATE,
        "return_date": config.RETURN_DATE,
        "type": "1",
        "travel_class": str(config.TRAVEL_CLASS),
        "adults": str(config.ADULTS),
        "currency": config.CURRENCY,
        "sort_by": str(config.SORT_BY),
        "layover_duration": f"{config.MIN_CONNECTION_MIN},1440",
        "exclude_conns": ",".join(config.EXCLUDED_AIRPORTS),
    }


def _client():
    """Return a SerpApi client carrying the API key from config."""
    return serpapi.Client(api_key=config.SERPAPI_API_KEY)


def search_outbound():
    """Search outbound flights; each group carries a departure_token."""
    return dict(_client().search(_base_params()))


def search_returns(departure_token):
    """Search return flights for a chosen outbound; groups carry a booking_token."""
    params = _base_params()
    params["departure_token"] = departure_token
    return dict(_client().search(params))


def search_booking_options(booking_token):
    """Fetch the booking options (sellers) for a full itinerary."""
    params = _base_params()
    params["booking_token"] = booking_token
    return dict(_client().search(params))


def normalize_leg(group):
    """Flatten a raw flight group into a leg of simplified segments/connections.

    Times are kept as "YYYY-MM-DD HH:MM" strings; connection durations in minutes.
    """
    segments = []
    for flight in group.get("flights", []):
        departure = flight.get("departure_airport", {})
        arrival = flight.get("arrival_airport", {})
        segments.append({
            "from": departure.get("id", ""),
            "to": arrival.get("id", ""),
            "departure": departure.get("time", ""),
            "arrival": arrival.get("time", ""),
            "airline": flight.get("airline", ""),
            "flight": flight.get("flight_number", ""),
        })
    connections = []
    for layover in group.get("layovers", []):
        connections.append({
            "airport": layover.get("id", ""),
            "duration_min": layover.get("duration", 0),
        })
    return {"segments": segments, "connections": connections}
