from django.shortcuts import render
from django.conf import settings
from . import utils

def weather_dashboard(request):
    """
    Dashboard view to preview current weather, forecast, and alerts.
    Fetches data from external API and structures it to match the expected JSON format.
    """
    api_key = getattr(settings, 'WEATHER_API_KEY', None)
    location_name = request.GET.get('location', 'Nairobi')
    
    # Initialize empty data structures
    location_data = {}
    current_data = {}
    forecast_data = {}
    alerts_data = {}

    if api_key:
        # Fetch raw data from utils (assumed to call external API and return JSON/dict)
        raw_weather = utils.fetch_weather_updates(api_key, location_name)
        raw_forecast = utils.fetch_weather_forecast(api_key, location_name, days=7)
        raw_alerts = utils.fetch_weather_alerts(api_key, location_name)

        # Process location info
        if raw_weather and 'location' in raw_weather:
            loc = raw_weather['location']
            location_data = {
                "name": loc.get('name'),
                "region": loc.get('region'),
                "country": loc.get('country'),
                "lat": loc.get('lat'),
                "lon": loc.get('lon'),
                "tz_id": loc.get('tz_id'),
                "localtime_epoch": loc.get('localtime_epoch'),
                "localtime": loc.get('localtime'),
            }

        # Process current weather info
        if raw_weather and 'current' in raw_weather:
            curr = raw_weather['current']
            current_data = {
                "last_updated_epoch": curr.get('last_updated_epoch'),
                "last_updated": curr.get('last_updated'),
                "temp_c": curr.get('temp_c'),
                "temp_f": curr.get('temp_f'),
                "is_day": curr.get('is_day'),
                "condition": curr.get('condition', {}),
                "wind_mph": curr.get('wind_mph'),
                "wind_kph": curr.get('wind_kph'),
                "wind_degree": curr.get('wind_degree'),
                "wind_dir": curr.get('wind_dir'),
                "pressure_mb": curr.get('pressure_mb'),
                "pressure_in": curr.get('pressure_in'),
                "precip_mm": curr.get('precip_mm'),
                "precip_in": curr.get('precip_in'),
                "humidity": curr.get('humidity'),
                "cloud": curr.get('cloud'),
                "feelslike_c": curr.get('feelslike_c'),
                "feelslike_f": curr.get('feelslike_f'),
                "windchill_c": curr.get('windchill_c'),
                "windchill_f": curr.get('windchill_f'),
                "heatindex_c": curr.get('heatindex_c'),
                "heatindex_f": curr.get('heatindex_f'),
                "dewpoint_c": curr.get('dewpoint_c'),
                "dewpoint_f": curr.get('dewpoint_f'),
                "vis_km": curr.get('vis_km'),
                "vis_miles": curr.get('vis_miles'),
                "uv": curr.get('uv'),
                "gust_mph": curr.get('gust_mph'),
                "gust_kph": curr.get('gust_kph'),
            }

        # Process forecast info
        if raw_forecast and 'forecast' in raw_forecast:
            forecast_data = raw_forecast['forecast']

        # Process alerts info (depends on API structure)
        # Assuming alerts come as a list or dict in raw_alerts
        if raw_alerts:
            alerts_data = raw_alerts  # Adjust if needed to match your API response structure

    context = {
        'location': location_name,
        'location_data': location_data,
        'current': current_data,
        'forecast': forecast_data,
        'alerts': alerts_data,
    }

    return render(request, 'dashboard.html', context)
