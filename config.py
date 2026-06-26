"""Configuration constants for the flight finder.

Edit the values below to change the search. The SerpApi key is read from the
SERPAPI_API_KEY environment variable and is never hardcoded.
"""

import os

ORIGIN                = "POA"
DESTINATION           = "KRK"
DEPARTURE_DATE        = "2026-08-01"
RETURN_DATE           = "2026-08-17"
EXCLUDED_AIRPORTS     = ["GIG", "CGH"]   # never allowed as a connection
MIN_CONNECTION_MIN    = 120              # minimum 2h at each connection
MAX_RESULTS           = 10
MAX_OUTBOUNDS_EXPLORED = 30              # cost ceiling
ADULTS                = 1
TRAVEL_CLASS          = 1                # 1=economy
CURRENCY              = "BRL"
SORT_BY               = 1                # 1=top flights

SERPAPI_API_KEY = os.environ.get("SERPAPI_API_KEY")
