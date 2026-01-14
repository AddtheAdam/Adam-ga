"""
Weather App for Kids (VS Code + Python)
--------------------------------------

This program asks for a city name (like "Boston" or "Miami"),
optionally asks for a state/region and country, then:
1) Finds latitude/longitude using Open‑Meteo Geocoding
2) Fetches CURRENT weather using Open‑Meteo Forecast

Why state + country?
- Some city names exist in many places (Springfield, London, etc.).
- Adding state/country helps pick the correct match.

APIs (no key needed ✅):
1) Geocoding (city -> latitude/longitude)
   https://geocoding-api.open-meteo.com/v1/search?name=...
2) Forecast (lat/lon -> current weather)
   https://api.open-meteo.com/v1/forecast?latitude=...&longitude=...&current=...
"""

from __future__ import annotations

from urllib.parse import quote
from urllib.request import urlopen
import json


def get_json(url: str) -> dict:
    """
    Download JSON from a URL and return it as a Python dictionary.
    """
    with urlopen(url) as response:
        text = response.read().decode("utf-8")
        return json.loads(text)


def _clean_text(s: str | None) -> str:
    return (s or "").strip()


def _is_iso2_country_code(s: str) -> bool:
    return len(s) == 2 and s.isalpha()


def _normalize_us_state(state: str) -> str:
    """
    Accepts common US 2-letter abbreviations (CA, NY, etc.) and expands them.
    If it's not a known abbreviation, returns the original string.
    """
    abbr = state.strip().upper()
    us = {
        "AL": "Alabama",
        "AK": "Alaska",
        "AZ": "Arizona",
        "AR": "Arkansas",
        "CA": "California",
        "CO": "Colorado",
        "CT": "Connecticut",
        "DE": "Delaware",
        "FL": "Florida",
        "GA": "Georgia",
        "HI": "Hawaii",
        "ID": "Idaho",
        "IL": "Illinois",
        "IN": "Indiana",
        "IA": "Iowa",
        "KS": "Kansas",
        "KY": "Kentucky",
        "LA": "Louisiana",
        "ME": "Maine",
        "MD": "Maryland",
        "MA": "Massachusetts",
        "MI": "Michigan",
        "MN": "Minnesota",
        "MS": "Mississippi",
        "MO": "Missouri",
        "MT": "Montana",
        "NE": "Nebraska",
        "NV": "Nevada",
        "NH": "New Hampshire",
        "NJ": "New Jersey",
        "NM": "New Mexico",
        "NY": "New York",
        "NC": "North Carolina",
        "ND": "North Dakota",
        "OH": "Ohio",
        "OK": "Oklahoma",
        "OR": "Oregon",
        "PA": "Pennsylvania",
        "RI": "Rhode Island",
        "SC": "South Carolina",
        "SD": "South Dakota",
        "TN": "Tennessee",
        "TX": "Texas",
        "UT": "Utah",
        "VT": "Vermont",
        "VA": "Virginia",
        "WA": "Washington",
        "WV": "West Virginia",
        "WI": "Wisconsin",
        "WY": "Wyoming",
        "DC": "District of Columbia",
    }
    return us.get(abbr, state.strip())


def _format_place(result: dict) -> str:
    name = result.get("name") or "Unknown"
    admin1 = result.get("admin1") or ""
    country = result.get("country") or ""
    parts = [name]
    if admin1:
        parts.append(admin1)
    if country:
        parts.append(country)
    return ", ".join(parts)


def _pick_city_interactively(results: list[dict]) -> dict:
    """
    Show matches and let the user choose. Returns a single chosen result dict.
    """
    if len(results) == 1:
        return results[0]

    print("\nI found multiple places with that name. Pick the correct one:")
    shown = results[:10]
    for i, r in enumerate(shown, start=1):
        lat = r.get("latitude")
        lon = r.get("longitude")
        extra = f" (lat {lat}, lon {lon})" if lat is not None and lon is not None else ""
        print(f"{i}) {_format_place(r)}{extra}")

    while True:
        choice = input("Type a number (or press Enter for 1): ").strip()
        if choice == "":
            return shown[0]
        if choice.isdigit():
            n = int(choice)
            if 1 <= n <= len(shown):
                return shown[n - 1]
        print("Please type a valid number from the list.")


