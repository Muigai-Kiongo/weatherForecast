from django.contrib import admin
from .models import Profile, Location, UserLocation, WeatherForecast, WeatherAlert, Notification

# --- Customize Admin Site Titles ---
admin.site.site_header = "Weather Dashboard Admin"
admin.site.site_title = "Weather Forecast Admin Portal"
admin.site.index_title = "Manage Weather App Data"

# --- Register Models with Custom Display ---
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_units', 'preferred_language', 'receive_email_alerts')
    search_fields = ('user__username', 'preferred_language')
    list_filter = ('preferred_units', 'receive_email_alerts')

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'latitude', 'longitude', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)

@admin.register(UserLocation)
class UserLocationAdmin(admin.ModelAdmin):
    list_display = ('user', 'location', 'is_default', 'added_at')
    search_fields = ('user__username', 'location__name')
    list_filter = ('is_default', 'added_at')

@admin.register(WeatherForecast)
class WeatherForecastAdmin(admin.ModelAdmin):
    list_display = ('location', 'forecast_time', 'temperature', 'humidity', 'wind_speed', 'precipitation', 'weather_description')
    search_fields = ('location__name', 'weather_description')
    list_filter = ('forecast_time',)
    readonly_fields = ('weather_description', 'weather_icon')

    def save_model(self, request, obj, form, change):
        if obj.precipitation > 0:
            if obj.temperature <= 0:
                obj.weather_description = "Snowy"
                obj.weather_icon = "//cdn.weatherapi.com/weather/64x64/day/326.png"
            else:
                obj.weather_description = "Rainy"
                obj.weather_icon = "//cdn.weatherapi.com/weather/64x64/day/308.png"
        elif obj.wind_speed > 20:
            obj.weather_description = "Windy"
            obj.weather_icon = "//cdn.weatherapi.com/weather/64x64/day/248.png"
        elif obj.humidity > 70:
            obj.weather_description = "Cloudy"
            obj.weather_icon = "//cdn.weatherapi.com/weather/64x64/day/119.png"
        elif obj.temperature > 20:
            obj.weather_description = "Sunny"
            obj.weather_icon = "//cdn.weatherapi.com/weather/64x64/day/113.png"
        else:
            obj.weather_description = "Clear"
            obj.weather_icon = "//cdn.weatherapi.com/weather/64x64/day/113.png"
        super().save_model(request, obj, form, change)

@admin.register(WeatherAlert)
class WeatherAlertAdmin(admin.ModelAdmin):
    list_display = ('alert_type', 'location', 'severity', 'start_time', 'end_time', 'is_active')
    search_fields = ('alert_type', 'location__name', 'message')
    list_filter = ('severity', 'is_active', 'start_time', 'end_time')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'alert', 'method', 'is_read', 'sent_at')
    search_fields = ('user__username', 'alert__alert_type')
    list_filter = ('method', 'is_read', 'sent_at')
