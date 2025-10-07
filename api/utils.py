import requests
import logging
from typing import Any, Dict, List, Optional, Union

WEATHER_API_URL = "https://api.weatherapi.com/v1/current.json"
WEATHER_API_URL_FORECAST = "https://api.weatherapi.com/v1/forecast.json"
WEATHER_API_URL_ALERTS = "https://api.weatherapi.com/v1/alerts.json"
WEATHER_API_URL_SEARCH = "https://api.weatherapi.com/v1/search.json"
WEATHER_API_URL_HISTORY = "https://api.weatherapi.com/v1/history.json"

logger = logging.getLogger(__name__)

def _make_request(url: str, params: Dict[str, Any], session: Optional[requests.Session] = None) -> Union[Dict, List, None]:
    """Internal helper to make a GET request and handle errors uniformly."""
    try:
        sess = session or requests
        response = sess.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as http_err:
        logger.error(
            f"HTTP error occurred for URL {url} with params {params}: {http_err} - {getattr(response, 'text', '')}"
        )
    except requests.exceptions.RequestException as req_err:
        logger.error(
            f"Request exception for URL {url} with params {params}: {req_err}"
        )
    except Exception as err:
        logger.error(
            f"An unexpected error occurred for URL {url} with params {params}: {err}"
        )
    return None

def fetch_weather_updates(api_key: str, location: str, aqi: str = 'no', session: Optional[requests.Session] = None) -> Dict:
    params = {
        'key': api_key,
        'q': location,
        'aqi': aqi,
    }
    data = _make_request(WEATHER_API_URL, params, session)
    return data if isinstance(data, dict) else {}

def fetch_weather_forecast(api_key: str, location: str, days: int = 7, aqi: str = 'no', alerts: str = 'no', session: Optional[requests.Session] = None) -> Dict:
    params = {
        'key': api_key,
        'q': location,
        'days': days,
        'aqi': aqi,
        'alerts': alerts
    }
    data = _make_request(WEATHER_API_URL_FORECAST, params, session)
    return data if isinstance(data, dict) else {}

def fetch_weather_alerts(api_key: str, location: str, session: Optional[requests.Session] = None) -> List[Dict]:
    params = {
        'key': api_key,
        'q': location,
    }
    data = _make_request(WEATHER_API_URL_ALERTS, params, session)
    if isinstance(data, dict):
        return data.get('alerts', {}).get('alert', [])
    return []

def fetch_city_search(api_key: str, city: str, session: Optional[requests.Session] = None) -> Optional[Dict]:
    """
    Searches for a city using WeatherAPI's search endpoint.
    Returns a dict with 'lat', 'lon', 'name', 'country' if found, else None.
    """
    if not (api_key and city):
        return None
    params = {
        'key': api_key,
        'q': city,
    }
    data = _make_request(WEATHER_API_URL_SEARCH, params, session)
    if isinstance(data, list) and data:
        loc = data[0]
        return {'lat': loc['lat'], 'lon': loc['lon'], 'name': loc['name'], 'country': loc['country']}
    return None

def fetch_historical_weather(api_key: str, location: str, start_date: str, end_date: str, session: Optional[requests.Session] = None) -> Dict:
    """
    Fetch historical weather data for a location between start_date and end_date (inclusive).
    Returns a dict with 'forecastday' key containing a list of daily weather dicts.
    Dates must be in 'YYYY-MM-DD' format.
    """
    results = []
    from datetime import datetime, timedelta
    try:
        s = datetime.strptime(start_date, "%Y-%m-%d")
        e = datetime.strptime(end_date, "%Y-%m-%d")
    except Exception as err:
        logger.error(f"Invalid date format: {err}")
        return {"forecastday": []}
    delta = timedelta(days=1)
    while s <= e:
        params = {'key': api_key, 'q': location, 'dt': s.strftime("%Y-%m-%d")}
        data = _make_request(WEATHER_API_URL_HISTORY, params, session)
        if data and "forecast" in data and "forecastday" in data["forecast"]:
            results.extend(data["forecast"]["forecastday"])
        else:
            logger.warning(f"No data for date {s.strftime('%Y-%m-%d')}")
        s += delta
    return {"forecastday": results}