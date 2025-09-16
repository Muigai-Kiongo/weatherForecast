from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    preferred_units = models.CharField(
        max_length=10,
        choices=[('metric', 'Metric (°C, m/s)'), ('imperial', 'Imperial (°F, mph)')],
        default='metric'
    )
    preferred_language = models.CharField(max_length=10, default='en')
    receive_email_alerts = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username}'s profile"


class Location(models.Model):
    name = models.CharField(max_length=100)  # e.g., "Nairobi"
    latitude = models.DecimalField(max_digits=8, decimal_places=5)
    longitude = models.DecimalField(max_digits=8, decimal_places=5)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class UserLocation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='locations')
    location = models.ForeignKey(Location, on_delete=models.CASCADE)
    is_default = models.BooleanField(default=False)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'location')

    def __str__(self):
        return f"{self.user.username} - {self.location.name}"

class WeatherForecast(models.Model):
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='forecasts')
    forecast_time = models.DateTimeField()  # Time the forecast is for
    temperature = models.FloatField()
    humidity = models.FloatField()
    wind_speed = models.FloatField()
    precipitation = models.FloatField(default=0.0)
    weather_description = models.CharField(max_length=255)
    weather_icon = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)  # Track last update time

    class Meta:
        unique_together = ('location', 'forecast_time')
        ordering = ['-forecast_time']

    def __str__(self):
        return f"Forecast for {self.location.name} at {self.forecast_time}"


class WeatherAlert(models.Model):
    SEVERITY_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
    ]

    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='alerts')
    alert_type = models.CharField(max_length=50)  # e.g., "Flood", "Storm", "Heatwave"
    message = models.TextField()
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='info')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.alert_type} alert for {self.location.name}"


class Notification(models.Model):
    METHOD_CHOICES = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('in_app', 'In-App'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    alert = models.ForeignKey(WeatherAlert, on_delete=models.CASCADE, related_name='notifications')
    sent_at = models.DateTimeField(auto_now_add=True)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Notification to {self.user.username} via {self.method}"
