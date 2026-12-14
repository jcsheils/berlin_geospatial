"""Up to which year after planting each Berlin district waters its young street trees.

Source: answers of the district offices to parliamentary questions (Abgeordnetenhaus Berlin).
docs/municipal_care_limits.md lists each statement and compares it with the number of trees the
district says it waters. A limit of 10 means that trees up to age 10 (season year minus planting
year) are still watered and trees aged 11 are not.

This replaces the table used until 14 December 2026, which gave Pankow 10 instead of 11 years,
applied Steglitz-Zehlendorf's 15 years for poorly supplied sites to all its trees, and listed
Mitte and Charlottenburg-Wilmersdorf as not stated.
"""
from __future__ import annotations

# Latest statement of each district. Spandau and Marzahn-Hellersdorf state no age.
CURRENT = {
    "Mitte": 5,
    "Charlottenburg-Wilmersdorf": 6,
    "Steglitz-Zehlendorf": 8,
    "Neukölln": 10,
    "Treptow-Köpenick": 10,
    "Lichtenberg": 10,
    "Reinickendorf": 10,
    "Pankow": 11,
    "Friedrichshain-Kreuzberg": 12,
    "Tempelhof-Schöneberg": 12,
}
NOT_STATED = ("Spandau", "Marzahn-Hellersdorf")

# Limits that differed in earlier seasons: (last season it applied, limit).
EARLIER = {
    "Charlottenburg-Wilmersdorf": (2022, 5),
    "Pankow": (2022, 12),
    "Tempelhof-Schöneberg": (2022, 10),
}


def in_season(district: str, year: int) -> int | None:
    """Limit that applied in one season, as far as the statements show it."""
    if district in EARLIER and year <= EARLIER[district][0]:
        return EARLIER[district][1]
    return CURRENT.get(district)
