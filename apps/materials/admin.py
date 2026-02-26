"""
Materials App - CORRECTED Admin Configuration
Location: apps/materials/admin.py

This version matches the CORRECTED Material model
Removed references to non-existent fields: comfort, abrasion_resistance, moisture_absorption
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Material, CategorySummary


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    """
    Admin interface for Material model - CORRECTED
    """
    
    list_display = [
        'material_id',
        'material_name',
        'category',
        'grade',
        'eco_friendly_badge',
        'breathability',
        'water_resistance',
        'durability_display',
        'reference_link',
    ]
    
    list_filter = [
        'category',
        'eco_friendly',
        'breathability',
        'water_resistance',
        'flexibility',
        'sustainability_rating',  # Changed from 'comfort' (doesn't exist)
    ]
    
    search_fields = [
        'material_id',
        'material_code',
        'material_name',
        'alternate_names',
        'description',
        'special_notes',
    ]
    
    readonly_fields = [
        'created_at',
        'updated_at',
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'material_id',
                'material_code',
                'material_name',
                'category',
                'grade',
                'description',
                'alternate_names',
            )
        }),
        ('Thickness Properties', {
            'fields': (
                'thickness_range',
                ('thickness_min', 'thickness_max', 'thickness_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Tensile Strength', {
            'fields': (
                ('tensile_strength_min', 'tensile_strength_max', 'tensile_strength_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Force', {
            'fields': (
                ('force_min', 'force_max', 'force_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Elongation', {
            'fields': (
                ('elongation_min', 'elongation_max', 'elongation_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Flex Cycles', {
            'fields': (
                ('flex_cycles_min', 'flex_cycles_max', 'flex_cycles_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Tear Strength', {
            'fields': (
                ('tear_strength_min', 'tear_strength_max', 'tear_strength_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Ratings', {
            'fields': (
                'hand_feel_rating',
                'durability_rating',
                'finish_quality_rating',
                'overall_rating',
            ),
        }),
        ('Density', {
            'fields': (
                ('density_min', 'density_max', 'density_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Cost', {
            'fields': (
                ('cost_min', 'cost_max', 'cost_avg'),
            ),
            'classes': ('collapse',),
        }),
        ('Performance Characteristics', {
            'fields': (
                'surface_description',
                'breathability',
                'water_resistance',
                'flexibility',
                'sustainability_rating',
            ),
        }),
        ('Sustainability', {
            'fields': (
                'eco_friendly',
            ),
        }),
        ('Additional Information', {
            'fields': (
                'special_notes',
                'reference_source',
                'reference_url',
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
    
    def eco_friendly_badge(self, obj):
        """Display eco-friendly status with colored badge"""
        colors = {
            'Yes': 'green',
            'No': 'red',
            'Maybe': 'orange',
        }
        color = colors.get(obj.eco_friendly, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.eco_friendly or 'N/A'
        )
    eco_friendly_badge.short_description = 'Eco-Friendly'
    
    def durability_display(self, obj):
        """Display durability rating with visual indicator"""
        if obj.durability_rating:
            rating = float(obj.durability_rating)
            # Color code based on rating
            if rating >= 8:
                color = 'green'
            elif rating >= 6:
                color = 'orange'
            else:
                color = 'red'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{}/10</span>',
                color,
                obj.durability_rating
            )
        return 'N/A'
    durability_display.short_description = 'Durability'
    
    def reference_link(self, obj):
        """Display reference URL as clickable link"""
        if obj.reference_url:
            return format_html(
                '<a href="{}" target="_blank" style="color: blue;">View Source</a>',
                obj.reference_url
            )
        return 'No reference'
    reference_link.short_description = 'Reference'
    
    actions = ['export_as_csv']
    
    def export_as_csv(self, request, queryset):
        """Export selected materials as CSV"""
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="materials_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Material ID', 'Material Name', 'Category', 'Grade',
            'Tensile Strength (avg)', 'Elongation (avg)', 'Durability',
            'Eco-Friendly', 'Reference URL'
        ])
        
        for material in queryset:
            writer.writerow([
                material.material_id,
                material.material_name,
                material.category,
                material.grade or '',
                material.tensile_strength_avg or '',
                material.elongation_avg or '',
                material.durability_rating or '',
                material.eco_friendly or '',
                material.reference_url or '',
            ])
        
        return response
    export_as_csv.short_description = "Export selected materials as CSV"


@admin.register(CategorySummary)
class CategorySummaryAdmin(admin.ModelAdmin):
    """
    Admin interface for CategorySummary model
    """
    
    list_display = [
        'category',
        'material_count_display',
        'description_short',
        'applications_short',
    ]
    
    search_fields = [
        'category',
        'description',
        'typical_applications',
    ]
    
    readonly_fields = [
        'material_count',
        'created_at',
        'updated_at',
    ]
    
    fieldsets = (
        ('Category Information', {
            'fields': (
                'category',
                'material_count',
            )
        }),
        ('Details', {
            'fields': (
                'description',
                'typical_applications',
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
    
    def material_count_display(self, obj):
        """Display material count with badge"""
        return format_html(
            '<span style="background-color: #4CAF50; color: white; padding: 3px 10px; border-radius: 3px; font-weight: bold;">{}</span>',
            obj.material_count
        )
    material_count_display.short_description = 'Material Count'
    
    def description_short(self, obj):
        """Display truncated description"""
        if obj.description:
            return obj.description[:100] + '...' if len(obj.description) > 100 else obj.description
        return 'N/A'
    description_short.short_description = 'Description'
    
    def applications_short(self, obj):
        """Display truncated applications"""
        if obj.typical_applications:
            return obj.typical_applications[:100] + '...' if len(obj.typical_applications) > 100 else obj.typical_applications
        return 'N/A'
    applications_short.short_description = 'Applications'
    
    actions = ['update_material_counts']
    
    def update_material_counts(self, request, queryset):
        """Update material counts for selected categories"""
        for category_summary in queryset:
            category_summary.update_material_count()
        self.message_user(request, f"Updated material counts for {queryset.count()} categories.")
    update_material_counts.short_description = "Update material counts"


# Customize admin site header and title
admin.site.site_header = "FDDI Footwear Materials Database"
admin.site.site_title = "Materials DB Admin"
admin.site.index_title = "Welcome to FDDI Materials Database Administration"