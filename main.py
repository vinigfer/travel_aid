"""Entry point: run the search and emit the results to terminal and JSON."""

import config
from search import search_itineraries
from output import print_table, save_json


def main():
    """Search itineraries, print the table, save JSON, and warn if capped."""
    if not config.SERPAPI_API_KEY:
        raise SystemExit("Set the SERPAPI_API_KEY environment variable.")

    itineraries, ceiling_reached = search_itineraries()
    print_table(itineraries)

    path = f"results_{config.ORIGIN}_{config.DESTINATION}_{config.DEPARTURE_DATE}.json"
    save_json(itineraries, path)
    print(f"Saved to {path}")

    if ceiling_reached:
        print(
            f"Warning: explored-outbounds ceiling of {config.MAX_OUTBOUNDS_EXPLORED} reached; "
            f"fewer than {config.MAX_RESULTS} itineraries found."
        )


if __name__ == "__main__":
    main()