def find_city_location(city_name: str, state_or_region: str = "", country: str = "") -> dict:
    """
    Uses the Open-Meteo geocoding API to find a city, with optional state/country filtering.

    Returns a dictionary with keys:
    - name, country, country_code, admin1, latitude, longitude

    If the city isn't found, returns {} (an empty dict).
    """
    city_name = _clean_text(city_name)
    state_or_region = _clean_text(state_or_region)
    country = _clean_text(country)

    if not city_name:
        return {}

    # If the user gave a state, include it in the search string to improve matching.
    query_name = city_name
    if state_or_region:
        query_name = f"{city_name}, {state_or_region}"

    safe_name = quote(query_name)

    # If the user gave a 2-letter ISO country code (US, CA, GB...), we can pass it directly.
    country_code_filter = ""
    country_name_filter = ""
    if country:
        if _is_iso2_country_code(country):
            country_code_filter = country.upper()
        else:
            country_name_filter = country

    url = (
        "https://geocoding-api.open-meteo.com/v1/search"
        f"?name={safe_name}"
        "&count=20"
        "&language=en"
        "&format=json"
    )
    if country_code_filter:
        url += f"&country={quote(country_code_filter)}"

    data = get_json(url)
    results = data.get("results", []) or []
    if not results:
        return {}

    # Normalize a few common cases (US state abbreviations).
    normalized_state = state_or_region
    if state_or_region:
        # If the user didn't specify a country, this still helps for many US users.
        normalized_state = _normalize_us_state(state_or_region)

    def matches_country(r: dict) -> bool:
        if country_code_filter:
            return (r.get("country_code") or "").upper() == country_code_filter
        if country_name_filter:
            return (r.get("country") or "").casefold() == country_name_filter.casefold()
        return True

    def matches_state(r: dict) -> bool:
        if not normalized_state:
            return True
        return (r.get("admin1") or "").casefold() == normalized_state.casefold()

    filtered = [r for r in results if matches_country(r) and matches_state(r)]

    # If the filters were too strict, fall back to the full list.
    candidates = filtered if filtered else results

    chosen = _pick_city_interactively(candidates)
    return {
        "name": chosen.get("name"),
        "country": chosen.get("country"),
        "country_code": chosen.get("country_code"),
        "admin1": chosen.get("admin1"),
        "latitude": chosen.get("latitude"),
        "longitude": chosen.get("longitude"),
    }


def get_current_weather(latitude: float, longitude: float) -> dict:
    """
    Uses Open-Meteo forecast API to fetch CURRENT weather data.
    """
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}"
        f"&longitude={longitude}"
        "&current=temperature_2m,wind_speed_10m,wind_direction_10m"
        "&temperature_unit=fahrenheit"
        "&wind_speed_unit=mph"
        "&timezone=auto"
    )
    data = get_json(url)
    return data.get("current", {}) or {}


def print_weather_report(city_info: dict, current: dict) -> None:
    """
    Print a nice weather report for the user.
    """
    city_line = city_info.get("name") or "Unknown place"
    if city_info.get("admin1"):
        city_line += f", {city_info['admin1']}"
    if city_info.get("country"):
        city_line += f", {city_info['country']}"

    print("\n========================================")
    print(f" Weather for: {city_line}")
    print("========================================")

    time = current.get("time", "unknown time")
    temp = current.get("temperature_2m", "unknown")
    wind_speed = current.get("wind_speed_10m", "unknown")
    wind_dir = current.get("wind_direction_10m", "unknown")

    print(f"Time (local): {time}")
    print(f"Temperature: {temp} °F")
    print(f"Wind speed : {wind_speed} mph")
    print(f"Wind dir   : {wind_dir}°")
    print("========================================\n")


def main() -> None:
    print("Hi! Let's get the current weather.")
    city = input("Type a city near you (example: 'New York'): ").strip()
    state = input("Optional: type your state/region (example: 'New York' or 'NY'): ").strip()
    country = input("Optional: type your country (best: 2-letter code like 'US', 'CA', 'GB'): ").strip()

    if not city:
        print("You didn't type a city. Please run again and type one.")
        return

    try:
        city_info = find_city_location(city, state_or_region=state, country=country)
        if not city_info:
            print("Sorry — I couldn't find that city. Try a different spelling.")
            return

        current = get_current_weather(city_info["latitude"], city_info["longitude"])
        if not current:
            print("Hmm, I found the city but couldn't get weather data right now.")
            return

        print_weather_report(city_info, current)

    except Exception as e:
        print("\nSomething went wrong while fetching the weather.")
        print("Error:", e)


if __name__ == "__main__":
    main()

