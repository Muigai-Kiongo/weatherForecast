from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_GET
from django.template.loader import render_to_string
from django.db.models import Count, Avg, Sum
import weasyprint
from .models import Location, UserLocation, WeatherAlert, WeatherForecast
from . import utils
import requests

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
        default_fav = UserLocation.objects.filter(user=request.user, is_default=True).select_related('location').first()
        query = default_fav.location.name if default_fav else "Nairobi"

    location_data = {}
    current_data = {}
    forecast_data = {}
    alerts_data = {}

    chart_labels = []
    chart_maxtemps = []
    chart_mintemps = []
    chart_humidity = []
    sparkline_data = []
    for day in forecast_data.get('forecastday', []):
        hours = day['hour']
        temps = [h['temp_c'] for h in hours]
        humidity = [h['humidity'] for h in hours]
        sparkline_data.append({
            "labels": [h['time'].split(' ')[1] for h in hours],  # just time (HH:MM)
            "temps": temps,
            "humidity": humidity
        })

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
            # Prepare chart data for Chart.js
            for day in forecast_data.get('forecastday', []):
                chart_labels.append(day['date'])
                chart_maxtemps.append(day['day']['maxtemp_c'])
                chart_mintemps.append(day['day']['mintemp_c'])
                chart_humidity.append(day['day']['avghumidity'])

        if raw_alerts:
            alerts_data = raw_alerts

    # --- Local Alerts and Forecasts from DB ---
    try:
        location_obj = Location.objects.get(name__iexact=query)
        local_alerts = WeatherAlert.objects.filter(location=location_obj, is_active=True)
        local_forecasts = WeatherForecast.objects.filter(location=location_obj).order_by('-forecast_time')
    except Location.DoesNotExist:
        local_alerts = WeatherAlert.objects.none()
        local_forecasts = WeatherForecast.objects.none()

    # --- Merge & Categorize Alerts ---
    all_alerts = []

    # API alerts
    if alerts_data and 'alerts' in alerts_data:
        for alert in alerts_data['alerts']:
            all_alerts.append({
                "source": "API",
                "alert_type": alert.get('event', 'Weather Alert'),
                "message": alert.get('description', ''),
                "severity": alert.get('severity', 'info').lower(),
                "start_time": alert.get('start'),
                "end_time": alert.get('end'),
            })

    # Local alerts
    for alert in local_alerts:
        all_alerts.append({
            "source": "Local",
            "alert_type": alert.alert_type,
            "message": alert.message,
            "severity": alert.severity.lower(),
            "start_time": alert.start_time,
            "end_time": alert.end_time,
        })

    # Categorize alerts
    categorized_alerts = {
        "info": [a for a in all_alerts if a['severity'] == 'info'],
        "warning": [a for a in all_alerts if a['severity'] == 'warning'],
        "critical": [a for a in all_alerts if a['severity'] == 'critical'],
    }

    local_current = local_forecasts.first() if local_forecasts else None

    # --- Analytics Calculations ---
    total_active_alerts = WeatherAlert.objects.filter(is_active=True).count()
    
    popular_loc_qs = UserLocation.objects.values('location__name').annotate(count=Count('location')).order_by('-count').first()
    popular_location = popular_loc_qs['location__name'] if popular_loc_qs else "N/A"
    
    local_stats = local_forecasts.aggregate(
        avg_temp=Avg('temperature'),
        total_precip=Sum('precipitation')
    )
    avg_temp = round(local_stats['avg_temp'], 1) if local_stats['avg_temp'] is not None else 0
    total_precip = round(local_stats['total_precip'], 1) if local_stats['total_precip'] is not None else 0
    
    cond_dist = list(local_forecasts.values('weather_description').annotate(count=Count('id')))
    cond_labels = [c['weather_description'] for c in cond_dist]
    cond_data = [c['count'] for c in cond_dist]

    context = {
        'location': location_name or '',
        'location_data': location_data,
        'current': current_data,
        'local_current': local_current,
        'forecast': forecast_data,
        'alerts': categorized_alerts,
        'local_forecasts': local_forecasts,
        # Analytics Data
        'total_active_alerts': total_active_alerts,
        'popular_location': popular_location,
        'avg_temp': avg_temp,
        'total_precip': total_precip,
        'cond_labels': cond_labels,
        'cond_data': cond_data,
        # Chart.js data
        'chart_labels': chart_labels,
        'chart_maxtemps': chart_maxtemps,
        'chart_mintemps': chart_mintemps,
        'chart_humidity': chart_humidity,
        "sparkline_data": sparkline_data,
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

@login_required
@require_GET
def weather_report(request):
    """
    Returns historical weather data for a given location and date range as JSON for report preview.
    """
    api_key = getattr(settings, 'WEATHER_API_KEY', None)
    location = request.GET.get('location')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    # Validate input
    if not (location and start_date and end_date):
        return JsonResponse({'error': 'All fields required.'}, status=400)
    if not api_key:
        return JsonResponse({'error': 'Weather API key not set.'}, status=403)

    # Fetch historical weather data (utils.fetch_historical_weather returns {"forecastday": [...]})
    data = utils.fetch_historical_weather(api_key, location, start_date, end_date)
    forecastdays = data.get("forecastday", [])

    if not forecastdays:
        return JsonResponse({'error': 'No data found for selected range.'}, status=404)

    preview = [
        {
            "date": day["date"],
            "avgtemp_c": day["day"].get("avgtemp_c"),
            "avghumidity": day["day"].get("avghumidity"),
            "condition": day["day"]["condition"].get("text"),
            "maxtemp_c": day["day"].get("maxtemp_c"),
            "mintemp_c": day["day"].get("mintemp_c"),
            "precip_mm": day["day"].get("totalprecip_mm"),
        }
        for day in forecastdays
        if "day" in day and "condition" in day["day"]
    ]
    return JsonResponse({"preview": preview})

@login_required
@require_GET
def download_report_pdf(request):
    api_key = getattr(settings, 'WEATHER_API_KEY', None)
    location = request.GET.get('location')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if not (location and start_date and end_date):
        return HttpResponse("Missing parameters", status=400)

    data = utils.fetch_historical_weather(api_key, location, start_date, end_date)
    forecastdays = data.get("forecastday", [])
    report_rows = [
        {
            "date": day["date"],
            "avgtemp_c": day["day"].get("avgtemp_c"),
            "avghumidity": day["day"].get("avghumidity"),
            "condition": day["day"]["condition"].get("text"),
            "maxtemp_c": day["day"].get("maxtemp_c"),
            "mintemp_c": day["day"].get("mintemp_c"),
            "precip_mm": day["day"].get("totalprecip_mm"),
        }
        for day in forecastdays
        if "day" in day and "condition" in day["day"]
    ]

    # Precompute chart points
    x_step = 50
    y_base = 180
    points_max = []
    points_min = []

    for i, row in enumerate(report_rows):
        points_max.append(f"{50 + i * x_step},{y_base - row['maxtemp_c']}")
        points_min.append(f"{50 + i * x_step},{y_base - row['mintemp_c']}")

    context = {
        "location": location,
        "start_date": start_date,
        "end_date": end_date,
        "report_rows": report_rows,
        "points_max": " ".join(points_max),
        "points_min": " ".join(points_min),
    }

    html_string = render_to_string('report_pdf.html', context)
    pdf_file = weasyprint.HTML(string=html_string).write_pdf()
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="weather_report_{location}_{start_date}_to_{end_date}.pdf"'
    return response
