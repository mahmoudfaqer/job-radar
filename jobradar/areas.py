"""Which part of the region a listing is in.

The boards print locations in their own words ("Ain Sokhna, As Suways, Egypt",
"\u0627\u0644\u0633\u0648\u064a\u0633"), so the area a visitor filters by is decided here, from
the one region block in config.json.
"""

OTHER = "elsewhere"


def classify(location, region):
    """Return the area id for a location string.

    The region's areas are checked in the order config.json lists them, most
    specific first, so "Ain Sokhna, As Suways" is Ain Sokhna and not Suez.
    """
    text = (location or "").lower()
    for area in (region or {}).get("areas", []):
        markers = area.get("match") or []
        if any(marker.lower() in text for marker in markers):
            return area.get("id") or OTHER
    return OTHER


def labels(region):
    """Area id -> label, in the order the page shows them."""
    return {area.get("id"): area.get("label") for area in (region or {}).get("areas", [])}
