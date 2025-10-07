from django.urls import path
from . import views

urlpatterns = [
    path('', views.weather_dashboard, name='weather_dashboard'),
    path('add_favorite/', views.add_favorite_location, name='add_favorite_location'),
    path('remove_favorite/<int:loc_id>/', views.remove_favorite_location, name='remove_favorite_location'),
    path('set_default/<int:loc_id>/', views.set_default_location, name='set_default_location'),
    path('api/search_city/', views.search_city, name='search_city'),            # For city search AJAX
    path('api/weather_report/', views.weather_report, name='weather_report'),    # For historical report AJAX
    path('api/download_report_pdf/', views.download_report_pdf, name='download_report_pdf'),
]