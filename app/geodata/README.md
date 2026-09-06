Geographic data for local city/country resolution ([location_geocoding.py](../services/location_geocoding.py)).

Source: [GeoNames](https://www.geonames.org/), licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

- `cities.json` — every city with population >= 15,000, trimmed to name/alternate
  names/country code/population (from `cities15000.txt`, 2026-09-06 dump).
- `countries.json` — country code → English name (from `countryInfo.txt`, same dump).

Regenerate by downloading `cities15000.zip` and `countryInfo.txt` from
`download.geonames.org/export/dump/` and re-running the extraction (name,
alternatenames, country code, population columns only).
