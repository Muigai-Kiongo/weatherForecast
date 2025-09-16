import requests
import logging
from typing import Any, Dict, List, Optional, Union

WEATHER_API_URL = "https://api.weatherapi.com/v1/current.json"
WEATHER_API_URL_FORECAST = "https://api.weatherapi.com/v1/forecast.json"
WEATHER_API_URL_ALERTS = "https://api.weatherapi.com/v1/alerts.json"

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
    """
    Fetch current weather data for a given location.
    :param api_key: API key for the weather service.
    :param location: Location query (city name, coordinates, etc).
    :param aqi: 'yes' or 'no' to include air quality data.
    :param session: Optional requests.Session for advanced use/testing.
    :return: Weather data as dict, or empty dict on error.
    """
    params = {
        'key': api_key,
        'q': location,
        'aqi': aqi,
    }
    data = _make_request(WEATHER_API_URL, params, session)
    return data if isinstance(data, dict) else {}

def fetch_weather_forecast(api_key: str, location: str, days: int = 7, aqi: str = 'no', alerts: str = 'no', session: Optional[requests.Session] = None) -> Dict:
    """
    Fetch weather forecast data for a given location.
    :param api_key: API key for the weather service.
    :param location: Location query.
    :param days: Number of days for forecast (1-10).
    :param aqi: 'yes' or 'no' to include air quality data.
    :param alerts: 'yes' or 'no' to include weather alerts in the forecast.
    :param session: Optional requests.Session.
    :return: Forecast data as dict, or empty dict on error.
    """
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
    """
    Fetch weather alerts for a given location.
    :param api_key: API key for the weather service.
    :param location: Location query.
    :param session: Optional requests.Session.
    :return: List of weather alerts, or empty list on error.
    """
    params = {
        'key': api_key,
        'q': location,
    }
    # WeatherAPI has a separate endpoint for alerts, but forecast endpoint can also include alerts if requested
    data = _make_request(WEATHER_API_URL_ALERTS, params, session)
    if isinstance(data, dict):
        # WeatherAPI returns alerts under the 'alerts' key
        return data.get('alerts', {}).get('alert', [])
    return []