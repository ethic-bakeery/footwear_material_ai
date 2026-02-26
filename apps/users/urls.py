"""
Users App - URLs
Location: apps/users/urls.py

URL patterns for user authentication and profile management
"""

from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # Authentication
    path('register', views.register_view, name='register'),
    path('login', views.login_view, name='login'),
    path('logout', views.logout_view, name='logout'),
    
    # Profile
    path('profile/', views.profile_view, name='profile'),
    
    # Favorites
    path('favorites', views.favorites_view, name='favorites'),
    path('favorites/add/<str:material_id>/', views.favorite_add_view, name='favorite_add'),
    path('favorites/<int:favorite_id>/remove/', views.favorite_remove_view, name='favorite_remove'),
    

    
    # Search History
    path('history_export', views.history_export_view, name='history_export'),
    path('history', views.history_view, name='history'),
    path('history/<int:search_id>/', views.history_detail_view, name='history_detail'),
    path('history/<int:search_id>/delete/', views.history_delete_view, name='history_delete'),
]