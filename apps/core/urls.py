"""
URL Configuration for Core Views
Location: apps/core/urls.py (create new app if needed)

URL patterns matching the HTML templates
"""

from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    
    # Dashboard
    path('dashboard/', views.dashboard_view, name='dashboard'),

    path('', views.dashboard_view, name='home'),  # Default to dashboard
    
    # Search
    path('property-search/', views.property_search_view, name='property_search'),
    
    # Results
    path('results/', views.results_display_view, name='results'),
    path('results/<int:search_id>/', views.results_display_view, name='results_detail'),
]