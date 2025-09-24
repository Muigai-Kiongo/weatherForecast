from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_GET
import requests
from .models import Location, UserLocation
from . import utils

@login_required
def weather_dashboard(request):
    api_key = getattr(settings, 'WEATHER_API_KEY', None)
    location_name = request.GET.get('location', '')
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')

    if lat and lon:
        query = f"{lat},{lon}"
    elif location_name:
        query = location_name
    else:
        # Use default location: user's default favorite or Nairobi
        default_fav = UserLocation.objects.filter(user=request.user, is_default=True).select_related('location').first()
        query = default_fav.location.name if default_fav else "Nairobi"

    location_data = {}
    current_data = {}
    forecast_data = {}
    alerts_data = {}

    if api_key:
        raw_weather = utils.fetch_weather_updates(api_key, query)
        raw_forecast = utils.fetch_weather_forecast(api_key, query, days=7)
        raw_alerts = utils.fetch_weather_alerts(api_key, query)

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

        if raw_forecast and 'forecast' in raw_forecast:
            forecast_data = raw_forecast['forecast']

        if raw_alerts:
            alerts_data = raw_alerts

    context = {
        'location': location_name or '',
        'location_data': location_data,
        'current': current_data,
        'forecast': forecast_data,
        'alerts': alerts_data,
    }
    return render(request, 'dashboard.html', context)

@login_required
def add_favorite_location(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        lat = request.POST.get('latitude') or None
        lon = request.POST.get('longitude') or None
        if name:
            loc_kwargs = {'name': name}
            if lat: loc_kwargs['latitude'] = lat
            if lon: loc_kwargs['longitude'] = lon
            loc, created = Location.objects.get_or_create(**loc_kwargs)
            UserLocation.objects.get_or_create(user=request.user, location=loc)
            messages.success(request, f"{name} added to your favorites!")
        else:
            messages.error(request, "City name is required.")
    return redirect('weather_dashboard')

@login_required
def remove_favorite_location(request, loc_id):
    user_loc = get_object_or_404(UserLocation, user=request.user, location_id=loc_id)
    user_loc.delete()
    messages.success(request, "Favorite location removed.")
    return redirect('weather_dashboard')

@login_required
def set_default_location(request, loc_id):
    UserLocation.objects.filter(user=request.user).update(is_default=False)
    user_loc = get_object_or_404(UserLocation, user=request.user, location_id=loc_id)
    user_loc.is_default = True
    user_loc.save()
    messages.success(request, f"{user_loc.location.name} set as your default location!")
    return redirect('weather_dashboard')


@require_GET
@login_required
def search_city(request):
    city = request.GET.get('q')
    api_key = getattr(settings, 'WEATHER_API_KEY', None)
    result = utils.fetch_city_search(api_key, city)
    if result:
        return JsonResponse(result)
    elif not (api_key and city):
        return JsonResponse({'error': 'Missing city or API key.'}, status=400)
    else:
        return JsonResponse({'error': 'City not found.'}, status=404)