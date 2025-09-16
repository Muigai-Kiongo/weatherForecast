from django.urls import path
from . import views

urlpatterns = [
     path('dashboard/', views.weather_dashboard, name='weather_dashboard'),
    # path('', views.index, name='index'),
    # path('forecast', views.forecast, name='forecast'),
    # path('weather', views.weather, name='weather'),
]