# """
# AI Engine URLs - CNN Integration
# Location: apps/ai_engine/urls.py

# URL patterns for image-based material identification
# """

# from django.urls import path
# from . import views

# app_name = 'ai_engine'

# urlpatterns = [
#     # ── Page views ────────────────────────────────────────────────────────────
#     path('image-upload/',     views.image_upload_view,   name='image_upload'),
#     path('property-search/',  views.property_search_view, name='property_search'),
#     path('hybrid-search/',    views.hybrid_search_view,  name='hybrid_search'),
#     path('model-status/',     views.model_status_view,   name='model_status'),
#     path('help/',             views.help_guide,           name='help'),

#     # ── AJAX / API endpoints ──────────────────────────────────────────────────
#     path('api/predict/',          views.predict_api,          name='predict_api'),
#     path('api/property-search/',  views.property_search_api,  name='property_search_api'),
#     path('api/quick-search/',     views.quick_search_api,     name='quick_search_api'),

#     # ── Favorites ─────────────────────────────────────────────────────────────
#     path(
#         'favorites/save/<str:material_id>/',
#         views.save_result_to_favorites,
#         name='save_favorites',
#     ),
# ]

# """
# AI Engine URLs
# Location: apps/ai_engine/urls.py
# """

from django.urls import path
from . import views

app_name = 'ai_engine'

urlpatterns = [
    # Image-based search
    path('image-upload/', views.image_upload_view, name='image_upload'),
    
    # Property-based search
    path('property-search/', views.property_search_view, name='property_search'),
    path('api/property-search/', views.property_search_api, name='property_search_api'),
    
    # Material details
    path('material-detail/<str:material_id>/', views.material_detail_api, name='material_detail'),
    
    # Favorites
    path('save-favorite/<str:material_id>/', views.save_to_favorites, name='save_to_favorites'),
    
    # Model status
    path('model-status/', views.model_status_view, name='model_status'),
]