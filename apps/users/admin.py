"""
Users Admin
Location: apps/users/admin.py
"""

from django.contrib import admin
from .models import UserProfile, SearchHistory, FavoriteMaterial


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Admin interface for UserProfile"""
    
    list_display = [
        'user',
        'organization',
        'phone',
        'total_searches',
        'image_searches',
        'property_searches',
        'hybrid_searches',
    ]
    
    list_filter = [
        'organization',
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'user__first_name',
        'user__last_name',
        'organization',
        'phone',
    ]
    
    readonly_fields = [
        'total_searches',
        'image_searches',
        'property_searches',
        'hybrid_searches',
    ]
    
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Contact Information', {
            'fields': ('organization', 'phone')
        }),
        ('Preferences', {
            'fields': ('default_component', 'default_footwear_type')
        }),
        ('Statistics (Read-only)', {
            'fields': (
                'total_searches',
                'image_searches',
                'property_searches',
                'hybrid_searches'
            ),
            'classes': ('collapse',)
        }),
    )


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    """Admin interface for SearchHistory"""
    
    list_display = [
        'id',
        'user',
        'search_type',
        'created_at',
        'identified_material',
        'confidence_score',
        'is_deleted',
    ]
    
    list_filter = [
        'search_type',
        'created_at',
        'is_deleted',
        'used_tta',
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'identified_material__material_name',
        'image_filename',
    ]
    
    readonly_fields = [
        'created_at',
        'uploaded_image',
        'image_thumbnail',
        'search_duration_ms',
    ]
    
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'search_type', 'created_at')
        }),
        ('Image Data', {
            'fields': ('uploaded_image', 'image_thumbnail', 'image_filename'),
            'classes': ('collapse',)
        }),
        ('Property Data', {
            'fields': ('input_properties',),
            'classes': ('collapse',)
        }),
        ('Results', {
            'fields': ('identified_material', 'confidence_score', 'top_matches')
        }),
        ('Context', {
            'fields': ('target_component', 'footwear_type', 'user_notes'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('search_duration_ms', 'used_tta', 'is_deleted'),
            'classes': ('collapse',)
        }),
    )
    
    def has_delete_permission(self, request, obj=None):
        """Prevent hard delete - use soft delete instead"""
        return False


@admin.register(FavoriteMaterial)
class FavoriteMaterialAdmin(admin.ModelAdmin):
    """Admin interface for FavoriteMaterial"""
    
    list_display = [
        'id',
        'user',
        'material',
        'added_at',
    ]
    
    list_filter = [
        'added_at',
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'material__material_name',
        'material__material_id',
        'notes',
    ]
    
    readonly_fields = [
        'added_at',
    ]
    
    date_hierarchy = 'added_at'
    
    fieldsets = (
        ('Favorite', {
            'fields': ('user', 'material', 'added_at')
        }),
        ('Notes', {
            'fields': ('notes',),
        }),
    )