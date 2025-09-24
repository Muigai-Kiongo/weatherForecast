from django.urls import path
from . import views

urlpatterns = [
    path('', views.weather_dashboard, name='weather_dashboard'),
    path('add_favorite/', views.add_favorite_location, name='add_favorite_location'),
    path('remove_favorite/<int:loc_id>/', views.remove_favorite_location, name='remove_favorite_location'),
    path('set_default/<int:loc_id>/', views.set_default_location, name='set_default_location'),
]