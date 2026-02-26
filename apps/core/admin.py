"""
Core App - Admin Configuration
Location: apps/core/admin.py

Provides admin interface for ComponentRequirement model
"""

from django.contrib import admin
from .models import ComponentRequirement


@admin.register(ComponentRequirement)
class ComponentRequirementAdmin(admin.ModelAdmin):
    """
    Admin interface for ComponentRequirement model
    """
    
    list_display = [
        'component',
        'footwear_type',
        'tensile_min',
        'elongation_min',
        'tear_min',
        'durability_min',
        'breathability',
        'water_resistance',
    ]
    
    list_filter = [
        'component',
        'footwear_type',
    ]
    
    search_fields = [
        'component',
        'footwear_type',
        'recommended_categories',
        'priority_properties',
    ]
    
    readonly_fields = [
        'created_at',
        'updated_at',
    ]
    
    fieldsets = (
        ('Component Information', {
            'fields': (
                'component',
                'footwear_type',
            )
        }),
        ('Minimum Requirements', {
            'fields': (
                'tensile_min',
                'elongation_min',
                'tear_min',
                'durability_min',
                'breathability',
                'water_resistance',
            ),
        }),
        ('Recommendations', {
            'fields': (
                'recommended_categories',
                'priority_properties',
            ),
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )