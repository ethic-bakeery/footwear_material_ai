"""
Users Admin - Complete Implementation
Location: apps/users/admin.py
"""

from django.contrib import admin
from django.utils.html import format_html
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
        'created_at',
    ]
    
    list_filter = [
        'organization',
        'created_at',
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
        'created_at',
        'updated_at',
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
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    date_hierarchy = 'created_at'
    
    def has_add_permission(self, request):
        """Profiles are auto-created via signals"""
        return False


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    """Admin interface for SearchHistory"""
    
    list_display = [
        'id',
        'user',
        'search_type',
        'created_at',
        'identified_material_link',
        'confidence_score',
        'duration_display',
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
        'identified_material__material_id',
        'image_filename',
    ]
    
    readonly_fields = [
        'created_at',
        'uploaded_image_display',
        'thumbnail_display',
        'search_duration_ms',
        'top_matches_display',
        'properties_display',
    ]
    
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'search_type', 'created_at')
        }),
        ('Image Data', {
            'fields': ('uploaded_image_display', 'thumbnail_display', 'uploaded_image', 'image_filename'),
            'classes': ('collapse',)
        }),
        ('Property Data', {
            'fields': ('properties_display', 'input_properties'),
            'classes': ('collapse',)
        }),
        ('Results', {
            'fields': ('identified_material', 'confidence_score', 'top_matches_display', 'top_matches')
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
    
    def identified_material_link(self, obj):
        """Display material as link"""
        if obj.identified_material:
            return format_html(
                '<a href="/admin/materials/material/{}/change/">{}</a>',
                obj.identified_material.material_id,
                obj.identified_material.material_name
            )
        return '-'
    identified_material_link.short_description = 'Material'
    
    def duration_display(self, obj):
        """Display search duration"""
        if obj.search_duration_ms:
            if obj.search_duration_ms < 1000:
                return f"{obj.search_duration_ms}ms"
            else:
                return f"{obj.search_duration_ms / 1000:.2f}s"
        return '-'
    duration_display.short_description = 'Duration'
    
    def uploaded_image_display(self, obj):
        """Display uploaded image"""
        if obj.uploaded_image:
            return format_html(
                '<img src="{}" style="max-width: 200px; max-height: 200px;" />',
                obj.uploaded_image.url
            )
        return '-'
    uploaded_image_display.short_description = 'Uploaded Image'
    
    def thumbnail_display(self, obj):
        """Display thumbnail"""
        if obj.image_thumbnail:
            return format_html(
                '<img src="{}" style="max-width: 100px; max-height: 100px;" />',
                obj.image_thumbnail.url
            )
        elif obj.uploaded_image:
            return format_html(
                '<img src="{}" style="max-width: 100px; max-height: 100px;" />',
                obj.uploaded_image.url
            )
        return '-'
    thumbnail_display.short_description = 'Thumbnail'
    
    def top_matches_display(self, obj):
        """Display top matches in readable format"""
        if obj.top_matches:
            html = '<ul style="margin: 0; padding-left: 20px;">'
            for match in obj.top_matches[:5]:
                confidence = match.get('confidence', match.get('match_score', 0))
                html += f"<li>{match.get('material_name', 'Unknown')} - {confidence:.1f}%</li>"
            html += '</ul>'
            return format_html(html)
        return '-'
    top_matches_display.short_description = 'Top Matches'
    
    def properties_display(self, obj):
        """Display input properties in readable format"""
        if obj.input_properties:
            html = '<table style="border-collapse: collapse;">'
            for key, value in obj.input_properties.items():
                html += f'<tr><td style="padding: 2px 10px 2px 0; font-weight: bold;">{key}:</td><td style="padding: 2px 0;">{value}</td></tr>'
            html += '</table>'
            return format_html(html)
        return '-'
    properties_display.short_description = 'Input Properties'
    
    def has_delete_permission(self, request, obj=None):
        """Prevent hard delete - use soft delete instead"""
        return False
    
    actions = ['mark_as_deleted', 'restore_deleted']
    
    def mark_as_deleted(self, request, queryset):
        """Soft delete selected searches"""
        count = queryset.update(is_deleted=True)
        self.message_user(request, f'{count} search(es) marked as deleted.')
    mark_as_deleted.short_description = 'Mark selected as deleted'
    
    def restore_deleted(self, request, queryset):
        """Restore soft-deleted searches"""
        count = queryset.update(is_deleted=False)
        self.message_user(request, f'{count} search(es) restored.')
    restore_deleted.short_description = 'Restore selected searches'


@admin.register(FavoriteMaterial)
class FavoriteMaterialAdmin(admin.ModelAdmin):
    """Admin interface for FavoriteMaterial"""
    
    list_display = [
        'id',
        'user',
        'material_link',
        'material_category',
        'added_at',
        'has_notes',
    ]
    
    list_filter = [
        'added_at',
        'material__category',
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
    
    def material_link(self, obj):
        """Display material as link"""
        if obj.material:
            return format_html(
                '<a href="/admin/materials/material/{}/change/">{}</a>',
                obj.material.material_id,
                obj.material.material_name
            )
        return '-'
    material_link.short_description = 'Material'
    
    def material_category(self, obj):
        """Display material category"""
        return obj.material.category if obj.material else '-'
    material_category.short_description = 'Category'
    
    def has_notes(self, obj):
        """Display if notes exist"""
        return '✓' if obj.notes else '-'
    has_notes.short_description = 'Notes'