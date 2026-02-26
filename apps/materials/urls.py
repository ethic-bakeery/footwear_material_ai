# apps/materials/urls.py
from django.urls import path
from . import views

app_name = 'materials'

urlpatterns = [
    path('', views.material_list, name='list'),
    path('<str:material_id>/', views.material_detail, name='detail'),
    path('category/<str:category>/', views.material_category, name='category'),
]